# NAPA Listing & Pricing Scraper

Collect product titles, part numbers, displayed prices, and product links from NAPA search-result pages into CSV files for review and analysis.

## The business problem

Product information can be spread across many pages of a retailer's catalog. Reviewing each listing manually makes it difficult to assemble a consistent set of observations for comparison. For this project, the requested workflow started with NAPA's lift-support search results and needed the information already visible on each listing card.

The collection also needed to allow a person to choose a ZIP code or store before reading prices, because the browsing context can affect what the website displays.

## What I built

I developed a Python scraper that opens a visible browser, allows a 30-second manual setup step, collects listing-card fields, and follows the enabled **Next Page** control. It produces a file for the current run and a separate history file that accumulates observations.

For example, a listing for a lift support becomes a row containing its title, displayed part number, price text, numeric price, product link, and UTC observation time. The following row is **fictional** and illustrates the output format; it is not a captured NAPA price.

| Item title | Part number | Price text | Numeric price | Currency |
|---|---|---|---:|---|
| Example lift support | DEMO 00123 | $49.99 | 49.99 | USD |

The source uses a search URL as input. It does not require a part-number spreadsheet, open individual product pages, or explicitly scroll the page. Browser automation may scroll the pagination control into view when clicking it.

## How it works

1. Open the configured search URL in Chromium and load saved browser state when available.
2. Pause for a person to accept cookies and select the appropriate ZIP code or store.
3. Wait for product cards to appear and their count to stabilize, then extract fields from each visible card.
4. Append each row to history and save a snapshot of the current run after each page.
5. Click **Next Page**, with direct navigation to its URL as a fallback, and repeat until a stopping condition is reached.

```mermaid
flowchart LR
    A[Search URL] --> B[Manual ZIP / store setup]
    B --> C[Product listing cards]
    C --> D[Field extraction]
    D --> E[History CSV and run snapshot]
    E --> F{Next page available?}
    F -->|Yes| C
    F -->|No| G[Finish]
```

## Technologies and system design

| Technology | Role |
|---|---|
| Python | Coordinates the collection loop, timestamps, delays, and file persistence. |
| Playwright and Chromium | Load dynamic pages, preserve browser state, and operate pagination. |
| JavaScript evaluated in the page | Reads fields from NAPA's rendered product-card elements. |
| CSV | Stores observations in an accessible format for subsequent review or analysis. |
| Jupyter | Provides an optional notebook interface to the same scraper source. |

The implementation uses one browser context and page. Listing-card extraction keeps each product's fields together in the primary extraction path. An in-memory set of visited page URLs helps stop navigation loops. Incremental history writes retain completed observations when later processing fails, although the two output files are not transactional.

## My contribution

I defined the listing-based collection requirements, selected the fields and manual store-setup workflow, and iterated on the extraction and pagination behavior using supplied page markup and error reports. The implementation uses Playwright's browser automation capabilities and the website's existing listing interface.

## Why it matters

The output creates a structured record of what the browser displayed, which can support product-list reviews and pricing analysis. Keeping the original price text alongside a numeric value makes it easier to inspect parsing decisions.

The project demonstrates collection and persistence logic. It does not establish measured time savings, complete catalog coverage, exact product matching, or verified store-specific prices.

## Current status and limitations

This repository preserves the complete v4.0 scraper and includes offline checks for its Python helpers, embedded JavaScript, notebook consistency, and synthetic listing fixtures. No new live NAPA run was performed while preparing this public package.

- The primary extraction path reads rendered product cards. Its page-level fallback has a documented defect that can produce title-only rows.
- A stable card count does not establish that all prices have loaded. Broad price fallback matching can select an unrelated dollar amount.
- The selected store is not verified or recorded in the output. Saved browser state is not a resume checkpoint.
- Repeated runs can append duplicate observations. There is no product deduplication or CSV schema migration.
- Snapshot replacement, cleanup, and the broad runtime-error retry have known failure cases. These are described in the technical notes.
- Offline checks do not establish current website compatibility, browser behavior, or price accuracy.

See [technical context and limitations](docs/TECHNICAL_CONTEXT.md), [validation scope](docs/VALIDATION.md), and [source provenance](docs/PROVENANCE.md) for supporting detail.

Built by [Can Kuvelet](https://kuvelet.github.io/portfolio/).
