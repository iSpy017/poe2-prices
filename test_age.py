import datetime
import unittest

import age


class Tests(unittest.TestCase):
    def test_counts_whole_minutes(self):
        now = datetime.datetime(2026, 12, 26, 20, 0, tzinfo=datetime.timezone.utc)
        self.assertEqual(age.minutes({"fetchedAt": "2026-12-26T19:34:30+00:00"}, now), 25)


if __name__ == "__main__":
    unittest.main()
