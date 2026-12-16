"""Draw docs/realism_demo.svg (held-out distances against chi-square(3)) from the demo run."""

import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from will_they_collide.pipeline import ROOT

SIZE, PAD, LIMIT = 420, 50, 14.0


def main(
    saved: Path = ROOT / "output" / "demo" / "result.json", chart: Path = ROOT / "docs" / "realism_demo.svg"
) -> None:
    result = json.loads(saved.read_text())
    if result["mode"] != "demo":
        raise ValueError("the committed chart is drawn from demo results only")
    d2 = np.sort(result["realism"]["d2_sample"])
    theory = chi2.ppf((np.arange(len(d2)) + 0.5) / len(d2), 3)
    scale = (SIZE - 2 * PAD) / LIMIT
    x, y = lambda v: PAD + v * scale, lambda v: SIZE - PAD - v * scale
    dots = "".join(
        f'<circle cx="{x(a):.1f}" cy="{y(b):.1f}" r="1.5"/>' for a, b in zip(theory, d2) if max(a, b) <= LIMIT
    )
    share = result["realism"]["share"]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" font-family="sans-serif" font-size="13">'
        f'<rect width="100%" height="100%" fill="white"/><g fill="#1f5f99">{dots}</g>'
        f'<path d="M{x(0)},{y(0)}L{x(LIMIT)},{y(LIMIT)}M{x(0)},{y(0)}H{x(LIMIT)}M{x(0)},{y(0)}V{y(LIMIT)}" stroke="#555" fill="none"/>'
        f'<text x="{PAD}" y="22">SYNTHETIC demo: {share:.1%} of held-out errors inside the 95% bound</text>'
        f'<text x="{PAD}" y="{SIZE - 18}">chi-square(3) quantile (0 to {LIMIT:g})</text>'
        f'<text transform="translate(22 {SIZE - PAD}) rotate(-90)">squared distance</text></svg>'
    )
    chart.write_text(svg + "\n")


if __name__ == "__main__":
    main()
