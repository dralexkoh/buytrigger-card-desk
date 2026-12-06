import unittest
from fx_convert import to_minor

# Page rate from public-targets-config.json, observed 2026-11-18.
GBPJPY = '209.93'
GBPUSD = '1.3168'


class FxConvertTests(unittest.TestCase):
    def test_wartortle_yen_is_from_pounds_not_pence(self):
        # Raw £18.74 and PSA grading £35, as on the Japanese tab first row.
        self.assertEqual(to_minor(1874, GBPJPY, True), 3934)
        self.assertEqual(to_minor(3500, GBPJPY, True), 7348)
        # The live bug treated pence as pounds (100x too large).
        self.assertNotEqual(to_minor(3500, GBPJPY, True), 734755)
        self.assertNotEqual(to_minor(1874, GBPJPY, True), 393409)

    def test_usd_cents_are_unchanged(self):
        self.assertEqual(to_minor(3500, GBPUSD, False), 4609)
        self.assertEqual(to_minor(1874, GBPUSD, False), 2468)

    def test_rounds_half_up(self):
        self.assertEqual(to_minor(1, '209.93', True), 2)  # 2.0993 -> 2
        self.assertEqual(to_minor(100, '209.93', True), 210)


if __name__ == '__main__':
    unittest.main()
