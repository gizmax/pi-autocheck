# Changelog

## 0.1.2

Changes made while putting the harness to work on real tickets. None of them has been benchmarked; the numbers in STUDY.md belong to 0.1.0 and 0.1.1.

- The check is also read from a `## Verifikace` heading.
- A verification section with several code blocks: the first block and every later block tagged as shell (`bash`, `sh`, `shell`, `zsh`, `console`) form the check. A later block without a tag is left out, because it is as likely to be sample output as a command.
- A check that passed before any change no longer answers "PASSED, write the final answer" when it passes again. The harness says once that the result does not prove the task, stays silent on later passes, and still reports a regression and the recovery from it.
- New `AUTOCHECK_SLOW_MS` (default 30 s, `0` switches it off): a check that took longer is not re-run after every turn. It runs at the start and when the agent is about to finish, and the model is told so.

## 0.1.1

Changes that came out of the benchmark of 0.1.0 (see STUDY.md, "Version 0.1.1").

- `chmod` counts as a change: the check is re-run after a turn that only changed a file's mode.
- `set_check` on a check that is fixed by the task (from `AUTOCHECK_CMD` or the prompt) no longer answers with a bare refusal. It runs the fixed check and returns its current result.
- New `AUTOCHECK_BASH_TIMEOUT` (default 300 s): the model's own `bash` calls that set no timeout get one, so a command that never returns cannot hold a run forever.
- New `AUTOCHECK_ATTACH` (`message` by default, `prompt` to append the pack and the check result to the user's prompt instead). The two placements measured the same.

## 0.1.0

First version: context pack, check loop, settle guard, length guard, `set_check`, pack-only mode. This is the version measured in the final benchmark (git tag `bench-v1`).
