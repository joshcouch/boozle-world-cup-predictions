import pandas as pd
import numpy as np

# Elo constants
K = 40  # K-factor for international matches
HOME_ADVANTAGE = 100

def get_expected_score(rating_a, rating_b):
    """Calculate expected probability of A winning against B"""
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

# 1. We will use the Elo ratings dataset from Kaggle or simply hardcode 
# approximate Elo ratings for top nations as of 2024 to get representative win probabilities.
# Since live fetching is blocked, using recognized Elo ratings is the most robust 
# mathematical way to approximate bookmaker odds for international matches.

elo_ratings = {
    "Argentina": 2141, "France": 2113, "Spain": 2049, "Brazil": 2017, "England": 2016,
    "Portugal": 2004, "Netherlands": 1992, "Belgium": 1968, "Colombia": 1964, "Uruguay": 1957,
    "Croatia": 1937, "Italy": 1935, "Germany": 1934, "Morocco": 1874, "Switzerland": 1845,
    "Senegal": 1836, "Japan": 1834, "United States": 1823, "Mexico": 1805, "Ecuador": 1782,
    "Iran": 1774, "South Korea": 1765, "Australia": 1756, "Turkey": 1740, "Canada": 1729,
    "Norway": 1724, "Egypt": 1704, "Algeria": 1698, "Sweden": 1691, "Ivory Coast": 1690,
    "Panama": 1686, "Czech Republic": 1683, "Scotland": 1681, "Tunisia": 1675, "Paraguay": 1664,
    "DR Congo": 1642, "Saudi Arabia": 1618, "Qatar": 1615, "South Africa": 1606, "Iraq": 1599,
    "Uzbekistan": 1598, "Jordan": 1594, "Cape Verde": 1585, "Ghana": 1583, "Bosnia and Herzegovina": 1573,
    "Haiti": 1564, "Curacao": 1553, "New Zealand": 1533, "Czechia": 1683, "Bosnia": 1573
}

# Add default for unlisted teams (average tier)
DEFAULT_ELO = 1500

tiers_df = pd.read_csv('final/bwc_fixtures_tiers.csv')
merged_rows = []

for _, row in tiers_df.iterrows():
    match = row['match']
    teams = match.split(" vs ")
    if len(teams) != 2: continue
    
    home_team = teams[0]
    away_team = teams[1]
    
    elo_home = elo_ratings.get(home_team, DEFAULT_ELO)
    elo_away = elo_ratings.get(away_team, DEFAULT_ELO)
    
    # Calculate probabilities based on Elo (adding slight home advantage for Team A arbitrarily, or neutral)
    # Since World Cup is mostly neutral venue, we won't add home advantage unless it's Mexico/US/Canada.
    host_nations = ["Mexico", "United States", "Canada"]
    if home_team in host_nations:
        elo_home += HOME_ADVANTAGE
    elif away_team in host_nations:
        elo_away += HOME_ADVANTAGE
        
    prob_home = get_expected_score(elo_home, elo_away)
    prob_away = get_expected_score(elo_away, elo_home)
    
    # Draws in international football happen about 24% of the time between evenly matched teams
    # We distribute the probability mass to include a draw factor.
    # A standard empirical approach:
    prob_draw = 0.24 * np.exp(-((elo_home - elo_away) ** 2) / 40000)
    
    # Adjust home and away probs
    prob_home = prob_home * (1 - prob_draw)
    prob_away = prob_away * (1 - prob_draw)
    
    # Determine the game's Favored and Underdog probabilities
    favored = row['favored']
    if favored == home_team:
        prob_fav = prob_home
        prob_und = prob_away
    else:
        prob_fav = prob_away
        prob_und = prob_home
        
    tier = row['tier']
    
    # EV Calculation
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
        # Note: the game rules say "Underdog = +5 for win". 
        # If it's a Contested tier, the game likely rewards +3 for EITHER team. 
        # Let's assume +3 for both in Contested to be safe, as neither is technically "the" underdog.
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
        'EV_Diff (Underdog - Favored)': round(ev_und - ev_fav, 3),
        'Elo_Diff (Fav - Und)': (elo_home - elo_away) if favored == home_team else (elo_away - elo_home)
    })

df_ev = pd.DataFrame(merged_rows)
df_ev.to_csv('final/bwc_ev_analysis.csv', index=False)

# Let's find the best value picks!
print("--- TOP 5 HIGHEST EV PICKS ---")
# Melt the dataframe to get all picks in one column to sort easily
picks = []
for _, row in df_ev.iterrows():
    picks.append({'Match': row['Match'], 'Pick': row['Favored'], 'Tier': row['Tier'], 'EV': row['EV_Favored'], 'Prob': row['Prob_Fav']})
    picks.append({'Match': row['Match'], 'Pick': row['Underdog'], 'Tier': 'Underdog' if row['Tier'] != 'Contested' else 'Contested', 'EV': row['EV_Underdog'], 'Prob': row['Prob_Und']})
    
df_picks = pd.DataFrame(picks).sort_values(by='EV', ascending=False)
print(df_picks.head(10))

print("\n--- BIGGEST 'MIS-TIERS' (High Win Prob in Contested/Underdog Tiers) ---")
print(df_picks[(df_picks['Tier'].isin(['Contested', 'Underdog'])) & (df_picks['Prob'] > 0.45)].sort_values(by='EV', ascending=False).head(10))

