"""Read the five-light experiment. Requires only Python 3.10+."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median


def load(path):
    laps = defaultdict(list)
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = int(row["run"]), int(row["lap"]), row["mode"]
            laps[key].append(tuple(float(row[k]) if row[k] else None for k in
                                   ("distance_m", "interval_ms", "gpu_ms", "path_ms")))
    for run, order in enumerate(("hpssph", "hsppsh"), 1):
        modes = "".join(k[2][0] for k in sorted(laps) if k[0] == run)
        if modes != order:
            raise ValueError(f"Unexpected lap order in run {run}")
    return laps


def profile(rows, shift=0, field=2):
    """Median time per 10 m. Shift changes only the frame used for position."""
    cells = [[] for _ in range(45)]
    for i, sample in enumerate(rows):
        if sample[field] is None or not 0 <= i + shift < len(rows):
            continue
        pos = rows[i + shift][0]
        if 0 <= pos < 450:
            cells[int(pos // 10)].append(sample[field])
    if min(map(len, cells)) < 5:
        raise ValueError("Insufficient samples in a 10 m section")
    return list(map(median, cells))


def difference(laps, run=None, shift=0, field=2):
    def average(mode):
        curves = [profile(rows, shift, field) for (r, _, m), rows in laps.items()
                  if m == mode and run in (None, r)]
        return list(map(mean, zip(*curves, strict=True)))
    return [a - b for a, b in zip(average("pulse"), average("steady"), strict=True)]


def tail(laps, mode):
    intervals = [dt for (_, _, m), rows in laps.items() if m == mode
                 for pos, dt, *_ in rows if 0 <= pos < 450 and dt is not None]
    return sum(t > 1000 / 30 for t in intervals), sum(t > 40 for t in intervals), len(intervals)


if __name__ == "__main__":
    laps = load(Path(__file__).with_name("frames.csv"))
    for run in (1, 2, None):
        d = difference(laps, run)
        print(f'Run {run or "combined"}   pulse minus steady   {mean(d):+.4f} ms   '
              f'{sum(x > 0 for x in d)}/45 sections positive')
    for mode in ("pulse", "steady"):
        slow, over40, n = tail(laps, mode)
        print(f"{mode:6}   above 33⅓ ms   {slow}/{n} ({slow/n:.2%})   above 40 ms   {over40}/{n}")
    print(f"Path tracer   {mean(difference(laps, field=3)):+.4f} ms")
    offsets = [mean(difference(laps, shift=i)) for i in range(-4, 5)]
    print(f"Position sensitivity   {min(offsets):+.4f} to {max(offsets):+.4f} ms")
