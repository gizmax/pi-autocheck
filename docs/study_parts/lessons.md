## Where HarnessMM's approach is good

- **It needs no check and no tests.** A plan is a prediction of the next commands, whatever they are. The check loop needs a command whose exit code means "done".
- **It removes the round trip, not only the routine.** When the model's prediction holds, several commands run on one request. Where a round trip is expensive (a remote model with seconds of latency per request, or input tokens that are billed on every turn) that matters more than it does on a local server with a prefix cache.
- **It is the right tool for long command sequences** (build, migrate, deploy, inspect), which our tasks do not contain. A check loop does nothing for a task that is twenty shell commands and no test.
- **Its guard is conservative, and the plans are used.** A successor runs only when the receipt of the previous step matches what the model predicted. In 131 of the 134 runs where a plan was written, at least one step ran without another model turn.

## What works better for a local 35B model

- **Do not ask the model to predict; do the deterministic part yourself.** Which files matter, what the test command is and whether the tests pass are facts the harness can compute. A plan asks the model to generate the same facts as predictions, and generating is the slow part of a local model: HarnessMM's plans cost 20 to 50 % more output tokens than our loop for the same number of turns.
- **Keep the edit tools.** In terminal-only variants every edit is a heredoc or a Python one-liner inside a shell command. Both models can do it, but they generate more (model A: 4 100 output tokens per short task against 2 600 with the built-in tools), and on the hardest long tasks the "write everything in one command" turn ran into the output limit. With `edit` and `write` available the same models never hit the limit.
- **One message per turn, short.** Report the check once after all edits of a turn, with the last informative lines only. Reporting after every edit raised tokens by 41 % in the first prototype.
- **Guard the exit.** Both models sometimes declare success while the check fails (6 of 158 autocheck runs). One bounded "the check still fails" message fixed every one of them.
- **Do not expect time back where a turn is cheap.** Time follows generated text, not turns. On model B an unassisted turn takes 2.4 seconds and the round trip itself costs almost nothing, so with half the turns the model simply wrote the same amount in longer turns (4.9 seconds each) and finished no sooner. On model A a turn takes 6 seconds and carries more overhead; there the same halving was worth about 20 % of the time on short tasks.
- **Give the model's own commands a timeout.** One run waited 22 minutes on an endless loop the model had written itself. An agent without a default command timeout cannot be left unattended.
- **Context alone is not enough.** Model A with the pack but without the check loop was no better than the baseline and produced the longest runs of the whole benchmark.
