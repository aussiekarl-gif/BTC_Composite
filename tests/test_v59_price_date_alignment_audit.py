import csv
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from engines.research.v59_price_date_alignment_audit import (
    GENESIS,
    _cycle_signature,
    _read_cycle,
    _read_v59,
    audit_price_date_alignment,
)


class V59PriceDateAlignmentAuditTests(unittest.TestCase):
    def _write_cycle(self, path: Path, rows):
        columns = [
            "observation_date_utc", "btc_usd_observed_close",
            "prior_row_hash", "row_hash",
        ]
        previous = GENESIS
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            for day, price in rows:
                row = {
                    "observation_date_utc": day,
                    "btc_usd_observed_close": str(price),
                    "prior_row_hash": previous,
                }
                row["row_hash"] = _cycle_signature(row, columns)
                writer.writerow(row)
                previous = row["row_hash"]

    def _write_v59(self, path: Path, rows):
        payload = []
        for day, price in rows:
            captured = dt.date.fromisoformat(day) + dt.timedelta(days=1)
            payload.append({
                "schema": 1,
                "signal_date": day,
                "captured_at_utc": captured.isoformat() + "T01:00:00+00:00",
                "btc_usd": price,
                "paper_only": True,
                "asx_ibit_trade_executable": False,
            })
        path.write_text(
            "".join(json.dumps(row) + "\n" for row in payload),
            encoding="utf-8",
        )

    def test_detects_one_day_lag_only_when_both_dates_discriminate(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", 100.0),
                ("2026-12-02", 80.0),
            ])
            self._write_v59(v59, [("2026-12-02", 100.0)])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["comparisons"][0]["classification"], "ONE_DAY_LAG"
            )
            self.assertEqual(report["status"], "INSUFFICIENT_OVERLAP")

    def test_confirms_repeated_one_day_lag_without_changing_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-11-30", 120.0),
                ("2026-12-01", 100.0),
                ("2026-12-02", 80.0),
                ("2026-12-03", 60.0),
            ])
            self._write_v59(v59, [
                ("2026-12-01", 120.0),
                ("2026-12-02", 100.0),
                ("2026-12-03", 80.0),
            ])
            before_cycle = cycle.read_bytes()
            before_v59 = v59.read_bytes()
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["status"], "ONE_DAY_LAG_CONFIRMED_BY_CROSS_TAPE"
            )
            self.assertEqual(report["classification_counts"]["ONE_DAY_LAG"], 3)
            self.assertEqual(cycle.read_bytes(), before_cycle)
            self.assertEqual(v59.read_bytes(), before_v59)
            self.assertFalse(report["source_tapes_modified"])
            self.assertFalse(report["model_inputs_modified"])

    def test_recognises_same_date_alignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-11-30", 80.0),
                ("2026-12-01", 100.0),
                ("2026-12-02", 120.0),
                ("2026-12-03", 140.0),
            ])
            self._write_v59(v59, [
                ("2026-12-01", 100.0),
                ("2026-12-02", 120.0),
                ("2026-12-03", 140.0),
            ])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(report["status"], "SAME_DATE_ALIGNMENT")
            self.assertEqual(report["classification_counts"]["SAME_DATE"], 3)

    def test_flat_adjacent_prices_are_ambiguous_not_lagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", 100.0),
                ("2026-12-02", 100.0),
            ])
            self._write_v59(v59, [("2026-12-02", 100.0)])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["comparisons"][0]["classification"],
                "AMBIGUOUS_ADJACENT_CLOSES",
            )

    def test_inconclusive_price_basis_is_not_forced_into_a_date_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", 100.0),
                ("2026-12-02", 80.0),
            ])
            self._write_v59(v59, [("2026-12-02", 90.0)])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["comparisons"][0]["classification"],
                "INCONCLUSIVE_PRICE_BASIS",
            )

    def test_prior_day_only_is_suggestive_not_confirmed(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [("2026-12-01", 100.0)])
            self._write_v59(v59, [("2026-12-02", 100.0)])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["comparisons"][0]["classification"], "PRIOR_DAY_ONLY"
            )
            self.assertEqual(report["status"], "INSUFFICIENT_OVERLAP")

    def test_corrupt_cycle_hash_chain_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            self._write_cycle(cycle, [("2026-12-01", 100.0)])
            text = cycle.read_text(encoding="utf-8").replace(",100.0,", ",101.0,")
            cycle.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash"):
                _read_cycle(cycle)

    def test_duplicate_v59_dates_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [("2026-12-01", 100.0)])
            self._write_v59(v59, [
                ("2026-12-01", 100.0),
                ("2026-12-01", 100.0),
            ])
            with self.assertRaisesRegex(ValueError, "increasing and unique"):
                _read_v59(v59)


if __name__ == "__main__":
    unittest.main()
