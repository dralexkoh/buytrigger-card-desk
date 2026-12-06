"""Build Chaos Rising, Phantasmal Flames and Perfect Order public trackers.

Reuses the generator in build_set_trackers.py (same membership rule, page code,
price page and tests). Membership is the English base printing only: Holofoil,
or Normal when that card has no Holofoil row. Reverse Holofoil and sealed
products are left out.

The seed guide is the live 5 Dec 2026 TCGCSV prices file (Last-Modified
2026-12-05T20:02:39Z). The daily pipeline adds later days from
data/refresh/observations.

Mega Charizard X ex 125/094 already belongs to TCG Modern, so its roster and
cache image fields use assets/tcg-modern/, the same rule as #70, #74 and #87.
Modern 100 membership is unchanged.

Chase bands are ranked by the 5 Dec Raw market guide, highest first, including
Mega Hyper Rares when they sit in the top ten. Page copy does not mention
grading.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_set_trackers as base  # noqa: E402

base.RELEASE = '2026-12-05'
base.BUILT_AT = '2026-12-05T20:04:37+00:00'
base.EXPIRES_AT = '2026-12-07T20:04:37+00:00'
base.WINDOWS = {
    'chaos-rising': 'ChaosRising',
    'phantasmal-flames': 'PhantasmalFlames',
    'perfect-order': 'PerfectOrder',
}

# Official Pokémon TCG API set ids. Phantasmal Flames scans are on
# images.pokemontcg.io/me2; Perfect Order (me3) and Chaos Rising (me4)
# hi-res scans are hosted on images.scrydex.com, as with Delta Reign (me6).
SCRYDEX_SETS = {'me3', 'me4'}
SCRYDEX_PLACEHOLDER_BYTES = 186316

SHARED_MODERN = {
    '662184',  # Mega Charizard X ex 125/094
}

_original_fetch = base.fetch


def download_one(card, folder):
    token = card['image_token']
    api_set = card['api_set']
    urls = []
    if api_set not in SCRYDEX_SETS:
        urls.append(f'https://images.pokemontcg.io/{api_set}/{token}_hires.png')
        urls.append(f'https://images.pokemontcg.io/{api_set}/{token}.png')
    urls.append(f'https://images.scrydex.com/pokemon/{api_set}-{token}/large')
    last = None
    for url in urls:
        try:
            png = _original_fetch(url)
            if 'scrydex.com' in url and len(png) <= SCRYDEX_PLACEHOLDER_BYTES:
                last = RuntimeError(f'placeholder or empty scan ({len(png)} bytes)')
                continue
            dest = folder / f"{card['productId']}.jpg"
            width, height = base.save_jpeg(png, dest)
            return {
                'productId': card['productId'],
                'number': card['number'],
                'name': card['name'],
                'source_url': url,
                'file': f"{card['image_dir']}/{card['productId']}.jpg",
                'width': width,
                'height': height,
                'sha256': base.sha256(dest.read_bytes()).hexdigest(),
            }
        except Exception as exc:
            last = exc
    raise RuntimeError(f"{card['productId']} {card['number']}: {last}")


base.download_one = download_one

# Reverse-only printings (if any) have a collector number but no Holofoil or
# Normal row. Skip them; do not fail the set.
_original_choose = base.choose


def choose(group_id, set_name):
    products, prices, digest = base.load_group(group_id)
    chosen = []
    sealed = 0
    skipped = 0
    for product in products:
        number = base.ext(product).get('Number')
        if not number:
            sealed += 1
            continue
        rows = prices.get(product['productId']) or {}
        if 'Holofoil' in rows:
            printing = 'Holofoil'
        elif 'Normal' in rows:
            printing = 'Normal'
        else:
            skipped += 1
            continue
        usd = rows[printing].get('marketPrice')
        if isinstance(usd, bool) or not isinstance(usd, (int, float)) or usd <= 0:
            raise SystemExit(f'{product["productId"]} has no positive guide')
        rarity = base.ext(product).get('Rarity') or ''
        chosen.append({
            'productId': str(product['productId']),
            'groupId': str(group_id),
            'name': product['name'],
            'set': set_name,
            'number': number,
            'language': 'English',
            'printing': printing,
            'rarity': rarity,
            'usd': usd,
            'url': product.get('url') or f'https://www.tcgplayer.com/product/{product["productId"]}',
            'image_token': base.image_token(number),
        })
    print(f'  group {group_id}: {len(chosen)} base printings, {sealed} sealed, {skipped} reverse-only or pattern skipped', flush=True)
    return chosen, sealed, digest


base.choose = choose

base.SPECS = [
    {
        'index': 'chaos-rising',
        'title': 'Chaos Rising',
        'full': 'Chaos Rising',
        'count': 122,
        'baseline': '2026-05-22',
        'baseline_text': '22 May 2026',
        'groups': [(24655, 'ME04: Chaos Rising', 'me4')],
        'search_set': 'ME04: Chaos Rising',
        'source_groups': '24655',
        'heroes': [
            ('693517', 'Mega Greninja ex 116/086'),
            ('693518', 'Mega Greninja ex 122/086'),
            ('693465', 'Cinccino ex 119/086'),
        ],
        'chase': ['693517', '693518', '693465', '693510', '693513', '693451', '693542', '693516', '693564', '693489'],
        'chase_source': '5 Dec 2026 Raw market guide, highest first. Ranked by price; after the six Special Illustration Rares and the Mega Hyper Rare, the next three cards complete a 10-card band.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>86',
        'labels_js': '{"all": "All 122 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 122 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>86)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 122 English cards from ME04: Chaos Rising, one of each base printing, including 36 secret rares (087–122) and Mega Greninja ex 116/086. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 22 May 2026, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Chaos Rising, including {secrets} secret rares.',
        'secret_over': 86,
        'footer': 'Chaos Rising prices',
        'page_title': 'Pokémon Chaos Rising raw prices · BuyTrigger.Cards',
        'heading': 'Chaos Rising raw prices',
    },
    {
        'index': 'phantasmal-flames',
        'title': 'Phantasmal Flames',
        'full': 'Phantasmal Flames',
        'count': 130,
        'baseline': '2025-11-14',
        'baseline_text': '14 November 2025',
        'groups': [(24448, 'ME02: Phantasmal Flames', 'me2')],
        'search_set': 'ME02: Phantasmal Flames',
        'source_groups': '24448',
        'heroes': [
            ('662184', 'Mega Charizard X ex 125/094'),
            ('662185', 'Mega Charizard X ex 130/094'),
            ('662183', 'Mega Charizard X ex 109/094'),
        ],
        'chase': ['662184', '662185', '662183', '662193', '662150', '662195', '662215', '662190', '662222', '662182'],
        'chase_source': '5 Dec 2026 Raw market guide, highest first.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>94',
        'labels_js': '{"all": "All 130 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 130 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>94)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 130 English cards from ME02: Phantasmal Flames, one of each base printing, including 36 secret rares (095–130) and Mega Charizard X ex 125/094. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 14 November 2025, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Phantasmal Flames, including {secrets} secret rares.',
        'secret_over': 94,
        'footer': 'Phantasmal Flames prices',
        'page_title': 'Pokémon Phantasmal Flames raw prices · BuyTrigger.Cards',
        'heading': 'Phantasmal Flames raw prices',
    },
    {
        'index': 'perfect-order',
        'title': 'Perfect Order',
        'full': 'Perfect Order',
        'count': 124,
        'baseline': '2026-03-27',
        'baseline_text': '27 March 2026',
        'groups': [(24587, 'ME03: Perfect Order', 'me3')],
        'search_set': 'ME03: Perfect Order',
        'source_groups': '24587',
        'heroes': [
            ('684339', 'Mega Zygarde ex 124/088'),
            ('684342', 'Meowth ex 121/088'),
            ('684338', 'Mega Zygarde ex 120/088'),
        ],
        'chase': ['684339', '684342', '684338', '684385', '684392', '684362', '684395', '684415', '684341', '684333'],
        'chase_source': '5 Dec 2026 Raw market guide, highest first. Ranked by price; after the Mega Hyper Rare and the six Special Illustration Rares, the next three cards complete a 10-card band.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>88',
        'labels_js': '{"all": "All 124 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 124 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>88)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 124 English cards from ME03: Perfect Order, one of each base printing, including 36 secret rares (089–124) and Mega Zygarde ex 124/088. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 27 March 2026, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Perfect Order, including {secrets} secret rares.',
        'secret_over': 88,
        'footer': 'Perfect Order prices',
        'page_title': 'Pokémon Perfect Order raw prices · BuyTrigger.Cards',
        'heading': 'Perfect Order raw prices',
    },
]

_original_test_source = base.test_source

SECRETS = {
    'chaos-rising': (86, 36),
    'phantasmal-flames': (94, 36),
    'perfect-order': (88, 36),
}


def test_source(spec):
    source = _original_test_source(spec)
    over, count = SECRETS[spec['index']]
    extra = f'''
    def test_secret_rares(self):
        secrets = [card for card in self.cards if int(card['number'].split('/', 1)[0]) > {over}]
        self.assertEqual(len(secrets), {count})
'''
    if spec['index'] == 'chaos-rising':
        source = source.replace(
            "re.search(r'index level|index change|since launch|performance', text, re.I)",
            "re.search(r'index level|index change|since launch|performance', text.replace(\"Roxie's Performance\", ''), re.I)",
            1,
        )
    marker = '\n\nclass PageTests'
    return source.replace(marker, extra + marker, 1)


base.test_source = test_source


RIGHTS = {
    'chaos-rising': (
        'Card artwork © The Pokémon Company / Nintendo / Creatures / GAME FREAK. '
        'Images retrieved via the Pokémon TCG API (api.pokemontcg.io, set id me4), '
        'hi-res scans hosted on images.scrydex.com.'
    ),
    'phantasmal-flames': (
        'Card artwork © The Pokémon Company / Nintendo / Creatures / GAME FREAK. '
        'Images retrieved from images.pokemontcg.io.'
    ),
    'perfect-order': (
        'Card artwork © The Pokémon Company / Nintendo / Creatures / GAME FREAK. '
        'Images retrieved via the Pokémon TCG API (api.pokemontcg.io, set id me3), '
        'hi-res scans hosted on images.scrydex.com.'
    ),
}


def _fix_source_lists():
    for spec in base.SPECS:
        path = base.ROOT / 'data/market-rosters' / f"{spec['index']}.json"
        payload = base.json.loads(path.read_text())
        groups = ', '.join(f'{group_id} {name}' for group_id, name, _api in spec['groups'])
        payload['sourceList'] = (
            f"TCGCSV {groups}. English base printing only (Holofoil, or Normal where that card has no Holofoil). "
            f"Reverse Holofoil and {spec['_sealed']} sealed products with no collector number are left out. "
            f"Guides are the 5 Dec 2026 TCGCSV prices file (live group file, Last-Modified 2026-12-05T20:02:39Z). "
            f"No launch-day archive was backfilled."
        )
        base.write_json(path, payload)
        prov_path = base.ROOT / 'assets' / spec['index'] / 'provenance.json'
        prov = base.json.loads(prov_path.read_text())
        prov['rights'] = RIGHTS[spec['index']]
        base.write_json(prov_path, prov)


def main():
    base.build_thirtieth_files = lambda: None
    base.main()
    _fix_source_lists()
    root = base.ROOT
    for product_id in SHARED_MODERN:
        src = root / 'assets' / 'phantasmal-flames' / f'{product_id}.jpg'
        dest = root / 'assets' / 'tcg-modern' / f'{product_id}.jpg'
        if not src.is_file():
            raise SystemExit(f'missing Phantasmal Flames image {src}')
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        modern_path = f'assets/tcg-modern/{product_id}.jpg'
        for rel in ('data/market-rosters/phantasmal-flames.json', 'data/market-cache/phantasmal-flames-current.json'):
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
