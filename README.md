# 🎯 Bamboozle World Cup 2026 — AI-Powered Prediction Strategy

**Using prediction markets, expected value analysis, and collaboration with AI agents via Google Antigravity CLI to gain an edge in a last-man-standing World Cup prediction game.**

## Learnings

Working with AI agents on this did considerably reduce development time, however it was not without its own frustrations. The agents would continually try to explore files outside of the project, despite contrary instruction, and occasionally get stuck in loops executing redundant commands.

Some aspects were far simpler to do manually than to automate. E.g. Given the strong anti-scraping protection of sites like Polymarket, the collection of results after each gameweek was far more easily done via a user initiated browser session, then handing over control to gemini in Chrome. 

This project is a case study in **AI-enabled product thinking**:

1. **Problem decomposition** — Broke a fuzzy social game into a quantitative optimisation problem with clear inputs (odds), constraints (no repeat picks), and an objective function (maximise EV).

2. **Iterative refinement** — Evolved through three distinct data sources (bookmaker odds → Elo ratings → prediction markets) as each prior approach hit limitations, converging on the highest-signal input.

3. **Effective AI collaboration** — Used AI as a force multiplier for tasks I directed but didn't want to hand-code: reverse-engineering obfuscated JavaScript, building Bradley-Terry probability models, and generating match-by-match EV tables. Each prompt was scoped to a specific analytical question.

4. **Data pipeline thinking** — Built a repeatable workflow: collect odds → normalise → merge with game tiers → calculate EV → rank picks. By Gameweek 3, refreshing the analysis for a new set of fixtures took minutes, not hours.

5. **Strategic reasoning under constraints** — The "no repeat picks" rule transforms this from 18 independent decisions into a constrained optimisation problem. Looking ahead to preserve high-EV options for future matchdays is a form of multi-period portfolio planning.

---

## The Game

"Bamboozle World Cup" is a social prediction game played among friends during the 2026 FIFA World Cup. Players pick one team per matchday to win across 18 group-stage matchdays, scoring points based on the game's tiered fixture system:

| Tier | Win | Loss | Edge Opportunity |
|------|-----|------|-----------------|
| **Heavy Favourite** | +1 | 0 | Safe anchor — no downside |
| **Likely** | +2 | -1 | Moderate risk/reward |
| **Contested** | +3 | -1 | High risk/reward |
| **Underdog** | +5 | -1 | Explosive — if the game mis-tiers a fixture |

The key constraint: **you cannot pick the same team twice**. Final league positions determine how many "lives" you carry into a knockout round.

## The Insight

The game assigns tiers using a **static, pre-tournament ranking difference** baked into the website's JavaScript. But real match probabilities shift constantly as the tournament progresses. By comparing the game's hardcoded tiers against **live prediction market odds**, I could identify fixtures where the reward structure dramatically overvalues or undervalues a team — classic expected value (EV) exploitation.

---

## How I Built This (AI-Assisted, Human-Directed)

This project was built iteratively across three gameweeks using an AI coding assistant. Each phase below shows the **prompt I gave** and the **output it produced**, demonstrating how I decomposed a fuzzy real-world problem into concrete, actionable analysis steps.

### Phase 1 — Exploration & Reverse Engineering (June 10th)

> **My approach:** Understand the game mechanics, gather data, and build the analytical foundation.

| Step | What I Did | What the AI Built |
|------|-----------|-------------------|
| **Understand the domain** | Downloaded historical World Cup match data from GitHub | [`fetch_wc_data.py`](fetch_wc_data.py) — Fetched and split data for the last 10 World Cups |
| **Test a hypothesis** | Asked: *"Do host nations outperform at home World Cups?"* (2026 is hosted by USA/Mexico/Canada) | [`evaluate_hosts.py`](evaluate_hosts.py) — Elo-based analysis comparing host PPM at home vs. away tournaments, with [visualisation](host_performance_comparison.png) |
| **Reverse-engineer the game** | Extracted the 810KB JavaScript bundle from the game's webpage and asked the AI to find the tiering logic | [`extract_logic.py`](extract_logic.py) — Parsed the JS to extract all 72 fixtures, their tiers, and the favoured/underdog designation into [`bwc_fixtures_tiers.csv`](final/bwc_fixtures_tiers.csv) |
| **Understand the EV landscape** | Asked for a theoretical EV analysis across all tiers and win probabilities | [`strategy_analysis.py`](strategy_analysis.py) — Calculated breakeven win probabilities for each tier (e.g., Contested breaks even at 25%, Underdog at 16.7%) |
| **First EV model (bookmaker odds)** | Pointed at a CSV of bookmaker odds from football-data.co.uk | [`calculate_ev.py`](calculate_ev.py) — Merged bookmaker implied probabilities with game tiers to find the first set of EV exploits |
| **Second EV model (Elo ratings)** | When live odds scraping failed due to anti-bot protection, pivoted to Elo ratings | [`calculate_ev_elo.py`](calculate_ev_elo.py) — Built a full Bradley-Terry model using Elo ratings with home advantage adjustment for host nations |
| **Third EV model (Polymarket)** | Manually collected prediction market odds from Polymarket and fed them in as a CSV | [`calculate_poly_real.py`](calculate_poly_real.py) — The definitive model: direct match win/draw/loss probabilities from a liquid prediction market, eliminating the need to infer match odds from tournament-winner odds |

