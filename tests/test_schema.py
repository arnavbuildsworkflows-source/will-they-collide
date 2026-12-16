import copy
import json
from pathlib import Path

import jsonschema
import pytest

SCHEMA = json.loads((Path(__file__).resolve().parents[1] / "web" / "scene3_orbit.schema.json").read_text())
ORBIT = {"name": "SYNTHETIC", "a_km": 7178.0, "e": 0.001, "i_deg": 74.0, "raan_deg": 1.0,
         "argp_deg": 2.0, "M0_deg": 3.0, "band": "LEO"}
DOCUMENT = {  # SYNTHETIC minimal document
    "meta": {"schema": "scene3_orbit/1.0", "repo": "will-they-collide", "version": "demo",
             "commit": "0000000", "generated": "2026-01-01T00:00:00Z", "source": "synthetic",
             "note": "sample data"},
    "epoch": "2026-01-01T00:00:00Z",
    "objects": [{"id": 100001, **ORBIT}, {"id": 100002, **ORBIT}],
    "event": {"primary": "A", "secondary": "B", "tca": "2026-01-01T00:00:00Z", "miss_km": 1.0,
              "rel_speed_kms": 10.0, "ellipse": {"a_km": 1.0, "b_km": 0.5, "rot_deg": 10.0},
              "pc_2d": 1e-4, "pc_mc": 1e-4, "mc_samples": 1000,
              "approach": [{"t_s": -60, "primary": [0, 0], "secondary": [1, 1]},
                           {"t_s": 0, "primary": [0, 0], "secondary": [1, 0]}]},
    "realism": {"n": 100, "chi2_pass_rate": 0.94, "expected_rate": 0.95},
    "insurance": {"fleet_size": 40, "insured_value": 1.0, "el": 0.1, "var995": 1.0,
                  "stress": {"scenario": "x", "el": 0.2, "var995": 1.0}},
    "headline": "one sentence with a number 1",
}


def test_minimal_document_is_valid():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)
    jsonschema.validate(DOCUMENT, SCHEMA)


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.pop("headline"),
        lambda d: d.update(extra=1),
        lambda d: d["event"].update(pc_2d=1.5),
        lambda d: d["realism"].update(chi2_pass_rate=94),
        lambda d: d["meta"].update(schema="scene3_orbit/2.0"),
        lambda d: d["event"].update(tca="2026-01-01"),
    ],
)
def test_violations_fail(change):
    bad = copy.deepcopy(DOCUMENT)
    change(bad)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, SCHEMA)
