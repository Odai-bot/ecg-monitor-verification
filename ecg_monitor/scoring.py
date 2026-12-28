"""Beat-by-beat comparison between detected and reference beats."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Score:
    tp: int
    fp: int
    fn: int

    @property
    def sensitivity(self):
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else float("nan")

    @property
    def ppv(self):
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else float("nan")

    def __add__(self, other):
        return Score(self.tp + other.tp, self.fp + other.fp, self.fn + other.fn)


def score_beats(reference, detected, tolerance):
    """One-to-one matching in time order; a pair matches if it is within `tolerance`."""
    ref, det = np.sort(reference), np.sort(detected)
    i = j = tp = 0
    while i < len(ref) and j < len(det):
        gap = det[j] - ref[i]
        if abs(gap) <= tolerance:
            tp, i, j = tp + 1, i + 1, j + 1
        elif gap < 0:
            j += 1
        else:
            i += 1
    return Score(tp, len(det) - tp, len(ref) - tp)
