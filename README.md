# NAPA Product & Price Scraping

Reviewing a retailer's product range means bringing together information spread across many listing pages. A useful comparison needs the product name, part number, price and source link together, with a record of when the observation was made.

I built this Python browser-automation workflow to collect that information from NAPA search results. It turns listing cards into structured CSV files that can be reviewed outside the website. The original requirement focused on lift-support listings and allowed a person to choose the browsing location before collection began.

## From search results to reviewable records

Each observation keeps the title, displayed part number, extracted price text, numeric price, product link and UTC timestamp. For example, the existing fictional fixture turns an "Example lift support" card with part number `DEMO 00123` and a displayed `$49.99` price into one row. The price remains available both as text and as `49.99` for sorting or analysis.

Two outputs serve different review needs: a current-run snapshot shows the observations collected in that session, while a history file appends observations across runs.

## How the collection works

1. Load the configured search page, reusing saved browser state when available, and allow manual location setup.
2. Wait for product cards to appear and their count to stabilize briefly.
3. Read each visible card's fields, preferring its structured price attribute before looking for price text.
4. Append completed rows to history and refresh the run snapshot after each page.
5. Follow the next-page control, using its destination URL if the click fails. Stop when navigation ends, repeats a visited URL, or reaches the page limit.

The primary extraction path works within each product card, keeping the title, identifier and price associated with the same listing. Incremental saving retains completed observations as the collection proceeds. The visited-page check addresses navigation loops; it is separate from product matching.

## Technologies and design

| Technology | Role |
|---|---|
| Python | Coordinates page processing, price conversion, timestamps and file writes. |
| Playwright and Chromium | Load rendered pages, maintain the browsing session and operate pagination. |
| JavaScript | Reads product fields from the page's rendered elements. |
| CSV | Stores current-run and historical observations in tabular files. |
| Jupyter | Provides a notebook interface to the same collection code. |

One browser context and one page support the sequential workflow. Saved browser state carries cookies and preferences between sessions; it is distinct from the observation files.

## My contribution and practical value

I defined the listing-based collection requirements, selected the output fields and manual store-selection step, and iterated on extraction and pagination using page markup and error reports. Playwright provides browser control; the project-specific work connects NAPA's listing structure to a consistent observation record.

The resulting files give product and pricing reviewers a table they can filter, compare and trace back to individual listings. Keeping extracted price text beside the numeric value also makes parsing decisions inspectable.

## Current scope

The repository contains the complete v4.0 source, a matching notebook, fictional examples and existing offline verification. Recorded checks cover eight price cases, CSV writing, three listing fixtures, embedded JavaScript syntax and source/notebook consistency. They establish those local behaviors; current live-site compatibility and business impact have not been measured.

This is listing-page collection. The output does not verify or record the selected store, and history retains repeated observations rather than maintaining a deduplicated product catalog. Extraction and persistence edge cases are documented in the technical notes. The public source preserves the original behavior; private conversations, browser sessions and real datasets are excluded.

## Implementation references

- [Collection source](napa_scraper.py) and [notebook](NapaScraper_V4_0.ipynb)
- [Architecture, output fields and detailed behavior](docs/TECHNICAL_CONTEXT.md)
- [Verification scope and evidence](docs/VALIDATION.md)
- [Source provenance and public-package changes](docs/PROVENANCE.md)

Built by [Can Kuvelet](https://kuvelet.github.io/portfolio/).
