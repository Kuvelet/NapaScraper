# NapaScraper continuation instructions

Read README.md, docs/TECHNICAL_CONTEXT.md, docs/RECREATE.md, docs/VALIDATION.md, and docs/PROVENANCE.md before changing this project.

## Purpose and source boundary

This is the complete NAPA v4.0 listing scraper, prepared as an independent public repository. napa_scraper.py is byte-identical to the recovered latest complete source. The notebook code is the same source; its introductory Markdown is a public-package adaptation. Original conversation archives and earlier versions remain in the owner's separate local archive and are not dependencies of this repository.

The input is START_URL, not parts.csv. Preserve the 30-second manual cookie/ZIP/store step unless the user asks to change it. The scraper reads listing cards and clicks pagination; it has no explicit scrolling or product-detail visits. State loads at startup and saves once after the manual pause. It has no restart/resume or deduplication.

The last historical discussion suggested slower click timings, but did not supply a complete replacement. The v4.0 constants remain READ_DELAY_SEC=(1.0,1.8) and PAGE_DELAY_SEC=(1.2,2.4). Do not silently apply historical fragments or remove the direct-navigation fallback.

## Recreating on another computer

Follow docs/RECREATE.md. The repository includes complete source, notebook, dependency declarations, optional PowerShell setup, a script launcher, a Jupyter launcher, synthetic examples, and offline tests. It does not include an installed environment, browser binaries, cookies, company data, or a historical dependency lock. Python 3.14.5 was used for static/helper validation; a fresh Playwright environment was not installed or live-tested for this package. Record the dependency versions and browser version after a future authorized installation and smoke test.

Opening the notebook does not execute it. Running its code cell, run.ps1, or napa_scraper.py starts live scraping. setup.ps1 downloads dependencies and Chromium. Require current user authorization for installations or live website activity; a request merely to inspect or edit this repository is not permission to scrape. Never execute or import the scraper to perform a syntax check. The offline validator extracts reviewed helpers with AST and runs JavaScript only in a synthetic local adapter.

## Known issues and changes

The fallback can return title-only rows, readiness checks counts rather than price completeness, CSV snapshots have a non-atomic fallback, cleanup can skip the final save, and the broad RuntimeError handler can run main twice. These are preserved and documented. Reproduce a defect offline, make a separately documented change, and update matching Python/notebook source together when fixing it. Do not describe the current implementation as production-ready or claim tests establish live extraction accuracy.

Do not put installation commands in the portfolio README. Keep its business story, implementation overview, contribution, and evidence boundaries readable; place operational instructions here and in docs/RECREATE.md. Keep runtime state, diagnostics, and actual outputs out of version control. Fictional examples must stay explicitly labeled. No live scraping, dependency installation, or publication occurred during draft preparation.
