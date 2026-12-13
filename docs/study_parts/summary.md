# Doing the routine for the model

**A check-loop harness for local coding agents, measured against an unassisted agent and against Microsoft's HarnessMM on two 35B models.**

Tomáš Pflanzer · December 2026 · `pi-autocheck` 0.1.1 · [repository](https://github.com/gizmax/pi-autocheck)

## Summary

A coding agent on a local 35B model spends most of its turns on routine: reading files one by one, running the tests, reading the output, running them again. We compared two ways of taking that routine away, on 17 tasks, two models and 834 runs.

- **`pi-autocheck`** (this repository): the harness attaches the files and the current test result before the first request, runs the check itself after every turn that changed files, and does not let the agent finish while the check fails.
- **HarnessMM** (Microsoft): the model writes a plan with the commands it expects to run next, and the harness executes the steps whose predictions hold without asking the model again.

What the measurements show:

1. **Both cut model turns by about half or more.** Against the unassisted agent, `pi-autocheck` needs 37 to 71 % fewer turns and HarnessMM 35 to 80 % fewer, depending on model, task length and mode; all sixteen intervals exclude zero. Between the two there is no reliable difference in turns. HarnessMM's two lowest figures, on model A's long tasks, include runs that failed after one to four turns; among the runs that solved those tasks the two needed the same number of turns (17.7 and 18.2).
2. **`pi-autocheck` gets there with less generated text.** It produces 11 to 36 % fewer output tokens than HarnessMM in all eight comparisons (the interval excludes zero in five) and finishes 4 to 35 % sooner (reliably in four). On a local server, output tokens are what takes time.
3. **Fewer turns did not buy time against the unassisted agent.** `pi-autocheck` ranged from 20 % faster to 28 % slower, and only one of the eight intervals excludes zero (model A, short tasks, free mode: −20 %). The models write as much in fewer, longer turns. HarnessMM was slower than the unassisted agent in seven of eight comparisons (−10 to +57 %, reliably in all four on model B), and the terminal-only variant was never faster (+0 to +71 %).
4. **`pi-autocheck` was the only variant that never failed a task**: 0 of 170 runs, against 3 of 170 for the unassisted agent, 5 of 170 for terminal-only, 8 of 170 for HarnessMM and 1 of 154 for context-only. All 17 failures were on the long tasks, 14 of them on model A, and 14 were replies cut off at the output limit. `pi-autocheck` had its reply cut in three runs too; its guard told the model to continue in smaller steps and all three passed.
5. **On the long tasks of model A the difference is in what a solved task costs.** `pi-autocheck` solved 16 of 16 runs, the unassisted agent 13, terminal-only 12, HarnessMM 9. Counting the time of failed runs in, one solved task cost 578 seconds with `pi-autocheck`, 686 unassisted, 857 terminal-only and 1 170 with HarnessMM.
6. **Context alone is not enough.** The files without the check loop helped model B (−24 to −47 % turns) and did nothing for model A (−10 to +13 %).

What this is not: a ranking of the two projects. HarnessMM was built for long command sequences with expensive round trips, and our tasks are edit-and-test jobs on a local server with a prefix cache, which is the case a check loop is built for. The plan authoring tool is our adapter, not the authors' release (see *What was compared*).

**If you run a local model on coding tasks that have tests:** let the harness run the tests and hand the model the result, keep the edit tools, raise the output limit to at least 32k tokens, and make the harness react when a reply is cut instead of ending the run. The rest of this document says how we measured that, where it fails, and how to check it on your own model in about an hour.
