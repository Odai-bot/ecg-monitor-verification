"""Score the detector against cardiologist annotations in the MIT-BIH Arrhythmia Database.

Downloads the records once (about 85 MB) from PhysioNet's public S3 bucket into data/mitdb.
Follows the usual reporting convention: the four paced records are left out, the first five
minutes of each record are not scored, the match window is 150 ms, and ventricular flutter
episodes (which have no separate beats) are excluded.
"""
import argparse
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import wfdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ecg_monitor import detect_qrs  # noqa: E402
from ecg_monitor.scoring import Score, score_beats  # noqa: E402

URL = "https://physionet-open.s3.amazonaws.com/mitdb/1.0.0/"
DATA = ROOT / "data" / "mitdb"
RECORDS = ("100 101 103 105 106 108 109 111 112 113 114 115 116 117 118 119 121 122 123 124 "
           "200 201 202 203 205 207 208 209 210 212 213 214 215 219 220 221 222 223 228 230 "
           "231 232 233 234").split()          # 44 records, without paced 102 104 107 217
BEATS = set("NLRBAaJSVrFejnE/fQ?")
SKIP_S, WINDOW_S = 300, 0.150


def fetch(record):
    DATA.mkdir(parents=True, exist_ok=True)
    for ext in ("hea", "dat", "atr"):
        path = DATA / f"{record}.{ext}"
        if not path.exists():
            part = path.with_suffix(path.suffix + ".part")
            urllib.request.urlretrieve(URL + path.name, part)
            part.replace(path)


def evaluate(record):
    rec = wfdb.read_record(DATA / record, layout="uniform")
    ann = wfdb.read_annotations(DATA / record, annotator="atr")
    fs = rec.metadata.fs
    ref = np.array([s for s, c in zip(ann.sample, ann.symbol) if c in BEATS])
    det = detect_qrs(rec.signals.values[:, 0], fs)

    starts = [s for s, c in zip(ann.sample, ann.symbol) if c == "["]
    ends = [s for s, c in zip(ann.sample, ann.symbol) if c == "]"]
    excluded = [(0, SKIP_S * fs)] + list(zip(starts, ends))

    def keep(samples):
        mask = np.ones(len(samples), dtype=bool)
        for a, b in excluded:
            mask &= (samples < a) | (samples > b)
        return samples[mask]

    return score_beats(keep(ref), keep(det), WINDOW_S * fs)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--min-sensitivity", type=float, default=0.99)
    p.add_argument("--min-ppv", type=float, default=0.99)
    p.add_argument("--output", type=Path, help="also write the table as Markdown")
    args = p.parse_args()

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(fetch, RECORDS))
    scores = {r: evaluate(r) for r in RECORDS}
    total = sum(scores.values(), Score(0, 0, 0))
    ok = total.sensitivity >= args.min_sensitivity and total.ppv >= args.min_ppv

    rows = [f"| {n} | {s.tp + s.fn} | {s.fn} | {s.fp} | {s.sensitivity:.2%} | {s.ppv:.2%} |"
            for n, s in [*scores.items(), ("**All**", total)]]
    table = "\n".join(["| Record | Beats | Missed | False | Sensitivity | PPV |",
                       "|---|---|---|---|---|---|", *rows])
    verdict = (f"REQ-10 {'PASS' if ok else 'FAIL'}: sensitivity {total.sensitivity:.2%} "
               f"(min {args.min_sensitivity:.0%}), PPV {total.ppv:.2%} (min {args.min_ppv:.0%})")
    print(table, verdict, sep="\n\n")
    if args.output:
        args.output.write_text(f"# MIT-BIH results\n\n{verdict}\n\n{table}\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
