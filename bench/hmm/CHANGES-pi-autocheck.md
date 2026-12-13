# Changes to pi-harnessmm in this copy

This directory is a copy of `pi-harnessmm` from https://github.com/microsoft/HarnessMinusMinus
(commit `03724aae4c43e4452563794a904081797e5336fb`, 2026-11-27), licensed under Apache-2.0
(see `LICENSE` and `NOTICE`). It is included so that the benchmark can run HarnessMM the way its
authors' headline experiment does. One file is changed; the diff is in `author_bank.patch`.

`extensions/harnessmm.ts`:

- The `terminal` tool definition is kept in a constant so that a second tool can call it.
- The tool accepts an internal `__authoring` parameter that carries the plan text.
- New tool `author_bank` with the flat 15-key schema of the authors' structured authoring
  (`reproduction/humaneval_v23/structured_bank_author.mjs` upstream): a root command plus two successor
  candidates guarded by `return_code == 0`. It compiles the arguments into the same `<CHISEL_PLAN>` bank the
  extension parses from assistant text, and executes it through the unchanged `terminal` path (same parser,
  same substitution controller, same policy).

Why: the published pi port only reads plans from free assistant text. With that, neither of our two
~35B models ever produced a valid plan (0 of 26 runs each), so nothing was substituted and the comparison
would have been against an inert extension. With the structured tool one model authors a plan in almost
every run and the other in roughly a third of them.

Nothing else is modified. The controller, guard, admission and policy code are upstream's.
