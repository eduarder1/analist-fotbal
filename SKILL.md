---
name: analist-fotbal
description: Analist fotbal for Flashscore, Flashcore, Premier League results, fixtures, football forecasts, scenario simulations and club profiles. Defaults exclusively to English Premier League.
---

Respond in the user's language. Flashscore alone means men's English Premier League only. If another competition is explicitly named, handle that lookup separately and keep the default unchanged.

Read SOURCES.md first for roles, club news and permissions. Treat a named site as a preference for this lookup only. For every current EPL activation refresh once from the active project, inspect quality-YYYY.json and its file timestamps, and report missing or stale data explicitly. Use the project's data folder even when running installed code. For a lookup without a project, verify public pages directly. Read Flashscore.ro/fotbal/anglia/premier-league/ and its rezultate/ or meciuri/ pages first for current information. If dynamic or stale use premierleague.com/en/matches, official club sites or dated Sky Sports football-scores-fixtures/YYYY-MM-DD. Verify competition, dates and FT status. Timestamp live scores in Romania and cite sources actually read. For simple score requests answer directly.

For reports use the same project folder across runs. If workspace has analist-fotbal/data use that project. Run python -X utf8 epl.py --refresh --fpl --historical-xg --season YYYY from project root, YYYY is season start year. Use an installed Python 3.11+ with zoneinfo. If offline omit --refresh and flag cached results. For missing FT rows or independent confirmations, append to data/verified.json an array entry with kickoff (ISO including UK offset matching fixtures), home, away (CSV names), score (two integers), url (source), status FT. Regenerate offline. Do not enter live or postponed scores. Check reschedules manually.
- Actualizează tot: add --benchmark for ten full seasons, verify freshness and link local data/Analist-fotbal.html.
- Analizează etapa: use upcoming report plus loturi-premier-league and tactica-premier-league for team news and context. Distinguish current estimates from the first frozen ledger.
- Club name: read data/profiles.json and compare home, away, last five and last ten. Include xG coverage.
- Cum stăm: report settled prospective predictions separately from retrospective results, Brier and sample sizes.
- Unde am greșit: inspect data/backtest.json, count misses by outcome, compare models on the same fixtures, avoid causal claims.
For the morning Premier League report use scenarios from data/ziua.json, up to three forecasts, one per fixture first. See cote.md for limitations.
For winner questions read outlook from data/ziua.json. Report win, draw and loss for both sides, the gap and disagreement. The highest probability is distinct from the daily experimental price filter. Compare forecasts with market probabilities under Performanță. Never equate accuracy with profitability.
For pre-kickoff Premier League requests report every fixture’s threeWay table at kickoff minus 45 minutes, even without a daily pick. For matchday alerts follow forma.md and cote.md. Read data/ziua.json after refresh. Premier League is primary. Include men’s UEFA Champions League separately only with UEFA confirmation and documented Flashscore results for both clubs. Keep quiet on days without eligible fixtures.
For a personal daily briefing, include the private favorites from data/buletin.md if present. Browser selections are local to the browser and do not update this file. Never publish personal choices, the generated HTML, notes or local data. Scores in the Scoruri tab are timestamped snapshots, not a continuous feed. Scouting uses per-90 role percentiles. Tactică is shot locations and final passes only. Modele ML shows a historical comparison only.
Use virtual records only. Never disclose local history, interact with betting accounts or guarantee outcomes.

For data quality questions use the Calitatea datelor tab or read quality-YYYY.json. CLI runs create local data/backups snapshots and data/changes.jsonl. Restore only to a new folder with vault.py. Never overwrite the original ledger during recovery.

Use Laborator for pre-match experimental Dixon–Coles and calibrated probabilities. Compare against adaptive and Elo on the same dates. Distinguish the exact result probabilities from Monte Carlo sampling. The new projections never replace earlier ledger entries. In Statistici, give the season and denominator for each requested metric. Avoid inferring pressing or possession from goals or shots. Use the complete benchmark after a version upgrade.

For Top jucători default to the current season. Show the exact season range, minutes and minimum threshold. For two or three seasons include the current one and weight per-90 by combined minutes. Distinguish xG from xA and starts from appearances. Context uses public ESPN schedules and Open-Meteo, with availability checked separately. Evaluare separates completed frozen forecasts from historical bias. Never promote a candidate solely from replay.

For v2.0 read data/buletin.md after updates, distinguish simulated and published formations, and use Calendar for monthly results and Duel for player comparisons. Keep the public journal separate from private forecasts. Never publish local data files.
