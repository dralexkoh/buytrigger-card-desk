"""Holiday Gift Guide for buytrigger.cards, live at /deals/holiday-gift-guide/ (7 to 20 Dec 2026).

A standalone Deals page, never the homepage hero. Twelve picks (singles and sealed,
Mew, Gengar and Mewtwo) under US$25 and US$50, each with the dated TCGplayer market
price (TCGCSV daily snapshot), a real TCGplayer product photo kept in the repo, and
ONE labelled affiliate link.

Gates. The page is built only when ALL of these hold; otherwise gift-guide.js is an
empty stub and no /deals/holiday-gift-guide/ page, sitemap entry or hub link exists:
  1. every pick has an Impact tracking link in data/gift-guide/links.csv
     (product, tcgplayer_url, impact_url, subId, created); https, host in ALLOWED_HOSTS,
     not the bare programme link, and a `u` deep link (if present) matching the product;
  2. every pick has a TCGplayer market price at or under its tier cap, snapshot at most
     MAX_PRICE_AGE_DAYS old (prices are fetched live at build time from TCGCSV, with
     data/gift-guide/prices.json as the dated fallback);
  3. the clock is on or after GO_LIVE (7 Dec 2026 08:00 London = 08:00 UTC).
Never publish TCGplayer sales, order or commission figures. Never open or fetch an
affiliate link. Run `python3 scripts/gift_guide.py --refresh` to rewrite prices.json.
"""
from __future__ import annotations

import csv
import html as htmlmod
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Pokémon Holiday Gift Guide: Picks Under $25 and $50"
ROUTE = "deals/holiday-gift-guide"
PATH = "deals/holiday-gift-guide/"
URL = "https://buytrigger.cards/deals/holiday-gift-guide/"
HERO = "assets/gift-guide-2026/hero-1600x900.webp"
HERO_ALT = (
    "Curated graphic: Mew VMAX and Gengar VMAX from Fusion Strike, Mewtwo ex 151/128 from 30th Celebration "
    "and the full-art Mew ex 193/165 from 151, beside the BuyTrigger.Cards and TCGplayer logos."
)
HERO_CREDIT = "Card images and TCGplayer logo: TCGplayer. Card artwork © Pokémon. Graphic: BuyTrigger.Cards."
GO_LIVE = datetime(2026, 12, 7, 8, 0, tzinfo=timezone.utc)  # Mon 7 Dec 2026, 08:00 London (GMT)
GUIDE_END = date(2026, 12, 20)
MAX_PRICE_AGE_DAYS = 3
CAPS = (25.0, 50.0)
ALLOWED_HOSTS = {"partner.tcgplayer.com"}
BARE_LINKS = {"https://partner.tcgplayer.com/rEMGxQ"}
SUBID = "subId1=deal;subId2=site;subId3={key}"  # affiliate-accounts-status.md scheme
TCGCSV = "https://tcgcsv.com/tcgplayer/3"
PICKS_FILE = "data/gift-guide/picks.json"
PRICES_FILE = "data/gift-guide/prices.json"
LINKS_FILE = "data/gift-guide/links.csv"


def esc(value) -> str:
    return htmlmod.escape(str(value), quote=True)


def usd(value: float) -> str:
    return f"US${value:,.2f}"


def pretty(day: str) -> str:
    d = datetime.strptime(day, "%Y-%m-%d")
    return f"{d.day} {d.strftime('%B')} {d.year}"


def now_utc() -> datetime:
    override = os.environ.get("GIFT_GUIDE_NOW")
    if override:
        return datetime.fromisoformat(override).astimezone(timezone.utc)
    return datetime.now(timezone.utc)


def load_picks(root: Path = ROOT) -> list[dict]:
    return json.loads((root / PICKS_FILE).read_text())["picks"]


def product_id(url: str) -> str | None:
    parts = urllib.parse.urlparse(url).path.strip("/").split("/")
    return parts[1] if len(parts) > 1 and parts[0] == "product" and parts[1].isdigit() else None


def _get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "buytrigger-cards-gift-guide"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_prices(picks: list[dict]) -> dict:
    """Latest TCGCSV (TCGplayer market price) for each pick's exact sub-type."""
    stamp = _get("https://tcgcsv.com/last-updated.txt").decode().strip()
    as_of = stamp[:10]
    out: dict[str, dict] = {}
    for gid in sorted({p["groupId"] for p in picks}):
        rows = json.loads(_get(f"{TCGCSV}/{gid}/prices"))["results"]
        for r in rows:
            for p in picks:
                if p["groupId"] == gid and str(r["productId"]) == p["productId"] and r["subTypeName"] == p["subType"]:
                    if r.get("marketPrice") is not None:
                        out[p["productId"]] = {"market": float(r["marketPrice"]), "low": r.get("lowPrice")}
    return {
        "schemaVersion": 1,
        "asOf": as_of,
        "snapshotStamp": stamp,
        "measure": "TCGplayer market price, USD, via TCGCSV (daily snapshot)",
        "source": "https://tcgcsv.com/",
        "prices": out,
    }


_PRICE_MEMO: dict = {}


