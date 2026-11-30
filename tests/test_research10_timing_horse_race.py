from engines.research.research10_timing_horse_race import research10_weight


def test_research10_strict_three_x_gate():
    assert research10_weight({"risk10": 0.20}, "r10_3x_le_020") == 3.0
    assert research10_weight({"risk10": 0.20001}, "r10_3x_le_020") == 0.0


def test_research10_conservative_gate_stops_above_half():
    assert research10_weight({"risk10": 0.50}, "r10_1x_le_050") == 1.0
    assert research10_weight({"risk10": 0.50001}, "r10_1x_le_050") == 0.0


def test_research10_tiered_gate_is_monotonic():
    assert research10_weight({"risk10": 0.10}, "r10_tiered_3_2_1") == 3.0
    assert research10_weight({"risk10": 0.30}, "r10_tiered_3_2_1") == 2.0
    assert research10_weight({"risk10": 0.45}, "r10_tiered_3_2_1") == 1.0
    assert research10_weight({"risk10": 0.70}, "r10_tiered_3_2_1") == 0.0


def test_invalid_research10_score_fails_closed():
    assert research10_weight({"risk10": float("nan")}, "r10_3x_le_020") == 0.0
    assert research10_weight({"risk10": 1.1}, "r10_3x_le_020") == 0.0
