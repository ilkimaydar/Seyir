# CP4, plan R1: the nearest rival, a TPR-tree over the moving corner points

Written by the writing step on 2026-12-24T15:20Z, before the runs named here, after the report of a blind reader (a file of ours, point H1, run R1; point M1, run R2). PLAN.md and PLAN_ADDENDUM_S.md stay as they were hashed.

**What had been seen.** All results of the short set (CP4-S1, S2b, S3) and the two reports of the blind reader. Of the new rival only a rehearsal on invented tracks (rival.py --mock), which measured that the program runs. No page count of the new rival on a real track exists.

## 1. The rival
Take the lower and the upper side of a box on both axes as one moving point in four dimensions and put these points into a TPR-tree. The rectangle that the tree stores for a page is L-, L+, H-, H+ with their speeds, that is, our outer box and our core. Both kinds of answers are window queries on it. The rival gets our bounds for convex growth (the same 80 bytes, 50 entries per inner page) and the same search, so it differs from our tree in one thing only: **how it groups the boxes.** It chooses the path, splits a page and reinserts by the usual rules of the TPR-tree in four dimensions (integral of the volume over the horizon; distances and sorting on all four axes). Our tree uses the weighted sum of Proposition 2, weight 0.2. *Core, plain* is a third thing: it groups by outer boxes and only carries the core along.
Engine: code/engine/boxes.cpp, kind "corner". All other kinds give the same pages as the engine of the short set (18 methods, 756 rows on one invented stream, equal). Tests: tests/test_corner.py (the stored entry is the smallest rectangle around the four-dimensional points; the split is the best of all cuts, against a second program; answers against brute force).

**Names.** "corner points" (usual insertion) and "corner points, best path" (insertion of the TPR*-tree). As for the other rivals, the printed line takes for each kind of answer the better of the two.
**Settings.** Chosen on 20 July 2024, as for every tree, by the fewest pages for both questions together: five horizons (0, 1/32, 1/16, 1/8, 1/4 of the interval) and, only for this rival, also two sides of the zone in its cost (the usual one of all trees, or zero, which is the plain volume). It thus gets twice as many settings as our tree.

## 2. Runs
| Name | Command | Machine | Content |
|---|---|---|---|
| CP4-R1_corner_points | `python3 -B rival.py pages --minutes 19` | 8 processes, shared | ships, eight test days, at 30, 60 and 15 minutes; eight days laid over one another at 15 minutes (112,418 ships, the stream of the timing run); then aircraft, four days, at 15 minutes |
| CP4-R1t_corner_time | `python3 -B rival.py time --minutes 9` | alone | microseconds per query and update as in CP4-S3, with the rival; all trees measured again in one session |

The tests run beside the first command. Growth curves, settings of the old methods, days, seeds, zones, page size and "no buffer" are those of the short set (stored.json). **Check of sameness:** *rectangle* and *core, weighted* run again. Their pages and answers have to equal the stored rows of CP4-S1, S2b and S3 one by one, and the checksums of the files have to be equal; otherwise no number of the run is used before the reason is found.

## 3. What is read off
1. Pages per query for certain and for possible answers, means over the zones up to 20 km (ships) and 200 km (aircraft): one new line in Table 3.
2. Ratios *core, weighted* / better corner-point tree, for certain (r_c) and for possible answers (r_p), each interval, with 95 percent intervals as in analyse.py (days, then quarters of an hour); counted a second time by recount.py.
3. The same pages for 112,418 ships; pages touched per update; microseconds from the second run.
4. *Core, weighted, sharper test* (R2 of the blind reader): percent of pages saved for certain answers at 30 and 60 minutes and for aircraft.

## 4. What each outcome means, fixed now
**Which tree is the method** is decided on the training day by rule R1 of PLAN.md ("the simpler tree first"): the weighted insertion stays the method of our experiments only if it reads at least 3 percent fewer pages (both questions together) than the better corner-point tree at two of the intervals 15, 30, 60 minutes. Otherwise the corner-point tree with our bounds is the method, the headline numbers are its numbers, and Section 5.2 becomes a variant that did not pay.
**What the text says** is decided by the test days, r_c at 15, 30, 60 minutes and for aircraft:
| | Outcome | Title | Abstract | Advice (Section 7) and contributions |
|---|---|---|---|---|
| A | r_c at most 0.95 at two of the three intervals of ships, and not above 1.05 at the third | stays | names the rival with its measured gap beside the comparison with the best tree without a bound from the inside | the core brings most of the gain and the weighted insertion the rest; to get the full gain, change the insertion |
| B | r_c between 0.95 and 1.05 at two or three of them | stays | says that a TPR-tree over the corner points does as well | either insertion will do; the third contribution is reduced to the cost formula that explains the pages; no gain is claimed for the insertion |
| C | r_c at least 1.05 at two of the three | stays | the numbers of the corner-point tree carry the claim | build the TPR-tree over corner points with our bounds; the weighted insertion is reported as weaker |
Mixed cases are described interval by interval, and the abstract takes the weaker statement. The title names no method and holds in every case. In every case the words "best rival tree" are only used where they are true with the new rival included; the comparison with the four old rivals is then called "the best tree without a bound from the inside". r_p above 1.05 is said beside r_c. Aircraft are reported apart and may differ.
Theorems 1 and 2 and Propositions 1 and 2 do not depend on the run.
**Sharper test:** if it saves less than 1 percent of the pages everywhere, it is mentioned in the answer to the blind reader and in the README only; from 1 percent on, it gets one sentence in Section 5.1.

## 5. Rules
A part counts only if all its days are there (ships: eight per interval; aircraft: at least two, compared on the same days). If the limit cuts a part, the manuscript prints what is there and does not guess. Every result is reported, whatever it shows.
