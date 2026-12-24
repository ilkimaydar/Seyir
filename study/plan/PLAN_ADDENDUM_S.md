# CP4, addendum S to PLAN.md: the short set of runs

Written by the design step on 2026-12-24 before any of these runs. PLAN.md stays as it was hashed on 2026-12-24T03:40:33Z; its long runs CP-4_20 to CP-4_25 stay in the queue. Order 3 of the owner asks for runs that end early, so that the manuscript can be filled.

**What had been seen.** Of the test days nothing. One probe (CP4-S0) read the training day 20 July 2024 for ships (22,668 objects, 82 s) and the first 1,437 aircraft files of the same day. It measured how long the steps take and printed a growth curve of that day. No page count of a test day exists.

## 1. Runs
| Name | Limit | Content, in this order |
|---|---|---|
| CP4-S1 | 26 min | Ships. Growth curves from both training days; coverage and answers against the true tracks on the eight test days; tuning on 20 July; main test on the eight test days at 30, 60, 15, and 5 minutes between reports. Then at 30 minutes the variants, the public tree, boxes that hold 99 percent, one report a minute, questions about the next 5 and 15 minutes. |
| CP4-S2 | 20 min | Aircraft. One training day (20 July 2024: growth curve and tuning), then the test days 10 April, 10 October, 10 January, 10 July 2024, one after the other, at 15 and 5 minutes. |
| CP4-S3 | 14 min | Ships, times in memory, alone on its machine: 1, 4, 8, and 2 test days laid over one another, one report every 15 minutes, 30 minutes of stream, three passes. |

Programs: those of PLAN.md (same engine, same settings, same tuning, same seeds). New is only `short.py`, which orders the steps and stops at the limit, and two options in `experiment.py` (a list of methods, an earlier end). `orjson` reads the trace files instead of `json`.

## 2. What is smaller than in the plan
- One report a minute: the first four test days, the first half of the three hours, and four trees only (rectangle and core with their two insertions each). The trees are not tuned for this stream; each takes the share of the interval as its horizon that was best for it at 5 minutes.
- Boxes of 99 percent: at 30 minutes only. Questions about the next minutes: at 30 instead of 15 minutes.
- Aircraft: one training day instead of two, no run at one minute, two to four test days.
- Times: at most eight days laid over one another instead of 32; seven methods.

## 3. When a run is cut
A run stops at its limit. Only days on which all methods have finished count (`analyse.py`, function `whole_days`); they are taken as they come, in the order of the list. A part with fewer than four ship days or two aircraft days is not reported. This rule does not look at any result.

## 4. Which outcomes the short set can decide
| | In the short set | If it fails, the manuscript prints |
|---|---|---|
| H1, H1r | decided at 15, 30, and 60 minutes, as in the plan | "from half an hour on", "from an hour on", or, if it fails everywhere, the measured ratio in words in abstract and conclusion, with the sentence that we had expected more |
| H2 | decided at 5, 15, 30, 60 minutes (and at one minute if that part ends) | the price in the abstract, in words |
| H3 | decided only if the part with one report a minute ends on four days; otherwise the manuscript speaks of the range from 5 to 60 minutes and makes no claim about denser reports | the figure without the sentence that rare reports are the reason |
| H4 | decided at 5, 15, 30, 60 minutes | the measured share beside the word "certain" |
| H5 | decided at 4 and 8 days laid over one another (the plan: 4, 16, 32) with the same limits | "fewer pages, but not less time in memory" |
| H6 | decided for the days that ended; the values of the single days are printed, the interval comes from the quarters of an hour within the days | aircraft as the case in which the core does not reach the limit |
| R1 | decided as in the plan, on the training day | -- |

Limits, statistics, and rules 1 to 4 of PLAN.md hold unchanged. With fewer than four days, days are not resampled.

## 5. Short and long
If the long runs end later, they replace the short ones where they are the better evidence (more days, more ships at a time); both are kept, and the manuscript says which one it prints.
