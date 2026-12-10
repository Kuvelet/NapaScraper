# Recreate this project on another computer

This file is the operational handoff for a future Codex chat or developer. It is intentionally separate from the portfolio README.

## Prerequisites and version status

- Python 3 with venv and pip. The source and standard-library helpers were checked with Python 3.14.5 on Windows. No fresh Playwright runtime was installed for this package, so this is not a tested browser-environment version claim.
- A desktop session for the visible Chromium browser and manual ZIP/store step.
- Network access for dependency installation and, when deliberately requested, NAPA access.
- Node.js for the additional offline JavaScript checks. Validation used Node.js v24.22.3. Node is not a scraper runtime dependency.

The recovered program did not provide a dependency lock. requirements.txt and requirements-notebook.txt therefore declare dependencies without claiming exact historical versions. After an authorized installation and runtime check, save the resolved versions and browser version as a dated environment record. A package freeze alone does not capture OS-level browser dependencies or website behavior.

## Windows setup

Clone or download the complete repository to a writable directory. Open PowerShell in that directory. With the user's authorization to install dependencies:

```powershell
python --version
.\setup.ps1 -Notebook
```

The helper creates a local .venv, installs the notebook requirements, and downloads the Playwright Chromium version matched to the installed package. Omit -Notebook when only command-line execution is wanted. If PowerShell policy prevents script execution, use the equivalent individual commands rather than changing machine policy:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-notebook.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

Use this interpreter for all project commands. Selecting the project environment avoids mixing package installations from another scraper.

## macOS or Linux setup

The Python source has no machine-specific paths. With explicit authorization to install:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-notebook.txt
.venv/bin/python -m playwright install chromium
```

Linux may require system libraries for Chromium. Inspect the Playwright installation error and the current official platform requirements before installing OS packages. A desktop/display is needed for the default visible browser. These platforms were not executed during preparation.

## Configuration

Edit the SETTINGS constants near the top of napa_scraper.py. Apply the same changes in the notebook code cell if using the notebook. config.example.json documents the original defaults; it is **not loaded by the program**.

| Setting | Meaning |
|---|---|
| START_URL | Search-result URL; defaults to the NAPA lift-support search. No input CSV is used. |
| HEADLESS | False keeps Chromium visible for the manual setup step. |
| MAX_PAGES | Maximum extracted page iterations; the original loop can navigate once beyond the cap. |
| READ_DELAY_SEC / PAGE_DELAY_SEC | Random delay ranges. They are not guarantees about total click cadence. |
| HISTORY_CSV / RUN_CSV | Relative output paths, resolved from the working directory. |
| STORAGE_STATE_PATH | Local browser state path; may contain cookies and local storage. |
| ENABLE_DIAGNOSTICS | Whether to overwrite diag_cards.html after extraction. |

Keep a separate output directory or back up old outputs before changing schema. The program appends to history without validating headers. It does not read old results to resume or skip products.

## Open a notebook without scraping

On Windows, double-click open-jupyter.cmd, or run:

```powershell
.\.venv\Scripts\python.exe -m jupyterlab --ServerApp.ip=127.0.0.1 --ServerApp.root_dir=. --ServerApp.default_url=/lab/tree/NapaScraper_V4_0.ipynb
```

On macOS/Linux, run the corresponding .venv/bin/python command from the repository root. Select the kernel belonging to this .venv. Opening the notebook does not run its code cell; executing the cell begins live scraping. The notebook contains the complete script source, including its notebook-aware runner.

## Deliberate live execution

Only after current user authorization to access the website, run .\run.ps1 on Windows, or .venv/bin/python napa_scraper.py from the repository root on macOS/Linux. The Windows launcher anchors the working directory to its own location.

During the 30-second visible-browser pause, accept cookies and choose the ZIP/store. The code does not confirm the chosen store or persist its identity in output. It then begins collecting and paginating. To request a small test, first reduce MAX_PAGES in the source being run; note the documented one-extra-navigation behavior. Keep test outputs separate from existing history.

## Files produced by a run

- napa_parts_history.csv: append per observation, including repeated observations across runs.
- napa_parts_run.csv: current invocation snapshot after each page and after successful cleanup.
- napa_state.json: browser storage state, loaded on startup and saved once after the manual step.
- diag_cards.html: overwritten markup snippets when diagnostics are enabled.

All are ignored by Git. Do not commit state, real diagnostics, or real datasets without a separate review. The examples directory contains fictional schema examples only.

## Offline validation

```powershell
python tests/validate_offline.py
```

This uses Python's standard library and invokes Node only for JavaScript parsing and synthetic DOM fixture checks. It never imports the scraper, launches a browser, or uses the network. Node checks are clearly reported as skipped when Node is unavailable. docs/validation.json contains the recorded preparation result. Run with --report path.json to save a new report without overwriting the preparation record.

After installation, an import-only environment check can verify the package itself without running the scraper:

```powershell
.\.venv\Scripts\python.exe -c "from playwright.async_api import async_playwright; print('Playwright import available')"
.\.venv\Scripts\python.exe -m pip check
```

Those environment checks were not run for this package. Offline checks are not substitutes for a separately authorized, bounded live validation.
