## How to try this on your own model

The numbers above are for two models. Whether they hold for yours takes about an hour to find out.

1. **Install and run one task by hand.** `pi -e ./pi-autocheck -p "your usual task"` in a repository with tests. Look at the first message the model receives: the pack, the check that was found and its current result. If the check is wrong, set `AUTOCHECK_CMD`.
2. **Decide what you pay for.** On a local server you pay in seconds, and seconds follow output tokens, so watch output tokens and wall time. With a provider that bills input tokens, turns matter more, because each turn re-sends the conversation.
3. **Measure, do not eyeball.** Copy `bench/config.example.json`, point it at your pi binary, provider and model, and run the short suite with two variants and two repetitions:
   ```bash
   cd bench
   python3 run.py base,autocheck --reps 2 --suite short --out results/mine.jsonl
   python3 analyze.py results/mine.jsonl --variants base,autocheck --mode ticket --exclude-infra
   ```
   That is 104 runs. Single runs vary a lot (the same task took our baseline between 4 and 18 turns), so do not judge from a handful.
4. **Add your own tasks.** A task is a directory with `repo/`, `ticket.md` and `verify.sh`. Five real tickets from your own backlog tell you more than our seventeen synthetic ones.
5. **Check the two failure modes before trusting a long run.**
   - *Output limit.* If a run ends with stop reason `length` and no edit, the model spent its whole output budget thinking. Raise the output limit and cap thinking (on vLLM: `thinking_token_budget` in the request; in pi: `samplingParams` of the model in `models.json`). The length guard continues such a reply, but a model that keeps planning will hit the limit again.
   - *Runaway runs.* Look at the maximum, not only the mean. Without a check loop the pack-only and terminal-only variants had runs of 38 and 52 turns on tasks that normally take 6.
6. **Keep the check cheap and safe.** It runs after every turn that changed files. Seconds, no network, no side effects.

### Settings that mattered here

| Setting | Why |
|---|---|
| Output limit ≥ 32k tokens for multi-file tasks | at 16k one model stopped before its first edit on long tasks |
| A cap on thinking tokens | without it, a "write everything in one go" turn can be all thinking |
| A timeout on the model's own shell commands (`AUTOCHECK_BASH_TIMEOUT`, 300 s by default) | one run sat for 22 minutes in an endless loop the model had written itself |
| `AUTOCHECK_PROTECT=tests/` when tickets say "do not change the tests" | turns the instruction into a rule; costs nothing |
