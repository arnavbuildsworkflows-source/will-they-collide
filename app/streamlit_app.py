"""Explore one saved run: featured event, covariance realism and fleet losses."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import chi2

from will_they_collide.appdata import load

DEFAULT = Path(__file__).resolve().parents[1] / "output" / "demo" / "result.json"


def event_view(result: dict) -> None:
    event, mc = result["event"], result["event"]["mc"]
    st.subheader(f"{event['primary']} and {event['secondary']}")
    st.caption(f"Closest approach {event['tca']} UTC. One encounter, not an annual probability.")
    one, two, three = st.columns(3)
    one.metric("Miss distance (km)", f"{event['miss_km']:.3f}")
    two.metric("Relative speed (km/s)", f"{event['rel_speed_kms']:.2f}")
    three.metric("2D collision probability", f"{event['pc_2d']:.2e}")
    st.write(
        f"Simulation: {mc['estimate']:.2e} (99% interval {mc['low']:.2e} to {mc['high']:.2e}, "
        f"{mc['hits']} hits in {mc['draws']:,} draws)."
    )
    figure = go.Figure()
    for name in ("primary", "secondary"):
        points = [step[name] for step in event["approach"]]
        figure.add_scatter(x=[p[0] for p in points], y=[p[1] for p in points], name=name)
    figure.update_layout(xaxis_title="plane x (km)", yaxis_title="plane y (km)")
    st.plotly_chart(figure)
    st.caption("Projection onto the encounter plane: motion along the relative velocity is hidden.")


def realism_view(result: dict) -> None:
    realism = result["realism"]
    st.subheader("Is the uncertainty realistic?")
    one, two, three = st.columns(3)
    one.metric("Inside 95% bound", f"{realism['share']:.1%}" if realism["share"] is not None else "n/a")
    two.metric("Held-out cases", realism["n"])
    three.metric("Rating", realism["rating"])
    st.caption(
        f"Evidence: {realism.get('evidence', 'not assessed')} ({realism.get('evidence_reason', 'old result file')}). "
        f"Distinct targets {realism.get('n_newer', 'n/a')}, objects {realism.get('n_objects', 'n/a')}, "
        f"manoeuvre exclusions {realism.get('excluded_manoeuvre', 'n/a')}, unscored {realism.get('unscored', 'n/a')}."
    )
    if realism.get("evidence") != "limited":
        st.warning("The rating applies the percentage rule only. The evidence does not support a validation claim.")
    if realism.get("by_bin"):
        st.dataframe(pd.DataFrame(realism["by_bin"]), hide_index=True)
    d2 = sorted(realism["d2_sample"])
    theory = chi2.ppf((np.arange(len(d2)) + 0.5) / len(d2), 3)
    figure = go.Figure()
    figure.add_scatter(x=theory, y=d2, mode="markers", name="held-out")
    figure.add_scatter(x=[0, theory[-1]], y=[0, theory[-1]], mode="lines", name="calibrated")
    figure.update_layout(xaxis_title="chi-square(3) quantile", yaxis_title="squared distance")
    st.plotly_chart(figure)
    st.caption("Points above the line mean the covariance is too small. The newer element set is "
               "a proxy for truth, not truth.")


def fleet_view(result: dict) -> None:
    insurance = result["insurance"]
    st.subheader("Illustrative fleet loss per year (CAD)")
    st.info("All insurance inputs are assumed for illustration. Not observed pricing or a quote.")
    st.json(insurance["assumptions"], expanded=False)
    rows = {
        name: {"expected loss": f"{insurance[name]['el']:,.0f}", "99.5% loss": f"{insurance[name]['var995']:,.0f}"}
        for name in ("base", "stress")
    }
    st.table(pd.DataFrame.from_dict(rows, orient="index"))
    figure = go.Figure()
    for name, points in insurance["distribution"].items():
        figure.add_bar(x=[p["loss"] for p in points], y=[p["share"] for p in points], name=name)
    figure.update_layout(xaxis_title="annual loss", yaxis_title="share of simulated years", yaxis_type="log")
    st.plotly_chart(figure)


def main() -> None:
    st.title("Will they collide?")
    try:
        result = load(Path(os.environ.get("WTC_RESULT", DEFAULT)))
    except (FileNotFoundError, ValueError) as error:
        st.error(str(error))
        return
    if result["mode"] == "demo":
        st.warning("SYNTHETIC demonstration data. These are not real satellites or findings.")
    st.caption(f"Source: {result['source']}. Generated {result['generated']}.")
    event_view(result)
    realism_view(result)
    fleet_view(result)


main()
