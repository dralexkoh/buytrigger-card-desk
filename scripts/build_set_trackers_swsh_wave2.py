"""Build five English Sword & Shield set trackers.

SWSH09: Brilliant Stars (plus its Trainer Gallery group), SWSH10: Astral
Radiance (plus its Trainer Gallery group), SWSH06: Chilling Reign, SWSH05:
Battle Styles and Celebrations (plus Celebrations: Classic Collection).

Reuses the generator in build_set_trackers.py. Membership is the English base
printing only: Holofoil, or Normal when that card has no Holofoil row. Reverse
Holofoil and sealed products (no collector number) are left out.

Brilliant Stars and Astral Radiance Trainer Gallery groups are included, the
same way Lost Origin and Silver Tempest include theirs. Celebrations Classic
Collection is included the same way Crown Zenith includes the Galarian
Gallery: a second TCGCSV group on the same tracker. Each gallery card keeps
assets/<slug>/<its own product id>.jpg.

The seed guide is the live 21 Dec 2026 TCGCSV prices file (the public release
in refresh-status.json). Nothing here reads an eBay URL or an affiliate link.
No launch-day price is invented. The daily pipeline adds later days.

Blaziken VMAX 201/198 already belongs to TCG Modern, so its roster and cache
image fields use assets/tcg-modern/, the same rule as #70 and #74. The set
original stays in place. Modern 100 membership is unchanged.
"""
from __future__ import annotations

import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_set_trackers as base  # noqa: E402

base.RELEASE = '2026-12-21'
base.BUILT_AT = '2026-12-21T20:06:23+00:00'
base.EXPIRES_AT = '2026-12-23T20:06:23+00:00'
base.WINDOWS = {
    'brilliant-stars': 'BrilliantStars',
    'astral-radiance': 'AstralRadiance',
    'chilling-reign': 'ChillingReign',
    'battle-styles': 'BattleStyles',
    'celebrations': 'Celebrations',
}

SHARED_MODERN = {
    'chilling-reign': {
        '241673',  # Blaziken VMAX 201/198
    },
}
# Official Pokémon TCG image-host tokens for Celebrations Classic Collection.
# Several reprints share a collector-number head (15/102, 15/82, 15/132, 15/106),
# so the host keys those scans as 15_A, 15_B, 15_C and 15_D.
CLASSIC_TOKENS = {
    '2/102': '2_A',
    '4/102': '4_A',
    '15/102': '15_A',
    '73/102': '73_A',
    '8/82': '8_A',
    '15/82': '15_B',
    '15/132': '15_C',
    '24/53': '24_A',
    '20/111': '20_A',
    '66/64': '66_A',
    '9/95': '9_A',
    '86/109': '86_A',
    '88/92': '88_A',
    '93/101': '93_A',
    '17/17': '17_A',
    '15/106': '15_D',
    '109/111': '109_A',
    '145/147': '145_A',
    '107/123': '107_A',
    '113/114': '113_A',
    '114/114': '114_A',
    '54/99': '54_A',
    '97/146': '97_A',
    '76/108': '76_A',
    '60/145': '60_A',
}
SKIPPED_REVERSE = {}
LAST_MODIFIED = {
    2948: '2026-12-21T20:03:42Z',
    3020: '2026-12-21T20:03:40Z',
    3040: '2026-12-21T20:03:42Z',
    3068: '2026-12-21T20:03:40Z',
    2807: '2026-12-21T20:03:43Z',
    2765: '2026-12-21T20:03:42Z',
    2867: '2026-12-21T20:03:40Z',
    2931: '2026-12-21T20:03:40Z',
}
EBAY_NAMES = {
    "______'s Pikachu": 'Birthday Pikachu',
}


def image_token(number):
    head = number.split('/', 1)[0]
    upper = head.upper()
    if upper.startswith('TG'):
        return upper
    if number in CLASSIC_TOKENS:
        return CLASSIC_TOKENS[number]
    return str(int(head))


def number_key(number):
    head = number.split('/', 1)[0]
    upper = head.upper()
    if upper.startswith('TG'):
        return (1, int(upper[2:]), number)
    if number in CLASSIC_TOKENS:
        return (2, int(head) if head.isdigit() else 0, number)
    if head.isdigit():
        return (0, int(head), number)
    return (3, 0, number)


base.image_token = image_token
base.number_key = number_key


def is_pattern(name):
    return 'pattern' in str(name or '').casefold()


