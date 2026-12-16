import numpy as np
import pytest

from will_they_collide.fleet import annual_expected_loss, make_fleet
from will_they_collide.losses import simulate_losses, summarise
from will_they_collide.stress import stress_band


def test_zero_exposure_and_certain_loss():
    fleet = make_fleet(5, 10.0, 1.0, 0.0)
    assert not simulate_losses(fleet, 100).any()
    assert (simulate_losses(fleet.assign(annual_pc=1.0), 100) == 50).all()


@pytest.mark.parametrize("rho", [0.0, 0.5])
def test_mean_matches_analytic_expected_loss_under_any_dependence(rho):
    fleet = make_fleet(40, 100.0, 0.7, 0.02)
    summary = summarise(simulate_losses(fleet, 200_000, rho=rho))
    assert summary["el"] == pytest.approx(annual_expected_loss(fleet), abs=4 * summary["el_se"])


def test_tail_matches_binomial_and_dependence_widens_it():
    # 40 independent p=0.02: P(N<=3)=0.9918, P(N<=4)=0.9986, so the 99.5% point is 4 losses
    fleet = make_fleet(40, 100.0, 1.0, 0.02)
    independent = summarise(simulate_losses(fleet, 200_000))
    assert independent["var995"] == 400
    assert summarise(simulate_losses(fleet, 200_000, rho=0.5))["var995"] > 400
    low, high = independent["var995_interval"]
    assert low <= 400 <= high


def test_rare_portfolio_has_zero_quantile():
    assert summarise(simulate_losses(make_fleet(1, 100.0, 1.0, 0.001), 10_000))["var995"] == 0


def test_stress_changes_only_one_band_with_paired_draws():
    fleet = make_fleet(30, 100.0, 1.0, 0.02)
    same = stress_band(fleet, "800-850", 1.0)
    np.testing.assert_allclose(same.annual_pc, fleet.annual_pc)
    stressed = stress_band(fleet, "800-850", 3.0)
    inside = fleet.band == "800-850"
    np.testing.assert_allclose(stressed.annual_pc[inside], 1 - 0.98**3)
    assert (stressed.annual_pc[~inside] == 0.02).all() and inside.sum() == 10
    base = simulate_losses(fleet, 5000)
    assert (simulate_losses(stressed, 5000) >= base).all()
    with pytest.raises(ValueError):
        stress_band(fleet, "nowhere", 2.0)
