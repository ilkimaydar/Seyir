> This is a cleaned copy of the plan that was written before the runs of this folder. Names of internal files were taken out and the words that
> point to the manuscript were replaced. No method, data set, measure, limit, rule or time was changed.

# Plan U1 of CP4, written 2027-01-01T14:48:42Z (before any run of this plan)

Written for the revision of 1 January 2027. Items 7 (scale, disk) and 14 (formula against counted pages)
of a test reader's report, and gaps found on reading. Nothing of the earlier plans or criteria is changed.

## Data
adsb.lol globe_history 2024 (GitHub releases, ODbL 1.0), the four aircraft test days of our experiments: 2024-04-10,
2024-10-10, 2024-01-10, 2024-07-10, window 14:00-18:15. All six archive parts downloaded today; their SHA-256
equal those of ../data_files.csv (listed in SHA256SUMS here). Ship files (NOAA) cannot be reached from this
machine, so no ship run is made.

## Programs
The programs of the runs (code/experiment.py, streams.py, stored.json: growth curves and tuned settings; engine
boxes.cpp, SHA-256 d0a7ccff...). For counting buffer misses and dumping entries, a copy of the engine here has
added C functions and one line in query() that records the page numbers; the search is unchanged. Control: the
copy must return the same answers and page counts as the original, else the run is void. Traces are read by one
process, so objects are numbered in the order of the archive.

## Runs and fixed readings
U1a, draws of report times (15 min). Five draws (stream seeds 21 to 25; zones seed 21), all six trees
(rectangle usual and best path, shortest side usual and weighted, core plain, core weighted, corner points usual
and best path) and time buckets, each draw with all methods together, settings as stored.
 Reading: ratios of pages over the zone sides of 20, 50, 100, 200 km (our headline set), certain and
 possible. The claim "a tree with cores reads about half the pages of the best tree without them" holds if ours /
 best coreless (certain) is below 0.6 in every draw. "Corner points are better for aircraft" holds if corner /
 ours (certain) is below 1 in every draw. Otherwise the claim is narrowed to what the draws show.
U1b, aircraft variants (draw 21): weights 0.05, 0.1, 0.35, 0.5, 0.8; zone side assumed by the insertion x0.2 and
 x5; cores on the lowest inner level only; core and shortest side; centres and radii. Diagnostic, no headline
 changes, no choice made from it. Reading for the sentence "the likely reason is that the second sum, zero once
 cores outgrow the zones, stops guiding our insertion": supported if x5 removes at least half of the gap between
 ours and corner points for certain answers; else the sentence goes.
U2, scale (15 min): live aircraft of one day, of the four days merged, and of 5 and about 22 shifted copies of
 the merged stream (copy 0 unshifted; every other copy moved east or west by a random distance of up to 500 km,
 same latitudes, so boxes and scale are unchanged; semi-synthetic and said so). Methods: rectangle (usual),
 shortest side weighted, core plain, core weighted, corner points best path. 100 zones per side and checkpoint,
 checkpoints every 600 s from 16:00 (to 16:30; to 16:10 above 500,000 objects). The largest size may be dropped
 if the run passes 30 minutes; said so if it happens.
U3, buffer: in U2, for each tree, checkpoint, side and kind of query, an LRU buffer of 0, 50 and 500 pages,
 empty at the start of the 100 queries, root always in memory; pages missed per query.
 Reading for U2/U3: the saving "carries to larger sets and to a buffered disk" holds for a size and buffer if
 ours misses fewer pages than every tree without cores for certain answers (mean over sides up to 200 km). Any
 size or buffer where it does not is printed as such.
U4, formula (6) against counted pages (draw 21, four days, each checkpoint): entries of all inner pages of
 rectangle, core plain, core weighted and corner points (best path); 20,000 zones per side with lower corners
 uniform over one region F that holds every corner from which a zone meets any outer box; mean of pages read
 below the root against P and C of (6). Reading: the formula is confirmed if every ratio counted/formula, per
 method, side and kind, over all checkpoints, lies in [0.98, 1.02]. Second reading, no criterion: the ratio ours /
 rectangle for certain answers from the formula beside the ratio counted in our own zones over objects.

## Measures, statistics, limits
Page counts and misses are deterministic for a draw. Spread is given over draws (U1a: mean, smallest, largest)
and over days. No times are reported from this machine (shared). Runs go through a lock file at nice 19, one
process, memory under 2.5 GB.
