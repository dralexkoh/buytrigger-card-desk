"""Local pictures for Feature and news Buy on eBay blocks. No network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from card_images import block_cards, card_images, image_for

ROOT = Path(__file__).resolve().parents[1]
UMBREON = 'Umbreon ex|161/131|Prismatic Evolutions'
MISSING = {
    'Moltres|30/110|Legendary Collection',
    'Umbreon (Poke Ball Pattern)|059/131|Prismatic Evolutions',
    'Espeon (Master Ball Pattern)|033/131|Prismatic Evolutions',
    # CGC vs PSA update, 5 Dec 2026: the story shows these pictures in its own figures.
    'Charizard V|154/172|Brilliant Stars',
    'Mewtwo VSTAR|221/172|VSTAR Universe',
    'Pikachu with Grey Felt Hat|085|Scarlet & Violet Promos',
    # UPC promos brief, 7 Dec 2026: the 30th Celebration promos show their TCGplayer pictures in the story's card strip.
    'Umbreon ex|110|30th Celebration',
    'Espeon ex|108|30th Celebration',
    'Pikachu ex|107|30th Celebration',
    'Pikachu ex|109|30th Celebration',
    # Crash or Crease ep3, 15 Dec 2026: tie-in regular Giratina V 130/196 has no shipped local picture.
    'Giratina V|130/196|Lost Origin',
    # Crash or Crease ep4, 16 Dec 2026: tie-in regular Rayquaza VMAX 111/203 has no shipped local picture.
    'Rayquaza VMAX|111/203|Evolving Skies',
    # Crash or Crease ep5, 17 Dec 2026: tie-in regular Giratina VSTAR 131/196 has no shipped local picture.
    'Giratina VSTAR|131/196|Lost Origin',
    # Crash or Crease ep6, 18 Dec 2026: tie-in regular Evolving Skies Espeon VMAX 065/203 has no shipped local picture.
    'Espeon VMAX|065/203|Evolving Skies',
    # Japanese vs English same-art Feature, 17 Dec 2026: Japanese printings have no shipped local picture for the eBay block.
    'Blastoise ex|202/165|Japanese Pokémon Card 151',
    'Charizard ex|201/165|Japanese Pokémon Card 151',
    'Dawn|115/080|Japanese Inferno X',
    'Dragonair|182/165|Japanese Pokémon Card 151',
    'Eevee ex|223/187|Japanese Terastal Fest ex',
    "Erika's Invitation|206/165|Japanese Pokémon Card 151",
    'Espeon ex|211/187|Japanese Terastal Fest ex',
    'Gengar ex|131/103|Japanese 30th Celebration',
    "Lillie's Determination|091/063|Japanese Mega Brave",
    'Mega Charizard X ex|110/080|Japanese Inferno X',
    'Mega Charizard X ex|116/080|Japanese Inferno X',
    'Mega Darkrai ex|118/081|Japanese Abyss Eye',
    'Mega Dragonite ex|246/193|Japanese MEGA Dream ex',
    'Mega Dragonite ex|250/193|Japanese MEGA Dream ex',
    'Mega Gengar ex|240/193|Japanese MEGA Dream ex',
    'Mega Greninja ex|120/083|Japanese Ninja Spinner',
    'Mega Lucario ex|088/063|Japanese Mega Brave',
    'Mega Rayquaza ex|110/076|Japanese Storm Emeralda',
    'Mega Rayquaza ex|113/076|Japanese Storm Emeralda',
    'Mew ex|135/103|Japanese 30th Celebration',
    'Mewtwo ex|134/103|Japanese 30th Celebration',
    'Pikachu ex|234/193|Japanese MEGA Dream ex',
    'Roaring Moon ex|218/187|Japanese Terastal Fest ex',
    "Rosa's Encouragement|115/080|Japanese Nihil Zero",
    'Sylveon ex|212/187|Japanese Terastal Fest ex',
    'Umbreon ex|217/187|Japanese Terastal Fest ex',
    'Venusaur ex|200/165|Japanese Pokémon Card 151',
    'Zapdos ex|204/165|Japanese Pokémon Card 151',
    # Japan chase budget tiers Feature, 18 Dec 2026: Japanese printings have no shipped local picture for the eBay block.
    'Giratina VSTAR|261/172|Japanese VSTAR Universe',
    'Iono|096/071|Japanese Clay Burst',
    'Mega Garchomp Z ex|111/078|Japanese Aura Seeker',
    'Mega Lucario Z ex|110/078|Japanese Aura Seeker',
    'Mega Lucario ex|092/063|Japanese Mega Brave',
    'Mew ex|129/103|Japanese MEGA Expansion 30th Celebration',
    'Mew ex|135/103|Japanese MEGA Expansion 30th Celebration',
    'Mew ex|347/190|Japanese Shiny Treasure ex',
    'Mewtwo VSTAR|221/172|Japanese VSTAR Universe',
    "Team Rocket's Mewtwo ex|125/098|Japanese The Glory of Team Rocket",
    'Tinkaton ex|093/071|Japanese Clay Burst',
}


class CardImages(unittest.TestCase):
    def setUp(self):
        self.cards = block_cards(ROOT)
        self.images = card_images(ROOT)

    def test_blocks_match_shipped_files_and_leave_three_without_a_picture(self):
        self.assertEqual(len(self.cards), 140)
        self.assertEqual(len(self.images), 87)
        keys = {f"{card['name']}|{card['number']}|{card['set']}" for card in self.cards}
        self.assertEqual(set(self.images) | MISSING, keys)
        for key in MISSING:
            self.assertNotIn(key, self.images)
            name, number, set_name = key.split('|')
            self.assertIsNone(image_for(ROOT, name, number, set_name))

    def test_set_tracker_jpg_beats_the_modern_index_and_the_set_must_match(self):
        self.assertEqual(self.images[UMBREON], 'assets/prismatic-evolutions/610516.jpg')
        self.assertEqual(self.images['Charizard ex|199/165|Scarlet & Violet 151'], 'assets/sv-151/517045.jpg')
        self.assertEqual(self.images['Mega Rayquaza ex|138/103|Delta Reign'], 'assets/delta-reign/728061.jpg')
        self.assertEqual(self.images['Pikachu ex|238/191|Surging Sparks'], 'assets/surging-sparks/590027.jpg')
        self.assertEqual(self.images['Mega Darkrai ex|116/084|Pitch Black'], 'assets/pitch-black/704873.jpg')
        self.assertEqual(self.images['Charizard|4/102|30th Celebration'], 'assets/thirtieth/714372.jpg')
        self.assertEqual(self.images['Lugia|149/147|30th Celebration'], 'assets/thirtieth/714386.jpg')
        self.assertIsNone(image_for(ROOT, 'Charizard', '4/102', 'Base Set'))
        self.assertIsNone(image_for(ROOT, 'Umbreon ex', '161/131', 'Evolving Skies'))

    def test_modern_index_webp_is_the_fallback_when_no_set_file_exists(self):
        self.assertEqual(self.images['Umbreon VMAX|215/203|Evolving Skies'], 'assets/modern-006-low.webp')
        self.assertEqual(self.images['Rayquaza VMAX|218/203|Evolving Skies'], 'assets/modern-010-low.webp')
        self.assertEqual(self.images['Lugia V|186/195|Silver Tempest'], 'assets/modern-049-low.webp')

    def test_a_pattern_card_uses_the_one_shipped_file_named_with_its_product(self):
        path = self.images['Umbreon (Master Ball Pattern)|059/131|Prismatic Evolutions']
        self.assertEqual(path, 'assets/newsroom-20261119c/prismatic-master-ball-umbreon-610679.webp')
        self.assertNotEqual(path, self.images[UMBREON])

    def test_every_path_is_a_local_asset_and_the_module_does_not_fetch(self):
        source = (ROOT / 'scripts' / 'card_images.py').read_text()
        for banned in ('urllib', 'requests', 'httpx', 'socket', 'urlopen', 'tcgplayer-cdn', 'cloudflare'):
            self.assertNotIn(banned, source)
        for key, path in self.images.items():
            self.assertTrue(path.startswith('assets/'), key)
            self.assertNotIn('..', path)
            self.assertFalse(path.startswith('http'), key)
            self.assertTrue((ROOT / path).is_file(), path)


if __name__ == '__main__':
    unittest.main()
