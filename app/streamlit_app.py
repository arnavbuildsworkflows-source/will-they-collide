"""Explore one saved run: featured event, covariance realism and fleet losses."""

import os
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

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


main()
