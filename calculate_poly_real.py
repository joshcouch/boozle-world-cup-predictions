import pandas as pd

# Load Polymarket odds
try:
    poly_df = pd.read_csv('final/Polymarket odds 10th June.csv', header=None)
    poly_df.columns = ['Date', 'Time', 'Home', 'HomeProb', 'DrawProb', 'Away', 'AwayProb']
    poly_df = poly_df.iloc[1:].copy()
except Exception as e:
    print(f"Error reading Polymarket CSV: {e}")
    exit()

def clean_prob(p):
    if isinstance(p, str):
        p = p.replace('%', '').strip()
        try:
            return float(p) / 100.0
        except:
            return 0.001
    return 0.001

poly_df['HomeProb'] = poly_df['HomeProb'].apply(clean_prob)
poly_df['DrawProb'] = poly_df['DrawProb'].apply(clean_prob)
poly_df['AwayProb'] = poly_df['AwayProb'].apply(clean_prob)

name_mapping = {
    "Czechia": "Czech Republic", 
    "Korea Republic": "South Korea", 
    "Bosnia-Herzegovina": "Bosnia", 
    "Türkiye": "Turkey", 
    "Curaçao": "Curacao",
    "Côte D'Ivoire": "Ivory Coast",
    "Cabo Verde": "Cape Verde",
    "IR Iran": "Iran"
}

def norm_name(name):
    for poly_name, tier_name in name_mapping.items():
        if name == poly_name:
            return tier_name
        if name == tier_name:
            return poly_name
    return name

new_odds_dict = {}
for _, row in poly_df.iterrows():
    home = norm_name(row['Home'].strip())
    away = norm_name(row['Away'].strip())
    match_key = " vs ".join(sorted([home, away]))
    
    new_odds_dict[match_key] = {
        home: row['HomeProb'],
        away: row['AwayProb'],
        'Draw': row['DrawProb']
    }

print("Loaded Polymarket match odds for", len(new_odds_dict), "matches")

tiers_df = pd.read_csv('final/bwc_fixtures_tiers.csv')
merged_rows = []
unmatched = []

for _, row in tiers_df.iterrows():
    match = row['match']
    teams = match.split(" vs ")
    if len(teams) != 2: continue
    
    home_team = teams[0]
    away_team = teams[1]
    
    mapped_home = norm_name(home_team)
    mapped_away = norm_name(away_team)
    
    match_key = " vs ".join(sorted([mapped_home, mapped_away]))
    
    if match_key not in new_odds_dict:
        match_key_orig = " vs ".join(sorted([home_team, away_team]))
        if match_key_orig in new_odds_dict:
            match_key = match_key_orig
        else:
            # specifically for Czechia/South Korea
            if match == "South Korea vs Czechia":
                match_key = " vs ".join(sorted(["South Korea", "Czechia"]))
                
            if match_key not in new_odds_dict:
                unmatched.append(match)
                continue
            
    odds = new_odds_dict[match_key]
    
    prob_home = odds.get(mapped_home, odds.get(home_team))
    prob_away = odds.get(mapped_away, odds.get(away_team))
    prob_draw = odds['Draw']
    
    total = prob_home + prob_away + prob_draw
    prob_home /= total
    prob_away /= total
    prob_draw /= total
    
    favored = row['favored']
    if favored == home_team:
        prob_fav = prob_home
        prob_und = prob_away
    else:
        prob_fav = prob_away
        prob_und = prob_home
        
    tier = row['tier']
    
    def calc_ev(prob_win, tier_pts_win, tier_pts_loss):
        prob_loss = 1 - prob_win
        return (prob_win * tier_pts_win) + (prob_loss * tier_pts_loss)
        
    if tier == 'Heavy Fave':
        ev_fav = calc_ev(prob_fav, 1, 0)
        ev_und = calc_ev(prob_und, 5, -1)
    elif tier == 'Likely':
        ev_fav = calc_ev(prob_fav, 2, -1)
        ev_und = calc_ev(prob_und, 5, -1)
    elif tier == 'Contested':
        ev_fav = calc_ev(prob_fav, 3, -1)
        ev_und = calc_ev(prob_und, 3, -1) 
        
    merged_rows.append({
        'Match': match,
        'Tier': tier,
        'Favored': favored,
        'Underdog': row['underdog'],
        'Prob_Fav': round(prob_fav, 3),
        'Prob_Und': round(prob_und, 3),
        'Prob_Draw': round(prob_draw, 3),
        'EV_Favored': round(ev_fav, 3),
        'EV_Underdog': round(ev_und, 3),
    })

df_ev = pd.DataFrame(merged_rows)
df_ev.to_csv('final/bwc_ev_analysis_polymarket_real.csv', index=False)

if unmatched:
    print(f"Failed to match {len(unmatched)} fixtures: {unmatched[:5]}")

picks = []
for _, row in df_ev.iterrows():
    picks.append({'Match': row['Match'], 'Pick': row['Favored'], 'Tier': row['Tier'], 'EV': row['EV_Favored'], 'Prob': row['Prob_Fav']})
    picks.append({'Match': row['Match'], 'Pick': row['Underdog'], 'Tier': 'Underdog' if row['Tier'] != 'Contested' else 'Contested', 'EV': row['EV_Underdog'], 'Prob': row['Prob_Und']})
    
df_picks = pd.DataFrame(picks).sort_values(by='EV', ascending=False)
print("\n--- TOP 10 HIGHEST EV PICKS (POLYMARKET) ---")
print(df_picks.head(10))

print("\n--- BIGGEST 'MIS-TIERS' (High Win Prob in Contested/Underdog Tiers) ---")
print(df_picks[(df_picks['Tier'].isin(['Contested', 'Underdog'])) & (df_picks['Prob'] > 0.45)].sort_values(by='EV', ascending=False).head(10))

strategy = f"""# Bamboozle World Cup 2026 Strategy (Polymarket EV)

Based on live prediction market odds vs the hardcoded tiering system in the game.

## The Edge
The game classifies fixtures into tiers ('Heavy Fave', 'Likely', 'Contested', 'Underdog') based on a static, pre-tournament Elo ranking difference. By comparing the True Match Win Probability (from Polymarket) to the Tier points reward (+3 for Contested, +5 for Underdog), we find high-EV exploits where the game has mis-tiered the fixture.

## Top Picks Overview
1.  Target "Contested" (+3 pts) matches where the team actually has a >50% win probability.
2.  Target "Underdog" (+5 pts) matches where the team is not actually a massive underdog.
3.  Use "Heavy Fave" (+1 pt, 0 loss) only as a safe anchor when you must protect your leaderboard position.

## Highest Expected Value (EV) Exploit Picks

{df_picks.head(15).to_string(index=False)}

## Key Takeaway for GW1
Lock in those high EV 'Contested' (+3) matches where Polymarket actually has them favored to win.
"""
with open('final/strategy.md', 'w') as f:
    f.write(strategy)
