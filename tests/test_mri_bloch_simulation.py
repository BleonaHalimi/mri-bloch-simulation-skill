import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "skills/mri-bloch-simulation/scripts"))

import check_inversion  # noqa: E402
import numpy as np  # noqa: E402


def test_the_example_and_its_checks():
    check_inversion.main()


def test_null_inversion_time_in_the_reference():
    """Repeats inversion, wait TI, read, recover, until steady, and compares with the formula."""
    for t1, tr, train in ((0.35, 3.0, 0.1), (0.35, 0.8, 0.1), (2.5, 9.0, 0.2)):
        ti = t1 * np.log(2 / (1 + np.exp(-(tr - train) / t1)))
        mz = 1.0
        for _ in range(50):
            read = 1 - (1 + mz) * np.exp(-ti / t1)  # after a full inversion of mz
            mz = 1 - np.exp(-(tr - ti - train) / t1)  # the echo train leaves nothing along the field
        assert abs(read) < 1e-9


def test_start_up_shots_in_the_reference():
    t1, tr, angle = 0.9, 0.05, np.radians(30)
    e1 = np.exp(-tr / t1)
    shots = int(np.ceil(np.log(0.01) / np.log(np.cos(angle) * e1)))
    steady, mz = (1 - e1) / (1 - e1 * np.cos(angle)), 1.0
    for _ in range(shots):
        mz = 1 - (1 - mz * np.cos(angle)) * e1
    assert abs(mz - steady) <= 0.0101 * (1 - steady)
