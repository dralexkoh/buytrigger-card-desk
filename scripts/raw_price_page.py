"""Build a public raw price page from data/prices/<slug>.json.

Rows, the card count and the "as of" date are read from that file at build
time. Replacing the JSON and rebuilding the site republishes the page.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import html
import json
import math
import re
import struct
import subprocess

from bs4 import BeautifulSoup

from digest_signup import digest_signup_html

SOURCE_NAME = 'TCGCSV market price'
SHARE_IMAGE = 'https://buytrigger.cards/assets/family-wide.jpg'
STYLESHEET = 'prices-table.css'
SCRIPTS = ('psa10-public.js', 'commerce.js', 'prices-table.js', 'analytics.js')


def load_snapshot(path: Path) -> dict:
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or not isinstance(data.get('cards'), list):
        raise ValueError('Price snapshot must be an object with a cards array')
    return data


def format_source_date(iso_date: str) -> str:
    day = datetime.strptime(iso_date, '%Y-%m-%d')
    return f'{day.day} {day.strftime("%b")} {day.year}'


def snapshot_source_date(snapshot: dict) -> str:
    value = snapshot.get('source_date') if isinstance(snapshot, dict) else None
    if not isinstance(value, str):
        raise ValueError('Price snapshot source_date is missing')
    format_source_date(value)
    return value


def read_source_date(root: Path, snapshot_path: Path) -> str:
    return snapshot_source_date(load_snapshot(root / snapshot_path))


def number_key(value: str):
    parts = []
    for part in re.split(r'(\d+)', value):
        if not part:
            continue
        parts.append((0, int(part)) if part.isdigit() else (1, part.casefold()))
    return tuple(parts)


def _price(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError('Raw price must be a positive number or null')
    return float(value)


def usd(value):
    if value is None:
        return '—'
    return f'${float(value):,.2f}'


def price_attr(value):
    if value is None:
        return ''
    text = format(float(value), 'f')
    if '.' in text:
        text = text.rstrip('0').rstrip('.')
    return text


def display_price(value):
    number = _price(value)
    return price_attr(number), usd(number)


def _jpeg_size(path: Path):
    data = path.read_bytes()
    if data[:2] != b'\xff\xd8':
        return None
    index = 2
    while index + 8 < len(data):
        if data[index] != 0xFF:
            index += 1
            continue
        marker = data[index + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack('>HH', data[index + 5:index + 9])
            return width, height
        if marker in (0xD8, 0xD9):
            index += 2
            continue
        length = struct.unpack('>H', data[index + 2:index + 4])[0]
        index += 2 + length
    return None


def short_name(name: str, number: str) -> str:
    suffix = ' - ' + number
    if name.endswith(suffix):
        return name[:-len(suffix)]
    return name


def chase_cards(priced: list, roster: dict) -> list:
    """Cards marked chase_rank in the set roster, lowest rank first (1 = top)."""
    by_id = {card['product_id']: card for card in priced}
    chosen = []
    seen = set()
    for raw in roster.get('cards') or []:
        rank = raw.get('chase_rank')
        if rank is None:
            continue
        if isinstance(rank, bool) or not isinstance(rank, int) or rank < 1:
            raise ValueError('chase_rank must be a positive integer')
        product_id = str(raw.get('productId') or '')
        if product_id in seen:
            raise ValueError('Duplicate chase card: ' + product_id)
        seen.add(product_id)
        card = by_id.get(product_id)
        if card is None:
            continue
        chosen.append({**card, 'chase_rank': rank, 'display_name': short_name(card['name'], card['number'])})
    ranks = [card['chase_rank'] for card in chosen]
    if len(ranks) != len(set(ranks)):
        raise ValueError('Duplicate chase_rank')
    chosen.sort(key=lambda card: (card['chase_rank'], card['product_id']))
    return chosen


def load_chase(priced: list, root: Path, spec: dict) -> list:
    roster_path = spec.get('roster')
    if not roster_path:
        return []
    roster = json.loads((root / roster_path).read_text())
    return chase_cards(priced, roster)


def _chase_tile(card, spec, date_text):
    name = html.escape(card['display_name'])
    number = html.escape(card['number'])
    label = html.escape(spec['price_header'])
    shown = usd(card['price'])
    if card['image']:
        art = (
            f'<img src="{html.escape(card["image"], quote=True)}" alt="{html.escape(card["display_name"] + " " + card["number"], quote=True)}"'
            ' width="200" height="279" decoding="async"'
            + (' loading="eager"' if card['chase_rank'] <= 4 else ' loading="lazy"')
            + '>'
        )
    else:
        art = f'<span class="chase-fallback">{name}</span>'
    return (
        f'<button type="button" class="chase-tile" data-chase-card="{card["product_id"]}"'
        f' aria-label="Show {html.escape(card["display_name"] + " " + card["number"], quote=True)} in the card list">'
        f'<span class="chase-art">{art}</span>'
        f'<strong>{name}</strong>'
        f'<span class="chase-number">{number}</span>'
        f'<span class="chase-price"><span>{label}</span><b>{shown}</b></span>'
        f'<small>as of {html.escape(date_text)}</small>'
        '</button>'
    )


def chase_block(cards, spec, date_text, sentence):
    if not cards:
        return ''
    note = sentence + '. US-market references in USD, not offers.'
    tiles = ''.join(_chase_tile(card, spec, date_text) for card in cards)
    return (
        '<section class="chase-band chase-band-inset" id="chase-cards" aria-labelledby="chase-title">'
        '<div class="chase-head"><h2 id="chase-title">Chase cards</h2>'
        f'<p>{html.escape(note)}</p></div>'
        f'<div class="chase-strip">{tiles}</div>'
        '</section>'
    )


def prepare_cards(snapshot: dict, root: Path, spec: dict):
    seen = set()
    cards = []
    for raw in snapshot['cards']:
        name = raw.get('name')
        number = raw.get('number')
        subset = raw.get('set_name')
        product_id = str(raw.get('tcgplayer_product_id') or '')
        image_path = raw.get('image_path') or ''
        if not isinstance(name, str) or not name.strip():
            raise ValueError('Card name missing')
        if not isinstance(number, str) or not number.strip():
            raise ValueError('Card number missing')
        if not isinstance(image_path, str):
            raise ValueError('Image path missing for ' + product_id)
        label = spec['accept_set'](subset)
        if not re.fullmatch(r'\d{3,12}', product_id):
            raise ValueError('Bad TCGplayer product id: ' + product_id)
        if product_id in seen:
            raise ValueError('Duplicate product id: ' + product_id)
        seen.add(product_id)
        spec['accept_image'](product_id, image_path)
        price = _price(raw.get('raw_price_usd'))
        image_file = root / image_path
        cards.append({
            'name': name.strip(),
            'number': number.strip(),
            'subset': subset,
            'label': label,
            'search_set': spec.get('search_set') or subset,
            'price': price,
            'product_id': product_id,
            'image': image_path if image_file.is_file() else None,
            'image_size': _jpeg_size(image_file) if image_file.is_file() else None,
        })
    cards.sort(key=lambda card: (
        card['price'] is None,
        -(card['price'] or 0),
        card['name'].casefold(),
        number_key(card['number']),
        card['product_id'],
    ))
    return cards


def ebay_buttons(cards):
    """Ask commerce.js for the row buttons and the page note. campid stays in commerce.json."""
    script = Path(__file__).resolve().parent / 'render_ebay_buys.cjs'
    payload = json.dumps({
        'cards': [
            {
                'id': card['product_id'],
                'name': card['name'],
                'number': card['number'],
                'set': card.get('search_set') or '',
            }
            for card in cards
        ],
        'options': {
            'placement': 'price',
            'detail': False,
            'stack': False,
            'pill': False,
            'note': False,
        },
    }).encode()
    raw = subprocess.check_output(['node', str(script)], input=payload)
    parsed = json.loads(raw)
    return {row['id']: row['html'] for row in parsed['rows']}, parsed['pageNote']


_EBAY_BAR = re.compile(r'<div\b[^>]*\bclass="[^"]*\bebay-bar\b[^"]*"[^>]*>.*?</div>', re.S)
_EBAY_NOTE = re.compile(r'<div\b[^>]*\bclass="[^"]*\bebay-footnote\b[^"]*"[^>]*>.*?</div>', re.S)


def without_ebay_buttons(rendered: str) -> str:
    """Remove the eBay pill and the table note before the trading-language check."""
    cleaned = _EBAY_BAR.sub('', rendered)
    cleaned = _EBAY_NOTE.sub('', cleaned)
    return cleaned.replace('>Buy</th>', '></th>')


def _row(card, spec, buys=''):
    name = html.escape(card['name'])
    number = html.escape(card['number'])
    label = html.escape(card['label'])
    attr_name = spec['group_attr']
    search = html.escape(' '.join((
        card['name'], card['number'], card['label'], str(card['subset']),
    )).casefold(), quote=True)
    if card['image']:
        size = ''
        if card['image_size']:
            width, height = card['image_size']
            size = f' width="{width}" height="{height}"'
        image = (
            f'<img src="{html.escape(card["image"], quote=True)}" alt="{html.escape(card["name"], quote=True)}, {html.escape(card["number"], quote=True)}"'
            f'{size} loading="lazy" decoding="async">'
        )
    else:
        image = f'<span class="price-card-fallback">{name}</span>'
    href = f'https://www.tcgplayer.com/product/{card["product_id"]}'
    shown = usd(card['price'])
    return (
        f'<tr id="card-{card["product_id"]}" data-name="{html.escape(card["name"], quote=True)}" data-number="{html.escape(card["number"], quote=True)}" '
        f'data-{attr_name}="{html.escape(card["label"], quote=True)}" '
        f'data-price="{price_attr(card["price"])}" data-id="{card["product_id"]}" data-search="{search}">'
        f'<td class="price-card">{image}</td>'
        f'<td class="price-name">{name}</td>'
        f'<td class="price-number">{number}</td>'
        f'<td class="{spec["group_class"]}">{label}</td>'
        f'<td class="price-usd">{shown}</td>'
        f'<td class="price-psa10"><div class="psa10-ref" data-psa10-product="{card["product_id"]}">'
        f'<span class="psa10-label">PSA 10 reference price</span> '
        f'<b class="psa10-amount">No PSA 10 data</b></div></td>'
        f'<td class="price-link"><span class="price-out">{buys}'
        f'<a class="price-check" href="{href}" rel="nofollow sponsored noopener" target="_blank">Check price</a>'
        f'</span></td>'
        '</tr>'
    )


def _sort_options(options):
    parts = []
    for value, label, selected in options:
        selected_attr = ' selected' if selected else ''
        parts.append(f'<option value="{html.escape(value, quote=True)}"{selected_attr}>{html.escape(label)}</option>')
    return ''.join(parts)


def _column_heading(label, sort_key=None, selected=None, extra_class=''):
    class_attr = f' class="{extra_class}"' if extra_class else ''
    if not sort_key:
        return f'<th{class_attr} scope="col">{html.escape(label)}</th>'
    aria = selected or 'none'
    return (
        f'<th{class_attr} scope="col" aria-sort="{aria}">'
        f'<button type="button" data-sort="{html.escape(sort_key, quote=True)}">{html.escape(label)}</button></th>'
    )


def _table_head(spec):
    number = _column_heading('Number', 'number' if spec.get('number_sort') else None)
    group = _column_heading(spec['group_header'], 'set' if spec.get('group_sort') else None)
    price = _column_heading(spec['price_header'], 'price', selected='descending', extra_class='price-usd-col')
    psa = _column_heading('PSA 10 reference price', extra_class='price-psa10-col')
    return (
        '<thead><tr>'
        + _column_heading('Card', extra_class='price-card-col')
        + _column_heading('Name', 'name')
        + number
        + group
        + price
        + psa
        + _column_heading('Buy')
        + '</tr></thead>'
    )


# One sitewide footer. Set price pages stay on Market; they are not listed here.
FOOTER_LINKS = (
    ('About', 'index.html#about'),
    ('Card prices', 'market.html'),
    ('Advertise here ↗', 'advertise/'),
    ('Sources & corrections', 'index.html#method'),
    ('Privacy', 'index.html#privacy'),
    ('RSS', 'rss.xml'),
)


def footer_nav(page):
    nav = page.select_one('footer.compact-footer nav')
    if nav is None:
        return []
    return [(a.get_text(strip=True), a.get('href') or '') for a in nav.find_all('a')]


def expected_footer(absolute=False):
    return [
        (label, root_absolute_href(href) if absolute else href)
        for label, href in FOOTER_LINKS
    ]


def require_short_footer(page):
    found = footer_nav(page)
    if found != list(expected_footer(False)):
        raise ValueError('Footer navigation is ' + repr(found))
    if page.select('footer a[href*="prices/"]'):
        raise ValueError('Footer still lists a per-set price page')


def root_absolute_href(href: str) -> str:
    """Site links that must not depend on a document's directory or <base>."""
    if not isinstance(href, str) or href.startswith(('http://', 'https://', '//', 'mailto:', 'tel:')):
        return href
    if href.startswith('/'):
        return href
    if href.startswith('#'):
        return '/index.html' + href
    return '/' + href


