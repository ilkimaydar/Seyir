> This is a cleaned copy of the plan that was written before the runs of this folder. Names of internal files were taken out and the words that
> point to the manuscript were replaced. No method, data set, measure, limit, rule or time was changed.

# Plan U2 of CP4, written 2027-01-01T19:28:33Z (before any run of this plan)

Question (finding F2 of a second test reader): in run U2 of PLAN_U1.md every shifted copy repeats the
report times, velocities and radii of its original, and this may favour cores. Does the saving on the larger sets
stay when every copy draws its own report times? Nothing of the earlier plans, runs or criteria is changed.

## Data
The four aircraft test days of our experiments (adsb.lol globe_history 2024, GitHub releases, ODbL 1.0), the same archive
parts, downloaded again; their SHA-256 must equal those of ../data_files.csv. Tracks parsed by the program of
our experiments (streams.aircraft_tracks), window 14:00-18:15.

## Design
As U2 of PLAN_U1.md (engine upg1/src/boxes.cpp with the counting functions; methods rectangle, shortest side
weighted, core plain, core weighted, corner points with the best path; settings as stored; 100 zones per side and
checkpoint, zone seed 21; checkpoints every 600 s from 16:00, to 16:30, and to 16:10 above 500,000 objects; LRU
buffer of 0, 50 and 500 pages, empty at the start of each 100 queries) with one change: copy c >= 1 thins the
tracks with its own random phases (seed [21, day index, 900, c] in place of [21, day index, 900]). Shifts east or
west are the same as before. Sizes: four days (no copy), 5 copies, 22 copies.

## Control
The size without copies must give the stored rows of upg1/out/scale_pages.csv exactly (pages, misses, answers);
otherwise the run is void.

## Fixed readings
Certain answers, ours (core weighted) over the better of rectangle and shortest side, mean over zone sides of 20,
50, 100 and 200 km, pages without a buffer.
A. "The saving grows with the number of aircraft" holds for copies with own report times if this ratio is lower at
   5 copies than on the four days and lower at 22 copies than at 5 copies.
B. "Copies that share report times favour cores" is supported if the ratio with own report times exceeds the ratio
   with shared report times (0.312 at 5 copies, 0.129 at 22) by more than 0.05 at either size.
Also printed, without a criterion: the same ratios with 50 and 500 pages of buffer, corner points over ours, ours
over rectangle for possible answers.

## Limits
Copies still fly the same tracks. Page counts and misses are deterministic; no times are reported. Runs through
a lock file at nice 19, one process, memory under 2.5 GB (peak memory is logged). Whatever the result, it is
reported.
