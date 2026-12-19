"""Build eight English Pokémon TCG set trackers.

Paldea Evolved, Obsidian Flames, Twilight Masquerade, Black Bolt, White Flare,
Evolving Skies, Silver Tempest (plus its Trainer Gallery group) and Lost
Origin (plus its Trainer Gallery group).

Reuses the generator in build_set_trackers.py. Membership is the English base
printing only: Holofoil, or Normal when that card has no Holofoil row. Reverse
Holofoil and sealed products (no collector number) are left out.

Black Bolt and White Flare also sell Poké Ball and Master Ball pattern cards
as separate Holofoil products that repeat the base collector number. Those
stay out of the public index. Their scans are not saved under the pattern
product id, because the public image host keys art by collector number and
that would publish the base card's picture on the pattern's path.

Silver Tempest and Lost Origin Trainer Gallery groups are included, the same
way Crown Zenith includes the Galarian Gallery. Each gallery card keeps
assets/<slug>/<its own product id>.jpg.

The seed guide is the live 17 Dec 2026 TCGCSV prices file (the public release
in refresh-status.json). Nothing here reads an eBay URL or an affiliate link.
No launch-day price is invented. The daily pipeline adds later days.

Fifteen cards already belong to TCG Modern, so their roster and cache image
fields use assets/tcg-modern/, the same rule as #70 and #74. The set originals
stay in place. Obsidian Flames has no shared TCG Modern card.
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_set_trackers as base  # noqa: E402

base.RELEASE = '2026-12-17'
base.BUILT_AT = '2026-12-17T20:04:39+00:00'
base.EXPIRES_AT = '2026-12-19T20:04:39+00:00'
base.WINDOWS = {
    'paldea-evolved': 'PaldeaEvolved',
    'obsidian-flames': 'ObsidianFlames',
    'twilight-masquerade': 'TwilightMasquerade',
    'black-bolt': 'BlackBolt',
    'white-flare': 'WhiteFlare',
    'evolving-skies': 'EvolvingSkies',
    'silver-tempest': 'SilverTempest',
    'lost-origin': 'LostOrigin',
}

# Official Pokémon TCG image-host set ids (images.pokemontcg.io).
# Black Bolt is zsv10pt5. White Flare is rsv10pt5.
SHARED_MODERN = {
    'black-bolt': {
        '642546',  # Victini 171/086
        '642623',  # Zekrom ex 172/086
    },
    'white-flare': {
        '642289',  # Reshiram ex 173/086
        '644350',  # Victini 172/086
    },
    'paldea-evolved': {
        '497606',  # Magikarp 203/193
    },
    'twilight-masquerade': {
        '550258',  # Greninja ex 214/167
    },
    'evolving-skies': {
        '246696',  # Leafeon VMAX
        '246704',  # Sylveon VMAX
        '246719',  # Umbreon V
        '246723',  # Umbreon VMAX 215/203
        '246728',  # Rayquaza V
        '246733',  # Rayquaza VMAX 218/203
        '246758',  # Dragonite V
    },
    'lost-origin': {
        '284137',  # Giratina V 186/196
    },
    'silver-tempest': {
        '451834',  # Lugia V 186/195
    },
}
PATTERN_COUNTS = {}
LAST_MODIFIED = {
    23120: '2026-12-17T20:02:37Z',
    23228: '2026-12-17T20:02:37Z',
    23473: '2026-12-17T20:02:36Z',
    24325: '2026-12-17T20:02:36Z',
    24326: '2026-12-17T20:02:36Z',
    2848: '2026-12-17T20:02:38Z',
    3170: '2026-12-17T20:02:37Z',
    17674: '2026-12-17T20:02:36Z',
    3118: '2026-12-17T20:02:37Z',
    3172: '2026-12-17T20:02:36Z',
}


def image_token(number):
    head = number.split('/', 1)[0]
    upper = head.upper()
    if upper.startswith('GG') or upper.startswith('TG'):
        return upper
    return str(int(head))


def number_key(number):
    head = number.split('/', 1)[0]
    upper = head.upper()
    if upper.startswith('GG') or upper.startswith('TG'):
        return (1, int(upper[2:]), number)
    if head.isdigit():
        return (0, int(head), number)
    return (2, 0, number)


base.image_token = image_token
base.number_key = number_key


def is_pattern(name):
    return 'pattern' in str(name or '').casefold()


def display_name(name, number):
    """TCGCSV sometimes appends the collector number without the usual ' - ' separator.

    A slash in that suffix is rejected by the eBay search name check, so the row
    would ship without a Buy on eBay control. Keep the catalogue name, and write
    the same 'Name - number' form the other sets use.
    """
    raw = ' '.join(str(name or '').split())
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
            'image_token': image_token(number),
        })
    PATTERN_COUNTS[group_id] = patterns
    print(
        f'  group {group_id}: {len(chosen)} base printings, {sealed} sealed, '
        f'{patterns} pattern parallels left out, {skipped} reverse-only skipped',
        flush=True,
    )
    if skipped:
        raise SystemExit(f'{group_id} skipped {skipped} numbered cards with no base printing')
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


def spec_for(**fields):
    gallery = fields.pop('gallery')
    fields.update(gallery)
    return fields


base.SPECS = [
    spec_for(
        index='paldea-evolved',
        title='Paldea Evolved',
        full='Paldea Evolved',
        count=279,
        baseline='2023-06-09',
        baseline_text='9 June 2023',
        groups=[(23120, 'SV02: Paldea Evolved', 'sv2')],
        search_set='SV02: Paldea Evolved',
        source_groups='23120',
        heroes=[
            ('497606', 'Magikarp 203/193'),
            ('497629', 'Maushold 226/193'),
            ('497614', 'Raichu 211/193'),
        ],
        chase=['497606', '497629', '497614', '497625', '497681', '497599', '497678', '497689', '497604', '497607'],
        chase_source='17 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(193, 279),
        intro=intro_for(
            'All 279 English cards from SV02: Paldea Evolved, one of each base printing, including 86 secret rares (194–279) and Magikarp 203/193.',
            '9 June 2023',
        ),
        price_intro='All {count} English cards from Paldea Evolved, including {secrets} secret rares.',
        secret_over=193,
        footer='Paldea Evolved prices',
        page_title='Pokémon Paldea Evolved raw prices · BuyTrigger.Cards',
        heading='Paldea Evolved raw prices',
        sealed_note=36,
        pattern_note=0,
    ),
    spec_for(
        index='obsidian-flames',
        title='Obsidian Flames',
        full='Obsidian Flames',
        count=230,
        baseline='2023-08-11',
        baseline_text='11 August 2023',
        groups=[(23228, 'SV03: Obsidian Flames', 'sv3')],
        search_set='SV03: Obsidian Flames',
        source_groups='23228',
        heroes=[
            ('509980', 'Charizard ex 223/197'),
            ('509945', 'Ninetales 199/197'),
            ('509949', 'Cleffa 202/197'),
        ],
        chase=['509980', '509945', '509949', '509989', '509944', '509963', '509983', '509952', '509955', '509957'],
        chase_source='17 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(197, 230),
        intro=intro_for(
            'All 230 English cards from SV03: Obsidian Flames, one of each base printing, including 33 secret rares (198–230) and Charizard ex 223/197.',
            '11 August 2023',
        ),
        price_intro='All {count} English cards from Obsidian Flames, including {secrets} secret rares.',
        secret_over=197,
        footer='Obsidian Flames prices',
        page_title='Pokémon Obsidian Flames raw prices · BuyTrigger.Cards',
        heading='Obsidian Flames raw prices',
        sealed_note=34,
        pattern_note=0,
    ),
    spec_for(
        index='twilight-masquerade',
        title='Twilight Masquerade',
        full='Twilight Masquerade',
        count=226,
        baseline='2024-05-24',
        baseline_text='24 May 2024',
        groups=[(23473, 'SV06: Twilight Masquerade', 'sv6')],
        search_set='SV06: Twilight Masquerade',
        source_groups='23473',
        heroes=[
            ('550258', 'Greninja ex 214/167'),
            ('550264', 'Perrin 220/167'),
            ('550232', 'Eevee 188/167'),
        ],
        chase=['550258', '550264', '550232', '550231', '550261', '550260', '550254', '550263', '550225', '550230'],
        chase_source='17 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(167, 226),
        intro=intro_for(
            'All 226 English cards from SV06: Twilight Masquerade, one of each base printing, including 59 secret rares (168–226) and Greninja ex 214/167.',
            '24 May 2024',
        ),
        price_intro='All {count} English cards from Twilight Masquerade, including {secrets} secret rares.',
        secret_over=167,
        footer='Twilight Masquerade prices',
        page_title='Pokémon Twilight Masquerade raw prices · BuyTrigger.Cards',
        heading='Twilight Masquerade raw prices',
        sealed_note=36,
        pattern_note=0,
    ),
    spec_for(
        index='black-bolt',
        title='Black Bolt',
        full='Black Bolt',
        count=172,
        baseline='2025-07-18',
        baseline_text='18 July 2025',
        groups=[(24325, 'SV: Black Bolt', 'zsv10pt5')],
        search_set='SV: Black Bolt',
        source_groups='24325',
        heroes=[
            ('642546', 'Victini 171/086'),
            ('642623', 'Zekrom ex 172/086'),
            ('642618', 'Zekrom ex 166/086'),
        ],
        chase=['642546', '642623', '642618', '642558', '642617', '642622', '642601', '642553', '642605', '642584'],
        chase_source='17 Dec 2026 Raw market guide, highest first. Poké Ball and Master Ball pattern versions are left out.',
        gallery=standard_gallery(86, 172),
        intro=intro_for(
            'All 172 English cards from SV: Black Bolt, one of each base printing, including 86 secret rares (087–172) and Victini 171/086. Poké Ball and Master Ball pattern versions are left out.',
            '18 July 2025',
        ),
        price_intro='All {count} English cards from Black Bolt, including {secrets} secret rares. Poké Ball and Master Ball pattern versions are left out.',
        secret_over=86,
        footer='Black Bolt prices',
        page_title='Pokémon Black Bolt raw prices · BuyTrigger.Cards',
        heading='Black Bolt raw prices',
        sealed_note=34,
        pattern_note=152,
    ),
    spec_for(
        index='white-flare',
        title='White Flare',
        full='White Flare',
        count=173,
        baseline='2025-07-18',
        baseline_text='18 July 2025',
        groups=[(24326, 'SV: White Flare', 'rsv10pt5')],
        search_set='SV: White Flare',
        source_groups='24326',
        heroes=[
            ('644350', 'Victini 172/086'),
            ('642289', 'Reshiram ex 173/086'),
            ('642283', 'Reshiram ex 166/086'),
        ],
        chase=['644350', '642289', '642283', '642217', '642286', '642551', '642284', '642256', '642219', '642250'],
        chase_source='17 Dec 2026 Raw market guide, highest first. Poké Ball and Master Ball pattern versions are left out.',
        gallery=standard_gallery(86, 173),
        intro=intro_for(
            'All 173 English cards from SV: White Flare, one of each base printing, including 87 secret rares (087–173) and Victini 172/086. Poké Ball and Master Ball pattern versions are left out.',
            '18 July 2025',
        ),
        price_intro='All {count} English cards from White Flare, including {secrets} secret rares. Poké Ball and Master Ball pattern versions are left out.',
        secret_over=86,
        footer='White Flare prices',
        page_title='Pokémon White Flare raw prices · BuyTrigger.Cards',
        heading='White Flare raw prices',
        sealed_note=17,
        pattern_note=152,
    ),
    spec_for(
        index='evolving-skies',
        title='Evolving Skies',
        full='Evolving Skies',
        count=237,
        baseline='2021-08-27',
        baseline_text='27 August 2021',
        groups=[(2848, 'SWSH07: Evolving Skies', 'swsh7')],
        search_set='SWSH07: Evolving Skies',
        source_groups='2848',
        heroes=[
            ('246723', 'Umbreon VMAX 215/203'),
            ('246733', 'Rayquaza VMAX 218/203'),
            ('246728', 'Rayquaza V 194/203'),
        ],
        chase=['246723', '246733', '246728', '246758', '246719', '246696', '246704', '246756', '246689', '246700'],
        chase_source='17 Dec 2026 Raw market guide, highest first.',
        gallery=standard_gallery(203, 237),
        intro=intro_for(
            'All 237 English cards from SWSH07: Evolving Skies, one of each base printing, including 34 secret rares (204–237) and Umbreon VMAX 215/203.',
            '27 August 2021',
        ),
        price_intro='All {count} English cards from Evolving Skies, including {secrets} secret rares.',
        secret_over=203,
        footer='Evolving Skies prices',
        page_title='Pokémon Evolving Skies raw prices · BuyTrigger.Cards',
        heading='Evolving Skies raw prices',
        sealed_note=51,
        pattern_note=0,
    ),
    spec_for(
        index='silver-tempest',
        title='Silver Tempest',
        full='Silver Tempest',
        count=245,
        baseline='2022-11-11',
        baseline_text='11 November 2022',
        groups=[
            (3170, 'SWSH12: Silver Tempest', 'swsh12'),
            (17674, 'SWSH12: Silver Tempest Trainer Gallery', 'swsh12tg'),
        ],
        search_set='Silver Tempest',
        source_groups='(?:3170|17674)',
        heroes=[
            ('451834', 'Lugia V 186/195'),
            ('452034', 'Rayquaza VMAX TG20/TG30'),
            ('451995', 'Lugia VSTAR 202/195'),
        ],
        chase=['451834', '452034', '451995', '452009', '452030', '451825', '452048', '452031', '451987', '451833'],
        chase_source='17 Dec 2026 Raw market guide, highest first.',
        gallery=trainer_gallery(195, 245),
        intro=intro_for(
            'All 245 English cards from Silver Tempest, one of each base printing: 215 from the main set, including 20 secret rares (196–215) and Lugia V 186/195, and all 30 Trainer Gallery cards (TG01–TG30).',
            '11 November 2022',
        ),
        price_intro='All {count} English cards from Silver Tempest: 215 from the main set, including {secrets} secret rares, and all 30 Trainer Gallery cards.',
        secret_over=195,
        footer='Silver Tempest prices',
        page_title='Pokémon Silver Tempest raw prices · BuyTrigger.Cards',
        heading='Silver Tempest raw prices',
        sealed_note=40,
        pattern_note=0,
        trainer_count=30,
    ),
    spec_for(
        index='lost-origin',
        title='Lost Origin',
        full='Lost Origin',
        count=247,
        baseline='2022-09-09',
        baseline_text='9 September 2022',
        groups=[
            (3118, 'SWSH11: Lost Origin', 'swsh11'),
            (3172, 'SWSH11: Lost Origin Trainer Gallery', 'swsh11tg'),
        ],
        search_set='Lost Origin',
        source_groups='(?:3118|3172)',
        heroes=[
            ('284137', 'Giratina V 186/196'),
            ('284122', 'Aerodactyl V 180/196'),
            ('284278', 'Pikachu V TG16/TG30'),
        ],
        chase=['284137', '284122', '284278', '284283', '284266', '284258', '284303', '284156', '284270', '284251'],
        chase_source='17 Dec 2026 Raw market guide, highest first.',
        gallery=trainer_gallery(196, 247),
        intro=intro_for(
            'All 247 English cards from Lost Origin, one of each base printing: 217 from the main set, including 21 secret rares (197–217) and Giratina V 186/196, and all 30 Trainer Gallery cards (TG01–TG30).',
            '9 September 2022',
        ),
        price_intro='All {count} English cards from Lost Origin: 217 from the main set, including {secrets} secret rares, and all 30 Trainer Gallery cards.',
        secret_over=196,
        footer='Lost Origin prices',
        page_title='Pokémon Lost Origin raw prices · BuyTrigger.Cards',
        heading='Lost Origin raw prices',
        sealed_note=59,
        pattern_note=0,
        trainer_count=30,
    ),
]

_original_py = base.py_source
_original_test = base.test_source

SECRETS = {
    'paldea-evolved': (193, 86),
    'obsidian-flames': (197, 33),
    'twilight-masquerade': (167, 59),
    'black-bolt': (86, 86),
    'white-flare': (86, 87),
    'evolving-skies': (203, 34),
    'silver-tempest': (195, 20),
    'lost-origin': (196, 21),
}
TRAINER = {'silver-tempest', 'lost-origin'}
PATTERNS = {'black-bolt', 'white-flare'}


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
    if index in PATTERNS:
        extra += '''
    def test_pattern_versions_are_left_out(self):
        names = ' '.join(card['name'].casefold() for card in self.cards)
        self.assertNotIn('poke ball', names)
        self.assertNotIn('poké ball', names)
        self.assertNotIn('master ball', names)
        numbers = [card['number'] for card in self.cards]
        self.assertEqual(len(numbers), len(set(numbers)))
'''
    if index in TRAINER:
        groups = '17674' if index == 'silver-tempest' else '3172'
        main = '3170' if index == 'silver-tempest' else '3118'
        extra += f'''
    def test_trainer_gallery_is_included_with_its_own_images(self):
        gallery = [card for card in self.cards if card['number'].startswith('TG')]
        self.assertEqual(len(gallery), 30)
        self.assertEqual({{card['number'] for card in gallery}}, {{f'TG{{i:02d}}/TG30' for i in range(1, 31)}})
        script = (ROOT / '{index}.js').read_text()
        self.assertIn('{main}', script)
        self.assertIn('{groups}', script)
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
        patterns = sum(PATTERN_COUNTS.get(group_id, 0) for group_id, _name, _api in spec['groups'])
        if patterns != spec['pattern_note']:
            raise SystemExit(f"{spec['index']} pattern count {patterns} != {spec['pattern_note']}")
        if patterns:
            extra += ' Poké Ball and Master Ball pattern versions are left out.'
        if spec.get('trainer_count'):
            extra += f" All {spec['trainer_count']} Trainer Gallery cards are included."
        modified = ' and '.join(LAST_MODIFIED[group_id] for group_id, _name, _api in spec['groups'])
        files = 'live group file' if len(spec['groups']) == 1 else 'live group files'
        payload['sourceList'] = (
            f"TCGCSV {groups}. English base printing only (Holofoil, or Normal where that card has no Holofoil). "
            f"Reverse Holofoil and {spec['_sealed']} sealed products with no collector number are left out.{extra} "
            f"Guides are the 17 Dec 2026 TCGCSV prices file ({files}, Last-Modified {modified}). "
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
            if card.get('inIndex') is False:
                raise SystemExit(f'{index} cache marks a card out of the index')
            expected = (
                f"assets/tcg-modern/{card['productId']}.jpg"
                if card['productId'] in shared
                else f"assets/{index}/{card['productId']}.jpg"
            )
            if card['image'] != expected:
                raise SystemExit(f'{index} cache image {card["image"]}')
            point = card['points'][0]
            if point['day'] != base.RELEASE or point['status'] != 'ok' or not point['usd'] or point['usd'] <= 0:
                raise SystemExit(f'{index} {card["productId"]} has no 17 Dec guide')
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
            if not dest.exists():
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
    print('eight English set trackers written', flush=True)


if __name__ == '__main__':
    main()
