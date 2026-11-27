import pandas as pd
import numpy as np

# Load tiers
tiers_df = pd.read_csv('final/bwc_fixtures_tiers.csv')
print("Tiers head:")
print(tiers_df.head(2))

# Load odds
odds_df = pd.read_csv('WorldCup2026.csv')
print("Odds head:")
print(odds_df[['Date', 'Home', 'Away', 'H_Avg', 'D_Avg', 'A_Avg']].head(2))

# Normalize names (lowercase, remove spaces) for merging
def norm_name(name):
    if not isinstance(name, str): return ""
    return name.lower().replace(" ", "").replace("&", "and")

# We need to map the tiers_df matches to the odds_df matches
# We can do this by checking if both teams are in the match string
odds_df['norm_home'] = odds_df['Home'].apply(norm_name)
odds_df['norm_away'] = odds_df['Away'].apply(norm_name)

merged_rows = []
unmatched = []

for _, row in tiers_df.iterrows():
    # Split the match string (e.g., "Mexico vs South Africa")
    teams = row['match'].split(" vs ")
    if len(teams) != 2: continue
    t1, t2 = teams[0], teams[1]
    
    n_t1 = norm_name(t1)
    n_t2 = norm_name(t2)
    
    # Find match in odds
    match_odds = odds_df[((odds_df['norm_home'] == n_t1) & (odds_df['norm_away'] == n_t2)) | 
                         ((odds_df['norm_home'] == n_t2) & (odds_df['norm_away'] == n_t1))]
    
    if not match_odds.empty:
        # Get the first match (latest odds usually at top or bottom depending on file, we just take the first matched fixture)
        match_row = match_odds.iloc[0]
        
        # Determine odds for the favored and underdog teams
        if norm_name(row['favored']) == match_row['norm_home']:
            fav_odds = match_row['H_Avg']
            und_odds = match_row['A_Avg']
        else:
            fav_odds = match_row['A_Avg']
            und_odds = match_row['H_Avg']
            
        draw_odds = match_row['D_Avg']
        
        # Implied probabilities (with overround removal)
        implied_fav = 1 / fav_odds
        implied_und = 1 / und_odds
        implied_draw = 1 / draw_odds
        margin = implied_fav + implied_und + implied_draw
        
        prob_fav = implied_fav / margin
        prob_und = implied_und / margin
        prob_draw = implied_draw / margin
        
        # Calculate EV
        # 'Heavy Fave' = +1 point for a win, +0 for a loss
        # 'Likely' = +2 points for a win, -1 for a loss
        # 'Contested' = +3 points for a win, -1 for a loss
        # 'Underdog' = +5 points for a win, -1 for a loss
        
        def calc_ev(prob_win, tier_pts_win, tier_pts_loss):
            prob_loss = 1 - prob_win # Loss includes draw
            return (prob_win * tier_pts_win) + (prob_loss * tier_pts_loss)
            
        if row['tier'] == 'Heavy Fave':
            ev_fav = calc_ev(prob_fav, 1, 0)
            ev_und = calc_ev(prob_und, 5, -1) # Underdog pick in Heavy Fave is tier 'Underdog'
        elif row['tier'] == 'Likely':
            ev_fav = calc_ev(prob_fav, 2, -1)
            ev_und = calc_ev(prob_und, 5, -1)
        elif row['tier'] == 'Contested':
            ev_fav = calc_ev(prob_fav, 3, -1)
            ev_und = calc_ev(prob_und, 3, -1) # Wait, is picking the underdog in Contested 3 or 5?
            # Game rules say "Underdog = +5". The tier of the fixture might be "Contested", so both teams are Contested?
            # Actually, let's just calculate EV for picking the 'Favored' team according to the game logic, and 'Underdog' if applicable.
            
        merged_rows.append({
            'Match': row['match'],
            'Tier': row['tier'],
            'Favored': row['favored'],
            'Underdog': row['underdog'],
            'Prob_Fav': round(prob_fav, 3),
            'Prob_Und': round(prob_und, 3),
            'Odds_Fav': fav_odds,
            'Odds_Und': und_odds,
        })
    else:
        unmatched.append(row['match'])

print(f"Matched {len(merged_rows)} matches.")
if unmatched:
    print(f"Unmatched matches ({len(unmatched)}):", unmatched[:5])

pd.DataFrame(merged_rows).to_csv('final/ev_analysis_raw.csv', index=False)
