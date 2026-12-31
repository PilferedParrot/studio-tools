# When a faster drive looks slower

Open [the example](index.html) in any current browser. It runs offline. Every timing, scene and speed change here is synthetic. This example demonstrates two ways to misread a benchmark. It makes no claim about a particular game or graphics card.

## How to reproduce the reversal

A car moves at 60 km/h over five 10 m sections. It spends 600 ms on each. GPU time measures the rendering work. Elapsed time determines how many frames the run produces.

| Stretch | Original GPU / elapsed ms | Changed GPU / elapsed ms | Original / changed frame counts |
|---|---:|---:|---:|
| Open, 20 m | 10 / 12 | 9 / 12 | 100 / 100 |
| Woods, 30 m | 22 / 24 | 14 / 15 | 75 / 120 |

The median GPU time across drawn frames rises from 10 to 14 ms. But the mean of five equal-distance medians falls from 17.2 to 12 ms. Elapsed time per drawn frame falls from 3000/175 to 3000/220 ms, a saving of 3.506 ms. The choice depends on whether you care about sampled frames, matched places, or total throughput.

The browser toggles the strip widths to reveal which scenes contribute more frames. The numbers below the strips always show both summaries. Run `python3 distance.py` and `python3 test_distance.py -v` with standard Python for the calculations and five checks. One check compresses the whole drive into a single 10 m bin. The reversal returns. Reducing the bin width to 2 m recovers the expected result. Inspect sample counts and try more than one width.

## How to test run order

For lap index i starting at zero, each time is 22 ms plus the selected drift (0.12i − 0.06i² ms), minus 4 ms from the selected speed jump onward, minus any real B saving. The estimate is the mean of the four A laps minus the mean of the four B laps. The error subtracts the known saving.

- Start with the final lap 4 ms faster. The estimate is +1 ms although A and B are identical. Reverse the labels and the estimate is −1 ms.
- Set the jump to Never and enable smooth drift. The first two orders cancel it. Under ABBABAAB, A occupies zero-based positions 0, 3, 5, 6 and B occupies 1, 2, 4, 7. Both sums are 14. Both sums of squares are 70.
- Switch to AAAABBBB and try the same drift. Now the later four laps get the full benefit of the trend.

For an actual drive, verify the renderer setting and camera, record a separate warm-up, keep matched road coverage, and look for changes within a lap. A run with both labels on the same setting can expose a false improvement. Repeat that check under more than one launch condition. A stable control in one launch says little about a jump in another.

These synthetic examples illustrate sampling and drift. They do not estimate how often either occurs in practice.

By Pilfered Parrot · [MIT License](LICENSE)

## Support the work

If this helped you catch a misleading result, you can help fund our next experiment. [Support Pilfered Parrot on Patreon](https://www.patreon.com/c/PilferedParrot).
