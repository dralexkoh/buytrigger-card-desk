"""Build Ascended Heroes, Pitch Black and Mega Evolution public trackers.

Reuses the generator in build_set_trackers.py (same membership rule, page code,
price page and tests). Membership is the English base printing only: Holofoil,
or Normal when that card has no Holofoil row. Reverse Holofoil, sealed products
and (for Ascended Heroes) Poké Ball, Friend Ball and Energy Symbol Pattern
versions are left out — those pattern cards have no Holofoil or Normal row.

The seed guide is the live 5 Dec 2026 TCGCSV prices file (Last-Modified
2026-12-05T20:02:42Z). The daily pipeline adds later days from
data/refresh/observations.

Ten Ascended Heroes cards already belong to TCG Modern, so their roster and
cache image fields use assets/tcg-modern/, the same rule as #70 and #74.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_set_trackers as base  # noqa: E402

base.RELEASE = '2026-12-05'
base.BUILT_AT = '2026-12-05T20:02:42+00:00'
base.EXPIRES_AT = '2026-12-07T20:02:42+00:00'
base.WINDOWS = {
    'ascended-heroes': 'AscendedHeroes',
    'pitch-black': 'PitchBlack',
    'mega-evolution': 'MegaEvolution',
}

# Official Pokémon TCG API set ids. Mega Evolution scans are on
# images.pokemontcg.io/me1; Pitch Black (me5) and Ascended Heroes (me2pt5)
# hi-res scans are hosted on images.scrydex.com, as with Delta Reign (me6).
SCRYDEX_SETS = {'me5', 'me2pt5'}
SCRYDEX_PLACEHOLDER_BYTES = 186316

SHARED_MODERN = {
    '676038',  # Psyduck 226/217
    '676081',  # Mega Gengar ex 269/217
    '676088',  # Pikachu ex 276/217
    '676089',  # Pikachu ex 277/217
    '676092',  # Lillie's Clefairy ex 280/217
    '676093',  # Team Rocket's Mewtwo ex 281/217
    '676096',  # Mega Gengar ex 284/217
    '676102',  # Mega Dragonite ex 290/217
    '676106',  # Mega Charizard Y ex 294/217
    '676107',  # Mega Dragonite ex 295/217
}

_original_download = base.download_one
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

# Pattern / reverse-only printings in Ascended Heroes have a collector number
# but no Holofoil or Normal row. Skip them; do not fail the set.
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
        'index': 'ascended-heroes',
        'title': 'Ascended Heroes',
        'full': 'Ascended Heroes',
        'count': 295,
        'baseline': '2026-01-30',
        'baseline_text': '30 January 2026',
        'groups': [(24541, 'ME: Ascended Heroes', 'me2pt5')],
        'search_set': 'ME: Ascended Heroes',
        'source_groups': '24541',
        'heroes': [
            ('676096', 'Mega Gengar ex 284/217'),
            ('676088', 'Pikachu ex 276/217'),
            ('676102', 'Mega Dragonite ex 290/217'),
        ],
        'chase': ['676096', '676088', '676102', '676106', '676089', '676093', '676107', '676098', '676092', '676086'],
        'chase_source': '5 Dec 2026 Raw market guide, highest first.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>217',
        'labels_js': '{"all": "All 295 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 295 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>217)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 295 English cards from ME: Ascended Heroes, one of each base printing, including 78 secret rares (218–295). Poké Ball, Friend Ball and Energy Symbol Pattern versions are left out. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 30 January 2026, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Ascended Heroes, including {secrets} secret rares. Poké Ball, Friend Ball and Energy Symbol Pattern versions are left out.',
        'secret_over': 217,
        'footer': 'Ascended Heroes prices',
        'page_title': 'Pokémon Ascended Heroes raw prices · BuyTrigger.Cards',
        'heading': 'Ascended Heroes raw prices',
    },
    {
        'index': 'pitch-black',
        'title': 'Pitch Black',
        'full': 'Pitch Black',
        'count': 120,
        'baseline': '2026-07-17',
        'baseline_text': '17 July 2026',
        'groups': [(24688, 'ME05: Pitch Black', 'me5')],
        'search_set': 'ME05: Pitch Black',
        'source_groups': '24688',
        'heroes': [
            ('704873', 'Mega Darkrai ex 116/084'),
            ('704877', 'Mega Darkrai ex 120/084'),
            ('704874', 'Morpeko ex 117/084'),
        ],
        'chase': ['704873', '704877', '704874', '704871', '704872', '704876', '704875', '704868', '704858', '704866'],
        'chase_source': '5 Dec 2026 Raw market guide, highest first. Ranked by price; after the seven Special Illustration and Mega Hyper Rares, the next three Ultra Rares complete a 10-card band.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>84',
        'labels_js': '{"all": "All 120 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 120 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>84)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 120 English cards from ME05: Pitch Black, one of each base printing, including 36 secret rares (085–120) and Mega Darkrai ex 116/084. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 17 July 2026, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Pitch Black, including {secrets} secret rares.',
        'secret_over': 84,
        'footer': 'Pitch Black prices',
        'page_title': 'Pokémon Pitch Black raw prices · BuyTrigger.Cards',
        'heading': 'Pitch Black raw prices',
    },
    {
        'index': 'mega-evolution',
        'title': 'Mega Evolution',
        'full': 'Mega Evolution',
        'count': 188,
        'baseline': '2025-09-26',
        'baseline_text': '26 September 2025',
        'groups': [(24380, 'ME01: Mega Evolution', 'me1')],
        'search_set': 'ME01: Mega Evolution',
        'source_groups': '24380',
        'heroes': [
            ('654527', 'Mega Lucario ex 188/132'),
            ('654518', 'Mega Lucario ex 179/132'),
            ('654517', 'Mega Gardevoir ex 178/132'),
        ],
        'chase': ['654527', '654518', '654517', '654526', '654516', '654521', '654520', '654523', '654519', '654522'],
        'chase_source': '5 Dec 2026 Raw market guide, highest first.',
        'gallery_js': '"secret":c=>parseInt(c.number,10)>132',
        'labels_js': '{"all": "All 188 cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}',
        'options': '<option value="all">All 188 cards</option><option value="top20">Top 20 by Raw</option><option value="secret">Secret rares</option>',
        'issue': "if(n>132)return 'Secret rare · '+c.number;\n return c.number;",
        'intro': 'All 188 English cards from ME01: Mega Evolution, one of each base printing, including 56 secret rares (133–188) and Mega Lucario ex 188/132. Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. The source date is shown with the index. The index start date is 26 September 2025, the set’s English launch day; the index stays at — until a complete launch-day set of guides is available. Reverse holofoils and sealed products are left out.',
        'price_intro': 'All {count} English cards from Mega Evolution, including {secrets} secret rares.',
        'secret_over': 132,
        'footer': 'Mega Evolution prices',
        'page_title': 'Pokémon Mega Evolution raw prices · BuyTrigger.Cards',
        'heading': 'Mega Evolution raw prices',
    },
]

_original_test_source = base.test_source

SECRETS = {
    'ascended-heroes': (217, 78),
    'pitch-black': (84, 36),
    'mega-evolution': (132, 56),
}


def test_source(spec):
    source = _original_test_source(spec)
    over, count = SECRETS[spec['index']]
    extra = f'''
    def test_secret_rares(self):
        secrets = [card for card in self.cards if int(card['number'].split('/', 1)[0]) > {over}]
        self.assertEqual(len(secrets), {count})
'''
    if spec['index'] == 'pitch-black':
        extra += '''
    def test_mega_darkrai_sir_is_chase_one(self):
        darkrai = next(card for card in self.cards if card['number'] == '116/084')
        self.assertEqual(darkrai['name'], 'Mega Darkrai ex - 116/084')
        roster = __import__('json').loads((ROOT / 'data/market-rosters/pitch-black.json').read_text())
        ranked = next(card for card in roster['cards'] if card['number'] == '116/084')
        self.assertEqual(ranked['chase_rank'], 1)
'''
    if spec['index'] == 'ascended-heroes':
        extra += '''
    def test_pattern_versions_are_left_out(self):
        names = ' '.join(card['name'].casefold() for card in self.cards)
        self.assertNotIn('poke ball', names)
        self.assertNotIn('poké ball', names)
        self.assertNotIn('friend ball', names)
        self.assertNotIn('energy symbol', names)
'''
    marker = '\n\nclass PageTests'
    return source.replace(marker, extra + marker, 1)


base.test_source = test_source


RIGHTS = {
    'ascended-heroes': (
        'Card artwork © The Pokémon Company / Nintendo / Creatures / GAME FREAK. '
        'Images retrieved via the Pokémon TCG API (api.pokemontcg.io, set id me2pt5), '
        'hi-res scans hosted on images.scrydex.com.'
    ),
    'pitch-black': (
        'Card artwork © The Pokémon Company / Nintendo / Creatures / GAME FREAK. '
        'Images retrieved via the Pokémon TCG API (api.pokemontcg.io, set id me5), '
        'hi-res scans hosted on images.scrydex.com.'
    ),
    'mega-evolution': (
        'Card artwork © The Pokémon Company / Nintendo / Creatures / GAME FREAK. '
        'Images retrieved from images.pokemontcg.io.'
    ),
}


def _fix_source_lists():
    for spec in base.SPECS:
        path = base.ROOT / 'data/market-rosters' / f"{spec['index']}.json"
        payload = base.json.loads(path.read_text())
        groups = ', '.join(f'{group_id} {name}' for group_id, name, _api in spec['groups'])
        extra = ''
        if spec['index'] == 'ascended-heroes':
            extra = ' Poké Ball, Friend Ball and Energy Symbol Pattern versions are left out.'
        payload['sourceList'] = (
            f"TCGCSV {groups}. English base printing only (Holofoil, or Normal where that card has no Holofoil). "
            f"Reverse Holofoil and {spec['_sealed']} sealed products with no collector number are left out.{extra} "
            f"Guides are the 5 Dec 2026 TCGCSV prices file (live group file, Last-Modified 2026-12-05T20:02:42Z). "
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
    # Confirm Pitch Black chase 1 is Mega Darkrai ex 116/084 before any image rewrite.
    roster = base.json.loads((root / 'data/market-rosters/pitch-black.json').read_text())
    one = next(card for card in roster['cards'] if card.get('chase_rank') == 1)
    if one['productId'] != '704873' or one['number'] != '116/084':
        raise SystemExit(f'Pitch Black chase 1 is {one}, not Mega Darkrai ex 116/084')
    for product_id in SHARED_MODERN:
        src = root / 'assets' / 'ascended-heroes' / f'{product_id}.jpg'
        dest = root / 'assets' / 'tcg-modern' / f'{product_id}.jpg'
        if not src.is_file():
            raise SystemExit(f'missing Ascended Heroes image {src}')
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        modern_path = f'assets/tcg-modern/{product_id}.jpg'
        for rel in ('data/market-rosters/ascended-heroes.json', 'data/market-cache/ascended-heroes-current.json'):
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