def absolutize_document_nav(page):
    for region in page.select('header.masthead, footer'):
        for link in region.select('a[href]'):
            link['href'] = root_absolute_href(link.get('href', ''))


PSA10_PHRASES = ('PSA 10 reference price', 'No PSA 10 data')
# The credit sits in the same block: the label, the CardZ card or data link, the
# price date, and the CC BY 4.0 link. Nothing else in that sentence says PSA.
PSA10_CREDIT = re.compile(
    r'PSA 10 reference price:\s*'
    r'<a\b[^>]*>\s*CardZ Marketcap \(cardzmarketcap\.com\)\s*</a>'
    r',\s*data as of \d{1,2} [A-Z][a-z]{2} \d{4}\.\s*'
    r'<a\b[^>]*>\s*CC BY 4\.0\s*</a>\.'
    r'(?: Shown in USD to the cent\.)?'
)


def without_psa10_reference(text: str) -> str:
    """Drop the approved PSA 10 reference price block before a graded-language check.

    Allowed: the label, the "No PSA 10 data" empty state, and the CardZ credit
    with its date and licence link. Any other PSA mention is left in place.
    """
    text = PSA10_CREDIT.sub('', text)
    for phrase in PSA10_PHRASES:
        text = text.replace(phrase, '')
    return text


