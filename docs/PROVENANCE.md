# Source provenance and public-package adaptations

Prepared December 10, 2026. This repository contains the complete latest NAPA v4.0 source recovered from the owner's project history. It does not contain reconstructed missing code. The original recovery materials are preserved separately; this repository does not need them to operate.

The SHA-256 of napa_scraper.py is:

```text
66f2fbd901552200cb02e993b8e0362d8aca2eef3bb6e0230fa700aa1f1fa303
```

That file is byte-identical to the complete v4.0 source in the owner-held archive. No extraction, timing, pagination, state, or persistence behavior was changed. Known defects remain documented in TECHNICAL_CONTEXT.md.

## Adaptations

| File or group | Public-package change |
|---|---|
| NapaScraper_V4_0.ipynb | Updated introductory Markdown to describe this independent repository. Code remains identical and unexecuted. The notebook is a generated container, not an original supplied attachment. |
| config.example.json | Changed reference metadata to the public source location. Original settings remain unchanged, and the program still does not load this file. |
| requirements.txt | Declares Playwright and nest_asyncio. The latter is also needed by the original script's RuntimeError fallback, so it is included in runtime dependencies. |
| requirements-notebook.txt | Adds JupyterLab and ipykernel as optional recreation tooling. No historical dependency versions or unverified lockfile were invented. |
| setup.ps1 / run.ps1 | Adapted existing helpers to the independent package; added an explicit Python command parameter to setup and updated documentation pointers. |
| open-jupyter.cmd | New launcher opens the notebook in JupyterLab without executing its cell. |
| tests/validate_offline.py | New standalone validator, adapted from reviewed source-recovery helper and fixture checks. It operates on the public source and fictional fixtures without sibling projects or archives. |
| tests/offline_grid_check.js | Copied limited local DOM adapter. Only its introductory provenance comment changed. |
| examples | New fictional output schema example. It is not recovered or live-scraped data. |
| Documentation and .gitignore | New public explanation, agent handoff, recreation instructions, and runtime-file exclusions. |

Machine-readable source-file hashes and adaptation notes are in provenance.json. Original-relative paths in that file identify the private source snapshot for auditing; they are not required files or cross-repository links.

## Sanitization and exclusions

The complete scraper contains public retailer URLs and relative local filenames. No company database connection, credential, personal machine path, production input, or production output is needed by its implementation. Supporting documentation uses repository-relative paths and generic setup commands.

Browser state, cookies, installed environments, real diagnostics, real datasets, private conversation exports, earlier versions, and recovery account identifiers are excluded. Original raw website markup is replaced with clearly fictional test fixtures in this public package. Historical originals were not edited.

No new live scraping, dependency installation, GitHub commit, or publication was performed during this preparation.
