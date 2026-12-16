import copy
import json

import jsonschema
import pytest
from test_schema import DOCUMENT, SCHEMA

from will_they_collide.export import export, read_scene
from will_they_collide.pipeline import run


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    result = run(out, demo=True, mc_draws=2_000_000, loss_draws=5_000)
    return read_scene(export(result, out / "scene.json", commit="0" * 40))


def test_a_1_0_document_can_still_be_read(tmp_path):
    path = tmp_path / "old.json"
    path.write_text(json.dumps(DOCUMENT))
    assert read_scene(path)["meta"]["schema"] == "scene3_orbit/1.0"


def test_export_states_evidence_and_scope(scene):
    assert scene["meta"]["schema"] == "scene3_orbit/1.1"
    evidence, scope = scene["realism"]["evidence"], scene["scope"]
    assert evidence["level"] == "limited" and evidence["minimum_evidence_met"] is False
    assert evidence["distinct_objects"] == 1 and evidence["rule_rating"] == "pass"
    assert scope["data"] == "synthetic" and scope["sample"] == "unlabelled"
    assert scope["featured_covariance"] == ["pooled", "pooled"]
    assert scope["featured_probability_validated"] is False
    assert {r["estimator"] for r in scene["realism"]["coverage"]} >= {"as_used", "pooled"}


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.pop("scope"),
        lambda d: d["realism"].pop("evidence"),
        lambda d: d["scope"].update(featured_probability_validated=True),
    ],
)
def test_a_1_1_document_needs_them_and_cannot_claim_validation(scene, change):
    bad = copy.deepcopy(scene)
    change(bad)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, SCHEMA)
