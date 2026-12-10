# Offline validation

Run tests/validate_offline.py to check Python syntax, Python/notebook source equality, empty notebook outputs, eight isolated price cases, CSV writing behavior, embedded JavaScript syntax, and three synthetic listing fixtures.

The recorded result is in validation.json. The JavaScript fixture suite includes a normal hydrated card, a data-price preference case, and a deliberate reproduction of the title-only fallback defect. A passing defect-reproduction case means the limitation is understood; it does not mean extraction is correct in that scenario.

The helper tests extract only four reviewed synchronous functions using Python's abstract syntax tree. They do not import or execute the scraper module. JavaScript runs in Node's VM against a limited local tree adapter. The adapter implements only selectors used by the extraction routine, uses synthetic 100-by-100 rectangles, and recognizes only inline display:none or visibility:hidden. It is not a browser, full HTML parser, CSS layout engine, or hydration simulation.

No browser, live website, dependency installation, or external service is used. Tests do not establish current selectors, price correctness, store selection, full catalog coverage, Playwright integration, crash safety, or runtime behavior on another operating system. Exact historical dependency versions were not available.
