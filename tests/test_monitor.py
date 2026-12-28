import numpy as np
import pytest

from ecg_monitor import AlarmLimits, analyze
from ecg_monitor.synthetic import ecg_from_beats, make_ecg, muscle_noise

FS = 360


def rate_change(first_bpm, second_bpm, change=20.0, duration=50.0):
    a = np.arange(0.5, change, 60 / first_bpm)
    b = np.arange(a[-1] + 60 / second_bpm, duration - 0.4, 60 / second_bpm)
    return ecg_from_beats(np.r_[a, b], duration, FS), a[-1]


@pytest.mark.req("REQ-06")
@pytest.mark.parametrize("bpm, kind", [(40, "BRADYCARDIA"), (45, "BRADYCARDIA"),
                                       (130, "TACHYCARDIA"), (180, "TACHYCARDIA")])
def test_rate_alarm_within_10_s_of_onset(bpm, kind):
    x, onset = rate_change(75, bpm)
    alarms = analyze(x, FS).alarms
    assert [a.kind for a in alarms] == [kind]
    assert onset < alarms[0].time_s <= onset + 10


@pytest.mark.req("REQ-06")
@pytest.mark.parametrize("bpm", [55, 75, 100, 115])
def test_no_false_alarm_at_normal_rates(bpm):
    x, _ = make_ecg(bpm, 120)
    assert analyze(x + muscle_noise(x.size, 0.05), FS).alarms == []


@pytest.mark.req("REQ-06")
def test_alarm_is_raised_again_after_recovery():
    times = np.r_[np.arange(0.5, 15, 0.4), np.arange(15.5, 35, 0.8), np.arange(35.5, 50, 0.4)]
    alarms = analyze(ecg_from_beats(times, 51, FS), FS).alarms
    assert [a.kind for a in alarms] == ["TACHYCARDIA", "TACHYCARDIA"]


@pytest.mark.req("REQ-06")
def test_custom_limits():
    x, _ = make_ecg(75, 30)
    assert analyze(x, FS, AlarmLimits(low_bpm=80)).kinds() == {"BRADYCARDIA"}


@pytest.mark.req("REQ-07")
@pytest.mark.parametrize("noise_mv", [0.002, 0.01, 0.02])
def test_asystole_alarm_time(noise_mv):
    times = np.arange(0.5, 15, 0.8)
    x = ecg_from_beats(times, 30, FS) + muscle_noise(30 * FS, noise_mv, seed=3)
    alarms = analyze(x, FS).alarms
    assert [a.kind for a in alarms] == ["ASYSTOLE"]
    assert alarms[0].time_s == pytest.approx(times[-1] + 4.0, abs=0.1)


@pytest.mark.req("REQ-07")
def test_asystole_from_the_start():
    alarms = analyze(muscle_noise(20 * FS, 0.01), FS).alarms
    assert [(a.kind, a.time_s) for a in alarms] == [("ASYSTOLE", 4.0)]


@pytest.mark.req("REQ-07")
@pytest.mark.parametrize("pause_s, alarm", [(2.5, False), (3.8, False), (4.2, True), (6.0, True)])
def test_pause_around_the_asystole_limit(pause_s, alarm):
    before = np.arange(0.5, 15, 0.8)
    times = np.r_[before, np.arange(before[-1] + pause_s, 34, 0.8)]
    x = ecg_from_beats(times, 35, FS) + muscle_noise(35 * FS, 0.01)
    assert ("ASYSTOLE" in analyze(x, FS).kinds()) == alarm


@pytest.mark.req("REQ-08")
@pytest.mark.parametrize("value", [np.nan, 0.0, 5.0])
def test_lead_off_is_not_reported_as_asystole(value):
    x, times = make_ecg(75, 60)
    x += muscle_noise(x.size, 0.01)
    x[20 * FS:35 * FS] = value
    result = analyze(x, FS)
    assert [a.kind for a in result.alarms] == ["LEAD_OFF"]
    assert result.alarms[0].time_s == pytest.approx(21.0, abs=0.01)
    after = np.sum(result.beats > 35 * FS)
    assert abs(after - np.sum(times > 35)) <= 1


@pytest.mark.req("REQ-08")
def test_lead_never_connected():
    result = analyze(np.zeros(20 * FS), FS)
    assert result.kinds() == {"LEAD_OFF"}
    assert len(result.beats) == 0


@pytest.mark.req("REQ-08")
def test_short_dropout_is_bridged():
    x, times = make_ecg(75, 30)
    middle = round((times[10] + 0.45) * FS)
    x[middle:middle + 30] = np.nan
    result = analyze(x + muscle_noise(x.size, 0.01), FS)
    assert result.alarms == []
    assert len(result.beats) == len(times)


@pytest.mark.req("REQ-09")
@pytest.mark.parametrize("limits", [dict(low_bpm=130), dict(low_bpm=0), dict(asystole_s=0)])
def test_bad_alarm_limits_are_rejected(limits):
    with pytest.raises(ValueError, match="alarm limits"):
        AlarmLimits(**limits)
