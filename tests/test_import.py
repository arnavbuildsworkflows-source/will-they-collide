from pathlib import Path

import riskcore.models

import will_they_collide

ROOT = Path(__file__).resolve().parents[1]


def test_package_comes_from_this_checkout():
    assert Path(will_they_collide.__file__).is_relative_to(ROOT / "src")


def test_riskcore_is_importable():
    assert riskcore.models.RiskModel.__abstractmethods__ == {"fit", "predict", "validate"}
