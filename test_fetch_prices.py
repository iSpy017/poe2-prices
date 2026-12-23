import unittest

import fetch_prices as f

CORE = {"items": [{"id": "divine", "name": "Divine Orb"}], "rates": {"exalted": 300, "chaos": 30}, "primary": "divine"}


class Tests(unittest.TestCase):
    def test_exchange_skips_lines_without_name_or_value(self):
        data = {"core": CORE, "items": [{"id": "alch", "name": "Orb of Alchemy"}],
                "lines": [{"id": "alch", "primaryValue": 0.004, "volumePrimaryValue": 0.01}, {"id": "unknown", "primaryValue": 5}, {"id": "alch", "primaryValue": None}]}
        self.assertEqual(f.parse_exchange(data, "Currency"), [{"name": "Orb of Alchemy", "category": "Currency", "divine": 0.004, "traded": 2.5}])

    def test_converts_when_the_reference_currency_is_not_divine(self):
        core = {"items": [], "rates": {"divine": 0.01, "chaos": 0.1}, "primary": "exalted"}
        exalted, chaos, _ = f.parse_rates(core)
        self.assertAlmostEqual(exalted, 100)
        self.assertAlmostEqual(chaos, 10)
        line = f.parse_exchange({"core": core, "items": [{"id": "x", "name": "X"}], "lines": [{"id": "x", "primaryValue": 50}]}, "c")[0]
        self.assertAlmostEqual(line["divine"], 0.5)

    def test_build_adds_the_reference_currencies(self):
        snapshot = f.build("Test", lambda path: {"core": CORE, "items": [], "lines": []})
        self.assertEqual([i["name"] for i in snapshot["items"]], ["Divine Orb", "Exalted Orb", "Chaos Orb"])


if __name__ == "__main__":
    unittest.main()
