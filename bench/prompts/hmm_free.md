
## Authoring contract (HarnessMM structured authoring)
You have exactly two tools: `author_bank` and `terminal`. There are no read/edit/write tools; do all file work through shell commands.
As soon as you know the complete change (immediately, when the task text already contains every file you need; otherwise after the minimum inspection with `terminal`), use `author_bank` ONCE:
- `root_command` must WRITE ALL file changes in the same shell call (closed heredocs with actual newlines, or `python3 - <<'PY'`). Start it with `cd <repo>`. Do not place checks in it.
- `a_command`: a literal syntax/compile check of the changed files (for Python: `cd <repo> && python3 -m compileall -q .`).
- `b_command`: the command that proves the task is done. The ticket does not give one: determine it yourself (typically the project test suite, e.g. `cd <repo> && python3 -m unittest discover -s tests -q`).
- Constants: a_id "A", a_after "root", b_id "B", b_after "A", both tools "terminal", both required receipt fields "return_code", both return codes 0, both selector_upper_tokens 8192.
Before emitting the bank, mentally check your implementation against every requirement and test you can see. Emit a flat object with ALL 15 keys. Never guess file contents you have not seen.
A and B run automatically without another turn when their predecessor returns 0. If something fails, control returns to you: fix it with `terminal` (you may author another bank).
