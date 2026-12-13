## Reproducing the numbers

```bash
cd bench
cp config.example.json config.local.json      # pi binary, provider, model, working directory
python3 run.py base,pack,autocheck,terminal,hmm --reps 2 --suite short --out results/mine.jsonl
python3 run.py base,autocheck,terminal,hmm --reps 2 --suite long --out results/mine.jsonl
python3 analyze.py results/mine.jsonl --variants base,pack,autocheck,terminal,hmm --mode ticket --exclude-infra
```

- `run.py` is resumable: a combination that already has a row in the output file is skipped. `--retry-infra` repeats the runs that hit a server outage. Creating `results/STOP` ends the runner after the current run; no run is ever killed.
- The HarnessMM variants use the patched copy of Microsoft's extension in `bench/hmm/` (Apache-2.0, changes listed in [`bench/hmm/CHANGES-pi-autocheck.md`](bench/hmm/CHANGES-pi-autocheck.md)). It has no dependencies of its own beyond pi.
- `make_tables.sh` writes `results/TABLES.md`, `summary.py` writes `results/SUMMARY.md` and `summary.json`, `charts.py` draws the two figures, `claims.py` prints the counts quoted in the prose, and `docs/build_study.py` assembles this document.
- The extension has its own tests: `npm test` (unit and integration tests of the pack, the check detection, the guards and the tool handlers).

| File | Content |
|---|---|
| `bench/results/final_A.jsonl`, `final_B.jsonl` | the final benchmark, one JSON object per run |
| `bench/results/next_B.jsonl` | the re-measurement of version 0.1.1 on model B |
| `bench/results/phase1_*.jsonl` | the exploration phase |
| `bench/tasks/` | the 17 tasks: `repo/`, `ticket.md`, `verify.sh` |
| `bench/variants.json` | what each variant loads and sets |
