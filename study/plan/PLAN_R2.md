# CP4, plan R2: longer time horizons for every tree

Written by the repair step on 2026-12-24 (time of the hash: PLAN_HASH.txt), before any run named here, after a last reading of our text (a file of ours, finding a last reading of our text). PLAN.md, PLAN_ADDENDUM_S.md and PLAN_R1.md stay as they were hashed.

**Why.** The insertion of every tree minimizes a cost over a time horizon. The horizons tried on the training day were 0, 1/32, 1/16, 1/8 and 1/4 of the report interval. The best tree without cores, the shortest side with our weight, took the last of them at 15 and at 30 minutes, so a longer one may suit it better, and the ratio in the abstract may be too good for our tree.
**What had been seen.** All results of CP4-S1, S2b, S3, R1 and R1t. No page count for a horizon above 1/4 on a real track exists. Rehearsals on invented tracks only showed that the program runs.

## 1. Runs (8 processes, no times are measured)
CP4-R2_horizon, `python3 -B horizon.py --part ships --minutes 17`, holds points 1 and 2 and is the one that the manuscript waits for. CP4-R2b_horizon_aircraft, `python3 -B horizon.py --part aircraft --minutes 12`, holds point 3; there every choice so far lies inside the old grid, so the manuscript does not wait for it.
1. *Training day* (20 July 2024), as in the hashed plan: the same stream, zones, seeds and both questions together. Horizons 0, 1/32, 1/16, 1/8, 1/4 **and 1/2, 1 and 2** of the interval for all six trees at 5, 15, 30 and 60 minutes, and for both corner-point trees (with both sides of the zone in their cost, as in PLAN_R1) at 15, 30 and 60 minutes. The 180 old settings must give the stored pages.
2. *Test days.* A tree takes the setting with the fewest pages on the training day, as before. Every tree whose choice changes, ours too, runs its eight test days again at that interval; at 30 minutes also the 99 percent boxes and the queries ahead (and our variants, if our tree changes); at 5 minutes also the control at one minute, with the same share of the interval; at 15 minutes also the eight days laid over one another. Two unchanged trees run beside them; their pages and answers must equal the stored rows one by one, otherwise nothing of the run is used before the reason is found.
3. *Aircraft* at 15 minutes: the training day with all horizons for all eight trees; only if a longer one is chosen there, the four test days for all eight trees. The phases of the reports are another draw than in CP4-S2b (see PLAN_HASH.txt), so these rows are compared only with one another.

## 2. How the manuscript changes, fixed now
- **No choice changes:** the numbers stay; 6.1 says that horizons up to twice the interval were tried.
- **A choice changes:** the rows with the new setting replace the old ones of that tree and interval everywhere (tables, figures, text, supplement), whether the tree gets better or worse on the test days. The best tree without cores is chosen again by the rule of analyse.py (fewest mean pages for certain answers over the test days). **The headline ratio is whatever comes out.**
- **Words of the abstract, Section 7 and the conclusion** for ships follow the mean r of the ratios *our tree / best tree without cores* at 15, 30 and 60 minutes: up to 0.71 "about a third fewer"; 0.71 to 0.78 "about a quarter fewer"; 0.78 to 0.85 "about a fifth fewer"; above that the abstract says that the gain against this rival is small. The words may become weaker, never stronger than now. The words for aircraft change in the same way.
- **Limits of the plan:** H1 (at most 0.75 at 15, 30 and 60 minutes), H2, H3 and H6 are judged again with the new rows; a limit that is now missed is named in the text like the two others.
- **Rule R1** (does the weighted insertion stay the method, against the plain core and against the corner points) is judged again on the training day. If it fails, the table of PLAN_R1.md decides, and it is reported at once.
- **The end of the new grid:** if a tree takes two intervals, the manuscript says so in one clause.
- **Times** (microseconds, CP4-R1t) are not measured again. If the horizon of a timed tree changes at 15 minutes, the text says that its times belong to the earlier horizon.
- **If the run is not back when the final build has to stand:** the manuscript says in one clause that the grid ended at a quarter of the interval and that the shortest side took this end at 15 and 30 minutes.
Every result is reported, whatever it shows. A part counts only if all its days are there.
