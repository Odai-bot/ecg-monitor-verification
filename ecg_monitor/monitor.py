"""Heart rate, alarms and signal quality on top of the QRS detector."""
from dataclasses import dataclass, field

import numpy as np

from .detector import detect_qrs, validate

HR_BEATS = 8              # heart rate is averaged over this many RR intervals
LEAD_OFF_S = 1.0          # constant or missing signal for this long means no contact


@dataclass(frozen=True)
class AlarmLimits:
    low_bpm: float = 50.0
    high_bpm: float = 120.0
    asystole_s: float = 4.0

    def __post_init__(self):
        if not 0 < self.low_bpm < self.high_bpm or self.asystole_s <= 0:
            raise ValueError("alarm limits must satisfy 0 < low < high and asystole > 0")


@dataclass(frozen=True)
class Alarm:
    kind: str             # BRADYCARDIA, TACHYCARDIA, ASYSTOLE or LEAD_OFF
    time_s: float         # when the alarm is raised


@dataclass
class MonitorResult:
    beats: np.ndarray
    heart_rate: np.ndarray            # bpm after each beat, NaN until it is known
    alarms: list = field(default_factory=list)

    def kinds(self):
        return {a.kind for a in self.alarms}


def _runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(int)))
    return list(zip(edges[::2], edges[1::2]))


def lead_off_segments(x, fs):
    """Segments (start, end) where the signal is missing or perfectly constant."""
    bad = ~np.isfinite(x)
    same = np.zeros(x.size, dtype=bool)
    for a, b in _runs(np.diff(np.where(bad, 0.0, x)) == 0):
        if b - a >= LEAD_OFF_S * fs - 1:
            same[a:b + 1] = True
    return [(a, b) for a, b in _runs(bad | same) if b - a >= LEAD_OFF_S * fs - 1]


def analyze(signal, fs, limits=AlarmLimits()):
    """Run the full monitor on one ECG channel (millivolts)."""
    x = validate(signal, fs)
    off = lead_off_segments(x, fs)
    alarms = [Alarm("LEAD_OFF", a / fs + LEAD_OFF_S) for a, _ in off]

    # Analyse each connected segment alone, so a gap never counts as a long RR interval.
    beats, rates = [], []
    bounds = [0] + [i for seg in off for i in seg] + [x.size]
    for start, end in zip(bounds[::2], bounds[1::2]):
        if end - start < 2 * fs:
            continue
        part = x[start:end]
        good = np.isfinite(part)
        if not good.all():                    # bridge dropouts shorter than LEAD_OFF_S
            part = np.interp(np.arange(part.size), np.flatnonzero(good), part[good])
        b = detect_qrs(part, fs)
        hr = _heart_rate(b, fs)
        alarms += _rate_alarms(b, hr, fs, start, limits)
        alarms += _asystole_alarms(b, part.size, fs, start, limits)
        beats.append(b + start)
        rates.append(hr)

    alarms.sort(key=lambda a: a.time_s)
    return MonitorResult(np.concatenate(beats) if beats else np.array([], dtype=int),
                         np.concatenate(rates) if rates else np.array([]), alarms)


def _heart_rate(beats, fs):
    hr = np.full(len(beats), np.nan)
    for i in range(2, len(beats)):
        hr[i] = 60 * fs / np.mean(np.diff(beats[max(0, i - HR_BEATS):i + 1]))
    return hr


def _rate_alarms(beats, hr, fs, start, limits):
    alarms, active = [], None
    for b, rate in zip(beats, hr):
        kind = ("BRADYCARDIA" if rate < limits.low_bpm else
                "TACHYCARDIA" if rate > limits.high_bpm else None)
        if kind and kind != active:
            alarms.append(Alarm(kind, (b + start) / fs))
        active = kind
    return alarms


def _asystole_alarms(beats, size, fs, start, limits):
    marks = np.r_[0, beats, size]
    return [Alarm("ASYSTOLE", (a + start) / fs + limits.asystole_s)
            for a, b in zip(marks[:-1], marks[1:]) if b - a > limits.asystole_s * fs]
