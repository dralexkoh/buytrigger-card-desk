"""Build six English Scarlet & Violet set trackers.

SV01: Scarlet & Violet Base Set, SV04: Paradox Rift, SV05: Temporal Forces,
SV: Shrouded Fable, SV07: Stellar Crown and SV09: Journey Together.

Reuses the generator in build_set_trackers.py. Membership is the English base
printing only: Holofoil, or Normal when that card has no Holofoil row. Reverse
Holofoil and sealed products (no collector number) are left out. Shrouded Fable
also lists eight reverse-holofoil-only basic Energy products; those have no
Holofoil or Normal row and stay out of the public index.

The seed guide is the live 21 Dec 2026 TCGCSV prices file (the public release
in refresh-status.json). Nothing here reads an eBay URL or an affiliate link.
No launch-day price is invented. The daily pipeline adds later days.

None of these six sets currently share a TCG Modern printing.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_set_trackers as base  # noqa: E402

base.RELEASE = '2026-12-21'
base.BUILT_AT = '2026-12-21T20:06:23+00:00'
base.EXPIRES_AT = '2026-12-23T20:06:23+00:00'
base.WINDOWS = {
    'scarlet-violet': 'ScarletViolet',
    'paradox-rift': 'ParadoxRift',
    'temporal-forces': 'TemporalForces',
    'shrouded-fable': 'ShroudedFable',
    'stellar-crown': 'StellarCrown',
    'journey-together': 'JourneyTogether',
}

SKIPPED_REVERSE = {}
LAST_MODIFIED = {
    22873: '2026-12-21T20:03:42Z',
    23286: '2026-12-21T20:03:42Z',
    23381: '2026-12-21T20:03:41Z',
    23529: '2026-12-21T20:03:39Z',
    23537: '2026-12-21T20:03:39Z',
    24073: '2026-12-21T20:03:39Z',
}


def is_pattern(name):
    return 'pattern' in str(name or '').casefold()


def choose(group_id, set_name):
    products, prices, digest = base.load_group(group_id)
    chosen = []
    sealed = 0
    skipped = 0
    patterns = 0
    no_price = 0
    for product in products:
        number = base.ext(product).get('Number')
        if not number:
            sealed += 1
            continue
        if is_pattern(product.get('name')):
            patterns += 1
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
        if usd is None or usd == 0:
            # Keep the printing. A missing guide stays unpriced; never write 0.
            usd = None
            no_price += 1
        elif isinstance(usd, bool) or not isinstance(usd, (int, float)) or usd < 0:
            raise SystemExit(f'{product["productId"]} has an invalid guide')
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
    SKIPPED_REVERSE[group_id] = skipped
    print(
        f'  group {group_id}: {len(chosen)} base printings, {sealed} sealed, '
        f'{patterns} pattern parallels left out, {skipped} reverse-only skipped, '
        f'{no_price} with no current guide',
        flush=True,
    )
    if patterns:
        raise SystemExit(f'{group_id} still has {patterns} pattern products after the name check')
    return chosen, sealed, digest


base.choose = choose

_original_fetch = base.fetch


def fetch(url):
    last = None
    for attempt in range(4):
        try:
            return _original_fetch(url)
        except Exception as exc:  # noqa: BLE001 - retry the image host, then surface the last error
            last = exc
            time.sleep(0.5 * (attempt + 1))
    raise last


base.fetch = fetch

STANDARD_TAIL = (
    ' Open any card for its dated Raw market guides. Prices follow the daily Raw market-guide release. '
    'The source date is shown with the index. The index start date is {when}, the set’s English launch day; '
    'the index stays at — until a complete launch-day set of guides is available. '
    'Reverse holofoils and sealed products are left out.'
)


def intro_for(text, when, extra=''):
    return text + extra + STANDARD_TAIL.format(when=when)


def standard_gallery(secret_over, count):
    return {
        'gallery_js': f'"secret":c=>parseInt(c.number,10)>{secret_over}',
        'labels_js': f'{{"all": "All {count} cards", "top20": "Top 20 by Raw", "secret": "Secret rares"}}',
        'options': (
            f'<option value="all">All {count} cards</option>'
            '<option value="top20">Top 20 by Raw</option>'
            '<option value="secret">Secret rares</option>'
        ),
        'issue': f"if(n>{secret_over})return 'Secret rare · '+c.number;\n return c.number;",
    }


def spec_for(**fields):
    gallery = fields.pop('gallery')
    fields.update(gallery)
    return fields


base.SPECS = [
    spec_for(
        index='scarlet-violet',
        title='Scarlet & Violet',
        full='Scarlet & Violet',
        count=258,
        baseline='2023-03-31',
        baseline_text='31 March 2023',
        groups=[(22873, 'SV01: Scarlet & Violet Base Set', 'sv1')],
        search_set='SV01: Scarlet & Violet Base Set',
        source_groups='22873',
        heroes=[
            ('486623', 'Gardevoir ex 245/198'),
            ('490064', 'Slowpoke 204/198'),
            ('490070', 'Drowzee 210/198'),
        ],
        chase=['486623', '490064', '490070', '490071', '490072', '490074', '487086', '485259', '490073', '490044'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(198, 258),
        intro=intro_for(
            'All 258 English cards from SV01: Scarlet & Violet Base Set, one of each base printing, including 60 secret rares (199–258) and Gardevoir ex 245/198.',
            '31 March 2023',
        ),
        price_intro='All {count} English cards from Scarlet & Violet, including {secrets} secret rares.',
        secret_over=198,
        footer='Scarlet & Violet prices',
        page_title='Pokémon Scarlet & Violet raw prices · BuyTrigger.Cards',
        heading='Scarlet & Violet raw prices',
        sealed_note=46,
        reverse_note=0,
    ),
    spec_for(
        index='paradox-rift',
        title='Paradox Rift',
        full='Paradox Rift',
        count=266,
        baseline='2023-11-03',
        baseline_text='3 November 2023',
        groups=[(23286, 'SV04: Paradox Rift', 'sv4')],
        search_set='SV04: Paradox Rift',
        source_groups='23286',
        heroes=[
            ('523880', 'Groudon 199/182'),
            ('523887', 'Morpeko 206/182'),
            ('523934', 'Altaria ex 253/182'),
        ],
        chase=['523880', '523887', '523934', '523875', '523874', '523926', '523933', '523932', '523870', '523889'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(182, 266),
        intro=intro_for(
            'All 266 English cards from SV04: Paradox Rift, one of each base printing, including 84 secret rares (183–266) and Groudon 199/182.',
            '3 November 2023',
        ),
        price_intro='All {count} English cards from Paradox Rift, including {secrets} secret rares.',
        secret_over=182,
        footer='Paradox Rift prices',
        page_title='Pokémon Paradox Rift raw prices · BuyTrigger.Cards',
        heading='Paradox Rift raw prices',
        sealed_note=43,
        reverse_note=0,
    ),
    spec_for(
        index='temporal-forces',
        title='Temporal Forces',
        full='Temporal Forces',
        count=218,
        baseline='2024-03-22',
        baseline_text='22 March 2024',
        groups=[(23381, 'SV05: Temporal Forces', 'sv5')],
        search_set='SV05: Temporal Forces',
        source_groups='23381',
        heroes=[
            ('542898', 'Gastly 177/162'),
            ('542929', 'Raging Bolt ex 208/162'),
            ('542932', "Morty's Conviction 211/162"),
        ],
        chase=['542898', '542929', '542932', '542914', '542925', '542887', '542927', '542888', '542926', '542886'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(162, 218),
        intro=intro_for(
            'All 218 English cards from SV05: Temporal Forces, one of each base printing, including 56 secret rares (163–218) and Gastly 177/162.',
            '22 March 2024',
        ),
        price_intro='All {count} English cards from Temporal Forces, including {secrets} secret rares.',
        secret_over=162,
        footer='Temporal Forces prices',
        page_title='Pokémon Temporal Forces raw prices · BuyTrigger.Cards',
        heading='Temporal Forces raw prices',
        sealed_note=44,
        reverse_note=0,
    ),
    spec_for(
        index='shrouded-fable',
        title='Shrouded Fable',
        full='Shrouded Fable',
        count=99,
        baseline='2024-08-02',
        baseline_text='2 August 2024',
        groups=[(23529, 'SV: Shrouded Fable', 'sv6pt5')],
        search_set='SV: Shrouded Fable',
        source_groups='23529',
        heroes=[
            ('560389', 'Persian 078/064'),
            ('560409', 'Basic Darkness Energy 098/064'),
            ('560377', 'Houndoom 066/064'),
        ],
        chase=['560389', '560409', '560377', '560379', '560378', '560405', '560380', '560410', '560381', '560403'],
        chase_source='21 Dec 2026 Raw market guide, highest first. Eight reverse-holofoil-only basic Energy products are left out.',
        gallery=standard_gallery(64, 99),
        intro=intro_for(
            'All 99 English cards from SV: Shrouded Fable, one of each base printing, including 35 secret rares (065–099) and Persian 078/064.',
            '2 August 2024',
            extra=' Eight reverse-holofoil-only basic Energy products are left out.',
        ),
        price_intro='All {count} English cards from Shrouded Fable, including {secrets} secret rares. Eight reverse-holofoil-only basic Energy products are left out.',
        secret_over=64,
        footer='Shrouded Fable prices',
        page_title='Pokémon Shrouded Fable raw prices · BuyTrigger.Cards',
        heading='Shrouded Fable raw prices',
        sealed_note=30,
        reverse_note=8,
    ),
    spec_for(
        index='stellar-crown',
        title='Stellar Crown',
        full='Stellar Crown',
        count=175,
        baseline='2024-09-13',
        baseline_text='13 September 2024',
        groups=[(23537, 'SV07: Stellar Crown', 'sv7')],
        search_set='SV07: Stellar Crown',
        source_groups='23537',
        heroes=[
            ('567429', 'Squirtle 148/142'),
            ('567418', 'Bulbasaur 143/142'),
            ('567476', 'Dachsbun ex 169/142'),
        ],
        chase=['567429', '567418', '567476', '567472', '567478', '567474', '567435', '567484', '567439', '567482'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(142, 175),
        intro=intro_for(
            'All 175 English cards from SV07: Stellar Crown, one of each base printing, including 33 secret rares (143–175) and Squirtle 148/142.',
            '13 September 2024',
        ),
        price_intro='All {count} English cards from Stellar Crown, including {secrets} secret rares.',
        secret_over=142,
        footer='Stellar Crown prices',
        page_title='Pokémon Stellar Crown raw prices · BuyTrigger.Cards',
        heading='Stellar Crown raw prices',
        sealed_note=37,
        reverse_note=0,
    ),
    spec_for(
        index='journey-together',
        title='Journey Together',
        full='Journey Together',
        count=190,
        baseline='2025-03-28',
        baseline_text='28 March 2025',
        groups=[(24073, 'SV09: Journey Together', 'sv9')],
        search_set='SV09: Journey Together',
        source_groups='24073',
        heroes=[
            ('623611', "Lillie's Clefairy ex 184/159"),
            ('623614', 'Salamence ex 187/159'),
            ('623612', "N's Zoroark ex 185/159"),
        ],
        chase=['623611', '623614', '623612', '623610', '623613', '623588', '623609', '623616', '624677', '623589'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(159, 190),
        intro=intro_for(
            "All 190 English cards from SV09: Journey Together, one of each base printing, including 31 secret rares (160–190) and Lillie's Clefairy ex 184/159.",
            '28 March 2025',
        ),
        price_intro='All {count} English cards from Journey Together, including {secrets} secret rares.',
        secret_over=159,
        footer='Journey Together prices',
        page_title='Pokémon Journey Together raw prices · BuyTrigger.Cards',
        heading='Journey Together raw prices',
        sealed_note=38,
        reverse_note=0,
    ),
]

_original_py = base.py_source
_original_test = base.test_source

SECRETS = {
    'scarlet-violet': (198, 60),
    'paradox-rift': (182, 84),
    'temporal-forces': (162, 56),
    'shrouded-fable': (64, 35),
    'stellar-crown': (142, 33),
    'journey-together': (159, 31),
}


def py_source(spec):
    text = _original_py(spec)
    return text.replace(
        "if int(card['number'].split('/', 1)[0]) >",
        "if (head := card['number'].split('/', 1)[0]).isdigit() and int(head) >",
    )


def test_source(spec):
    source = _original_test(spec)
    over, count = SECRETS[spec['index']]
    index = spec['index']
    extra = f'''
    def test_secret_rares(self):
        secrets = [card for card in self.cards if card['number'].split('/', 1)[0].isdigit() and int(card['number'].split('/', 1)[0]) > {over}]
        self.assertEqual(len(secrets), {count})

    def test_image_path_is_this_product(self):
        for card in self.cards:
            self.assertEqual(card['image'], f"assets/{index}/{{card['product_id']}}.jpg")
'''
    if index == 'shrouded-fable':
        extra += '''
    def test_reverse_only_energy_products_are_left_out(self):
        names = ' '.join(card['name'].casefold() for card in self.cards)
        self.assertNotIn('reverse holofoil', names)
        numbers = [card['number'] for card in self.cards]
        self.assertEqual(len(numbers), len(set(numbers)))
        self.assertTrue(all('/' in card['number'] for card in self.cards))
'''
    marker = '\n\nclass PageTests'
    return source.replace(marker, extra + marker, 1)


base.py_source = py_source
base.test_source = test_source


def _fix_source_lists():
    for spec in base.SPECS:
        path = base.ROOT / 'data/market-rosters' / f"{spec['index']}.json"
        payload = base.json.loads(path.read_text())
        groups = ', '.join(f'{group_id} {name}' for group_id, name, _api in spec['groups'])
        extra = ''
        skipped = sum(SKIPPED_REVERSE.get(group_id, 0) for group_id, _name, _api in spec['groups'])
        if skipped != spec['reverse_note']:
            raise SystemExit(f"{spec['index']} reverse-only {skipped} != {spec['reverse_note']}")
        if skipped:
            extra += f' {skipped} reverse-holofoil-only basic Energy products are left out.'
        modified = ' and '.join(LAST_MODIFIED[group_id] for group_id, _name, _api in spec['groups'])
        payload['sourceList'] = (
            f"TCGCSV {groups}. English base printing only (Holofoil, or Normal where that card has no Holofoil). "
            f"Reverse Holofoil and {spec['_sealed']} sealed products with no collector number are left out.{extra} "
            f"Guides are the 21 Dec 2026 TCGCSV prices file (live group file, Last-Modified {modified}). "
            f"No launch-day archive was backfilled."
        )
        if spec['_sealed'] != spec['sealed_note']:
            raise SystemExit(f"{spec['index']} sealed {spec['_sealed']} != {spec['sealed_note']}")
        base.write_json(path, payload)


def _check_chase_and_membership():
    for spec in base.SPECS:
        index = spec['index']
        roster = base.json.loads((base.ROOT / 'data/market-rosters' / f'{index}.json').read_text())
        prices = base.json.loads((base.ROOT / 'data/prices' / f'{index}.json').read_text())
        cache = base.json.loads((base.ROOT / 'data/market-cache' / f'{index}-current.json').read_text())
        if len(roster['cards']) != spec['count'] or len(prices['cards']) != spec['count'] or len(cache['cards']) != spec['count']:
            raise SystemExit(f'{index} count drifted')
        ranked = [card for card in roster['cards'] if 'chase_rank' in card]
        ranked.sort(key=lambda card: card['chase_rank'])
        got = [card['productId'] for card in ranked]
        if got != spec['chase']:
            raise SystemExit(f'{index} chase {got} != {spec["chase"]}')
        by_id = {card['tcgplayer_product_id']: card['raw_price_usd'] for card in prices['cards']}
        if any(price is None or price <= 0 for price in by_id.values()):
            raise SystemExit(f'{index} seed guide is missing a positive price')
        ordered = sorted(by_id, key=lambda pid: (-by_id[pid], pid))
        if ordered[:10] != spec['chase']:
            raise SystemExit(f'{index} top 10 by guide {ordered[:10]} != chase {spec["chase"]}')
        names = ' '.join(card['name'].casefold() for card in roster['cards'])
        if 'pattern' in names:
            raise SystemExit(f'{index} published a pattern card')
        numbers = [card['number'] for card in roster['cards']]
        if len(numbers) != len(set(numbers)):
            raise SystemExit(f'{index} reused a collector number')
        for card in cache['cards']:
            expected = f"assets/{index}/{card['productId']}.jpg"
            if card['image'] != expected:
                raise SystemExit(f'{index} cache image {card["image"]}')
            point = card['points'][0]
            if point['day'] != base.RELEASE:
                raise SystemExit(f'{index} {card["productId"]} seed day drifted')
            if point['usd'] == 0:
                raise SystemExit(f'{index} {card["productId"]} wrote a zero guide')
            if point['status'] == 'ok':
                if not point['usd'] or point['usd'] <= 0:
                    raise SystemExit(f'{index} {card["productId"]} has no 21 Dec guide')
            elif point['status'] == 'no_price':
                if point['usd'] is not None:
                    raise SystemExit(f'{index} {card["productId"]} no_price is not null')
            else:
                raise SystemExit(f'{index} {card["productId"]} unexpected status {point["status"]}')
            if not point['source'].endswith(f"/{card['groupId']}/prices"):
                raise SystemExit(f'{index} {card["productId"]} source group drifted')


def _write_no_price_seeds():
    """If a seed guide is missing, keep the card and write no_price, never 0."""
    for spec in base.SPECS:
        missing = [card for card in spec['_cards'] if card['usd'] is None]
        if not missing:
            continue
        index = spec['index']
        cache_path = base.ROOT / 'data/market-cache' / f'{index}-current.json'
        cache = base.json.loads(cache_path.read_text())
        by_id = {card['productId']: card for card in missing}
        for card in cache['cards']:
            if card['productId'] not in by_id:
                continue
            point = card['points'][0]
            point['usd'] = None
            point['status'] = 'no_price'
        base.write_json(cache_path, cache)
        price_path = base.ROOT / 'data/prices' / f'{index}.json'
        prices = base.json.loads(price_path.read_text())
        for card in prices['cards']:
            if card['tcgplayer_product_id'] in by_id:
                card['raw_price_usd'] = None
        prices['cards'].sort(key=lambda card: (
            card['raw_price_usd'] is None,
            -(card['raw_price_usd'] or 0),
            card['name'].casefold(),
        ))
        base.write_json(price_path, prices)


def main():
    base.build_thirtieth_files = lambda: None
    base.main()
    _write_no_price_seeds()
    _fix_source_lists()
    _check_chase_and_membership()
    print('six Scarlet & Violet set trackers written', flush=True)


if __name__ == '__main__':
    main()
