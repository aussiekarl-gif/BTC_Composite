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
            "observation_date_utc", "signal_input_last_prior_close_date_utc",
            "prior_btc_usd_close", "btc_usd_observed_close",
            "prior_row_hash", "row_hash",
        ]
        previous = GENESIS
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            for day, input_day, prior_price, same_price in rows:
                row = {
                    "observation_date_utc": day,
                    "signal_input_last_prior_close_date_utc": input_day,
                    "prior_btc_usd_close": str(prior_price),
                    "btc_usd_observed_close": str(same_price),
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

    def test_detects_intended_prior_close_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-02", "2026-12-01", 100.0, 80.0),
            ])
            self._write_v59(v59, [("2026-12-02", 100.0)])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["comparisons"][0]["classification"],
                "PRIOR_CLOSE_INPUT_ALIGNED",
            )
            self.assertEqual(report["status"], "INSUFFICIENT_OVERLAP")

    def test_confirms_repeated_prior_close_alignment_without_changing_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", "2026-11-30", 120.0, 100.0),
                ("2026-12-02", "2026-12-01", 100.0, 80.0),
                ("2026-12-03", "2026-12-02", 80.0, 60.0),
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
            self.assertEqual(report["status"], "PRIOR_CLOSE_INPUT_ALIGNED")
            self.assertEqual(
                report["classification_counts"]["PRIOR_CLOSE_INPUT_ALIGNED"], 3
            )
            self.assertEqual(cycle.read_bytes(), before_cycle)
            self.assertEqual(v59.read_bytes(), before_v59)
            self.assertFalse(report["source_tapes_modified"])
            self.assertFalse(report["model_inputs_modified"])

    def test_flags_same_day_outcome_price_as_not_the_prior_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", "2026-11-30", 80.0, 100.0),
                ("2026-12-02", "2026-12-01", 70.0, 110.0),
                ("2026-12-03", "2026-12-02", 60.0, 120.0),
            ])
            self._write_v59(v59, [
                ("2026-12-01", 100.0),
                ("2026-12-02", 110.0),
                ("2026-12-03", 120.0),
            ])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["status"], "SAME_DATE_CLOSE_MATCH_NOT_PRIOR"
            )

    def test_flat_adjacent_closes_do_not_break_prior_date_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", "2026-11-30", 100.0, 100.0),
                ("2026-12-02", "2026-12-01", 100.0, 100.0),
                ("2026-12-03", "2026-12-02", 100.0, 100.0),
            ])
            self._write_v59(v59, [
                ("2026-12-01", 100.0),
                ("2026-12-02", 100.0),
                ("2026-12-03", 100.0),
            ])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(report["status"], "PRIOR_CLOSE_INPUT_ALIGNED")
            self.assertTrue(
                report["comparisons"][0]["same_date_close_also_within_tolerance"]
            )

    def test_inconclusive_price_basis_is_not_forced_into_a_date_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", "2026-11-30", 100.0, 80.0),
                ("2026-12-02", "2026-12-01", 100.0, 80.0),
                ("2026-12-03", "2026-12-02", 100.0, 80.0),
            ])
            self._write_v59(v59, [
                ("2026-12-01", 90.0),
                ("2026-12-02", 90.0),
                ("2026-12-03", 90.0),
            ])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["comparisons"][0]["classification"],
                "INCONCLUSIVE_PRICE_BASIS",
            )
            self.assertEqual(report["status"], "MIXED_OR_INCONCLUSIVE")

    def test_cycle_input_date_contract_mismatch_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", "2026-11-29", 100.0, 80.0),
                ("2026-12-02", "2026-11-30", 100.0, 80.0),
                ("2026-12-03", "2026-12-01", 100.0, 80.0),
            ])
            self._write_v59(v59, [
                ("2026-12-01", 100.0),
                ("2026-12-02", 100.0),
                ("2026-12-03", 100.0),
            ])
            report = audit_price_date_alignment(
                _read_v59(v59), _read_cycle(cycle)
            )
            self.assertEqual(
                report["comparisons"][0]["classification"],
                "CYCLE_INPUT_DATE_CONTRACT_MISMATCH",
            )

    def test_corrupt_cycle_hash_chain_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            self._write_cycle(cycle, [
                ("2026-12-01", "2026-11-30", 100.0, 80.0),
            ])
            text = cycle.read_text(encoding="utf-8").replace(",100.0,", ",101.0,")
            cycle.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash"):
                _read_cycle(cycle)

    def test_duplicate_v59_dates_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "cycle.csv"
            v59 = Path(tmp) / "v59.jsonl"
            self._write_cycle(cycle, [
                ("2026-12-01", "2026-11-30", 100.0, 80.0),
            ])
            self._write_v59(v59, [
                ("2026-12-01", 100.0),
                ("2026-12-01", 100.0),
            ])
            with self.assertRaisesRegex(ValueError, "increasing and unique"):
                _read_v59(v59)


if __name__ == "__main__":
    unittest.main()
