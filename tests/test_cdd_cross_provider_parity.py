"""Historical cross-provider regression test for daily Coin Days Destroyed.

BitcoinVero v2 is a pinned, partial-history comparison dataset. Its final UTC
date (2026-09-23) is partial and must not be compared with a complete OBM day.
The test deliberately checks only the common complete dates and does not feed
BitcoinVero values into any Research or Production calculation.
"""

import csv
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BITCOINVERO_PATH = ROOT / "data" / "BitcoinVero v2.csv"
OBM_PATH = (
    ROOT
    / "data"
    / "research"
    / "cowen_onchain"
    / "obm_cdd_btcxdays_daily.csv"
)
BITCOINVERO_PARTIAL_FINAL_DAY = "2026-09-23"
MAX_DAILY_ABSOLUTE_DIFFERENCE = 0.0001  # BTC-days; OBM is serialized to 8 decimals.


def read_bitcoinvero_cdd(path):
    """Read the published wide CSV, including its quoted single-field rows."""
    with path.open("r", newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))

    if not rows:
        raise AssertionError(f"BitcoinVero CSV is empty: {path}")

    # The uploaded release serializes each comma-separated row as one quoted
    # CSV field. Parse that inner row while also tolerating ordinary CSV.
    if len(rows[0]) == 1 and "," in rows[0][0]:
        header = next(csv.reader([rows[0][0]]))
        parsed_rows = [next(csv.reader([row[0]])) for row in rows[1:] if row]
    else:
        header = rows[0]
        parsed_rows = rows[1:]

    date_index = header.index("date")
    cdd_index = header.index("cdd")
    result = {}
    for row in parsed_rows:
        if not row:
            continue
        result[row[date_index]] = float(row[cdd_index])
    return result


def read_obm_cdd(path):
    result = {}
    with path.open("r", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            date = row["date_utc"][:10]
            result[date] = float(row["cdd_btc_days"])
    return result


class CDDCrossProviderParityTests(unittest.TestCase):
    def test_bitcoinvero_v2_matches_obm_on_complete_common_dates(self):
        self.assertTrue(BITCOINVERO_PATH.is_file(), BITCOINVERO_PATH)
        self.assertTrue(OBM_PATH.is_file(), OBM_PATH)

        bitcoinvero = read_bitcoinvero_cdd(BITCOINVERO_PATH)
        obm = read_obm_cdd(OBM_PATH)

        self.assertEqual(max(bitcoinvero), BITCOINVERO_PARTIAL_FINAL_DAY)
        self.assertNotIn(BITCOINVERO_PARTIAL_FINAL_DAY, obm)

        common_complete_dates = sorted(
            date
            for date in bitcoinvero.keys() & obm.keys()
            if date < BITCOINVERO_PARTIAL_FINAL_DAY
        )
        self.assertGreaterEqual(len(common_complete_dates), 6400)

        differences = [
            abs(bitcoinvero[date] - obm[date])
            for date in common_complete_dates
        ]
        max_difference = max(differences)
        cumulative_difference = abs(
            sum(
                bitcoinvero[date] - obm[date]
                for date in common_complete_dates
            )
        )

        self.assertLessEqual(
            max_difference,
            MAX_DAILY_ABSOLUTE_DIFFERENCE,
            msg=(
                "BitcoinVero/OBM daily CDD parity drifted: "
                f"max absolute difference={max_difference:.12g} BTC-days"
            ),
        )
        self.assertLessEqual(
            cumulative_difference,
            0.001,
            msg=(
                "BitcoinVero/OBM cumulative CDD parity drifted: "
                f"absolute difference={cumulative_difference:.12g} BTC-days"
            ),
        )


if __name__ == "__main__":
    unittest.main()
