# Five blinking lights and a slower drive

*Pilfered Parrot · Field notes 01 · December 31, 2026*

We were timing a drive through a stand of trees in our game. In a separate Chrome window, two green lights pulsed to show who was working. Three dots bounced while a reply was in progress.

We wondered whether the window was affecting the drive. So we left the window open, kept its contents in place and switched off those five CSS animations.

**With the lights steady, the game used 0.695 ms less GPU time per frame** on our test route. The indicators still told us who was working.

![Pulsing minus steady GPU time for 45 successive ten-metre sections. Forty-three bars are above zero. The two negative bars start at 120 and 170 metres.](drive.svg)

## Why we kept the window open

Our first comparison involved two different screens. The animated Work screen cost the game 0.553 ms per frame relative to a static Home screen. That comparison changed the whole page. What if Work was simply the more expensive layout?

We tried a CSS override on Work itself. With the indicators steady, Work actually measured 0.142 ms **below** Home. That small difference could be run order or noise. But it explains why switching pages gave us a different estimate. For the comparison we cared about, we could leave the layout alone.

| Chrome view | Mean of section medians, game GPU time |
|---|---:|
| Work, five pulsing indicators | 18.539 ms |
| Work, same indicators steady | 17.844 ms |
| Home, static reference | 17.986 ms |

The path tracer accounted for 0.633 ms of the 0.695 ms difference. These are game timings. We cannot tell from them how much GPU time Chrome spent drawing dots, or how much of the difference came from scheduling or compositing.

## Two orders, same direction

We ran a path-traced Godot drive and a hardware-accelerated Chrome window on one RTX 5070 Ti under a private 60 Hz Sway compositor. The game used a 1920 × 1080 viewport, 0.667 internal render scale, two bounces and fixed weather. The browser showed simulated work. We kept the slow color-changing background off throughout.

Each run began with one discarded warm-up lap. We then drove six laps. Home stayed at the ends as a reference. We reversed the order of the four Work laps for the second run.

| Run | Scored laps in order | Pulsing minus steady |
|---|---|---:|
| 1 | Home · pulse · steady · steady · pulse · Home | +0.635 ms |
| 2 | Home · steady · pulse · pulse · steady · Home | +0.755 ms |

A separate measure tells us how often the engine went more than 33⅓ ms between pre-draw events. It happened **296 times in 3,825 intervals** with pulses (7.74%) and **169 times in 3,936** with steady lights (4.29%). Above 40 ms each condition had just one interval. We did not measure when frames reached a physical display.

## Replay the analysis

Download this folder and run these commands from inside it with Python 3.10 or newer. Both use only the standard library. The first prints the results and the second regenerates the chart. Run `python3 test_replay.py` to check the results.

```sh
python3 replay.py
python3 chart.py
```

[frames.csv](frames.csv) contains 13,989 rows from the twelve scored laps. Each row gives the run, lap, mode, position relative to the scored start in metres, pre-draw interval, total GPU time and path tracer time. All times are in milliseconds. The approach and end of each lap provide context for the alignment check.

- **Matching.** Each row begins a pre-draw interval for matching GPU samples. We kept GPU times only when exactly one profiler sample fell between that pre-draw event (inclusive) and the next (exclusive). The interval column measures time since the previous pre-draw event. Empty cells mean unavailable. The CSV contains the resulting matches, so readers can repeat the analysis from that point.
- **Weighting.** For each lap, [replay.py](replay.py) takes the median GPU time in each 10 m section from 0 up to 450 m. We average those medians across laps of the same kind, then give all 45 sections equal weight. This avoids [giving a faster stretch more votes](../drive-benchmark/). Interval percentages count individual intervals because they answer a different question.
- **Timing uncertainty.** Shifting the position assigned to each GPU sample by up to four frames either way gave differences from +0.683 to +0.730 ms. This range describes sensitivity to alignment. The 45 neighboring sections share the same drives and cannot serve as 45 independent experiments.

## Try it on your own setup

Keep the same browser page visible. Add a temporary style rule targeting just the animated indicators, for example `.status-dot { animation: none !important; }`. Check that the lights stay readable and the animation count drops. Replay a fixed workload in both orders. Then try a pair with no change at all to see how far the timings move on their own.

Our updated interface pauses the pulses during tracked GPU work and keeps a visible **Running** label. We tested the two groups of dots together on one machine. Other compositors, refresh rates and games may give different answers. The replay covers the analysis only. The game and studio interface are separate projects.

[MIT license](../LICENSE) · If this helps you catch a misleading benchmark, [help fund our next experiment on Patreon](https://www.patreon.com/c/PilferedParrot).
