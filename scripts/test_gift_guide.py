import csv, os, tempfile, unittest
from pathlib import Path
from urllib.parse import quote

os.environ["GIFT_GUIDE_OFFLINE"] = "1"  # tests use the dated data/gift-guide/prices.json
import gift_guide as gg

ROOT = Path(__file__).resolve().parents[1]
AFTER = "2026-12-07T08:30:00+00:00"


def write_links(path, picks, host="https://partner.tcgplayer.com/c/1/2/3"):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product", "tcgplayer_url", "impact_url", "subId", "created"])
        for p in picks:
            w.writerow([p["name"], p["tcgplayerUrl"], f"{host}?u={quote(p['tcgplayerUrl'], safe='')}", "s", "2026-12-05"])


class GiftGuideGates(unittest.TestCase):
    def setUp(self):
        gg._PRICE_MEMO.clear()
        self.picks = gg.load_picks(ROOT)
        self.tmp = tempfile.mkdtemp()
        self.links = os.path.join(self.tmp, "links.csv")
        os.environ["GIFT_GUIDE_NOW"] = AFTER
        os.environ["GIFT_GUIDE_LINKS_TEST"] = self.links

    def tearDown(self):
        for k in ("GIFT_GUIDE_NOW", "GIFT_GUIDE_LINKS_TEST"):
            os.environ.pop(k, None)

    def test_picks_are_twelve_unique_with_photos_and_known_urls(self):
        self.assertEqual(len(self.picks), 12)
        self.assertEqual(len({p["productId"] for p in self.picks}), 12)
        for p in self.picks:
            self.assertEqual(gg.product_id(p["tcgplayerUrl"]), p["productId"])
            self.assertTrue((ROOT / p["image"]).is_file(), p["image"])
            self.assertNotRegex(p["name"] + p["set"], r"Lucario|Gardevoir")
        self.assertEqual({p["kind"] for p in self.picks}, {"single", "sealed"})

    def test_committed_prices_cover_every_pick_and_cap(self):
        prices = gg.load_prices(ROOT)
        for p in self.picks:
            self.assertLessEqual(prices["prices"][p["productId"]]["market"], 50.0)

    def test_empty_links_are_not_ready(self):
        write_links(self.links, [])
        st = gg.status(ROOT)
        self.assertFalse(st["ready"])
        self.assertTrue(any("no impact_url" in x for x in st["problems"]))

    def test_all_real_shaped_links_after_go_live_is_ready_unless_prices_stale(self):
        write_links(self.links, self.picks)
        st = gg.status(ROOT)
        self.assertEqual([x for x in st["problems"] if "days old" not in x], [])

    def test_bare_programme_link_and_foreign_hosts_rejected(self):
        write_links(self.links, self.picks[:1], host="https://partner.tcgplayer.com/rEMGxQ")
        pick = self.picks[0]
        self.assertIn("vanity", gg.link_problem(pick, gg.load_links(ROOT)[pick["productId"]]))  # u= on the vanity link is not a valid deep link
        link = {"impact_url": "https://partner.tcgplayer.com/rEMGxQ"}
        self.assertIn("vanity", gg.link_problem(pick, link))
        self.assertIn("https", gg.link_problem(pick, {"impact_url": "https://evil.example/c/1/2/3"}))
        self.assertIn("https", gg.link_problem(pick, {"impact_url": "http://partner.tcgplayer.com/c/1/2/3"}))
        other = {"impact_url": "https://partner.tcgplayer.com/c/1/2/3?u=" + quote("https://www.tcgplayer.com/product/1/x", safe="")}
        self.assertIn("does not point", gg.link_problem(pick, other))

    def test_before_go_live_is_never_ready(self):
        write_links(self.links, self.picks)
        os.environ["GIFT_GUIDE_NOW"] = "2026-12-07T07:59:00+00:00"
        self.assertTrue(any("before go-live" in x for x in gg.status(ROOT)["problems"]))

    def test_page_has_one_labelled_affiliate_link_per_pick_and_no_commission_figures(self):
        write_links(self.links, self.picks)
        os.environ["GIFT_GUIDE_NOW"] = "2026-12-07T08:30:00+00:00"
        gg._PRICE_MEMO[str(ROOT)] = {**gg.load_prices(ROOT), "asOf": "2026-12-06"}
        html = gg.page_html(ROOT)
        self.assertEqual(html.count('data-affiliate="tcgplayer-impact"'), 12)
        self.assertEqual(html.count('class="gift-pick-label">Affiliate link<'), 12)
        self.assertEqual(html.count("as of 6 December 2026"), 13)  # 12 picks + footer
        for banned in ("commission rate", "earned", "sales figure", "BuyTrigger "):
            self.assertNotIn(banned, html)
        self.assertNotIn("Lucario", html)
        self.assertNotIn("Gardevoir", html)


if __name__ == "__main__":
    unittest.main()
