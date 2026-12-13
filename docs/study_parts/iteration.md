## Version 0.1.1: what the benchmark changed in the harness

The final benchmark measured version 0.1.0 (git tag `bench-v1`). Reading its runs turned up three defects and one hypothesis. The fixes are version 0.1.1; the hypothesis was tested and dropped.

| Observation in the 0.1.0 runs | Change in 0.1.1 |
|---|---|
| On the bash-script task the model made its script executable with `chmod +x`, nothing else changed, and the check was not re-run. | A change of a file's mode counts as a change. |
| Model B called `set_check` to ask for a fresh result of a check that was fixed by the ticket, and got a bare refusal. It then ran the tests by hand. | `set_check` on a fixed check runs it and returns the current result. |
| One run waited 22 minutes on a shell script the model had written with an endless loop. pi's `bash` tool has no default timeout, so nothing would ever have ended it. | The model's `bash` calls that set no timeout get one (300 s by default, `AUTOCHECK_BASH_TIMEOUT`). Checked in a real run: the command is stopped, the model reads "timed out" and carries on. |
| Model B wrote about as many output tokens with the pack as without it, although it needed half the turns. We suspected the placement: the pack arrives as a separate message after the task. | New option `AUTOCHECK_ATTACH=prompt` appends the pack to the prompt itself. **It made no difference** (below), so the default stays `message`. |

**Re-measurement.** Model B, the 13 short tasks, both modes, 3 repetitions, six variants alternating: 468 runs, all passed, no outages.

| Mode | Variant | Turns | Turns vs base (95 % CI) | Output tokens | Wall vs base (95 % CI) |
|---|---|---|---|---|---|
| ticket | base | 4.8 | – | 1226 | – |
| ticket | 0.1.0 | 3.1 | −37 % (−53 to −17) | 1569 | +27 % (+3 to +51) |
| ticket | 0.1.1, pack as a message | 2.6 | −46 % (−54 to −37) | 1226 | −1 % (−10 to +13) |
| ticket | 0.1.1, pack in the prompt | 2.5 | −47 % (−55 to −40) | 1342 | +8 % (−10 to +36) |
| ticket | HarnessMM | 2.4 | −49 % (−56 to −42) | 2080 | +40 % (+23 to +61) |
| free | base | 5.5 | – | 1422 | – |
| free | 0.1.0 | 2.5 | −55 % (−60 to −50) | 1707 | +12 % (−21 to +63) |
| free | 0.1.1, pack as a message | 2.5 | −54 % (−58 to −50) | 1512 | +15 % (−16 to +56) |
| free | 0.1.1, pack in the prompt | 2.7 | −51 % (−57 to −42) | 1749 | +22 % (−14 to +73) |
| free | HarnessMM | 2.6 | −53 % (−57 to −48) | 2270 | +37 % (+19 to +56) |

What it shows:

- **Placement does not matter.** Prompt against message, directly: turns −3 % (−16 to +12) in ticket mode and +6 % (−8 to +24) in free mode; wall time +9 % and +7 %, both intervals wide around zero. In the exploration phase the pack was in the prompt and the model wrote less, but that phase also ran an older pi and a different pack text, and we could not reproduce the effect by moving the pack alone.
- **The two fixes show where they should.** On the bash-script task in ticket mode 0.1.0 needed 7.7 turns (the baseline 5.3) and 0.1.1 needed 3.3. Elsewhere the versions are within noise of each other.
- **The time result for model B stands.** With either version the model finishes in half the turns and about the same time as the unassisted agent. The median run takes as long as the baseline's in ticket mode (10.8 s) and a little less in free mode (11.3 against 12.9 s); the means are pulled up by a few runs in which the model wrote a very long reply.
- **HarnessMM's numbers repeat**: the same turns as ours, 40 to 70 % more output tokens, 37 to 47 % more time than the baseline.

The command timeout was added after this re-measurement and is covered by unit tests and one real run, not by the benchmark. The full tables are in [`bench/results/TABLES.md`](bench/results/TABLES.md).
