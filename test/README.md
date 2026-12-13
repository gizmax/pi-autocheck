# Tests

Run `npm test` (Node >= 22.19, built-in `node:test`, TypeScript via `--experimental-strip-types`) and `npx tsc --noEmit`.
No model, server or `pi` is needed: the extension is driven through a fake `pi` from `helpers.ts`, in real temp directories under `os.tmpdir()` (removed afterwards), with real tiny shell checks such as `test -f done.txt`.
- `core.files.test.ts` – `loadConfig`, `listFiles` (tree walk and git; git cases skip without `git`), `isTextFile`, `fingerprint`
- `core.check.test.ts` – `detectCheck`, `checkFromPrompt`, `filterOutput`, `runCheck` incl. process-group kill on timeout (two cases need `python3`, the survivor checks need `pgrep`; skipped otherwise)
- `core.pack.test.ts` – `mentionedFiles`, `buildPack`, `isProtected`, `systemNote`
- `index.test.ts` – the extension end to end: check resolution, context pack, check loop, settle guard, length guard, `set_check`, timeouts, protect, switches, pack-only mode (`AUTOCHECK_LOOP=0`)

Tests marked `todo` describe a known limitation; they fail on purpose and do not fail the run.

## Known limitations

- **Nested git repositories** (`todo` test): git lists an untracked nested repository as one entry `sub/`, so its files are missing from the pack and edits inside it do not trigger the check. A symlinked directory in a git repository is likewise one entry, which keeps the pack from being "the whole repository".
- **Truncation order of the walk with `max`** (`todo` test): outside git the walk fills `max` in directory order and sorts afterwards, so with more files than `max` it may keep `a/x.txt` and drop `a.txt`.
- **bash can write into protected paths**: `AUTOCHECK_PROTECT` only inspects the `edit` and `write` tools.
- **External signals**: a SIGTERM that reaches the check from elsewhere is reported as `FAILED (exit code 143)` (tested); a SIGKILL of the wrapper shell shows as `exit code null` and cannot clean up the job.
- **Windows paths / platforms**: untested. `runCheck` needs `bash` with job control; the kill of the whole process group was verified on macOS (bash 3.2) only, not on Linux.
