// Self-contained limited DOM adapter copied from the NAPA offline validation tooling.
// No browser, network or third-party modules. Not a full CSS/layout/HTML engine.
const fs = require('node:fs');
const vm = require('node:vm');
const input = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

function splitOutside(s, delimiter) {
  let q = null, bracket = 0, buf = '', out = [];
  for (const c of s) {
    if (q) { buf += c; if (c === q) q = null; continue; }
    if (c === '"' || c === "'") { q = c; buf += c; continue; }
    if (c === '[') bracket++;
    if (c === ']') bracket--;
    if (!bracket && c === delimiter) { if (buf.trim()) out.push(buf.trim()); buf = ''; }
    else buf += c;
  }
  if (buf.trim()) out.push(buf.trim());
  return out;
}
function matchesSimple(el, selector) {
  let s = selector;
  const tag = s.match(/^[A-Za-z][\w-]*/);
  if (tag) { if (el.tagName.toLowerCase() !== tag[0].toLowerCase()) return false; s = s.slice(tag[0].length); }
  while (s.length) {
    const cls = s.match(/^\.([\w-]+)/);
    if (cls) { if (!el.classList.includes(cls[1])) return false; s=s.slice(cls[0].length); continue; }
    const attr = s.match(/^\[([\w-]+)(?:(\^=|=)['"]([^'"]*)['"])?\]/);
    if (attr) {
      const value = el.getAttribute(attr[1]);
      if (value === null || (attr[2] === '=' && value !== attr[3]) || (attr[2] === '^=' && !value.startsWith(attr[3]))) return false;
      s=s.slice(attr[0].length); continue;
    }
    throw new Error('Unsupported selector in offline adapter: ' + selector);
  }
  return true;
}
function matches(el, selector) {
  return splitOutside(selector, ',').some(group => {
    const parts = splitOutside(group, ' ');
    if (!matchesSimple(el,parts.pop())) return false;
    let p = el.parentElement;
    while(parts.length) {
      const part = parts.pop();
      while(p && !matchesSimple(p,part)) p=p.parentElement;
      if(!p) return false;
      p=p.parentElement;
    }
    return true;
  });
}
function inflate(obj, parent=null) {
  if (typeof obj === 'string') return obj;
  const el={tagName:obj.tag.toUpperCase(),attrs:obj.attrs,parentElement:parent,children:[],
    classList:(obj.attrs.class || '').split(/\s+/).filter(Boolean),
    getAttribute(name) {return Object.hasOwn(this.attrs,name) ? this.attrs[name] : null;},
    getBoundingClientRect(){return {width:100,height:100};},
    querySelectorAll(selector){
      const found=[];
      const visit=n=>{for(const child of n.children){if(typeof child==='string')continue;if(matches(child,selector))found.push(child);visit(child);}};
      visit(this); return found;
    },
    querySelector(selector){return this.querySelectorAll(selector)[0] || null;}
  };
  el.children=obj.children.map(c=>inflate(c,el));
  Object.defineProperty(el,'textContent',{get(){return this.children.map(c=>typeof c==='string'?c:c.textContent).join('');}});
  return el;
}
const cases=input.cases.map(c=>{
  const document=inflate(c.tree);
  const context={document,location:{href:input.startUrl},URL,
    getComputedStyle(el){const style=el.attrs.style || '';return {visibility:/visibility\s*:\s*hidden/.test(style)?'hidden':'visible',display:/display\s*:\s*none/.test(style)?'none':'block'};}};
  // Exact original GRID_JS runs only on a local synthetic object tree.
  const actual=new vm.Script('('+input.grid+'\n)()').runInNewContext(context,{timeout:2000});
  const row=actual.items[0];
  const assertions=Object.entries(c.expected).map(([key,value])=>({key,expected:value,actual:row?.[key]??null,passed:(row?.[key]??null)===value}));
  const passed=assertions.every(x=>x.passed)&&actual.items.length===1&&actual.mode===c.expectedMode;
  return {name:c.name,provenance:c.provenance,classification:c.classification,expectedMode:c.expectedMode,actual,assertions,status:passed?'passed':'failed'};
});
process.stdout.write(JSON.stringify({gridCases:cases},null,2));
