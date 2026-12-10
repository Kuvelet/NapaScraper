# Technical context

## Version and architecture

The public program is the complete latest v4.0 source, unchanged. It uses Playwright's asynchronous Python API, one Chromium context, and one page. The default input is a NAPA lift-support search URL. There is no part-number CSV or company system integration.

The browser loads napa_state.json if present, navigates to the start URL, waits 30 seconds for manual cookie/ZIP/store setup, and attempts to save state. It does not recycle contexts in this version or save state again after each page. State is an authentication/preferences artifact, not a collection checkpoint.

The primary extraction JavaScript scans geo-product-list-item.hydrated elements with nonzero synthetic/real layout dimensions and visible display/visibility. It reads the title/link, labeled part number, and preferred price element. data-price takes precedence when valid, followed by price-element text and then the first dollar value elsewhere in the card. The output timestamp is generated per Python record in UTC. Currency is the fixed USD label; the browser does not independently validate it.

Pagination finds .geo-next-page a[aria-disabled="false"], clicks it, and waits for the URL to change. If needed, it navigates directly to the observed next href. The visited-URL set exists only for the current run. Locator clicks may scroll controls into view; no explicit scroll or product-detail visit is programmed.

## Output schema and persistence

| Column | Meaning |
|---|---|
| ts_utc | UTC timestamp for creation of this record. |
| site | Constant napaonline. |
| currency | Constant USD. |
| itemtitle | Listing title or null. |
| part_number | Extracted displayed Part # or null. |
| price_raw | Extracted dollar text or null. |
| price_numeric | Parsed numeric amount or null. |
| product_url | Absolute listing link or null. |

History appends after each record; the run snapshot rewrites after each page batch. Results also remain in memory. The final snapshot is attempted after cleanup. There is no multi-file transaction, restart checkpoint, product deduplication, output-schema migration, file locking, or concurrent-writer support.

## Preserved limitations

1. **Fallback loses fields:** the page-level fallback stops at the title anchor because its class already starts with geo-. Descendant queries then miss the anchor itself and sibling part/price fields. It restores only the title. An offline case deliberately reproduces this defect.
2. **Readiness is incomplete:** a stable card count does not establish price availability. The primary path returns any visible cards even if their extracted fields are null. Broad dollar matching can choose an unrelated amount.
3. **Pagination only checks URLs:** same-URL navigation may be missed; a changed URL does not establish refreshed contents. MAX_PAGES can still navigate once beyond the last extracted page, and the reported page counter can overstate extraction count.
4. **Persistence failure cases:** write_csv_atomic falls back from os.replace to deleting the old file and renaming the temporary file. That fallback is not atomic. A cleanup exception prevents the final snapshot, and an empty failed run can overwrite an old run snapshot.
5. **Runtime retry:** the outer RuntimeError handler can invoke main again after a runtime failure, including failures unrelated to an already-running notebook event loop. Partial history may therefore be followed by another run.
6. **Session and browser configuration:** store choice is not validated or written to the CSV. The original source rotates hard-coded user agents and viewports, sets ignore_https_errors=True, and includes launch flags. These are preserved implementation details and do not establish reliability or undetectability. The initializer string is an uninvoked arrow expression; its intended browser-property change is not verified.
7. **Price parser scope:** it expects two decimal places, removes thousands separators, and ignores a leading minus sign. It does not validate currency, taxes, promotions, availability, or exact product identity.

No fixes are silently applied to this publication copy. These issues are suitable for separately scoped revisions with tests and a documented behavior change. The incomplete historical slower-click suggestion is not a replacement implementation.

## Public-package boundary

The code and test tools are self-contained. Private recovery transcripts, old versions, account identifiers, raw website markup, browser state, and real outputs are not required for recreation and are excluded. The bundled fixtures and example CSV are new fictional data, labeled as such. The public README describes the purpose and engineering choices; detailed reconstruction instructions belong in RECREATE.md and AGENTS.md.
