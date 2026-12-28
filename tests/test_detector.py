import numpy as np
import pytest

from ecg_monitor import analyze, detect_qrs
from ecg_monitor.scoring import score_beats
from ecg_monitor.synthetic import (baseline_wander, ecg_from_beats, mains, make_ecg,
                                   muscle_noise)

FS = 360
RATES = [30, 40, 60, 75, 100, 150, 180, 200]


def score(x, times, fs=FS, tolerance_s=0.020):
    return score_beats(np.round(times * fs), detect_qrs(x, fs), tolerance_s * fs)


@pytest.mark.req("REQ-01")
@pytest.mark.req("REQ-02")
@pytest.mark.parametrize("bpm", RATES)
def test_clean_ecg_every_beat_within_20_ms(bpm):
    x, times = make_ecg(bpm, 60)
    s = score(x, times)
    assert (s.fn, s.fp) == (0, 0)


@pytest.mark.req("REQ-01")
def test_tall_t_waves_are_not_counted_as_beats():
    x, times = make_ecg(70, 60)
    t = np.arange(x.size) / FS
    for r in times:
        x += 0.8 * np.exp(-0.5 * ((t - r - 0.26) / 0.035) ** 2)
    s = score(x, times)
    assert (s.fn, s.fp) == (0, 0)


@pytest.mark.req("REQ-01")
def test_small_beat_is_recovered_by_search_back():
    times = np.arange(0.5, 29.5, 0.8)
    small = 20
    x = ecg_from_beats(np.delete(times, small), 30, FS)
    x += ecg_from_beats([times[small]], 30, FS, amplitude=0.42)
    s = score(x, times)
    assert (s.fn, s.fp) == (0, 0)


@pytest.mark.req("REQ-01")
def test_irregular_rhythm():
    rr = np.random.default_rng(1).uniform(0.45, 1.3, 60)
    times = 0.5 + np.cumsum(rr)
    s = score(ecg_from_beats(times, times[-1] + 1, FS), times)
    assert (s.fn, s.fp) == (0, 0)


@pytest.mark.req("REQ-03")
@pytest.mark.parametrize("bpm", RATES)
def test_heart_rate_accuracy(bpm):
    x, _ = make_ecg(bpm, 60)
    hr = analyze(x, FS).heart_rate
    assert np.isnan(hr[:2]).all()             # not shown before two intervals are known
    assert np.max(np.abs(hr[2:] - bpm)) <= max(2, 0.02 * bpm)


@pytest.mark.req("REQ-04")
@pytest.mark.parametrize("bpm", [45, 75, 160])
@pytest.mark.parametrize("name", ["mains50", "mains60", "wander", "muscle", "all"])
def test_noise(bpm, name):
    x, times = make_ecg(bpm, 60)
    noise = {"mains50": mains(x.size, FS, 50, 0.3), "mains60": mains(x.size, FS, 60, 0.3),
             "wander": baseline_wander(x.size, FS, 0.3, 1.0),
             "muscle": muscle_noise(x.size, 0.15, seed=bpm)}
    x += sum(noise[k] for k in ("mains50", "wander", "muscle")) if name == "all" else noise[name]
    s = score(x, times, tolerance_s=0.050)
    assert s.sensitivity >= 0.99 and s.ppv >= 0.99


@pytest.mark.req("REQ-04")
@pytest.mark.parametrize("bpm", [45, 75, 160])
def test_no_false_beats_at_start_up_in_muscle_noise(bpm):
    """Regression test for defects D-01 and D-02 (docs/defects.md)."""
    clean, times = make_ecg(bpm, 10)
    for seed in range(50):
        s = score(clean + muscle_noise(clean.size, 0.15, seed), times, tolerance_s=0.050)
        assert (s.fn, s.fp) == (0, 0), f"noise seed {seed}"


@pytest.mark.req("REQ-05")
@pytest.mark.parametrize("amplitude", [0.3, 1.0, 5.0, -0.3, -1.0])
def test_amplitude_and_polarity(amplitude):
    x, times = make_ecg(70, 60, amplitude=amplitude)
    s = score(x, times)
    assert (s.fn, s.fp) == (0, 0)


@pytest.mark.req("REQ-05")
@pytest.mark.parametrize("fs", [250, 360, 500, 1000])
def test_sampling_rates(fs):
    x, times = make_ecg(80, 60, fs=fs)
    s = score(x, times, fs)
    assert (s.fn, s.fp) == (0, 0)


@pytest.mark.req("REQ-09")
@pytest.mark.parametrize("signal, fs, message", [
    (np.zeros(100), 360, "2 seconds"),
    (np.zeros((2, 3600)), 360, "one-dimensional"),
    (np.zeros(3600), 50, "sampling rate"),
    (np.zeros(3600), float("nan"), "sampling rate"),
    (np.full(3600, np.nan), 360, "NaN"),
])
def test_invalid_input_is_rejected(signal, fs, message):
    with pytest.raises(ValueError, match=message):
        detect_qrs(signal, fs)
