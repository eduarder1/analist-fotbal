# Analist fotbal

A free, Romanian-language Premier League dashboard and three local Codex skills. No API key, betting account, cloud service or scheduled job. The dashboard works offline after the first download.

## Quick start

Use Python 3.11+ with IANA time zone data (on Windows, run python -m pip install tzdata if missing). From the repository directory run

    python -X utf8 test_epl.py
    python -X utf8 epl.py --season 2026 --refresh --benchmark

Open data/Analist-fotbal.html. Pass the season start year. Omit --refresh for offline use and --benchmark to skip the five-season comparison. The initial benchmark needs six completed seasons and the active season. Use python install.py to install the three skills in ~/.agents/skills. Existing skill directories are never overwritten. Start a new Codex turn in this project and ask “Flashscore”, “Analizează etapa”, “Chelsea”, “Cum stăm?” or “Unde am greșit?”.

## Methods and limitations

Football-Data.co.uk Premier League CSVs provide results, upcoming matches and average prices. Coverage and latency vary. Optional manual FT entries in data/verified.json fill gaps until CSV results arrive. Web checks for team news and tactical context take place in chat, not in the Python process. No private data is needed.

Elo starts at 1500 with a 55 point home advantage and K=24. Independent Poisson rates use up to ten prior games with venue weights, three prior matches of smoothing and a half blend of goals with xG when available. The adaptive model updates multinomial weights after each result using Elo as an offset. Each season starts with one prior warm-up season. The replay compares accuracy, multiclass Brier score and natural log loss. Smaller losses are better. Evaluation is exploratory and has no guarantee of future performance.

Scenario probabilities use a 0–20 score grid per side reweighted to the adaptive 1/X/2 probabilities. Joint outcomes sum compatible cells. This is a model assumption. Historical prices and predictions may differ from actual pre-match snapshots. The local ledger freezes the first prediction and tracks later price changes. One fictional unit per priced fixture. Reschedules need manual review.

Keep data/ private. This project distributes code only. Check data provider terms before sharing any output. MIT license applies only to original code.
