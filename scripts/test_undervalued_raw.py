import json
import unittest
from pathlib import Path
from undervalued_raw import overlay_english_raw, load_set_prices

ROOT = Path(__file__).resolve().parents[1]

class UndervaluedRawTests(unittest.TestCase):
    def test_tracked_sets_are_overlaid(self):
        index = load_set_prices(ROOT)
        self.assertIn('Paldean Fates', index)
        self.assertIn('233/091', index['Paldean Fates'])
        targets = overlay_english_raw(json.loads((ROOT/'public-targets-config.json').read_text()), ROOT)
        gardevoir = next(card for card in targets['review']['psaUpside'] if card['id']=='gardevoir-ex-sv045-233-en')
        self.assertEqual(gardevoir['reference']['rawGuide']['observedOn'], index['Paldean Fates']['233/091']['observedOn'])
        self.assertEqual(gardevoir['reference']['rawGuide']['usd'], index['Paldean Fates']['233/091']['usd'])
        charizard = next(card for card in targets['review']['psaUpside'] if card['id']=='charizard-ex-sv03-215-en')
        self.assertEqual(charizard['reference']['rawGuide']['observedOn'], index['Obsidian Flames']['215/197']['observedOn'])
        self.assertEqual(charizard['reference']['rawGuide']['usd'], index['Obsidian Flames']['215/197']['usd'])
        zoroark = next(card for card in targets['review']['psaUpside'] if card['id']=='zoroark-sv105w-143-en')
        self.assertEqual(zoroark['reference']['rawGuide']['observedOn'], index['White Flare']['143/086']['observedOn'])
        self.assertEqual(zoroark['reference']['rawGuide']['usd'], index['White Flare']['143/086']['usd'])

    def test_other_sets_keep_their_guide(self):
        original = json.loads((ROOT/'public-targets-config.json').read_text())
        targets = overlay_english_raw(json.loads((ROOT/'public-targets-config.json').read_text()), ROOT)
        groudon = next(card for card in targets['review']['psaUpside'] if card['id']=='groudon-sv04-199-en')
        source = next(card for card in original['review']['psaUpside'] if card['id']=='groudon-sv04-199-en')
        self.assertEqual(groudon['reference']['rawGuide'], source['reference']['rawGuide'])
        self.assertNotIn('observedOn', groudon['reference']['rawGuide'])

if __name__ == '__main__':
    unittest.main()
