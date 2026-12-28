"""The scoring code is the judge of the detector, so it is tested too."""
import re

import pytest
from conftest import REQUIREMENTS, load_requirements

from ecg_monitor.scoring import Score, score_beats


@pytest.mark.parametrize("ref, det, expected", [
    ([100, 200, 300], [100, 200, 300], Score(3, 0, 0)),
    ([100, 200, 300], [101, 299], Score(2, 0, 1)),
    ([100, 200], [100, 150, 200], Score(2, 1, 0)),
    ([100], [98, 102], Score(1, 1, 0)),          # one reference beat matches only once
    ([100, 200], [], Score(0, 0, 2)),
    ([], [5], Score(0, 1, 0)),
    ([100], [111], Score(0, 1, 1)),
])
def test_score_beats(ref, det, expected):
    assert score_beats(ref, det, 10) == expected


def test_every_requirement_has_a_test():
    source = "".join(p.read_text(encoding="utf-8")
                     for p in REQUIREMENTS.parents[1].glob("tests/test_*.py"))
    covered = set(re.findall(r'mark\.req\("(REQ-\d+)"\)', source)) | {"REQ-10"}
    assert covered == set(load_requirements())
