"""Check the tests themselves: put one bug at a time into the code and expect a failing test."""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MUTANTS = [  # (name, file, original text, buggy text)
    ("no T-wave rejection", "detector.py", "and not is_t_wave", ""),
    ("no search-back", "detector.py", "if missed:", "if False:"),
    ("threshold too high", "detector.py", "threshold = noise_level + 0.25 *",
     "threshold = noise_level + 0.9 *"),
    ("start-up level from the median (D-01)", "detector.py", "0.5 * max(learn), 0.0",
     "float(np.median(learn)), 0.0"),
    ("wrong filter band", "detector.py", "low=5.0, high=15.0", "low=0.5, high=60.0"),
    ("beats accepted at the record edge (D-02)", "detector.py", "EDGE_S = 0.05 ", "EDGE_S = 0.0 "),
    ("positive peaks only", "detector.py", "np.argmax(np.abs(filtered[lo:p + half + 1]))",
     "np.argmax(filtered[lo:p + half + 1])"),
    ("time shift of 30 ms", "detector.py", "return np.array(beats, dtype=int)",
     "return np.array(beats, dtype=int) + round(0.03 * fs)"),
    ("refractory period too long", "detector.py", "REFRACTORY_S = 0.20", "REFRACTORY_S = 0.40"),
    ("heart rate off by one interval", "monitor.py", "np.mean(np.diff(beats[max(0, i - HR_BEATS):i + 1]))",
     "((beats[i] - beats[max(0, i - HR_BEATS)]) / HR_BEATS)"),
    ("heart rate reacts too slowly", "monitor.py", "HR_BEATS = 8 ", "HR_BEATS = 30 "),
    ("brady and tachy swapped", "monitor.py", '"BRADYCARDIA" if rate <', '"BRADYCARDIA" if rate >'),
    ("alarm never re-arms", "monitor.py", "        active = kind", "        active = kind or active"),
    ("asystole after last beat missed", "monitor.py", "np.r_[0, beats, size]", "np.r_[0, beats]"),
    ("asystole limit doubled", "monitor.py", "if b - a > limits.asystole_s * fs",
     "if b - a > 2 * limits.asystole_s * fs"),
    ("lead-off ignores constant signal", "monitor.py", "_runs(bad | same)", "_runs(bad)"),
    ("lead-off ignores missing samples", "monitor.py", "bad = ~np.isfinite(x)",
     "bad = np.zeros(x.size, dtype=bool)"),
    ("limits not validated", "monitor.py", "if not 0 < self.low_bpm < self.high_bpm or",
     "if False and"),
]


def caught(mutant):
    _, name, old, new = mutant
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns("data", ".git", "__pycache__",
                                                                  ".pytest_cache", ".venv"))
        path = work / "ecg_monitor" / name
        text = path.read_text(encoding="utf-8")
        if old not in text:
            raise SystemExit(f"mutant is out of date, text not found in {name}: {old}")
        path.write_text(text.replace(old, new), encoding="utf-8")
        run = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q"], cwd=work,
                             capture_output=True, text=True)
        if run.returncode not in (0, 1):      # 1 = tests failed, others = pytest itself broke
            raise SystemExit(run.stdout + run.stderr)
        return run.returncode == 1


def main():
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        results = list(pool.map(caught, MUTANTS))
    for mutant, ok in zip(MUTANTS, results):
        print(f"{'caught  ' if ok else 'SURVIVED'}  {mutant[0]}")
    print(f"\n{sum(results)}/{len(results)} injected bugs caught")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