**Key strategic decision:** I chose Polymarket match-level odds over bookmaker odds or Elo models because they provide the cleanest signal — no overround to remove, no model assumptions about draw rates, and they update in real-time with market sentiment.

### Phase 2 — Gameweek 2 Refinement (June 18th)

> **My prompt:** *Refreshed Polymarket odds CSV for the new matchday window*

| What Changed | Output |
|-------------|--------|
| Updated odds data reflecting 1 week of tournament results | [`Polymarket odds 18th June.csv`](final/Polymarket%20odds%2018th%20June.csv) |
| Streamlined the EV script — removed the MHTML parsing complexity from Phase 1, standardised the team name normalisation | [`calculate_ev_june18.py`](calculate_ev_june18.py) |
| Cleaner output with proper normalisation of probabilities (sum to 1.0) | [`bwc_ev_analysis_june18.csv`](final/bwc_ev_analysis_june18.csv) |

### Phase 3 — Final Gameweek & Optimal Picks (June 24th)

> **My prompts:**
> 1. *"Read the rules file in /final to understand the world cup prediction game I'm playing"*
> 2. *"Use the Polymarket odds for 24th June to calculate the EV of each result, and recommend my final picks"*

By this point the workflow was refined. I provided:
- A clean CSV with odds **and** the game's tier/favoured metadata pre-merged
- A clear ask: calculate EV per matchday and recommend picks

The AI produced [`calculate_ev_june24.py`](calculate_ev_june24.py) with matchday-by-matchday rankings, and surfaced the key finding: **Netherlands (EV: 1.596) and Spain (EV: 1.574) were the two highest-value picks of the entire gameweek** — both cases where the game's tiering dramatically undervalued the actual favourite.

---

## The Strategy (Documented in [`strategy.md`](final/strategy.md))

```
1. Use latest prediction market odds to exploit mis-tiered games via EV
2. Be aggressive in Gameweek 1 when others play conservative
3. Look ahead to avoid burning high-value teams too early
4. Rely on market odds, not personal judgement — the crowd is smarter than any individual model
```

## The Result

Unfortunately, I did not perform particularly well in this competition. I believe that this is due to the near-random and low match count nature of tournament football which make the prediction of specific match results very difficult. E.g., how could you haved predicted Cape Verde would draw with Spain, or that Paraguay would knock out Germany. If I had the time, a thorough analysis of my predictions, including a retrospective comparison to predictions based on FIFA rankings, Kalshi, and other market maker odds as data sources would be interesting. 

---

## Project Structure

```
boozle/
├── final/                          # Outputs and reference data
│   ├── game_rules.txt              # Game rules (extracted from site)
│   ├── strategy.md                 # Strategic notes
│   ├── bwc_fixtures_tiers.csv      # All 72 fixtures with tiers (reverse-engineered)
│   ├── Polymarket odds *.csv       # Raw prediction market data (3 snapshots)
│   └── bwc_ev_analysis_*.csv       # EV analysis outputs per gameweek
├── world_cup_results/              # Historical WC match data (1986-2022)
├── fetch_wc_data.py                # Data collection
├── evaluate_hosts.py               # Host nation advantage analysis
├── extract_logic.py                # JS reverse engineering of game logic
├── strategy_analysis.py            # Theoretical EV/breakeven analysis
├── calculate_ev.py                 # EV model v1 (bookmaker odds)
├── calculate_ev_elo.py             # EV model v2 (Elo ratings)
├── calculate_poly_ev.py            # EV model v3a (Polymarket tournament odds)
├── calculate_poly_real.py          # EV model v3b (Polymarket match odds) ← GW1
├── calculate_ev_june18.py          # EV model — Gameweek 2
├── calculate_ev_june24.py          # EV model — Gameweek 3
└── host_performance_comparison.png # Host advantage visualisation
```

---

## Tech Stack

- **Python 3.11** (pandas, matplotlib, seaborn, BeautifulSoup)
- **Data sources:** Polymarket (prediction markets), football-data.co.uk (bookmaker odds), GitHub (historical results)
- **AI assistant:** Google Antigravity (Gemini / Claude models)
- **Package management:** uv

---

*Built during the FIFA World Cup 2026 group stages (June 10–28, 2026).*
