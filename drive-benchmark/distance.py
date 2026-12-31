"""A small road benchmark example, using only Python's standard library."""
from statistics import median, mean
from math import isfinite
import re


def check_render(log, expected):
    lines = [s for s in log.splitlines() if s.startswith("world appearance: path tracing on,")]
    if len(lines) != 1:
        raise ValueError("expected one path-tracing startup record")
    match = re.match(r"world appearance: path tracing on, (\d+) bounces?,", lines[0])
    if not match or int(match[1]) != expected:
        raise ValueError(f"expected {expected} bounces, got {lines[0]!r}")
    return lines[0]


def sections(samples, start, end, width=10, reduce=median):
    """Input is (metres, milliseconds), ordered by distance. Use 0.1 m precision."""
    if width <= 0 or end <= start or (end - start) % width:
        raise ValueError("expected complete, equal sections")
    groups = [[] for _ in range((end - start) // width)]
    prev = None
    for metres, ms in samples:
        dm = round(metres * 10)
        if prev is not None and dm < prev:
            raise ValueError("drive reversed")
        prev = dm
        if start*10 <= dm < end*10:
            if not isfinite(ms) or ms <= 0:
                raise ValueError("invalid time")
            groups[(dm - start*10) // (width*10)].append(ms)
    if not all(groups):
        raise ValueError("incomplete road coverage")
    return [reduce(g) for g in groups]


def generated(on):
    # At 60 km/h each 10 m takes 600 ms. Keep the simulation speed fixed.
    for i in range(5):
        if i < 2:
            gpu, frame = (9, 12) if on else (10, 12)
        else:
            gpu, frame = (14, 15) if on else (22, 24)
        for elapsed in range(0, 600, frame):
            yield i * 10 + elapsed / 60, gpu


def sensitivity(off, on, start, end, width=10):
    runs = [list(off), list(on)]
    pooled = [median(t for x,t in r if start*10 <= round(x*10) < end*10) for r in runs]
    bins = [sections(r, start, end, width) for r in runs]
    by_frame = pooled[0] - pooled[1]
    by_distance = mean(a-b for a,b in zip(*bins))
    return by_frame, by_distance, by_frame * by_distance < 0


def demo():
    off, on = (list(generated(x)) for x in (False, True))
    by_frame, by_distance, reversal = sensitivity(off,on,0,50)
    bins = [sections(r, 0, 50) for r in (off, on)]
    print("frames off/on", len(off), len(on))
    print("medians by 10 m off/on", *bins)
    print("off minus on, ms per frame")
    print("whole-drive median difference", by_frame)
    print("equal-distance mean of paired differences", by_distance)
    print("sign reversal", reversal)
    print("whole-drive elapsed ms per frame difference", 3000/len(off)-3000/len(on))


if __name__ == "__main__":
    demo()
