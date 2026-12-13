# Contributing

Bug reports, measurements on other models and pull requests are welcome.

## Development

```bash
npm install
npm test            # 285 tests, Node's built-in runner, no model needed
npm run typecheck
```

Node 22.19 or newer. The extension is plain TypeScript that Node runs directly; there is no build step.

- `src/core.ts` holds everything that can be tested without pi. Keep it pure and synchronous.
- `src/index.ts` holds the pi event handlers. Its tests run against a fake `pi` object (`test/helpers.ts`).
- A change in behaviour needs a test. Write the test first and watch it fail.
- Every message the model reads is part of the interface. If you change one, say why in the pull request, and expect to be asked for a measurement.

## Reporting a bug

Please include the pi version, the model and server, the values of any `AUTOCHECK_*` variables, and the `autocheck` messages from the session. If the check command was wrong, include the repository layout or the prompt block it was taken from.

## Sharing a measurement

A result on another model is the most useful contribution. Run the short suite with at least `base` and `autocheck`, two repetitions (see [`bench/README.md`](bench/README.md)), and open an issue with:

- the model, its quantisation, the server and whether it has a prefix cache,
- the output of `analyze.py` for both modes,
- the raw `.jsonl` file.

Results that contradict the study are as welcome as results that confirm it.

## Scope

The extension does one thing: it takes routine work around a task with an executable check away from the model. Features that need the model to plan, predict or follow a protocol are out of scope; the study explains why.

## Licence

By contributing you agree that your contribution is licensed under the MIT licence of this repository. `bench/hmm/` is third-party code under Apache-2.0 and keeps its own licence.
