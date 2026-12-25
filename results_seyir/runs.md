# Our runs
`python3 run_seyir_benchmarks.py --run NAME` starts one of them inside [`study/`](../study); `--dry` only prints its command. The minutes are those of our machine: Google Colab, high-memory runtime without a graphics processor: 8 virtual processors (AMD EPYC 7B12), 51 GB of memory, Python 3.13, g++ 13.3.

| name | what | minutes | command |
|---|---|---|---|
| ships | eight test days of ships, five report gaps, all methods | 17.9 | `` cd code; python3 short.py ships --minutes 26 `` |
| aircraft | four test days of aircraft | 10.1 | `` cd code; python3 short.py aircraft --minutes 26 `` |
| time | times in memory, up to 8 days laid over one another (the machine must be alone) | 4.0 | `` cd code; python3 short.py time --minutes 26 `` |
| corner | the TPR-tree over corner points on the same days of ships, and on aircraft | 9.4 | `` cd code; python3 rival.py pages --minutes 19 `` |
| corner_time | times of all trees in one session (the machine must be alone) | 3.4 | `` cd code; python3 rival.py time --minutes 9 `` |
| horizon | longer time horizons for every tree, and the test days again for the trees that chose one | 5.0 | `` cd code; python3 horizon.py --part ships --minutes 17 `` |
| horizon_aircraft | the same horizons for aircraft on the training day (no tree chose a longer one) | 1.4 | `` cd code; python3 horizon.py --part aircraft --minutes 12 `` |
| steps | longer steps and smaller cells for the time buckets, and the test days again with their new settings | 8.1 | `` cd code; python3 steps.py ships --minutes 17 `` |
| steps_aircraft | the same for aircraft; not used, because only two of the four days fitted into its time (`study/results/third_draw/`) | 11.9 | `` cd code; python3 steps.py aircraft --minutes 16 `` |