def display_name(name, number):
    """Keep catalogue names, and rewrite the few TCGCSV strings eBay search rejects.

    A slash in the name, or an underscore, fails the Buy on eBay name check.
    """
    raw = ' '.join(str(name or '').split())
    raw = EBAY_NAMES.get(raw, raw)
    if '/' in raw:
        stripped = re.sub(r'\s+-\s+\d+/\d+(?:\s+\(Secret\))?', '', raw).strip()
        if stripped:
            raw = stripped
    if f' - {number}' in raw:
        return raw
    head, _, denom = str(number).partition('/')
    loose = f'{int(head)}/{denom}' if head.isdigit() and denom else None
    for suffix in (str(number), loose):
        if suffix and raw.endswith(' ' + suffix):
            base_name = raw[:-(len(suffix) + 1)].strip()
            if base_name:
                return f'{base_name} - {number}'
    return raw


def choose(group_id, set_name):
    products, prices, digest = base.load_group(group_id)
    chosen = []
    sealed = 0
    skipped = 0
    patterns = 0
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
        if isinstance(usd, bool) or not isinstance(usd, (int, float)) or usd <= 0:
            raise SystemExit(f'{product["productId"]} has no positive guide')
        rarity = base.ext(product).get('Rarity') or ''
        token = CLASSIC_TOKENS[number] if group_id == 2931 else image_token(number)
        chosen.append({
            'productId': str(product['productId']),
            'groupId': str(group_id),
            'name': display_name(product['name'], number),
            'set': set_name,
            'number': number,
            'language': 'English',
            'printing': printing,
            'rarity': rarity,
            'usd': usd,
            'url': product.get('url') or f'https://www.tcgplayer.com/product/{product["productId"]}',
            'image_token': token,
        })
    SKIPPED_REVERSE[group_id] = skipped
    print(
        f'  group {group_id}: {len(chosen)} base printings, {sealed} sealed, '
        f'{patterns} pattern parallels left out, {skipped} reverse-only skipped',
        flush=True,
    )
    if skipped:
        raise SystemExit(f'{group_id} skipped {skipped} numbered cards with no base printing')
    if patterns:
        raise SystemExit(f'{group_id} still has {patterns} pattern products after the name check')
    if group_id == 2931 and {card['number'] for card in chosen} != set(CLASSIC_TOKENS):
        raise SystemExit('Classic Collection collector numbers drifted from the image-token map')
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


def intro_for(text, when):
    return text + STANDARD_TAIL.format(when=when)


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


def trainer_gallery(secret_over, count):
    spec = standard_gallery(secret_over, count)
    spec['gallery_js'] = (
        f'"trainer":c=>String(c.number).startsWith(\'TG\'),\n  "secret":c=>parseInt(c.number,10)>{secret_over}'
    )
    spec['labels_js'] = (
        f'{{"all": "All {count} cards", "top20": "Top 20 by Raw", '
        '"trainer": "Trainer Gallery", "secret": "Secret rares"}'
    )
    spec['options'] = (
        f'<option value="all">All {count} cards</option>'
        '<option value="top20">Top 20 by Raw</option>'
        '<option value="trainer">Trainer Gallery</option>'
        '<option value="secret">Secret rares</option>'
    )
    spec['issue'] = (
        "if(String(c.number).startsWith('TG'))return 'Trainer Gallery · '+c.number;\n "
        f"if(n>{secret_over})return 'Secret rare · '+c.number;\n return c.number;"
    )
    return spec


def classic_gallery(count):
    return {
        'gallery_js': (
            '"classic":c=>c.set===\'Celebrations: Classic Collection\',\n  '
            '"secret":c=>c.number===\'025/025\''
        ),
        'labels_js': (
            f'{{"all": "All {count} cards", "top20": "Top 20 by Raw", '
            '"classic": "Classic Collection", "secret": "Secret rares"}'
        ),
        'options': (
            f'<option value="all">All {count} cards</option>'
            '<option value="top20">Top 20 by Raw</option>'
            '<option value="classic">Classic Collection</option>'
            '<option value="secret">Secret rares</option>'
        ),
        'issue': (
            "if(c.set==='Celebrations: Classic Collection')return 'Classic Collection · '+c.number;\n "
            "if(c.number==='025/025')return 'Secret rare · '+c.number;\n return c.number;"
        ),
    }


def spec_for(**fields):
    gallery = fields.pop('gallery')
    fields.update(gallery)
    return fields


