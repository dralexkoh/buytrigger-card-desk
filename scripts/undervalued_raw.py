"""Refresh English Undervalued raw prices from the site's daily TCGCSV files."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
RAW_MAX_AGE_DAYS = 14

def usd_text(value):
    text = f'{float(value):.2f}'
    return text[:-3] if text.endswith('.00') else text

def load_set_prices(root=ROOT):
    index = {}
    folder = root / 'data' / 'prices'
    if not folder.is_dir():
        return index
    for path in folder.glob('*.json'):
        data = json.loads(path.read_text())
        set_name = data.get('set_name')
        source_date = data.get('source_date')
        if not set_name or not source_date:
            continue
        by_number = {}
        for card in data.get('cards') or []:
            number = card.get('number')
            price = card.get('raw_price_usd')
            if number and price is not None:
                by_number[number] = {'usd': usd_text(price), 'observedOn': source_date, 'path': path.name}
        index[set_name] = by_number
    return index

def overlay_english_raw(targets, root=ROOT):
    """Update EN reference.rawGuide from data/prices where the exact set and number are tracked.

    Returns the same object. Untracked cards keep their existing TCGCSV guide.
    """
    index = load_set_prices(root)
    for card in (targets.get('review') or {}).get('psaUpside') or []:
        if card.get('language') != 'en' or card.get('kind') == 'watch':
            continue
        raw = (card.get('reference') or {}).get('rawGuide')
        if not raw:
            continue
        hit = (index.get(card.get('set')) or {}).get(card.get('number'))
        if not hit:
            continue
        raw['usd'] = hit['usd']
        raw['observedOn'] = hit['observedOn']
    return targets