def _guard_language(rendered: str, spec: dict):
    editorial = without_ebay_buttons(rendered)
    if re.search(r'PSA', without_psa10_reference(editorial)):
        raise ValueError('Price page contains PSA')
    if re.search(r'last sale|market cap|population', editorial, re.I):
        raise ValueError('Price page contains a forbidden PSA 10 phrase')
    text = BeautifulSoup(editorial, 'html.parser').get_text(' ')
    if re.search(r'\b(buy|sell|accumulate|invest)\b', text, re.I):
        raise ValueError('Price page contains buy, sell, accumulate or invest wording')
    for pattern in spec.get('text_bans') or []:
        if re.search(pattern, text, re.I):
            raise ValueError('Price page contains forbidden wording')
    phrase = spec.get('only_sale_phrase')
    if phrase:
        if re.search(r'sale', re.sub(re.escape(phrase), '', text, flags=re.I), re.I):
            raise ValueError('Price page contains sale wording')
        if re.search(r'sale', re.sub(re.escape(phrase), '', rendered, flags=re.I), re.I):
            raise ValueError('Price page contains sale wording')
    return rendered


def render_page(root: Path, spec: dict, snapshot: dict | None = None) -> str:
    snapshot = snapshot if snapshot is not None else load_snapshot(root / spec['snapshot'])
    date_text = format_source_date(snapshot_source_date(snapshot))
    cards = prepare_cards(snapshot, root, spec)
    if not cards:
        raise ValueError('Price snapshot has no cards')
    sentence = spec['source_lead'].format(source=SOURCE_NAME, date=date_text)
    count = len(cards)
    description = spec['description'](cards, date_text)
    title = spec['title']
    buys, ebay_note = ebay_buttons(cards)
    rows = ''.join(_row(card, spec, buys.get(card['product_id'], '')) for card in cards)
    if not any(buys.values()):
        ebay_note = ''
    chase = chase_block(load_chase(cards, root, spec), spec, date_text, sentence)
    digest = digest_signup_html(spec['form_id'], campaign=spec['campaign'])
    credit = ''
    if spec.get('image_credit'):
        credit = '<p class="price-image-credit">' + html.escape(spec['image_credit']) + '</p>'
    main = f'''
<section class="page-intro">
{chase}
<span class="kicker red-text">{html.escape(spec['kicker'])}</span>
<h1>{html.escape(spec['heading'])}<span class="red-text">.</span></h1>
<p class="price-lead">{html.escape(spec['intro'](cards))}</p>
</section>
<section class="price-sheet" aria-labelledby="price-table-title">
<div class="price-tools">
<label for="price-filter">Filter<input id="price-filter" type="search" placeholder="{html.escape(spec['filter_placeholder'], quote=True)}" autocomplete="off"></label>
<label for="price-sort">Sort<select id="price-sort">
{_sort_options(spec['sort_options'])}
</select></label>
<p id="price-count" role="status">{count} cards</p>
</div>
<h2 id="price-table-title">All {count} cards</h2>
<div class="price-table-wrap" tabindex="0" role="region" aria-label="{html.escape(spec['region_label'], quote=True)}">
<table class="price-table" id="price-table">
<caption class="visually-hidden">{html.escape(spec['caption'])}</caption>
{_table_head(spec)}
<tbody>{rows}</tbody>
</table>
</div>
<p id="price-empty" hidden>No cards match that filter.</p>
{ebay_note}
<p class="price-source"><strong>{html.escape(sentence)}.</strong> {html.escape(spec['source_note'])}</p>
</section>
{credit}
{digest}
'''
    page = BeautifulSoup((root / 'index.html').read_text(), 'html.parser')
    page.body['class'] = ['editorial-page', 'price-page']
    page.body['data-page'] = spec['data_page']
    if page.body.has_attr('data-route'):
        del page.body['data-route']
    for node in page.select('dialog, script'):
        node.decompose()
    base = page.new_tag('base', href='../../')
    page.head.insert(0, base)
    page.title.string = title
    page.select_one('meta[name=description]')['content'] = description
    page.select_one('link[rel=canonical]')['href'] = spec['url']
    for key, value in (
        ('og:title', title),
        ('og:description', description),
        ('og:url', spec['url']),
        ('og:type', 'website'),
        ('og:image', SHARE_IMAGE),
    ):
        tag = page.select_one(f'meta[property="{key}"]')
        if tag:
            tag['content'] = value
    for key, value in (
        ('twitter:card', 'summary_large_image'),
        ('twitter:title', title),
        ('twitter:description', description),
        ('twitter:image', SHARE_IMAGE),
        ('robots', 'index, follow, max-image-preview:large'),
        ('theme-color', '#df242b'),
    ):
        tag = page.select_one(f'meta[name="{key}"]')
        if tag:
            tag['content'] = value
    style = page.new_tag('link', rel='stylesheet', href=STYLESHEET)
    page.head.append(style)
    main_node = page.select_one('main')
    main_node.clear()
    main_node.append(BeautifulSoup(main, 'html.parser'))
    require_short_footer(page)
    absolutize_document_nav(page)
    for src in SCRIPTS:
        script = page.new_tag('script', src=src)
        script['defer'] = ''
        page.body.append(script)
    return _guard_language(str(page), spec)


def publish_price_page(root: Path, dist: Path, spec: dict):
    target = dist / spec['page_rel']
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_page(root, spec))