base.SPECS = [
    spec_for(
        index='brilliant-stars',
        title='Brilliant Stars',
        full='Brilliant Stars',
        count=216,
        baseline='2022-02-25',
        baseline_text='25 February 2022',
        groups=[
            (2948, 'SWSH09: Brilliant Stars', 'swsh9'),
            (3020, 'SWSH09: Brilliant Stars Trainer Gallery', 'swsh9tg'),
        ],
        search_set='Brilliant Stars',
        source_groups='(?:2948|3020)',
        heroes=[
            ('263873', 'Charizard V 154/172'),
            ('264221', 'Mimikyu V TG16/TG30'),
            ('264206', 'Umbreon VMAX TG23/TG30'),
        ],
        chase=['263873', '264221', '264206', '264222', '263893', '264207', '264209', '264208', '263885', '263872'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=trainer_gallery(172, 216),
        intro=intro_for(
            'All 216 English cards from Brilliant Stars, one of each base printing: 186 from the main set, including 14 secret rares (173–186) and Charizard V 154/172, and all 30 Trainer Gallery cards (TG01–TG30).',
            '25 February 2022',
        ),
        price_intro='All {count} English cards from Brilliant Stars: 186 from the main set, including {secrets} secret rares, and all 30 Trainer Gallery cards.',
        secret_over=172,
        footer='Brilliant Stars prices',
        page_title='Pokémon Brilliant Stars raw prices · BuyTrigger.Cards',
        heading='Brilliant Stars raw prices',
        sealed_note=49,
        trainer_count=30,
    ),
    spec_for(
        index='astral-radiance',
        title='Astral Radiance',
        full='Astral Radiance',
        count=246,
        baseline='2022-05-27',
        baseline_text='27 May 2022',
        groups=[
            (3040, 'SWSH10: Astral Radiance', 'swsh10'),
            (3068, 'SWSH10: Astral Radiance Trainer Gallery', 'swsh10tg'),
        ],
        search_set='Astral Radiance',
        source_groups='(?:3040|3068)',
        heroes=[
            ('272422', 'Machamp V 172/189'),
            ('272484', 'Starmie V TG13/TG30'),
            ('272419', 'Origin Forme Palkia V 167/189'),
        ],
        chase=['272422', '272484', '272419', '272413', '272495', '272427', '272425', '272415', '272710', '272492'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=trainer_gallery(189, 246),
        intro=intro_for(
            'All 246 English cards from Astral Radiance, one of each base printing: 216 from the main set, including 27 secret rares (190–216) and Machamp V 172/189, and all 30 Trainer Gallery cards (TG01–TG30).',
            '27 May 2022',
        ),
        price_intro='All {count} English cards from Astral Radiance: 216 from the main set, including {secrets} secret rares, and all 30 Trainer Gallery cards.',
        secret_over=189,
        footer='Astral Radiance prices',
        page_title='Pokémon Astral Radiance raw prices · BuyTrigger.Cards',
        heading='Astral Radiance raw prices',
        sealed_note=40,
        trainer_count=30,
    ),
    spec_for(
        index='chilling-reign',
        title='Chilling Reign',
        full='Chilling Reign',
        count=233,
        baseline='2021-06-18',
        baseline_text='18 June 2021',
        groups=[(2807, 'SWSH06: Chilling Reign', 'swsh6')],
        search_set='SWSH06: Chilling Reign',
        source_groups='2807',
        heroes=[
            ('241673', 'Blaziken VMAX 201/198'),
            ('241768', 'Galarian Moltres V 177/198'),
            ('241875', 'Snorlax 224/198'),
        ],
        chase=['241673', '241768', '241875', '241772', '241872', '241712', '241719', '241747', '241740', '241798'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(198, 233),
        intro=intro_for(
            'All 233 English cards from SWSH06: Chilling Reign, one of each base printing, including 35 secret rares (199–233) and Blaziken VMAX 201/198.',
            '18 June 2021',
        ),
        price_intro='All {count} English cards from Chilling Reign, including {secrets} secret rares.',
        secret_over=198,
        footer='Chilling Reign prices',
        page_title='Pokémon Chilling Reign raw prices · BuyTrigger.Cards',
        heading='Chilling Reign raw prices',
        sealed_note=43,
    ),
    spec_for(
        index='battle-styles',
        title='Battle Styles',
        full='Battle Styles',
        count=183,
        baseline='2021-03-19',
        baseline_text='19 March 2021',
        groups=[(2765, 'SWSH05: Battle Styles', 'swsh5')],
        search_set='SWSH05: Battle Styles',
        source_groups='2765',
        heroes=[
            ('234060', 'Tyranitar V 155/163'),
            ('234093', 'Rapid Strike Urshifu VMAX 170/163'),
            ('234043', 'Empoleon V 146/163'),
        ],
        chase=['234060', '234093', '234043', '234045', '234104', '234088', '234080', '234039', '234052', '234056'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(163, 183),
        intro=intro_for(
            'All 183 English cards from SWSH05: Battle Styles, one of each base printing, including 20 secret rares (164–183) and Tyranitar V 155/163.',
            '19 March 2021',
        ),
        price_intro='All {count} English cards from Battle Styles, including {secrets} secret rares.',
        secret_over=163,
        footer='Battle Styles prices',
        page_title='Pokémon Battle Styles raw prices · BuyTrigger.Cards',
        heading='Battle Styles raw prices',
        sealed_note=49,
    ),
    spec_for(
        index='celebrations',
        title='Celebrations',
        full='Celebrations',
        count=50,
        baseline='2021-10-08',
        baseline_text='8 October 2021',
        groups=[
            (2867, 'Celebrations', 'cel25'),
            (2931, 'Celebrations: Classic Collection', 'cel25c'),
        ],
        search_set='Celebrations',
        source_groups='(?:2867|2931)',
        heroes=[
            ('250320', 'Charizard 4/102'),
            ('250332', 'Umbreon Star 17/17'),
            ('250295', 'Mew 025/025'),
        ],
        chase=['250320', '250332', '250295', '250327', '250325', '250341', '250338', '250319', '250330', '250337'],
        chase_source='21 Dec 2026 Raw market guide, highest first.',
        gallery=classic_gallery(50),
        intro=intro_for(
            'All 50 English cards from Celebrations, one of each base printing: 25 from the main set, including Mew 025/025, and all 25 Classic Collection cards.',
            '8 October 2021',
        ),
        price_intro='All {count} English cards from Celebrations: 25 from the main set and all 25 Classic Collection cards.',
        secret_over=24,
        footer='Celebrations prices',
        page_title='Pokémon Celebrations raw prices · BuyTrigger.Cards',
        heading='Celebrations raw prices',
        sealed_note=51,
        classic_count=25,
    ),
]

_original_py = base.py_source
_original_test = base.test_source

SECRETS = {
    'brilliant-stars': (172, 14),
    'astral-radiance': (189, 27),
    'chilling-reign': (198, 35),
    'battle-styles': (163, 20),
    'celebrations': (24, 1),
}
TRAINER = {
    'brilliant-stars': ('2948', '3020'),
    'astral-radiance': ('3040', '3068'),
}


def py_source(spec):
    text = _original_py(spec)
    text = text.replace(
        "if int(card['number'].split('/', 1)[0]) >",
        "if (head := card['number'].split('/', 1)[0]).isdigit() and int(head) >",
    )
    if spec['index'] == 'celebrations':
        text = text.replace(
            "secrets = sum(1 for card in cards if (head := card['number'].split('/', 1)[0]).isdigit() and int(head) > 24)",
            "secrets = sum(1 for card in cards if card['number']=='025/025')",
        )
        # The generated intro already uses {secrets}; keep the Classic Collection wording.
        if '{secrets}' in spec['price_intro']:
            raise SystemExit('Celebrations price intro should not use a secret-rare count')
    return text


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
    if index == 'celebrations':
        extra = '''
    def test_secret_rares(self):
        secrets = [card for card in self.cards if card['number'] == '025/025']
        self.assertEqual(len(secrets), 1)

    def test_image_path_is_this_product(self):
        for card in self.cards:
            self.assertEqual(card['image'], f"assets/celebrations/{card['product_id']}.jpg")

    def test_classic_collection_is_included_with_its_own_images(self):
        classic = [card for card in self.cards if not str(card['number']).endswith('/025')]
        self.assertEqual(len(classic), 25)
        script = (ROOT / 'celebrations.js').read_text()
        self.assertIn('2867', script)
        self.assertIn('2931', script)
        self.assertIn('Classic Collection', script)
'''
    if index in TRAINER:
        main, gallery = TRAINER[index]
        extra += f'''
    def test_trainer_gallery_is_included_with_its_own_images(self):
        gallery = [card for card in self.cards if card['number'].startswith('TG')]
        self.assertEqual(len(gallery), 30)
        self.assertEqual({{card['number'] for card in gallery}}, {{f'TG{{i:02d}}/TG30' for i in range(1, 31)}})
        script = (ROOT / '{index}.js').read_text()
        self.assertIn('{main}', script)
        self.assertIn('{gallery}', script)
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
        if skipped:
            raise SystemExit(f"{spec['index']} reverse-only {skipped}")
        if spec.get('trainer_count'):
            extra += f" All {spec['trainer_count']} Trainer Gallery cards are included."
        if spec.get('classic_count'):
            extra += f" All {spec['classic_count']} Classic Collection cards are included."
        modified = ' and '.join(LAST_MODIFIED[group_id] for group_id, _name, _api in spec['groups'])
        files = 'live group file' if len(spec['groups']) == 1 else 'live group files'
        payload['sourceList'] = (
            f"TCGCSV {groups}. English base printing only (Holofoil, or Normal where that card has no Holofoil). "
            f"Reverse Holofoil and {spec['_sealed']} sealed products with no collector number are left out.{extra} "
            f"Guides are the 21 Dec 2026 TCGCSV prices file ({files}, Last-Modified {modified}). "
            f"No launch-day archive was backfilled."
        )
        if spec['_sealed'] != spec['sealed_note']:
            raise SystemExit(f"{spec['index']} sealed {spec['_sealed']} != {spec['sealed_note']}")
        base.write_json(path, payload)
        shared = SHARED_MODERN.get(spec['index'], set())
        for card in payload['cards']:
            expected = (
                f"assets/tcg-modern/{card['productId']}.jpg"
                if card['productId'] in shared
                else f"assets/{spec['index']}/{card['productId']}.jpg"
            )
            set_image = f"assets/{spec['index']}/{card['productId']}.jpg"
            if card['image'] not in {expected, set_image}:
                raise SystemExit(f"{spec['index']} {card['productId']} image {card['image']} != {expected}")
            if not (base.ROOT / set_image).is_file():
                raise SystemExit(f'missing {set_image}')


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
        shared = SHARED_MODERN.get(index, set())
        for card in cache['cards']:
            expected = (
                f"assets/tcg-modern/{card['productId']}.jpg"
                if card['productId'] in shared
                else f"assets/{index}/{card['productId']}.jpg"
            )
            if card['image'] != expected:
                raise SystemExit(f'{index} cache image {card["image"]}')
            point = card['points'][0]
            if point['day'] != base.RELEASE or point['status'] != 'ok' or not point['usd'] or point['usd'] <= 0:
                raise SystemExit(f'{index} {card["productId"]} has no 21 Dec guide')
            if point['usd'] == 0:
                raise SystemExit(f'{index} {card["productId"]} wrote a zero guide')
            if not point['source'].endswith(f"/{card['groupId']}/prices"):
                raise SystemExit(f'{index} {card["productId"]} source group drifted')


def _write_preserving(path, payload, original):
    if original.startswith('{\n "'):
        path.write_text(base.json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
    elif original.startswith('{\n'):
        base.write_json(path, payload)
    else:
        path.write_text(base.json.dumps(payload, separators=(',', ':'), sort_keys=True, ensure_ascii=False) + '\n')


def _point_shared_modern_images():
    root = base.ROOT
    for index, product_ids in SHARED_MODERN.items():
        for product_id in sorted(product_ids):
            src = root / 'assets' / index / f'{product_id}.jpg'
            dest = root / 'assets' / 'tcg-modern' / f'{product_id}.jpg'
            if not src.is_file():
                raise SystemExit(f'missing {index} image {src}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            modern_path = f'assets/tcg-modern/{product_id}.jpg'
            for rel in (
                f'data/market-rosters/{index}.json',
                f'data/market-cache/{index}-current.json',
                'data/market-rosters/tcg-modern.json',
                'data/market-cache/tcg-modern-current.json',
            ):
                path = root / rel
                if not path.is_file():
                    continue
                original = path.read_text()
                payload = base.json.loads(original)
                hits = [card for card in payload['cards'] if str(card['productId']) == product_id]
                if len(hits) != 1:
                    raise SystemExit(f'{rel}: expected one {product_id}')
                hits[0]['image'] = modern_path
                _write_preserving(path, payload, original)
    print('shared TCG Modern images pointed at assets/tcg-modern/', flush=True)


def main():
    base.build_thirtieth_files = lambda: None
    base.main()
    _fix_source_lists()
    _point_shared_modern_images()
    _check_chase_and_membership()
    print('five Sword & Shield set trackers written', flush=True)


if __name__ == '__main__':
    main()
