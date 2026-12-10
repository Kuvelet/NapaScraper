# ==============================================================================
# NAPA PLP Grid Scraper • Zero-Click / Zero-Scroll v4.0  (with pagination)
# URL: https://www.napaonline.com/en/search?text=lift%20supports&referer=v2
#
# - 30s manual step only (cookies / ZIP). After that: no clicks except pagination.
# - Primary strategy: read <geo-product-list-item.hydrated> cards.
# - Fallback: read page-level pods using the exact classes you provided.
# - Extracts Title, Part #, Price ($ and numeric), Product URL.
# - Paginates via ".geo-next-page a[aria-disabled='false']" until absent.
# - Two CSVs: napa_parts_history.csv (append) & napa_parts_run.csv (snapshot).
# - Diagnostics: diag_cards.html (first few cards) + console counts.
# ==============================================================================

import os, csv, re, asyncio, random, time
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Set

from playwright.async_api import async_playwright, TimeoutError as PWTimeoutError, Page, BrowserContext

# ------------------------- SETTINGS -------------------------
START_URL              = "https://www.napaonline.com/en/search?text=lift%20supports&referer=v2"
HEADLESS               = False
SITE_NAME              = "napaonline"
CURRENCY               = "USD"

WAIT_TIMEOUT_MS        = 30000      # wait budget for content to appear
DOM_STABLE_WINDOW_MS   = 900        # short stable window after components hydrate
READ_DELAY_SEC         = (1.0, 1.8) # human-ish think pauses (no movements)
PAGE_DELAY_SEC         = (1.2, 2.4) # human-ish pause between pages

MAX_PAGES              = 500        # hard stop just in case
HISTORY_CSV            = "napa_parts_history.csv"
RUN_CSV                = "napa_parts_run.csv"
STORAGE_STATE_PATH     = "napa_state.json"

UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]
VIEWPORT_POOL = [
    {"width": 1400, "height": 900},
    {"width": 1536, "height": 864},
    {"width": 1600, "height": 900},
    {"width": 1366, "height": 768},
]

ENABLE_DIAGNOSTICS = True

# ------------------------- Helpers -------------------------
def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

def ensure_csv(path: str, headers: List[str]):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(headers)

def append_row(path: str, row: Dict[str, Any], headers: List[str]):
    write_header = not os.path.exists(path) or os.path.getsize(path) == 0
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        if write_header: w.writeheader()
        w.writerow(row)

def write_csv_atomic(path: str, headers: List[str], rows: List[Dict[str, Any]]):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers); w.writeheader()
        for r in rows: w.writerow(r)
    try: os.replace(tmp, path)
    except Exception:
        if os.path.exists(path): os.remove(path)
        os.rename(tmp, path)

def parse_price(token: Optional[str]) -> Optional[float]:
    if not token: return None
    m = re.search(r'[\d,]+\.\d{2}', token or "")
    if not m: return None
    try: return float(m.group(0).replace(",",""))
    except: return None

async def read_pause():   await asyncio.sleep(random.uniform(*READ_DELAY_SEC))
async def page_pause():   await asyncio.sleep(random.uniform(*PAGE_DELAY_SEC))

# ------------------------- DOM readiness -------------------------
async def wait_for_hydrated_products(page: Page, timeout_ms: int = WAIT_TIMEOUT_MS, stable_window_ms: int = DOM_STABLE_WINDOW_MS):
    # Wait until *some* hydrated product exists
    await page.wait_for_function(
        """() => document.querySelectorAll('geo-product-list-item.hydrated').length > 0""",
        timeout=timeout_ms
    )
    # Then wait for a short stable window (count stops changing)
    last = -1
    stable_since = time.time()
    t0 = time.time()
    while True:
        curr = await page.evaluate("""() => document.querySelectorAll('geo-product-list-item.hydrated').length""")
        now = time.time()
        if curr == last:
            if (now - stable_since) * 1000 >= stable_window_ms:
                break
        else:
            stable_since = now
            last = curr
        if (now - t0) * 1000 > (timeout_ms + 5000):
            break
        await asyncio.sleep(0.12)

