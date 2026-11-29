"""Build the Surging Sparks and Destined Rivals public trackers.

Reuses the Paldean Fates / Crown Zenith / Fusion Strike generator in
build_set_trackers.py (same membership rule, page code, price page and tests).
Membership is the English base printing only: Holofoil, or Normal when that
card has no Holofoil row. Reverse Holofoil and sealed products are left out.

The seed guide is the TCGCSV prices file for 27 Nov 2026 (the live public
release date at build time), read from the official TCGCSV daily archive; its
bytes match the live group file the daily pipeline recorded that day (same
SHA-256). Nothing here reads an eBay URL or an affiliate link. The daily
pipeline adds later days from data/refresh/observations.

Two cards already belong to TCG Modern (Pikachu ex 238/191, Team Rocket's
Mewtwo ex 231/182), so their roster and cache image fields use the TCG Modern
path, the same rule as #70.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_set_trackers as base  # noqa: E402

base.RELEASE = '2026-11-27'
base.BUILT_AT = '2026-11-27T20:06:22+00:00'
base.EXPIRES_AT = '2026-11-29T20:06:22+00:00'
base.WINDOWS = {'surging-sparks': 'SurgingSparks', 'destined-rivals': 'DestinedRivals'}

SHARED_MODERN = {'590027', '633031'}

base.SPECS = [
    {
        'index': 'surging-sparks',
        'title': 'Surging Sparks',
        'full': 'Surging Sparks',
        'count': 252,
        'baseline': '2024-11-08',
        'baseline_text': '8 November 2024',
        'groups': [(23651, 'SV08: Surging Sparks', 'sv8')],
        'search_set': 'SV08: Surging Sparks',
        'source_groups': '23651',
        'heroes': [('590027', 'Pikachu ex 238/191'), ('589985', 'Latias ex 239/191'), ('590006', 'Milotic ex 237/191')],
        'chase': ['590027', '589985', '590006', '593169', '589967', '589930', '589987', '590026', '589860', '589973'],
        'chase_source': '27 Nov 2026 Raw market guide, highest first.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>191',
        'labels_js': '{"all": "All 252 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 252 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>191)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 252 English cards from Surging Sparks, one of each base printing, including 61 secret rares (192–252) and Pikachu ex 238/191. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 8 November 2024, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Surging Sparks, including {secrets} secret rares.',
        'secret_over': 191,
        'footer': 'Surging Sparks prices',
        'page_title': 'Pokémon Surging Sparks raw prices · BuyTrigger.Cards',
        'heading': 'Surging Sparks raw prices',
    },
    {
        'index': 'destined-rivals',
        'title': 'Destined Rivals',
        'full': 'Destined Rivals',
        'count': 244,
        'baseline': '2025-05-30',
        'baseline_text': '30 May 2025',
        'groups': [(24269, 'SV10: Destined Rivals', 'sv10')],
        'search_set': 'SV10: Destined Rivals',
        'source_groups': '24269',
        'heroes': [('633031', "Team Rocket's Mewtwo ex 231/182"), ('633032', "Cynthia's Garchomp ex 232/182"), ('633030', "Ethan's Ho-Oh ex 230/182")],
        'chase': ['633031', '633032', '633030', '633033', '633029', '633040', '632993', '633034', '633036', '633041'],
        'chase_source': '27 Nov 2026 Raw market guide, highest first.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>182',
        'labels_js': '{"all": "All 244 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 244 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>182)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 244 English cards from Destined Rivals, one of each base printing, including 62 secret rares (183–244) and Team Rocket’s Mewtwo ex 231/182. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 30 May 2025, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Destined Rivals, including {secrets} secret rares.',
        'secret_over': 182,
        'footer': 'Destined Rivals prices',
        'page_title': 'Pokémon Destined Rivals raw prices · BuyTrigger.Cards',
        'heading': 'Destined Rivals raw prices',
    },
]

_original_test_source = base.test_source


def test_source(spec):
    source = _original_test_source(spec)
    secrets = {'surging-sparks': (191, 61), 'destined-rivals': (182, 62)}[spec['index']]
    extra = f'''
    def test_secret_rares(self):
        secrets = [card for card in self.cards if int(card['number'].split('/', 1)[0]) > {secrets[0]}]
        self.assertEqual(len(secrets), {secrets[1]})
'''
    marker = '\n\nclass PageTests'
    return source.replace(marker, extra + marker, 1)


base.test_source = test_source


def main():
    base.build_thirtieth_files = lambda: None  # the 30th files are not rebuilt here
    base.main()
    root = base.ROOT
    for index, product_id in (('surging-sparks', '590027'), ('destined-rivals', '633031')):
        src = root / 'assets' / index / f'{product_id}.jpg'
        dest = root / 'assets' / 'tcg-modern' / f'{product_id}.jpg'
        if not dest.exists():
            shutil.copyfile(src, dest)
        modern_path = f'assets/tcg-modern/{product_id}.jpg'
        for rel in (f'data/market-rosters/{index}.json', f'data/market-cache/{index}-current.json'):
            path = root / rel
            payload = base.json.loads(path.read_text())
            hits = [card for card in payload['cards'] if card['productId'] == product_id]
            if len(hits) != 1:
                raise SystemExit(f'{rel}: expected one {product_id}')
            hits[0]['image'] = modern_path
            base.write_json(path, payload)
    print('shared TCG Modern images pointed at assets/tcg-modern/', flush=True)


if __name__ == '__main__':
    main()
