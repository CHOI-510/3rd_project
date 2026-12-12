# Repository instructions

## Experiment & Validation Documentation

Record tests and experiments for every change in control and FSM, RMF, Nav2,
Isaac Sim, equipment, MoveIt, robot arms, vision, learning, GUI, Web, DB, and
regression or system integration. Start with the smallest comparison that can
answer the question. Keep failed runs and diagnostics alongside successful runs.
Use `tools/experiment/record_run.py` or produce the equivalent run layout
described in [experiments/README.md](experiments/README.md).

- Give each execution a unique run ID. Save the time window, host and software
  versions, Git SHA and branch, dirty state, command, exit code, configuration,
  conditions, hypothesis, and actual outcome. Store a reviewed configuration
  snapshot and diff for dirty runs. Preserve original stdout/stderr and copy
  fixed-path logs into the run before the next execution overwrites them.
- Record applicable measured values with units, sampling method and timebase.
  Distinguish simulation time, wall time, mock tests, and real physics. Mark
  unavailable values as null or N/A, untested items as NOT TESTED, and lost
  historical material as NOT RECOVERABLE.
- Keep measured CSV/JSON and plot source. Use comparable axes, indicate sample
  counts, and mark timeout or failure positions. Keep screenshots when available.
  Write a Korean report with purpose, conditions, results, limitations,
  reproduction steps, and evidence paths. Update the issue comparison for
  repeat runs and account for changed controls.
- Share reviewed lightweight reports, metrics, plots, manifests, and
  reproduction scripts in Git. Keep raw long logs, recordings, bags, models,
  DBs, dumps, generated USD, and caches in external storage. Record location,
  size, and access instructions without implying that local storage is shared.
  Never commit secrets. Rebuild the shared index from per-run metadata.
- Include run IDs, artifact paths, reproduction command, and missing measurements
  in handoff. Keep running the feature if recording fails and report the
  artifact failure separately.
