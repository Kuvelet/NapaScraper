"""Offline checks of preserved source and synthetic examples; never imports scraper."""
import argparse
import ast
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import typing
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]


class TreeParser(HTMLParser):
    """Limited fragment adapter, not an HTML5 parser or browser layout engine."""
    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
            'link', 'meta', 'param', 'source', 'track', 'wbr'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = {'tag': 'document', 'attrs': {}, 'children': []}
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = {'tag': tag, 'attrs': {k: v or '' for k, v in attrs}, 'children': []}
        self.stack[-1]['children'].append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i]['tag'] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1]['children'].append(data)


def constants_from(tree):
    constants = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                constants[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                pass
    return constants


def helper_checks(tree):
    names = {'parse_price', 'ensure_csv', 'append_row', 'write_csv_atomic'}
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert len(selected) == len(names)
    namespace = {'os': os, 'csv': csv, 're': re, 'Optional': typing.Optional,
                 'Dict': typing.Dict, 'Any': typing.Any, 'List': typing.List}
    exec(compile(ast.Module(body=selected, type_ignores=[]), '<isolated reviewed helpers>', 'exec'), namespace)
    price_cases = [(None, None), ('', None), ('$49.99', 49.99), ('$1,234.56', 1234.56),
                   ('$0.00', 0.0), ('$49', None), ('no price', None), ('-$12.34', 12.34)]
    for token, expected in price_cases:
        actual = namespace['parse_price'](token)
        assert actual == expected, (token, actual, expected)
    with tempfile.TemporaryDirectory(prefix='napa-offline-') as temp:
        path = Path(temp) / 'sample.csv'
        headers = ['part_number', 'itemtitle', 'price_raw']
        rows = [{'part_number': '00123', 'itemtitle': 'Example, support "A"', 'price_raw': '$49.99'},
                {'part_number': 'DEMO2', 'itemtitle': 'Unicode sample ü', 'price_raw': ''}]
        namespace['ensure_csv'](str(path), headers)
        for row in rows:
            namespace['append_row'](str(path), row, headers)
        saved = path.read_bytes()
        namespace['ensure_csv'](str(path), headers)
        assert path.read_bytes() == saved
        with path.open(encoding='utf-8', newline='') as f:
            assert list(csv.DictReader(f)) == rows
        namespace['write_csv_atomic'](str(path), headers, rows[:1])
        with path.open(encoding='utf-8', newline='') as f:
            assert list(csv.DictReader(f)) == rows[:1]
        assert not Path(str(path) + '.tmp').exists()
    return {'priceCasesPassed': len(price_cases), 'csvChecksPassed': 4,
            'scope': 'Reviewed synchronous helpers only; normal filesystem round-trip, not crash safety.',
            'negativeSignBehaviorPreserved': 'The original parser returns 12.34 for -$12.34.'}


def collect_js(tree, constants):
    snippets = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr not in {'evaluate', 'wait_for_function', 'add_init_script'}:
            continue
        value = node.args[0] if node.args else None
        script = value.value if isinstance(value, ast.Constant) and isinstance(value.value, str) else constants.get(value.id) if isinstance(value, ast.Name) else None
        if script is not None:
            snippets.append({'line': node.lineno, 'method': node.func.attr, 'script': script})
    return snippets


def grid_cases():
    body = '''<div class="geo-pod-title"><a class="geo-prod_pod_title" href="/en/p/DEMO_00123" title="Example lift support">Example lift support</a></div>
<div class="geo-pod-normal-text"><span class="geo-pod-bold-text">Part #:</span> DEMO 00123</div>
<div class="geo-pod-price-cost">$49.99</div>'''
    expected = {'title': 'Example lift support', 'part_number': 'DEMO 00123', 'price_raw': '$49.99',
                'product_url': 'https://example.invalid/en/p/DEMO_00123'}
    cases = [
        {'name': 'synthetic_hydrated_card', 'html': '<geo-product-list-item class="hydrated">' + body + '</geo-product-list-item>',
         'expectedMode': 'cards', 'expected': expected, 'classification': 'synthetic extraction expectation'},
        {'name': 'synthetic_data_price_preferred', 'html': '<geo-product-list-item class="hydrated">' + body.replace('class="geo-pod-price-cost"', 'class="geo-pod-price-cost" data-price="25"') + '</geo-product-list-item>',
         'expectedMode': 'cards', 'expected': dict(expected, price_raw='$25.00'), 'classification': 'synthetic extraction expectation'},
        {'name': 'fallback_title_only_defect', 'html': '<div class="example-pod">' + body + '</div>',
         'expectedMode': 'fallback', 'expected': dict(expected, part_number=None, price_raw=None, product_url=None),
         'classification': 'known bug reproduction, not desired behavior'},
    ]
    for case in cases:
        parser = TreeParser()
        parser.feed(case.pop('html'))
        parser.close()
        case['tree'] = parser.root
        case['provenance'] = 'New fictional markup; no website response or company data.'
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, help='Optional output JSON path; defaults to console only.')
    args = parser.parse_args()
    source = (ROOT / 'napa_scraper.py').read_bytes()
    tree = ast.parse(source.decode('utf-8'))
    compile(tree, 'napa_scraper.py', 'exec')
    constants = constants_from(tree)
    notebook = json.loads((ROOT / 'NapaScraper_V4_0.ipynb').read_text(encoding='utf-8'))
    cells = [cell for cell in notebook['cells'] if cell['cell_type'] == 'code']
    assert ''.join(''.join(c['source']) for c in cells).encode('utf-8') == source
    assert all(c['execution_count'] is None and c['outputs'] == [] for c in cells)
    assert notebook['nbformat'] == 4
    cell_ids = [c['id'] for c in notebook['cells']]
    assert len(cell_ids) == len(set(cell_ids))
    assert all(re.fullmatch(r'[A-Za-z0-9_-]{1,64}', c) for c in cell_ids)
    config = json.loads((ROOT / 'config.example.json').read_text(encoding='utf-8'))
    for key, value in config['settings'].items():
        expected = list(constants[key]) if isinstance(constants[key], tuple) else constants[key]
        assert value == expected, key
    report = {'schemaVersion': 1, 'preparedDate': '2026-12-10', 'pythonVersion': sys.version.split()[0],
              'sourceSha256': hashlib.sha256(source).hexdigest(), 'pythonSyntaxPassed': True,
              'notebookSourceEqual': True, 'notebookUnexecuted': True, 'configurationReferenceMatches': True,
              'helpers': helper_checks(tree), 'scraperImported': False, 'scraperExecuted': False,
              'networkUsed': False, 'browserStarted': False, 'dependenciesInstalled': False}
    node = shutil.which('node')
    if node:
        snippets = collect_js(tree, constants)
        js_parser = "const fs=require('node:fs'),vm=require('node:vm');const x=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(x.map(s=>{new vm.Script('('+s.script+'\\n)');return {line:s.line,method:s.method,passed:true};})));"
        parsed = subprocess.run([node, '-e', js_parser], input=json.dumps(snippets), text=True, capture_output=True, check=True, timeout=20)
        with tempfile.TemporaryDirectory(prefix='napa-grid-') as temp:
            payload_path = Path(temp) / 'payload.json'
            payload = {'grid': constants['GRID_JS'], 'startUrl': 'https://example.invalid/en/search?text=example', 'cases': grid_cases()}
            payload_path.write_text(json.dumps(payload), encoding='utf-8')
            evaluated = subprocess.run([node, str(ROOT / 'tests/offline_grid_check.js'), str(payload_path)], text=True, capture_output=True, check=True, timeout=20)
        outcomes = json.loads(evaluated.stdout)['gridCases']
        assert all(case['status'] == 'passed' for case in outcomes), outcomes
        report['javascript'] = {'nodeVersion': subprocess.check_output([node, '--version'], text=True).strip(),
                                'parseChecks': json.loads(parsed.stdout), 'gridCases': outcomes,
                                'gridCasesPassed': len(outcomes), 'knownBugsReproduced': 1}
    else:
        report['javascript'] = {'status': 'skipped', 'reason': 'Node.js not found; no JavaScript syntax or DOM tests executed.'}
    output = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output, encoding='utf-8')
    print(output)


if __name__ == '__main__':
    main()
