# Defects found during verification

### D-01: false beats in the first seconds of a noisy signal
- **Found by:** `test_noise` (REQ-04), 45 and 75 bpm with 0.15 mV rms muscle noise. At 45 bpm, 14 false beats in 60 s, PPV 76% instead of at least 99%.
- **Cause:** the starting signal level was the median of the first peaks. In a noisy signal most of those peaks are noise, so the detector took the noise level for the beat level.
- **Fix:** start from half of the largest peak in the first three seconds.
- **Verified by:** `test_noise`, `test_no_false_beats_at_start_up_in_muscle_noise`.

### D-02: false beat in the first 30 ms of the record
- **Found by:** 300 noisy recordings (three heart rates, 100 noise seeds each) run after the D-01 fix; 28 false beats in total, all but one at the very start.
- **Cause:** the band-pass filter has no real data beyond the ends of the record, and the noise at the edge looked like a beat.
- **Fix:** a beat within 50 ms of the start or end of the record is not judged.
- **Verified by:** `test_no_false_beats_at_start_up_in_muscle_noise` (150 recordings, no false beats).

### T-01: gap in the tests, asystole time limit
- **Found by:** the mutation check. Doubling the asystole limit from 4 s to 8 s did not fail any test, because the only tested pause was 15 s long.
- **Fix:** `test_pause_around_the_asystole_limit` tests pauses of 2.5, 3.8, 4.2 and 6 s.