# ------------------------- Extraction JS (cards-first, then fallback) --------
GRID_JS = r"""
() => {
  const toAbs = (href) => { try { return new URL(href, location.href).toString(); } catch { return href || null; } };
  const text = (el) => (el ? (el.textContent || "").replace(/\s+/g, " ").trim() : null);
  const isVis = (el) => {
    if (!el) return false;
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.display === "none") return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };

  const collectFromCard = (card) => {
    // Title + URL
    const a = card.querySelector('.geo-pod-title a.geo-prod_pod_title, a.geo-prod_pod_title[href^="/en/p/"]');
    const title = a ? (a.getAttribute('title') || text(a)) : null;
    const href  = a ? toAbs(a.getAttribute('href')) : null;

    // Part #
    let part = null;
    const pnBlocks = card.querySelectorAll('.geo-pod-normal-text');
    for (const blk of pnBlocks) {
      const labelNode = blk.querySelector('.geo-pod-bold-text, .geo-pod-normal-text'); // covers mobile variant too
      const label = labelNode ? text(labelNode) : null;
      const body  = text(blk) || "";
      if (!label) continue;
      const norm = label.replace(/[:：]\s*$/,'').replace(/\s+/g,' ').trim().toLowerCase();
      const isPartLabel = /^(part\s*#|part\s*number|part\s*no\.?)$/i.test(norm) || /^part\s*#\s*:$/i.test(label);
      if (isPartLabel) {
        let m = body.match(/part\s*(?:#|number|no\.?)\s*:\s*(.+)$/i);
        if (m && m[1]) { part = m[1].trim(); break; }
        m = body.match(/part\s*(?:#|number|no\.?)\s*:?\s*(.+)$/i);
        if (m && m[1]) { part = m[1].trim(); break; }
      }
    }

    // Price ($##.##), prefer data-price
    let priceRaw = null;
    const priceNode = card.querySelector('.geo-pod-price-cost');
    if (priceNode) {
      const dp = priceNode.getAttribute('data-price');
      if (dp && /^\d+(\.\d{2})?$/.test(dp.trim())) {
        priceRaw = `$${Number(dp).toFixed(2)}`;
      } else {
        const m = (priceNode.textContent || "").match(/\$\s*[\d,]+\.\d{2}/);
        if (m) priceRaw = m[0].replace(/\s+/g,'');
      }
    }
    if (!priceRaw) {
      const t = card.textContent || "";
      const m = t.match(/\$\s*[\d,]+\.\d{2}/);
      if (m) priceRaw = m[0].replace(/\s+/g,'');
    }

    return { title: title || null, part_number: part || null, price_raw: priceRaw || null, product_url: href || null };
  };

  const results = [];

  // PRIMARY: web-component cards
  const cards = Array.from(document.querySelectorAll('geo-product-list-item.hydrated'));
  for (const c of cards) {
    if (!isVis(c)) continue;
    results.push(collectFromCard(c));
  }

  if (results.length > 0) return { mode: "cards", items: results };

  // FALLBACK: page-level product pods (same classes you provided)
  const anchors = Array.from(document.querySelectorAll('.geo-pod-title a.geo-prod_pod_title, a.geo-prod_pod_title[href^="/en/p/"]'));
  for (const a of anchors) {
    let el = a;
    for (let i=0; i<6 && el; i++) {
      if (el.classList && Array.from(el.classList).some(c => c.startsWith('geo-'))) break;
      el = el.parentElement;
    }
    const pod = el || a.parentElement || a;
    const obj = collectFromCard(pod);
    if (!obj.title) obj.title = a.getAttribute('title') || text(a) || null;
    results.push(obj);
  }

  return { mode: "fallback", items: results };
}
"""

# Next page query (returns absolute href or null)
NEXT_HREF_JS = r"""() => {
  const a = document.querySelector('.geo-next-page a[aria-disabled="false"]');
  if (!a) return null;
  try { return new URL(a.getAttribute('href'), location.href).toString(); }
  catch { return a.getAttribute('href'); }
}"""

# ------------------------- Diagnostics ---------------------------------------
async def dump_diag_cards(page: Page):
    if not ENABLE_DIAGNOSTICS:
        return
    try:
        html = await page.evaluate("""
        () => {
          const cards = Array.from(document.querySelectorAll('geo-product-list-item.hydrated'))
            .slice(0, 5)
            .map(el => el.outerHTML);
          const pods  = Array.from(document.querySelectorAll('.geo-pod-title a.geo-prod_pod_title'))
            .slice(0, 5)
            .map(a => {
              let el = a;
              for (let i=0;i<6 && el;i++){
                if (el.classList && Array.from(el.classList).some(c=>c.startsWith('geo-'))) return el.outerHTML;
                el = el.parentElement;
              }
              return a.outerHTML;
            });
          return [
            '<!-- First cards -->',
            ...cards,
            '<!-- First pods -->',
            ...pods
          ].join('\\n\\n<!-- === sep === -->\\n\\n');
        }
        """)
        with open("diag_cards.html","w",encoding="utf-8") as f:
            f.write(html)
        print("[DIAG] Wrote diag_cards.html (first cards/pods).")
    except Exception as e:
        print(f"[DIAG] Could not write diag_cards.html: {e}")

