"""One run: screen, estimate uncertainty, test it, price the fleet. Returns plain data."""

from dataclasses import asdict

import numpy as np
import pandas as pd

from will_they_collide.covariance import split_by_time
from will_they_collide.crosscheck import DRAWS, simulate
from will_they_collide.events import find_events
from will_they_collide.evidence import assess_evidence
from will_they_collide.fleet import make_fleet
from will_they_collide.losses import simulate_losses, summarise
from will_they_collide.plane import Unsupported
from will_they_collide.probability import CollisionModel, pc_2d
from will_they_collide.propagate import satrec, states
from will_they_collide.realism import assess, distances
from will_they_collide.scene import approach, elements_from_state, ellipse
from will_they_collide.sensitivity import BASE, sensitivity
from will_they_collide.stress import stress_band

STRESS_BAND, STRESS_MULTIPLIER = "800-850", 5.0
SCENE_OBJECTS = 1500
RADII_M = (5, 10, 20)  # combined hard-body radius; 10 m is the assumption D17


def event_table(elements: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """TEME states at TCA and each element set's forecast lead (days)."""
    by_id = elements.set_index("NORAD_CAT_ID", drop=False)
    rows = []
    for event in events.itertuples():
        row = {"id1": event.id1, "id2": event.id2, "error": None}
        for k, cat_id in ((1, event.id1), (2, event.id2)):
            record = by_id.loc[cat_id]
            try:
                r, v = states(satrec(record), pd.DatetimeIndex([event.tca]))
            except ValueError:
                r = v = np.full((1, 3), np.nan)
                row["error"] = "propagation_error"
            row |= {f"r{k}": r[0], f"v{k}": v[0]}
            lead = (event.tca - record.EPOCH).total_seconds() / 86400
            row[f"lead{k}"] = lead if lead > 0 else np.nan  # epoch after TCA is not a forecast
        rows.append(row)
    return pd.DataFrame(rows, index=events.index)


def scene_objects(elements: pd.DataFrame, epoch: pd.Timestamp, featured: list[int]) -> list[dict]:
    first = elements.NORAD_CAT_ID.isin(featured)
    chosen = pd.concat([elements[first], elements[~first]]).head(SCENE_OBJECTS)
    objects = []
    for _, record in chosen.iterrows():
        try:
            r, v = states(satrec(record), pd.DatetimeIndex([epoch]))
        except ValueError:
            continue  # counted by the caller as objects_not_propagated
        orbit = elements_from_state(r[0], v[0])
        objects.append({"id": int(record.NORAD_CAT_ID), "name": record.OBJECT_NAME, **orbit, "band": "LEO"})
    return objects


def distribution(losses: np.ndarray) -> list[dict]:
    values, counts = np.unique(losses, return_counts=True)
    return [{"loss": float(v), "share": float(c / len(losses))} for v, c in zip(values, counts)]


def insurance(draws: int, config: dict | None = None, multiplier: float = STRESS_MULTIPLIER) -> dict:
    """Base, stress and sensitivity from one configuration, including dependence and seed."""
    config = dict(BASE if config is None else config)
    fleet = make_fleet(*(config[k] for k in ("fleet_size", "insured_value", "loss_share", "annual_pc")))
    stressed = stress_band(fleet, STRESS_BAND, multiplier)
    losses = {
        name: simulate_losses(book, draws, seed=config["seed"], rho=config["rho"])
        for name, book in (("base", fleet), ("stress", stressed))
    }
    return {
        "assumptions": config | {"stress_band": STRESS_BAND, "multiplier": multiplier},
        **{name: summarise(x) for name, x in losses.items()},
        "distribution": {name: distribution(x) for name, x in losses.items()},
        "sensitivity": {k: t.to_dict("records") for k, t in sensitivity(config, draws).items()},
    }


def event_list(events: pd.DataFrame, scored: pd.DataFrame) -> list[dict]:
    """Every screened event, most probable first; unavailable ones keep their reason."""
    table = events.join(scored).sort_values("pc_2d", ascending=False, kind="stable", na_position="last")
    return [
        {
            "primary_id": int(e.id1), "secondary_id": int(e.id2),
            "tca": e.tca.strftime("%Y-%m-%dT%H:%M:%S.%fZ"), "miss_km": float(e.miss_km),
            "rel_speed_kms": float(e.rel_speed_kms), "at_endpoint": bool(e.at_endpoint),
            "pc_2d": None if pd.isna(e.pc_2d) else float(e.pc_2d),
            "reason": None if pd.isna(e.reason) else e.reason,
        }
        for e in table.itertuples()
    ]


def radius_sensitivity(miss: np.ndarray, cov: np.ndarray) -> list[dict]:
    """The featured probability for other combined radii. Unsupported cases stay unavailable."""
    rows = []
    for radius in RADII_M:
        try:
            rows.append({"radius_m": radius, "pc_2d": float(pc_2d(miss, cov, radius / 1000))})
        except Unsupported:
            rows.append({"radius_m": radius, "pc_2d": None})
    return rows


def analyse(
    elements: pd.DataFrame, history: pd.DataFrame, start: pd.Timestamp, duration_s: float,
    mc_draws: int = DRAWS, loss_draws: int = 200_000, split=split_by_time,
) -> dict:
    events = find_events(elements, start, duration_s, 5.0)
    train, test, cut = split(history)
    model = CollisionModel().fit(train)
    # targeted objects are never pooled with the representative ones
    close = test.group == "targeted" if "group" in test else pd.Series(False, index=test.index)
    main, targeted = test[~close], test[close]
    realism = assess(model.covariance, main)
    support = assess_evidence(model.covariance, main)
    table = event_table(elements, events)
    scored = model.score(table)
    probability, unscored = scored.pc_2d, scored.reason.value_counts().sort_index()
    if probability.isna().all():
        reasons = ", ".join(f"{k}: {n}" for k, n in unscored.items()) or "no screened events"
        raise ValueError(f"no screened event has a probability to report ({reasons})")
    top = probability.idxmax()
    event = events.loc[top]
    plane = model.plane(next(table.loc[[top]].itertuples()))
    miss, cov = plane.miss, plane.cov
    sides = [model.covariance.lookup(int(table.loc[top, f"id{k}"]), table.loc[top, f"lead{k}"]) for k in (1, 2)]
    check = simulate(miss, cov, model.radius_km, draws=mc_draws)
    by_id = elements.set_index("NORAD_CAT_ID", drop=False)
    primary, secondary = by_id.loc[event.id1], by_id.loc[event.id2]
    nominal = plane.axes @ (table.loc[top, "r2"] - table.loc[top, "r1"])
    objects = scene_objects(elements, start, [event.id1, event.id2])
    return {
        "counts": {
            "objects": len(elements), "events": len(events),
            "events_with_probability": int(probability.notna().sum()),
            "events_without_probability": {k: int(n) for k, n in unscored.items()},
            "events_at_window_endpoint": int(events.at_endpoint.sum()),
            "objects_not_propagated": min(len(elements), SCENE_OBJECTS) - len(objects),
            "events_epoch_after_tca": int(table[["lead1", "lead2"]].isna().any(axis=1).sum()),
            "residual_pairs_not_propagated": history.attrs.get("pairs_not_propagated", 0),
            "train_cases": len(train), "test_cases": len(test), "unscored_cases": realism.unscored,
        },
        "split_cut": cut.isoformat(),
        "events": event_list(events, scored),
        "epoch": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "objects": objects,
        "event": {
            "primary": primary.OBJECT_NAME, "secondary": secondary.OBJECT_NAME,
            "primary_id": int(event.id1), "secondary_id": int(event.id2),
            "tca": event.tca.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "miss_km": float(event.miss_km), "rel_speed_kms": float(event.rel_speed_kms),
            "at_endpoint": bool(event.at_endpoint),
            "tca_precise": event.tca.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
            "encounter": {
                "center_km": miss.tolist(),
                "nominal_offset_km": float(np.linalg.norm(nominal)),
                "corrected_offset_km": float(np.linalg.norm(miss)),
            },
            "ellipse": ellipse(cov), "pc_2d": float(probability[top]), "pc_mc": check.estimate,
            "mc_samples": check.draws, "mc": asdict(check),
            "mc_agrees": check.agrees(float(probability[top])),
            "radius_sensitivity": radius_sensitivity(miss, cov),
            "covariance": [{"scope": e.scope, "cases": e.n, "targets": e.targets} for e in sides],
            "approach": approach(primary, secondary, event.tca, axes=plane.axes),
        },
        "realism": {
            "n": realism.n, "n_newer": realism.n_newer, "share": realism.share, "rating": realism.scorecard.rating,
            "verdict": realism.scorecard.tests[0].verdict,
            "by_bin": realism.by_bin.to_dict("records"), "by_scope": realism.by_scope,
            "n_objects": realism.n_objects, "unscored": realism.unscored,
            "excluded_manoeuvre": realism.excluded_manoeuvre,
            "evidence": realism.evidence, "evidence_reason": realism.evidence_reason,
            "d2_sample": np.round(assess_distances(model, main), 3).tolist(),
            "sample": "representative" if "group" in test else "unlabelled",
            **support,
            "targeted": assess_evidence(model.covariance, targeted) if len(targeted) else None,
        },
        "insurance": insurance(loss_draws),
    }


def assess_distances(model: CollisionModel, test: pd.DataFrame) -> np.ndarray:
    """Held-out squared distances for plotting, thinned evenly to at most 2000 points."""
    d2 = distances(model.covariance, test).d2.dropna().to_numpy()
    return d2[:: max(1, int(np.ceil(len(d2) / 2000)))]
