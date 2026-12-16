import numpy as np

from will_they_collide.fleet import make_fleet
from will_they_collide.losses import simulate_losses
from will_they_collide.sensitivity import BASE, sensitivity


def test_adding_satellites_keeps_existing_draws():
    small = simulate_losses(make_fleet(4, 1.0, 1.0, 0.3), 1000)
    large = simulate_losses(make_fleet(8, 1.0, 1.0, 0.3), 1000)
    assert (large >= small).all()


def test_one_table_per_driver_with_exact_scaling():
    tables = sensitivity(BASE, draws=20_000)
    assert set(tables) == {"fleet_size", "insured_value", "loss_share", "rho", "annual_pc"}
    value = tables["insured_value"]
    # losses are linear in insured value, so EL per unit value is constant on paired draws
    np.testing.assert_allclose(value.el / value.value, value.el.iloc[0] / value.value.iloc[0])
    for table in tables.values():
        assert set(table.label) == {"illustrative"}
    assert tables["rho"].value.iloc[0] == 0
