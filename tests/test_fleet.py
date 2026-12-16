import pytest

from will_they_collide.fleet import annual_expected_loss, make_fleet


def test_one_satellite():
    fleet = make_fleet(1, insured_value=1_000_000, loss_share=0.5, annual_pc=0.01)
    assert annual_expected_loss(fleet) == pytest.approx(5_000)
    assert annual_expected_loss(fleet.assign(annual_pc=0.0)) == 0


def test_every_input_is_labelled_assumed_and_checked():
    fleet = make_fleet(3, 100.0, 1.0, 0.5)
    assert set(fleet.source) == {"assumed"} and set(fleet.currency) == {"CAD"}
    for bad in ({"annual_pc": 1.5}, {"loss_share": -0.1}, {"insured_value": float("nan")}):
        with pytest.raises(ValueError):
            annual_expected_loss(fleet.assign(**bad))
    with pytest.raises(ValueError):
        annual_expected_loss(fleet.assign(currency=["CAD", "USD", "CAD"]))
