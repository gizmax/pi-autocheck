# Doing the routine for the model

**A check-loop harness for local coding agents, measured against an unassisted agent and against Microsoft's HarnessMM on two 35B models.**

<!-- TODO verify every number in this part against bench/results/CLAIMS.md and SUMMARY.md once final_A is complete -->

## Summary

A coding agent on a local 35B model spends most of its turns on routine: reading files one by one, running the tests, reading the output, running them again. We compared two ways of taking that routine away, on 17 tasks, two models and 795 runs.

- **`pi-autocheck`** (this repository): the harness attaches the files and the current test result before the first request, runs the check itself after every turn that changed files, and does not let the agent finish while the check fails.
- **HarnessMM** (Microsoft): the model writes a plan with the commands it expects to run next, and the harness executes the steps whose predictions hold without asking the model again.

What the measurements show:

1. **Both cut model turns by about half.** Against the unassisted agent, `pi-autocheck` needs 39 to 71 % fewer turns and HarnessMM 35 to 70 % fewer, depending on model, task length and mode. Between the two there is no reliable difference in turns.
2. **`pi-autocheck` gets there with less generated text.** It produces 17 to 45 % fewer output tokens than HarnessMM in seven of eight comparisons, and finishes 15 to 40 % sooner in those seven. On a local server, output tokens are what takes time.
3. **Fewer turns did not always mean less time.** Against the unassisted agent, `pi-autocheck` was about 20 % faster on model A and no faster on model B (−9 to +22 %, intervals include zero). Model B is quick per turn, so saved turns save little, and the model writes more per turn when it has the whole repository in front of it. HarnessMM and the terminal-only variant were slower than the unassisted agent in every comparison (+6 to +71 %).
4. **`pi-autocheck` was the only variant that never failed a task**: 0 of 160 runs, against 2 of 161 for the unassisted agent, 2 of 161 for terminal-only, 3 of 160 for HarnessMM and 1 of 153 for context-only. Seven of the eight failures were on the two hardest tasks; six were replies cut off at the output limit, all in variants that either take the edit tools away or give context without a check.
5. **Context alone is not enough.** The files without the check loop helped model B (−24 to −47 % turns) and did nothing for model A (−10 to +13 %).

What this is not: a ranking of the two projects. HarnessMM was built for long command sequences with expensive round trips, and our tasks are short edit-and-test jobs on a local server with a prefix cache, which is the case a check loop is built for. The plan authoring tool is our adapter, not the authors' release (see *What was compared*).

**If you run a local model on coding tasks that have tests:** let the harness run the tests and hand the model the result, keep the edit tools, and raise the output limit to at least 32k tokens. The rest of this document says how we measured that, where it fails, and how to check it on your own model in about an hour.
