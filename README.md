# Analist fotbal 3.0

![Analist fotbal](logo.svg)

[Română](README.ro.md) · [Public journal](PREDICTIONS.md) · [Versions](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

## Calendar, pitch and comparisons

Use Calendar to browse fixtures by month and team. Teren displays a published ESPN XI when both complete lineups are available at refresh time, otherwise a labeled 4-4-2 simulation. Duel compares players by season totals or per 90. Local updates generate data/buletin.md with recent squad changes, fixture previews, results and monthly reviews. Local Codex reminders belong to the device and are not installed by this repository.

The public journal uses only public season results from Football-Data, independently from local records. Run python public_log.py --season 2026 to update it. The upstream GitHub workflow runs daily at 06:15 UTC when enabled. Change the season and file path on season rollover. Only original forecasts and final results go into the journal. Results are provisional until checked against an independent source. Missing fixtures and reschedules require review.

A free, Romanian-language Premier League dashboard and three local Codex skills. No API key or betting account required. The dashboard works offline after the first download.

## Quick start

Use Python 3.11+ with IANA time zone data (on Windows, run python -m pip install tzdata if missing). From the repository directory run

    python -X utf8 test_epl.py
    python -X utf8 test_quality.py
    python -X utf8 epl.py --season 2026 --refresh --benchmark --fpl --historical-xg

Open data/Analist-fotbal.html. Pass the season start year. Omit --refresh for offline use and --benchmark to skip the ten-season comparison. The initial benchmark needs eleven completed seasons and the active season. Use python install.py to install the three skills in ~/.agents/skills. Existing skill directories are never overwritten. Start a new Codex turn in this project and ask “Flashscore”, “Analizează etapa”, “Chelsea”, “Cum stăm?” or “Unde am greșit?”.

## v1.1 · Data quality

See [SOURCES.md](SOURCES.md) for source roles, attribution and access limits. The example uses optional personal-use FPL checks and historical xG archives. Omit those flags to skip fetching those sources. Previously downloaded files are still used offline. --refresh fetches the latest available results and fixtures on demand. No background polling. Archive sources are reused once validated.

Each data/quality-YYYY.json includes local cache timestamps in UTC, source names, issue details, missing fields and per-match status. Cache modification time is not the publisher's last update. A verified score requires agreement on the teams, day and goals between at least two sources. Different outlets can share an upstream supplier. Match statistics are checked for consistency, not independently certified.

- Verificat · matching results with all tracked statistics present
- Parțial · matching results with missing or rejected statistics
- Neverificat · only one result source
- Conflict · conflicting result or schedule, excluded from calculations
- Indisponibil · no confirmed final score yet

Statistics keys S, ST, F, C, Y, R and HT denote shots, shots on target, fouls, corners, yellow and red cards and half-time score. Historical dates use London time. The 2019/20 season includes July 2020. A 2015–17 Understat midnight date one day after an evening kickoff is accepted only with matching teams and score and is flagged in provider. Malformed imports fall back to valid local files where available. Resolve conflicting reports before relying on output.

## Methods and limitations

Football-Data.co.uk Premier League CSVs provide results, upcoming matches and average prices. Coverage and latency vary. Optional manual FT entries in data/verified.json fill gaps until CSV results arrive. Web checks for team news and tactical context take place in chat, not in the Python process. No private data is needed.

Elo starts at 1500 with a 55 point home advantage and K=24. Independent Poisson rates use up to ten prior games with venue weights, three prior matches of smoothing and a half blend of goals with xG when available. The adaptive model updates multinomial weights after each result using Elo as an offset. Each season starts with one prior warm-up season. The replay compares accuracy, multiclass Brier score and natural log loss. Smaller losses are better. Evaluation is exploratory and has no guarantee of future performance.

Scenario probabilities use a 0–20 score grid per side reweighted to the adaptive 1/X/2 probabilities. Joint outcomes sum compatible cells. This is a model assumption. Historical prices and predictions may differ from actual pre-match snapshots. The local ledger freezes the first prediction and tracks later price changes. One fictional unit per priced fixture. Reschedules need manual review.

Keep data/ private. This project distributes code only. Check data provider terms before sharing any output. MIT license applies only to original code.

## v1.2 · Backup and quality view

The CLI stages updates in a temporary directory, validates the original forecasts and records file-level changes in data/changes.jsonl. Before each run with existing data it creates a verified ZIP in data/backups/. Archives stay on this device and accumulate until you remove them. A local archive cannot protect against loss of the device.

Restore to a new folder, substituting the archive filename, then inspect the recovered files before using them.

    python vault.py data/backups/ARCHIVE.zip data/recovered
    python -X utf8 epl.py --data data/recovered
    python test_vault.py

Concurrent CLI updates are blocked by data/.update.lock. If the process is killed, verify no update is running and check the last archive before clearing a stale lock. Publication rolls back on ordinary file errors but cannot guarantee recovery during a power failure.

Open the Calitatea datelor tab for field coverage, local timestamps and match filters by status and club.

## v1.3 · Goal laboratory

The experimental Dixon–Coles model learns attack, defence, league baseline and home advantage from previous match days. It adjusts probabilities for 0–0, 0–1, 1–0 and 1–1 with a bounded online correlation parameter. A separate power calibration uses prior outcomes. All models forecast the entire UK match day before updating. Historical inputs can include later source corrections. The ten-season replay and last two seasons are walk-forward diagnostics, not untouched live trials. Compare Brier and log loss as well as accuracy.

The Laborator tab draws 100,000 reproducible scores per upcoming match from the 0–20 grid. Sampling illustrates the model, not an independent forecast. The original adaptive model still drives the virtual journal. Run python test_dixon.py for numerical tests.

## v1.4 · Match statistics

Open Statistici for season, team, venue and last 5/10/20 filters. Each metric reports coverage. Referee averages cover the selected season, independent of club filters. After an upgrade run the full quick-start command once to regenerate all seasons. Run python test_matchstats.py.

Historical PPDA is a pressing proxy, not a count of pressures. Lower means fewer opponent passes per defensive action. Understat data via Kaggle covers 2016/17 through 2023/24 in the ten-season sample. The 2024/25 and 2025/26 xGTables shot files provide goals from minute 75 onwards and set pieces including penalties. Where ESPN supplies a matched recent full-time event, the optional extended refresh can add possession and scoring times. Missing values are excluded. Post-match statistics are for display only.

## v1.5–1.7 · Players, match context and evaluation

Use --refresh --fpl for personal-use player snapshots, five completed gameweeks, two earlier FPL seasons, club schedules and local forecasts. All imports are optional. Top jucători defaults to the current season and 450 minutes. Two- and three-season windows include the current season. Totals use stable FPL codes. Rate statistics divide totals by total minutes. The team filter uses the latest club in the selected window, not a split of performances across transferred clubs. FPL assists differ from other providers. A chance of playing is not a starting probability. Data can be delayed.

Context uses public ESPN team schedules and approximate stadium coordinates with Open-Meteo. The displayed interval is kickoff to kickoff, not hours of rest. Check lineups and significant news separately. Observed team changes begin with the first snapshot. No automatic tactical inference, injury diagnosis or lineup guarantee.

Evaluare shows adaptive-model weekly replay and club bias separately from frozen, settled forecasts. The experimental candidate must have at least 100 matched games and improve both Brier and log loss to qualify for review. This threshold is a project choice, not statistical proof. No automatic replacement. Run python -m unittest test_insights test_dixon test_quality test_vault test_matchstats and python test_epl.py.

## Personalization

Choose Favorite → Personalizează to save a team and two players in this browser profile. On Windows, Analist-fotbal.cmd opens the generated report in an Edge app window. Do not share generated dashboards or data folders. The separate docs directory serves the public journal with browser-only preferences. See README.ro.md for optional research, snapshots and hosting.