# ------------------------- Scraper class -------------------------------------
class NapaZeroClick:
    def __init__(self, headless=True):
        self.headless = headless
        self._pw = None
        self._browser = None
        self.ctx: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def _new_context(self):
        if self.ctx: await self.ctx.close()
        ua = random.choice(UA_POOL)
        vp = random.choice(VIEWPORT_POOL)
        storage = STORAGE_STATE_PATH if os.path.exists(STORAGE_STATE_PATH) else None
        self.ctx = await self._browser.new_context(
            user_agent=ua,
            viewport=vp,
            timezone_id="America/New_York",
            locale="en-US",
            extra_http_headers={"Accept-Language":"en-US,en;q=0.9"},
            storage_state=storage,
            ignore_https_errors=True
        )
        self.page = await self.ctx.new_page()
        await self.page.add_init_script("() => { Object.defineProperty(navigator,'webdriver',{get:()=>false}); }")

    async def start(self):
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(
            headless=self.headless,
            args=["--disable-blink-features=AutomationControlled","--no-sandbox"]
        )
        await self._new_context()

        print("\n" + "="*78)
        print("Manual step: accept cookies / set ZIP or store (30 seconds).")
        print("="*78 + "\n")

        await self.page.goto(START_URL, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(30)  # your manual step
        try: await self.ctx.storage_state(path=STORAGE_STATE_PATH)
        except: pass

    async def stop(self):
        if self.ctx: await self.ctx.close()
        if self._browser: await self._browser.close()
        if self._pw: await self._pw.stop()

    async def scrape_current_page(self) -> List[Dict[str, Any]]:
        # Try card hydration; if it times out, we’ll still run fallback
        had_cards = False
        try:
            await wait_for_hydrated_products(self.page, WAIT_TIMEOUT_MS, DOM_STABLE_WINDOW_MS)
            had_cards = True
        except PWTimeoutError:
            print("[WARN] No hydrated cards detected within timeout; using fallback query.")

        await read_pause()
        payload = await self.page.evaluate(GRID_JS)
        await dump_diag_cards(self.page)

        mode = payload.get("mode")
        items = payload.get("items", [])
        print(f"[INFO] Extraction mode: {mode} | items: {len(items)} | hydrated_seen: {had_cards}")

        out: List[Dict[str, Any]] = []
        for r in items:
            out.append({
                "ts_utc": utc_now_iso(),
                "site": SITE_NAME,
                "currency": CURRENCY,
                "itemtitle": r.get("title"),
                "part_number": r.get("part_number"),
                "price_raw": r.get("price_raw"),
                "price_numeric": parse_price(r.get("price_raw")),
                "product_url": r.get("product_url"),
            })
        return out

    async def find_next_href(self) -> Optional[str]:
        try:
            href = await self.page.evaluate(NEXT_HREF_JS)
            return href
        except Exception:
            return None

    async def click_next_or_goto(self, next_href: str) -> bool:
        """Try to click the Next Page arrow; fallback to direct goto. Returns True if URL changed."""
        old_url = self.page.url
        try:
            # Try a gentle click first (humanlike)
            link = self.page.locator('.geo-next-page a[aria-disabled="false"]').first
            await link.wait_for(state="visible", timeout=2000)
            await read_pause()
            await link.click(timeout=2000)
            try:
                await self.page.wait_for_url(lambda u: u != old_url, timeout=5000)
                return True
            except PWTimeoutError:
                pass
        except Exception:
            pass

        # Fallback to direct navigation
        if next_href:
            await page_pause()
            await self.page.goto(next_href, wait_until="domcontentloaded", timeout=60000)
            return self.page.url != old_url
        return False

# ------------------------- Runner -------------------------------------------
async def main():
    headers = ["ts_utc","site","currency","itemtitle","part_number","price_raw","price_numeric","product_url"]
    ensure_csv(HISTORY_CSV, headers)
    ensure_csv(RUN_CSV, headers)

    scraper = NapaZeroClick(headless=HEADLESS)
    results: List[Dict[str, Any]] = []
    seen_urls: Set[str] = set()

    try:
        await scraper.start()

        page_idx = 1
        while page_idx <= MAX_PAGES:
            curr_url = scraper.page.url
            if curr_url in seen_urls:
                print(f"[STOP] URL already seen (loop safeguard): {curr_url}")
                break
            seen_urls.add(curr_url)

            print(f"\n===== Page {page_idx} | {curr_url} =====")
            batch = await scraper.scrape_current_page()

            # Save as we go
            for rec in batch:
                results.append(rec)
                append_row(HISTORY_CSV, rec, headers)
            write_csv_atomic(RUN_CSV, headers, results)

            print(f"[INFO] Page {page_idx}: captured {len(batch)} items. Total so far: {len(results)}.")

            # Find next page
            next_href = await scraper.find_next_href()
            if not next_href:
                print("[STOP] No 'Next Page' link detected. Done.")
                break

            # Move to next page
            changed = await scraper.click_next_or_goto(next_href)
            if not changed:
                print("[STOP] Could not navigate to next page (URL unchanged). Done.")
                break

            page_idx += 1
            await page_pause()

        print(f"[INFO] Extracted {len(results)} total items across {page_idx} page(s).")

    finally:
        await scraper.stop()
        write_csv_atomic(RUN_CSV, headers, results)
        print(f"\nScraping complete. {len(results)} rows written to {RUN_CSV}.")

# Jupyter/script-safe runner
if __name__ == "__main__":
    import sys, asyncio
    try:
        if "ipykernel" in sys.modules:
            try:
                import nest_asyncio; nest_asyncio.apply()
            except Exception: pass
            asyncio.get_event_loop().run_until_complete(main())
        else:
            asyncio.run(main())
    except RuntimeError:
        import nest_asyncio; nest_asyncio.apply()
        asyncio.get_event_loop().run_until_complete(main())
