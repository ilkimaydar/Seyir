# CP4, plan of the runs, version 2.0

Written by the design step on 2026-12-24 before any run on the data named here. The hash of this file and of the code stands in PLAN_HASH.txt. Seen before: only the pilot on the old Gothenburg sample (100 ships, `pilot/`) and invented tracks for the rehearsal. Nobody on the manuscript has looked at positions of the test days; the file of 10 April 2024 was read by the data step for another paper, and I know its counts.

## 1. Data
- **Ships.** NOAA Marine Cadastre, AIS, CC0, one file per day. Growth curves from 20 February and 20 July 2024. Test days: the 10th of each month, January to August 2024, 15:00 to 18:00 UTC. Scale: the 32 days 5 January 2024 plus 11 k days, laid over one another on one clock.
- **Aircraft.** adsb.lol daily archives on GitHub, ODbL 1.0. Growth curves from the same two days; test days 10 January, 10 April, 10 July, 10 October 2024, 16:00 to 18:00 UTC; on the ground left out, latitudes up to 70 degrees.
- Size and SHA-256 of every file are printed. If a file of a test day is missing, the next day takes its place, and this is written down.
- **Cleaning,** fixed in `streams.py`: a step that needs more than 40 m/s (ships) or 450 m/s (aircraft) starts a new object; a number with more than five such steps is left out.
- **Reports.** The tracks thinned to one report per object and 1, 5, 15, 30, 60 minutes (ships) or 1, 5, 15 minutes (aircraft), with a random phase per object. One minute is the published stream of the ships.
- **Boxes.** Radius eps + acc m (2 s - m)/2, m = min(s, sat). eps: 20 m for ships (twice NOAA's stated 10 m), radius of containment plus 10 m for aircraft (1,852 m where it is not sent). acc and sat per speed class: the smallest curve that holds 99.9 percent of the later positions in every age class up to 150 minutes on the training days (`fit_growth`). An object not heard for 2.5 gaps (at least 10 minutes) is taken out.
- **Zones.** Squares of 1, 2, 5, 10, 20, 50 km (ships) and 20, 50, 100, 200, 500 km (aircraft), laid at random over a random object; 100 per side and quarter of an hour. For ships also the ten seasonal speed zones of 50 CFR 224.105.

## 2. Methods
Same engine, pages of 4,096 bytes, 100 objects per leaf page. *rectangle* (TPR entries, plain insertion), *rectangle, best path* (TPR*-tree insertion), *shortest side* and *shortest side, weighted* (rule of the U-tree carried over to moving boxes), *core*, *core, weighted* (weight 0.2, fixed after the pilot), *time buckets* (B^x style, three speed classes, narrowed windows; pages counted as a lower bound), *scan*.
**Same tuning for all.** On 20 July, per report gap: horizon 0, 1/32, 1/16, 1/8, 1/4 of the gap for every tree; bucket length 1/16 to 1/2 of the gap and three or four cell sizes for the buckets. The setting with the fewest pages, certain and possible queries together, is used on the test days.
Parts and variants, reported without a claim: core and shortest side; core only in the entries above the leaves; box of centres with least and largest radius; weights 0.05 to 0.8; zone size of the cost function wrong by a factor of 5; boxes that hold 99 percent; questions about the next 5 and 15 minutes.

## 3. Measures
Pages read per query, the root counted, no buffer. Mean over the zone sides up to 20 km (ships) and 200 km (aircraft); 50 and 500 km and the official zones are shown apart, because there nothing can be gained. Pages read and written per update. Time in memory in one session on a quiet machine, best of three passes in rotating order. Against the true tracks: share of true positions inside their box; share of certain answers that are wrong; share of true answers that the possible list misses; wrong and missing answers of dead reckoning and of the last reported place.

## 4. Hypotheses
| | claim | passes if | fails if |
|---|---|---|---|
| H1 | certain queries, ships, every 15, 30 and 60 minutes: ours / best of the four rival trees | at most 0.75 at each gap | above 0.90 at two of them |
| H1r | the same against the best rectangle tree, 30 and 60 minutes | at most 0.60 | above 0.80 |
| H2 | price: possible queries, ours / best rectangle tree; pages per update | at most 1.10 at every gap | above 1.20 |
| H3 | the gain comes from sparse reports | ratio at one minute at least 0.85, falling from 1 to 5, 15 and 60 minutes | the order does not hold |
| H4 | the answers are right on days that were not used for the curves | true positions in their boxes at least 99.5 percent, wrong certain and missed possible answers at most 0.5 percent each; dead reckoning wrong or missing for at least 5 percent at 30 and 60 minutes, zones up to 5 km | below 99 percent |
| H5 | time, 4, 16 and 32 days laid over one another, every 15 minutes | certain at most 0.75, possible at most 1.10 of the rectangle; possible at most 0.5 of the time buckets | certain above 0.90 |
| H6 | aircraft, every 15 minutes | H1 and H2 hold | |

No claim is made for certain queries against the time buckets; the result is reported in the main table.
**Rule R1, the simpler tree first.** The weighted insertion stays the method only if, on the training day, it reads at least 3 percent fewer pages (both questions together) than the plain insertion at two of the gaps 15, 30, 60 minutes. Otherwise the plain tree with the core is the method of our experiments, and all hypotheses are read for it.

## 5. Statistics
Ratio of means; 95 percent percentile intervals from 10,000 resamples of days, then of the quarters of an hour in a day (`analyse.py`, written before the runs). Aircraft have four days: the four single values are shown beside the interval. Hypotheses are judged by the point value and the interval is printed; Holm's correction is not needed for limits that are set in advance, and no p-value is reported.

## 6. Rules
1. If H1 fails at 15 and 30 minutes and holds at 60, the manuscript says "from an hour on". If it fails at all gaps, the manuscript is not sent as it is; the authors decide.
2. If H4 fails, the word "surely" gets the measured share beside it, and the curves are not refitted on the test days.
3. A wrong answer against brute force in any run stops the run (the engine compares all methods with one another on every query, and the tests compare them with an independent program).
4. No page count or time of a pilot, a rehearsal or a stopped run enters the manuscript. Every change after the hash is written into section 8 with its time and reason.

## 7. Runs (Colab, CPU, at most 45 minutes each; priority: low, after the journal papers)
| Request | Command | Minutes |
|---|---|---|
| CP-4_20_facts_ships | facts ships | 20 |
| CP-4_21_facts_aircraft | facts aircraft | 30 |
| CP-4_22_pages_ships | pages ships | 40 |
| CP-4_23_pages_aircraft | pages aircraft | 40 |
| CP-4_24_time_ships | time ships (alone on its machine) | 40 |
| CP-4_25_check | statements in exact arithmetic on more than 20 million cases, tests, our plain tree against the TPR-tree of libspatialindex | 15 |
Then `analyse.py` here. One click for readers follows when the numbers stand.

## 8. Changes after the hash
None yet.
