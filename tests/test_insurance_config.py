import numpy as np
import pytest
from scipy.stats import binom

from will_they_collide.analysis import insurance
from will_they_collide.fleet import make_fleet
from will_they_collide.losses import simulate_losses
from will_they_collide.sensitivity import BASE

DRAWS = 100_000


@pytest.mark.parametrize("rho", [0.0, 0.5])
def test_base_stress_and_sensitivity_share_dependence_and_seed(rho):
    config = BASE | {"rho": rho, "seed": 7}
    run = insurance(DRAWS, config)
    same = next(v for v in run["sensitivity"]["rho"] if v["value"] == rho)
    assert (run["base"]["el"], run["base"]["var995"]) == (same["el"], same["var995"])
    direct = simulate_losses(make_fleet(40, 5e7, 0.7, 0.002), DRAWS, seed=7, rho=rho)
    assert run["base"]["el"] == direct.mean()
    unstressed = insurance(DRAWS, config, multiplier=1.0)
    assert unstressed["distribution"]["stress"] == unstressed["distribution"]["base"]
    assert run["assumptions"]["rho"] == rho and run["assumptions"]["seed"] == 7


def test_changing_the_shared_base_configuration_changes_every_view(monkeypatch):
    monkeypatch.setitem(BASE, "rho", 0.5)
    run = insurance(DRAWS)
    same = next(v for v in run["sensitivity"]["rho"] if v["value"] == 0.5)
    assert run["base"]["var995"] == same["var995"] and run["base"]["el"] == same["el"]


def exact(groups):
    """Loss-count distribution of independent binomial groups, by convolution."""
    pmf = np.array([1.0])
    for size, p in groups:
        pmf = np.convolve(pmf, binom.pmf(np.arange(size + 1), size, p))
    return pmf


def test_default_fleet_matches_exact_mean_and_quantile():
    run = insurance(200_000)
    stressed_p = 1 - (1 - 0.002) ** 5
    for name, groups in (("base", [(40, 0.002)]), ("stress", [(27, 0.002), (13, stressed_p)])):
        pmf = exact(groups)
        mean = 35e6 * pmf @ np.arange(len(pmf))
        assert run[name]["el"] == pytest.approx(mean, abs=4 * run[name]["el_se"])
        assert run[name]["var995"] == 35e6 * np.searchsorted(np.cumsum(pmf), 0.995)


def test_duplicate_satellite_ids_are_rejected():
    fleet = make_fleet(3, 100.0, 1.0, 0.02).assign(sat_id=[1, 1, 2])
    with pytest.raises(ValueError, match="sat_id"):
        simulate_losses(fleet, 10)
