import numpy as np
import pandas as pd

from will_they_collide import demo
from will_they_collide.analysis import event_table


def test_element_epoch_after_tca_gives_no_lead():
    elements = demo.elements().head(2)
    events = pd.DataFrame(
        {"id1": [100001] * 2, "id2": [100002] * 2,
         "tca": [demo.EPOCH + pd.Timedelta(hours=12), demo.EPOCH - pd.Timedelta(hours=1)]}
    )
    table = event_table(elements, events)
    assert table.lead1.iloc[0] == 0.5
    assert np.isnan(table.lead1.iloc[1]) and np.isnan(table.lead2.iloc[1])