def load_prices(root: Path = ROOT) -> dict:
    if str(root) not in _PRICE_MEMO:
        _PRICE_MEMO[str(root)] = _load_prices(root)
    return _PRICE_MEMO[str(root)]


def _load_prices(root: Path = ROOT) -> dict:
    """Fresh TCGCSV data when reachable (and GIFT_GUIDE_OFFLINE is unset), else the dated file."""
    picks = load_picks(root)
    if not os.environ.get("GIFT_GUIDE_OFFLINE"):
        try:
            fresh = fetch_prices(picks)
            if all(p["productId"] in fresh["prices"] for p in picks):
                return fresh
        except Exception:  # network gaps never stop the site build; the file is dated
            pass
    return json.loads((root / PRICES_FILE).read_text())


def load_links(root: Path = ROOT) -> dict[str, dict]:
    path = Path(os.environ["GIFT_GUIDE_LINKS_TEST"]) if os.environ.get("GIFT_GUIDE_LINKS_TEST") else root / LINKS_FILE  # test override only
    out: dict[str, dict] = {}
    if not path.exists():
        return out
    with path.open(newline="") as fh:
        for row in csv.DictReader(fh):
            pid = product_id((row.get("tcgplayer_url") or "").strip())
            if pid and (row.get("impact_url") or "").strip():
                out[pid] = {k: (v or "").strip() for k, v in row.items()}
    return out


def link_problem(pick: dict, link: dict | None) -> str | None:
    if not link:
        return "no impact_url in links.csv"
    u = link["impact_url"]
    p = urllib.parse.urlparse(u)
    if p.scheme != "https" or p.hostname not in ALLOWED_HOSTS or p.username or p.password:
        return f"impact_url must be https on {sorted(ALLOWED_HOSTS)}"
    if u.split("?")[0].rstrip("/") in BARE_LINKS:
        return "programme vanity link (rEMGxQ), not a product link; Impact deep links need the full /c/ tracking URL"
    deep = urllib.parse.parse_qs(p.query).get("u")
    if deep and product_id(deep[0]) != pick["productId"]:
        return "deep link u= does not point at this product"
    return None


def status(root: Path = ROOT) -> dict:
    """{'ready': bool, 'problems': [...], 'prices': ..., 'links': ...} (never raises)."""
    picks = load_picks(root)
    problems: list[str] = []
    try:
        prices = load_prices(root)
    except Exception as exc:  # pragma: no cover
        prices = {"asOf": "1970-01-01", "prices": {}}
        problems.append(f"prices unavailable: {exc}")
    links = load_links(root)
    age = (now_utc().date() - date.fromisoformat(prices["asOf"])).days
    if age > MAX_PRICE_AGE_DAYS:
        problems.append(f"prices as of {prices['asOf']} are {age} days old (max {MAX_PRICE_AGE_DAYS})")
    for p in picks:
        pr = prices["prices"].get(p["productId"])
        if not pr:
            problems.append(f"{p['key']}: no price")
        elif pr["market"] > CAPS[1]:
            problems.append(f"{p['key']}: {usd(pr['market'])} is over the US$50 cap")
        bad = link_problem(p, links.get(p["productId"]))
        if bad:
            problems.append(f"{p['key']}: {bad}")
    if now_utc() < GO_LIVE:
        problems.append("before go-live (7 Dec 2026 08:00 London)")
    return {"ready": not problems, "problems": problems, "prices": prices, "links": links}


def is_ready(root: Path = ROOT) -> bool:
    return status(root)["ready"]


def tier(price: float) -> int:
    return 0 if price <= CAPS[0] else 1


def card(pick: dict, price: dict, link: dict, as_of: str) -> str:
    meta = " · ".join(x for x in (pick["set"], pick["number"], pick["rarity"] if pick["kind"] == "single" else "Sealed product") if x)
    kind = "Sealed" if pick["kind"] == "sealed" else "Single"
    alt = f"TCGplayer product photo: {pick['name']}, {pick['set']}."
    return (
        '<li class="gift-pick">'
        f'<div class="gift-pick-photo"><img src="{esc(pick["image"])}" alt="{esc(alt)}" loading="lazy" decoding="async"></div>'
        '<div class="gift-pick-body">'
        f'<span class="gift-pick-kind">{kind}</span>'
        f'<h4>{esc(pick["name"])}</h4>'
        f'<p class="gift-pick-meta">{esc(meta)}</p>'
        f'<p class="gift-pick-price"><strong>{usd(price["market"])}</strong> <span>TCGplayer market price as of {esc(pretty(as_of))}</span></p>'
        f'<p class="gift-pick-note">{esc(pick["blurb"])}</p>'
        f'<a class="btn black" href="{esc(link["impact_url"])}" target="_blank" rel="sponsored nofollow noopener" '
        f'data-affiliate="tcgplayer-impact" data-gift-pick="{esc(pick["key"])}">View on TCGplayer</a>'
        '<span class="gift-pick-label">Affiliate link</span>'
        "</div></li>"
    )


