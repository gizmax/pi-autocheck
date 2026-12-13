# Changelog

## 0.1.1

Changes that came out of the benchmark of 0.1.0 (see STUDY.md, "Version 0.1.1").

- `chmod` counts as a change: the check is re-run after a turn that only changed a file's mode.
- `set_check` on a check that is fixed by the task (from `AUTOCHECK_CMD` or the prompt) no longer answers with a bare refusal. It runs the fixed check and returns its current result.
- New `AUTOCHECK_BASH_TIMEOUT` (default 300 s): the model's own `bash` calls that set no timeout get one, so a command that never returns cannot hold a run forever.
- New `AUTOCHECK_ATTACH` (`message` by default, `prompt` to append the pack and the check result to the user's prompt instead). The two placements measured the same.

## 0.1.0

First version: context pack, check loop, settle guard, length guard, `set_check`, pack-only mode. This is the version measured in the final benchmark (git tag `bench-v1`).
