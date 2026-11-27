import pandas as pd
import numpy as np

# Load Polymarket odds for June 24th
try:
    poly_df = pd.read_csv('final/Polymarket odds 24th June.csv', usecols=range(7))
    poly_df.columns = ['Date', 'Time', 'Team 1', 'Win Odds', 'Draw Odds', 'Team 2', 'Win Odds_Away']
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
    elif isinstance(p, (int, float)):
        if p > 1:
            return float(p) / 100.0
        return float(p)
    return 0.001

name_mapping = {
    "Bosnia-Herzegovina": "Bosnia",
    "Korea Republic": "South Korea",
    "Curaçao": "Curacao",
    "Côte d'Ivoire": "Ivory Coast",
    "Côte D'Ivoire": "Ivory Coast",
    "Türkiye": "Turkey",
    "Cabo Verde": "Cape Verde",
    "IR Iran": "Iran"
}

def norm_name(name):
    if not isinstance(name, str): return ""
    name = name.strip()
    for poly_name, tier_name in name_mapping.items():
        if name == poly_name or name == tier_name:
            return tier_name
    return name

# Create odds dictionary for matching
new_odds_dict = {}
for _, row in poly_df.iterrows():
    t1 = norm_name(row['Team 1'])
    t2 = norm_name(row['Team 2'])
    if not t1 or not t2: continue
    
    match_key = " vs ".join(sorted([t1, t2]))
    
    # Clean probabilities
    prob_t1 = clean_prob(row['Win Odds'])
    prob_draw = clean_prob(row['Draw Odds'])
    prob_t2 = clean_prob(row['Win Odds_Away'])
    
    new_odds_dict[match_key] = {
        t1: prob_t1,
        t2: prob_t2,
        'Draw': prob_draw
    }

print("Loaded Polymarket match odds for", len(new_odds_dict), "matches")

# Load tiers for matching
tiers_df = pd.read_csv('final/bwc_fixtures_tiers.csv')
merged_rows = []
unmatched = []

# Gameweek 3 corresponds to lines 50 to 73 in the bwc_fixtures_tiers.csv (indices 48 to 71)
gw3_tiers_df = tiers_df.iloc[48:72]

# Let's map each Matchday. 4 matches per Matchday.
# Matchday 13: 48-51
# Matchday 14: 52-55
# Matchday 15: 56-59
# Matchday 16: 60-63
# Matchday 17: 64-67
# Matchday 18: 68-71
# Let's assign Matchday number to each match in our loop

for idx, row in gw3_tiers_df.iterrows():
    match = row['match']
    teams = match.split(" vs ")
    if len(teams) != 2: continue
    
    t1, t2 = teams[0], teams[1]
    norm_t1, norm_t2 = norm_name(t1), norm_name(t2)
    
    match_key = " vs ".join(sorted([norm_t1, norm_t2]))
    
    # Let's assign matchday number
    matchday_num = 13 + (idx - 48) // 4
    
    if match_key not in new_odds_dict:
        unmatched.append(match)
        continue
        
    odds = new_odds_dict[match_key]
    
    # Identify which team is which
    prob_t1_val = odds.get(norm_t1, 0)
    prob_t2_val = odds.get(norm_t2, 0)
    prob_draw = odds['Draw']
    
    total = prob_t1_val + prob_t2_val + prob_draw
    if total > 0:
        prob_t1_val /= total
        prob_t2_val /= total
        prob_draw /= total
    
    favored = row['favored']
    underdog = row['underdog']
    
    if norm_name(favored) == norm_t1:
        prob_fav = prob_t1_val
        prob_und = prob_t2_val
    else:
        prob_fav = prob_t2_val
        prob_und = prob_t1_val
        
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
        # Both get contested reward (+3 / -1)
        ev_fav = calc_ev(prob_fav, 3, -1)
        ev_und = calc_ev(prob_und, 3, -1)
    else:
        ev_fav = 0
        ev_und = 0
        
    merged_rows.append({
        'Matchday': matchday_num,
        'Match': match,
        'Tier': tier,
        'Favored': favored,
        'Underdog': underdog,
        'Prob_Fav': round(prob_fav, 3),
        'Prob_Und': round(prob_und, 3),
        'Prob_Draw': round(prob_draw, 3),
        'EV_Favored': round(ev_fav, 3),
        'EV_Underdog': round(ev_und, 3),
    })

df_ev = pd.DataFrame(merged_rows)
output_path = 'final/bwc_ev_analysis_june24.csv'
df_ev.to_csv(output_path, index=False)
print(f"Saved analysis to {output_path}")

if unmatched:
    print(f"Failed to match {len(unmatched)} fixtures from tiers file: {unmatched}")

# Melt to get all options
picks = []
for _, row in df_ev.iterrows():
    picks.append({
        'Matchday': row['Matchday'],
        'Match': row['Match'],
        'Pick': row['Favored'],
        'Opponent': row['Underdog'],
        'Tier': row['Tier'],
        'Role': 'Favorite',
        'EV': row['EV_Favored'],
        'Prob': row['Prob_Fav']
    })
    picks.append({
        'Matchday': row['Matchday'],
        'Match': row['Match'],
        'Pick': row['Underdog'],
        'Opponent': row['Favored'],
        'Tier': 'Underdog' if row['Tier'] != 'Contested' else 'Contested',
        'Role': 'Underdog' if row['Tier'] != 'Contested' else 'Contested',
        'EV': row['EV_Underdog'],
        'Prob': row['Prob_Und']
    })
    
df_picks = pd.DataFrame(picks).sort_values(by='EV', ascending=False)
print("\n--- ALL PICKS SORTED BY EV ---")
print(df_picks.to_string(index=False))

# For each Matchday (13 to 18), let's print the options sorted by EV
for md in range(13, 19):
    print(f"\n--- MATCHDAY {md} ---")
    md_picks = df_picks[df_picks['Matchday'] == md].sort_values(by='EV', ascending=False)
    print(md_picks[['Pick', 'Opponent', 'Tier', 'EV', 'Prob']].to_string(index=False))
