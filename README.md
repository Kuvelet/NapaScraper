# NAPA Product & Price Scraping

Python scraper for collecting product titles, part numbers, prices, and links from NAPA listing pages. The repository contains the complete v4.0 source and a matching notebook.

## Input and output

The input is a configured search URL; the preserved default searches for lift supports. Each output row contains a title, displayed part number, price text, numeric price, product URL, UTC timestamp, site, and currency label.

The scraper appends observations to a history CSV and refreshes a current-run CSV after each page. Repeated observations remain in history. The selected store is not recorded or verified in the output.

## Implementation

The browser loads saved state when available and allows 30 seconds for manual location setup. It waits for listing cards, reads their fields, and follows the next-page control. Collection stops when navigation ends, repeats a visited URL, or reaches the page limit.

| Technology | Use |
|---|---|
| Python | Page processing, price conversion, timestamps, and file writes. |
| Playwright / Chromium | Rendered listings, browser state, and pagination. |
| JavaScript | Product-card field extraction. |
| CSV | Current-run results and cumulative history. |
| Jupyter | Notebook interface to the same source. |

Saved browser state retains cookies and preferences. It is separate from collection progress; the program has no restart checkpoint or product deduplication.

## My work

I defined the listing inputs and output fields, retained manual store selection, and refined extraction and pagination using page markup and error reports, with AI coding assistance.

## Verification

Recorded offline checks cover eight price cases, CSV writing, three synthetic listing fixtures, JavaScript syntax, and source/notebook consistency. One fixture reproduces the preserved title-only fallback defect. These checks describe local behavior, not current live-site compatibility.

## References

- [Python source](napa_scraper.py) and [notebook](NapaScraper_V4_0.ipynb)
- [Architecture, output fields, and known behavior](docs/TECHNICAL_CONTEXT.md)
- [Verification details](docs/VALIDATION.md)
- [Source provenance and public-package changes](docs/PROVENANCE.md)
