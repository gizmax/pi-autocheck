## Results

<!-- TODO verify the reading notes against the final tables -->

Turns per task, by variant. Dots are means over all runs of a cell; bars are 95 % bootstrap intervals over tasks. Blue is `pi-autocheck`.

![Model turns per task](docs/fig_turns.svg)

Wall time per task, same layout.

![Wall time per task](docs/fig_wall.svg)

The tables give the same data with the pass counts and output tokens. "vs base" is the change against the unassisted agent in the same cell; an interval that includes zero means the direction is not established.

<!-- include: bench/results/SUMMARY.md -->

**How to read them.**

- *Turns* fall for every variant that gets both context and a way to skip routine. The two variants without that (`pack` on model A, `terminal` on model A's short tasks) stay at the baseline.
- *Output tokens* go the other way for everything except `pi-autocheck`: a plan, a heredoc edit or a "now I have all files, let me write everything" reply is more text than a sequence of small edits.
- *Wall time* follows output tokens, not turns, on both servers. This is the main practical point for local models: a harness that saves turns by making the model generate more can end up slower.
- The long-task rows rest on four tasks. Read them for direction.

Per-task tables, medians, maxima and total tokens for model A are in [`bench/results/TABLES.md`](bench/results/TABLES.md). The raw runs are in `bench/results/final_A.jsonl` and `final_B.jsonl`, one JSON object per run.
