import pandas as pd
import pytest

from will_they_collide.sampling import allocate, draw, frame, targeted

SEED = 7


def elements(start, count, altitude):
    """SYNTHETIC circular orbits at one mean altitude (km)."""
    motion = (398600.8 / (6378.135 + altitude) ** 3) ** 0.5 * 86400 / (2 * 3.141592653589793)
    return pd.DataFrame({"NORAD_CAT_ID": range(start, start + count), "MEAN_MOTION": motion})


def population():
    return frame({
        "payload": elements(1, 30, 775),
        "debris": pd.concat([elements(100, 60, 825), elements(200, 10, 875)]),
    })


def test_frame_labels_each_object_by_source_type_and_altitude_sub_band():
    counts = population().groupby("stratum").size().to_dict()
    assert counts == {"debris 800-850": 60, "debris 850-900": 10, "payload 750-800": 30}


def test_proportional_allocation_uses_largest_remainders_and_keeps_every_stratum():
    assert allocate(pd.Series({"a": 60, "b": 30, "c": 10}), 15).to_dict() == {"a": 9, "b": 5, "c": 1}
    assert allocate(pd.Series({"a": 997, "b": 3}), 10).to_dict() == {"a": 9, "b": 1}


def test_draw_records_inclusion_probabilities_that_reproduce_the_population():
    sample = draw(population(), 20, SEED)
    assert len(sample) == 20 and sample.id.is_unique
    assert sample.weight.sum() == pytest.approx(100)
    assert (sample.probability * sample.weight).to_numpy() == pytest.approx(1)
    assert (sample.probability == sample.n_stratum / sample.size_stratum).all()


def test_draw_is_reproducible_and_ignores_row_order():
    people = population()
    again = draw(people.sample(frac=1, random_state=3), 20, SEED)
    assert list(again.id) == list(draw(people, 20, SEED).id)
    assert list(draw(people, 20, SEED + 1).id) != list(again.id)


def test_targeted_objects_come_from_the_closest_events_outside_the_sample():
    events = pd.DataFrame({"id1": [1, 3, 5], "id2": [2, 4, 6], "miss_km": [2.0, 0.1, 0.5]})
    assert targeted(events, exclude={3}, members={1, 2, 3, 4, 5}, n=3) == [4, 5, 1]
    with pytest.raises(ValueError, match="only"):
        targeted(events, exclude=set(), members={1, 2}, n=3)
