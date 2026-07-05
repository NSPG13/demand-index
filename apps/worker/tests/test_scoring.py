from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from demand_index.scoring import _compute_composite_score, _freshness_weight, _posting_value


def test_posting_value_prefers_salary_midpoint() -> None:
    assert _posting_value(100000, 120000) == 110000.0


def test_posting_value_falls_back_to_single_bound() -> None:
    assert _posting_value(None, 90000) == 90000.0
    assert _posting_value(85000, None) == 85000.0


def test_freshness_weight_decays_over_time() -> None:
    recent = datetime.now(timezone.utc) - timedelta(days=5)
    old = datetime.now(timezone.utc) - timedelta(days=120)
    assert _freshness_weight(recent) > _freshness_weight(old)


def test_composite_score_normalizes_components() -> None:
    score = _compute_composite_score(100.0, 20.0, 10.0, 200.0)
    assert round(score, 4) == 0.33