def section(heading: str, intro: str, items: list[str]) -> str:
    if not items:
        return ""
    return f'<h3>{heading}</h3>\n<p>{intro}</p>\n<ul class="gift-grid">{"".join(items)}</ul>\n'


def description(root: Path = ROOT) -> str:
    return (
        "Twelve Pokémon gift picks under US$25 and US$50: Mew, Gengar and Mewtwo singles and sealed products, "
        "with dated TCGplayer market prices. Affiliate links to TCGplayer."
    )


def page_html(root: Path = ROOT) -> str:
    st = status(root)
    picks = load_picks(root)
    prices, links = st["prices"], st["links"]
    as_of = prices["asOf"]
    buckets: dict[tuple[int, str], list[str]] = {}
    for p in sorted(picks, key=lambda x: prices["prices"][x["productId"]]["market"]):
        pr = prices["prices"][p["productId"]]
        buckets.setdefault((tier(pr["market"]), p["kind"]), []).append(card(p, pr, links[p["productId"]], as_of))
    parts = [
        section("Under $25: cards", "Single cards you can wrap flat and mail in a card.", buckets.get((0, "single"), [])),
        section("Under $25: sealed", "Packs and tins for someone who likes opening them.", buckets.get((0, "sealed"), [])),
        section("Under $50: cards", "A step up in art and finish for a favourite Pokémon.", buckets.get((1, "single"), [])),
        section("Under $50: sealed", "Something to play with or open on the day.", buckets.get((1, "sealed"), [])),
    ]
    closed = (
        f'<p class="gift-closed"><strong>This guide ran from 7 to 20 December 2026.</strong> Prices below are as of {esc(pretty(as_of))}.</p>'
        if now_utc().date() > GUIDE_END
        else ""
    )
    return f'''<header class="reading-head">
<a class="back-link" href="deals/">← Back to Deals</a>
<span class="kicker red-text">HOLIDAY GIFT GUIDE / TCGPLAYER</span>
<h1>{TITLE}</h1>
<p>Twelve picks for the Mew, Gengar and Mewtwo fan in your life, with the current TCGplayer market price on every one.</p>
<p class="news-credit">BuyTrigger.Cards · 7 to 20 December 2026 · Prices as of {esc(pretty(as_of))}.</p>
</header>
<figure class="reading-image">
<div class="story-cover full-image"><img src="{HERO}" alt="{esc(HERO_ALT)}" width="1600" height="900"></div>
<figcaption>{HERO_CREDIT}</figcaption>
</figure>
<div class="reading-layout">
<article class="article-body">
{closed}<p><strong>Affiliate disclosure.</strong> Every “View on TCGplayer” button below is an affiliate link. We may earn a commission from a purchase made through it, at no extra cost to you.</p>
<p>These are our picks, not a ranking. We chose Mew, Gengar and Mewtwo because that is what we collect, and we leaned towards good art. Each one is either a single card or a sealed product, and each sits under US$25 or US$50 at TCGplayer’s market price on the date shown.</p>
<p>TCGplayer’s market price is a guide drawn from recent sales on its marketplace. It is not an offer. What you pay depends on the seller, the condition, any shipping and the day you buy, and it can change before you check out. If a price has moved over a cap since we dated it, the pick moves tier or drops off when the page next rebuilds.</p>
{"".join(parts)}<h2>Before you buy a card as a gift</h2>
<p>Check the set name and card number against the photo, because Pokémon cards are often reprinted in different sets and finishes. Read the condition on the listing: a Near Mint card should arrive clean, while Lightly Played and below can cost less. A sleeve and a top loader cost very little and protect a gift card in the post. We are not predicting where any price goes, and nothing here is buying advice.</p>
<p class="small">Prices: TCGplayer market price via TCGCSV, snapshot dated {esc(pretty(as_of))}. Product photos: TCGplayer. Card artwork and product artwork © Pokémon. The TCGplayer links on this page are affiliate links. This is not buying advice.</p>
</article>
</div>'''


def write_js(path: Path, root: Path = ROOT) -> bool:
    """Always writes a loadable file. Returns True when the page is live-ready."""
    st = status(root)
    if st["ready"]:
        payload = (
            "window.BTGiftGuide="
            + json.dumps({"title": TITLE, "description": description(root), "html": page_html(root)}, ensure_ascii=False)
            + ";\nwindow.BTGiftGuide.page=function(){return window.BTGiftGuide.html;};\n"
        )
    else:
        payload = "window.BTGiftGuide=null;\n"
    path.write_text(payload)
    return st["ready"]


def hub_item(root: Path = ROOT) -> str:
    if not is_ready(root):
        return ""
    return f'<p><a class="text-link" href="{PATH}">Holiday Gift Guide: Pokémon picks under $25 and $50 →</a></p>'


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        data = fetch_prices(load_picks())
        (ROOT / PRICES_FILE).write_text(json.dumps(data, indent=1) + "\n")
        print("wrote", PRICES_FILE, data["asOf"], len(data["prices"]), "prices")
    else:
        s = status()
        print("ready" if s["ready"] else "NOT ready")
        for line in s["problems"]:
            print(" -", line)
