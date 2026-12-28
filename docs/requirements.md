# Requirements

Project requirements for the ECG monitor. They are written for this learning project and are
not a statement of compliance with any medical-device standard.

| ID | Requirement |
|---|---|
| REQ-01 | On a clean ECG, every beat is detected with no false beats, from 30 to 200 bpm. |
| REQ-02 | R peaks are located within 20 ms of their true time. |
| REQ-03 | The displayed heart rate is within 2 bpm or 2% of the true rate, whichever is larger, from 30 to 200 bpm. |
| REQ-04 | Detection keeps sensitivity and PPV of at least 99% with 50/60 Hz mains, baseline wander or muscle noise. |
| REQ-05 | Detection works for inverted leads, for QRS amplitudes of 0.3 to 5 mV, and for sampling rates of 250 to 1000 Hz. |
| REQ-06 | Bradycardia (below 50 bpm) and tachycardia (above 120 bpm) are alarmed within 10 s of onset; rates of 55 to 115 bpm raise no alarm. |
| REQ-07 | Asystole is alarmed 4 s after the last beat (up to 0.1 s tolerance), also with low noise on the line; a pause of 3.8 s or less is not alarmed. |
| REQ-08 | A missing or constant signal for 1 s raises LEAD_OFF, and never ASYSTOLE or a rate alarm; monitoring resumes after reconnection. |
| REQ-09 | Invalid input (short, wrong shape, low sampling rate, bad alarm limits) is rejected with a clear error. |
| REQ-10 | On the MIT-BIH Arrhythmia Database (44 records), sensitivity and PPV are each at least 99%. |
