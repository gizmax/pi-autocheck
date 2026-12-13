## Failure modes

**Output limit before the first edit.** Six runs ended with the model's reply cut at the output limit (32 768 tokens) in its very first turn, and five of them failed: four terminal-only or HarnessMM runs and one pack-only run, on the two hardest long tasks, on both models. In each case the model tried to produce the entire multi-file change in one reply. A cap on thinking tokens did not prevent it: model A stopped thinking at the cap and then continued the same deliberation as visible text (87 000 characters of "wait, let me check…"). Neither the baseline nor `autocheck` hit the limit in 318 runs; with edit tools and an early check result the models work in smaller steps. At the fleet's earlier limit of 16 384 tokens the problem was worse: in the exploration phase model A failed both HarnessMM long-task runs in free mode this way.

**Runaway runs.** On model A the short tasks normally take 4 to 8 turns, but 11 runs without a check loop took 15 or more (baseline up to 18, pack-only up to 52, terminal-only up to 38, HarnessMM up to 23). Typical pattern: a test keeps failing, the model re-reads and re-runs with small variations. With `autocheck` no short run exceeded 13 turns. Model B does not show this.

**Plans that are not written.** Model B authored a plan in 99 of 102 HarnessMM runs, model A in 35 of 57. When no plan is written, HarnessMM is the terminal-only variant with a larger system prompt.

**Tasks where the loop does not help.** The one bash-script task (`t10`): the models debug a shell script by running it, which no check loop replaces; `autocheck` needed as many turns as the baseline there. It also exposed two defects of version 0.1.0 that are fixed in 0.1.1: `chmod +x` did not count as a change, so the check was not re-run, and model B called `set_check` to ask for a re-run and got a bare refusal.

**A command that never returns.** In the re-measurement of version 0.1.1 one run of model B wrote a shell script with an endless loop and ran it. pi's `bash` tool has no default timeout, so the run stood still for 22 minutes until we stopped the script by hand (the agent itself was not touched and then finished the task). Version 0.1.1 gives such calls a timeout.

**Finishing with a failing check.** The settle guard fired in 6 of 158 `autocheck` runs; all six then passed.

**Editing the tests.** Did not happen in any of the 789 runs, with or without protection. Success is verified on a clean copy of the tests regardless.
