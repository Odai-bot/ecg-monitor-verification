# ECG Monitor: Algorithm and Verification in Python

![tests](https://github.com/Odai-bot/ecg-monitor-verification/actions/workflows/tests.yml/badge.svg)

A small ECG monitoring algorithm (heartbeat detection, heart rate, alarms, lead-off) and, mainly,
the **verification around it**: written requirements, automated tests traced to them, a run on
real patient recordings, a defect log, and a check that the tests really catch bugs.

> Learning project. Not a medical device, and not for clinical use.

![demo](docs/demo.png)

## Results

| Check | Result |
|---|---|
| Real recordings: MIT-BIH Arrhythmia Database, 44 records, 83,978 annotated beats | **99.59% sensitivity, 99.77% PPV** |
| Automated tests | 85 cases, all pass |
| Mutation check | 18 of 18 injected bugs are caught |

## Verification approach

1. **[Requirements](docs/requirements.md).** Ten numbered, measurable requirements, for example
   "asystole is alarmed 4 s after the last beat".
2. **Tests traced to requirements.** Each test names its requirement with `@pytest.mark.req`, and
   the run writes a [traceability report](docs/verification_report.md). A test fails if a
   requirement has no test.
3. **Synthetic ECG with known beat times.** Covers 30 to 200 bpm, mains noise, baseline wander,
   muscle noise, inverted leads, low amplitude, pauses, asystole and a disconnected lead.
4. **Real ECG.** The detector is compared beat by beat with cardiologist annotations
   ([results per record](docs/mitbih_results.md)).
5. **[Defect log](docs/defects.md).** What the tests found, the cause, the fix, and the test that
   now guards it.
6. **Mutation check.** One bug at a time is put into the code, and at least one test must fail.

All of it runs in GitHub Actions on every push.

## Algorithm

```
ECG ─► lead-off check ─► band-pass 5-15 Hz ─► derivative² ─► 150 ms integration
    ─► adaptive thresholds, T-wave rejection, search-back ─► R peaks
    ─► heart rate (last 8 intervals) ─► BRADYCARDIA / TACHYCARDIA / ASYSTOLE alarms
```

The detector follows Pan and Tompkins (1985). It works on a recorded signal, not sample by sample.

## Run it

```bash
pip install -r requirements.txt
pytest --vv-report=docs/verification_report.md   # tests + traceability report
python tools/evaluate_mitbih.py                  # downloads about 85 MB once
python tools/mutation_check.py
```

```python
from ecg_monitor import analyze
from ecg_monitor.synthetic import make_ecg

signal, true_beats = make_ecg(bpm=140, duration=30, fs=360)
print(analyze(signal, fs=360).alarms)            # one TACHYCARDIA alarm
```

## Known limits

- Weakest records: 108 (PPV 93%, noisy with tall P waves) and 201, 203, 114 (sensitivity 96-98%).
- One channel only. Ventricular fibrillation is not detected, and flutter episodes are not scored.
- The first five minutes of each record and the four paced records are not scored, as is usual for
  this database.

## Data

MIT-BIH Arrhythmia Database, Moody GB, Mark RG, *IEEE Eng in Med and Biol* 20(3):45-50 (2001),
from [PhysioNet](https://physionet.org/content/mitdb/1.0.0/) (ODC-By 1.0). It is downloaded, not
stored in this repository.

## How it was built

This project was built with an AI coding assistant (Claude Code).
