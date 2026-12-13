## How the harness got here: the exploration phase

Before the final benchmark, about a dozen variants were tried on the same short tasks (pi 1.1.0, 26 to 65 runs per variant and model, ticket mode unless stated). The full tables are in [`bench/results/TABLES.md`](bench/results/TABLES.md); this is what each step taught. Changes are in turns against the baseline, model A / model B.

| Step | What was tried | Turns | Lesson |
|---|---|---|---|
| `chain` | a system prompt asking the model to chain commands and batch edits | +8 % / −4 % | Asking does nothing. Neither model changes its habits because a prompt says so. |
| `ms2` | HarnessMM's pi extension as published (plans in free text) | +4 % / −6 % | 0 valid plans in 26 runs on either model. The extension was inert. |
| `t0` | terminal tool only, nothing else | −17 % / −18 % | Taking the read and edit tools away saves a little by itself; intervals include zero. |
| `ms3` | HarnessMM with the structured `author_bank` tool | −30 % / −18 % | With a schema to fill in, the models do write plans (model B in nearly every run, model A in about a third). |
| `pf` | files and tests prepended to the prompt | – / −31 % | Most of the early turns were reading. Giving the files up front removes them. |
| `t0pf`, `ms3pf` | the two above plus the prepended files | −29 % / −39 % and −39 % / −45 % | Context helps every approach; from here on every variant gets it. |
| `ff` | prepended files + the harness runs the ticket's check after each turn | −40 % / −53 % | The other half of the turns was running tests and re-reading output. |
| `ff2` | `ff` + settle guard, filtered output, "one message per turn" | −54 % / −52 % | Reporting once per turn (not once per edit) and blocking a premature finish removed the long tail. |
| `ff3` | free mode: the model declares the check with a tool (`set_check`) | −22 % / −46 % | Model A kept running the tests through the shell in 31 of 39 runs instead of declaring them. |
| `ff4` | free mode: the harness detects the test command itself | not run / −44 % | Detection beats asking. On model B it came close to HarnessMM's turn count (3.1 against 2.6) at half its wall time (9.6 s against 20.3 s). |
| long tasks, 16k output limit | terminal-only and plan variants on model A | 0 of 2 solved (`ms3pf`, free mode) | The model spent the whole output limit thinking and stopped before the first edit. Led to the length guard and the thinking cap. |

`pi-autocheck` 0.1.0 is `ff4` rewritten as a self-contained extension: the pack is built by the extension instead of the benchmark runner, the check comes from the prompt, from detection or from the model, and all messages are in English.
