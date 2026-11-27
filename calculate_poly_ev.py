import re
import pandas as pd
from bs4 import BeautifulSoup
import quopri

# Load the MHTML file
with open('final/2026 World Cup Odds & Predictions _ Polymarket.mhtml', 'r', encoding='utf-8', errors='ignore') as f:
    content = f.read()

# MHTML uses quoted-printable encoding, we need to decode it first
decoded_content = quopri.decodestring(content).decode('utf-8', errors='ignore')

# Use BeautifulSoup to parse the HTML part
soup = BeautifulSoup(decoded_content, 'lxml')

# Polymarket usually lists teams and their probabilities (e.g., "Brazil", "15%")
# We'll look for team names and the adjacent percentage
teams_prob = {}

# List of all possible World Cup teams to search for
world_cup_teams = [
    "France", "Spain", "Argentina", "England", "Portugal", "Brazil", "Netherlands", "Morocco", 
    "Belgium", "Germany", "Croatia", "Colombia", "Senegal", "Mexico", "United States", "Uruguay", 
    "Japan", "Switzerland", "Iran", "Turkey", "Ecuador", "Austria", "South Korea", "Australia", 
    "Algeria", "Egypt", "Canada", "Norway", "Panama", "Ivory Coast", "Sweden", "Paraguay", 
    "Czechia", "Scotland", "Tunisia", "DR Congo", "Uzbekistan", "Qatar", "Iraq", "South Africa", 
    "Saudi Arabia", "Jordan", "Bosnia", "Cape Verde", "Ghana", "Curacao", "Haiti", "New Zealand",
    "Bosnia and Herzegovina", "Czech Republic"
]

# A more robust regex approach for Polymarket's structure
# Often it's <div...><p>Team Name</p>...<p>15%</p></div> or similar
for team in world_cup_teams:
    # Look for the team name
    team_elements = soup.find_all(string=re.compile(fr'^\s*{team}\s*$', re.IGNORECASE))
    for el in team_elements:
        # Traverse up and look for a percentage nearby
        parent = el.parent
        for _ in range(4): # Look up to 4 levels up
            if parent:
                text = parent.get_text()
                # Find something like "15%" or "15.5%" or "<1%"
                match = re.search(r'(<)?(\d+(?:\.\d+)?)\s*%', text)
                if match:
                    val = float(match.group(2))
                    if match.group(1) == '<':
                        val = 0.5 # assign a small value for <1%
                    teams_prob[team] = val / 100.0 # Store as decimal probability
                    break
            parent = parent.parent
        if team in teams_prob:
            break

# Also try a purely regex based approach on the decoded text if soup fails
if len(teams_prob) < 10:
    for team in world_cup_teams:
        if team in teams_prob: continue
        # Look for "Team Name... 15%"
        match = re.search(fr'{team}.*?((?:<)?\d+(?:\.\d+)?)\s*%', decoded_content, re.IGNORECASE | re.DOTALL)
        if match:
            # But this is risky if the % is far away. Let's restrict the distance.
            match = re.search(fr'{team}.{{0,200}}?((?:<)?\d+(?:\.\d+)?)\s*%', decoded_content, re.IGNORECASE | re.DOTALL)
            if match:
                val_str = match.group(1)
                if val_str.startswith('<'):
                    val = 0.005
                else:
                    val = float(val_str) / 100.0
                teams_prob[team] = val

print(f"Extracted probabilities for {len(teams_prob)} teams.")
for k, v in list(teams_prob.items())[:10]:
    print(f"{k}: {v*100:.1f}%")

# Now recalculate EV
tiers_df = pd.read_csv('final/bwc_fixtures_tiers.csv')
merged_rows = []

# If a team isn't listed, assign a very small baseline probability
DEFAULT_PROB = 0.001

for _, row in tiers_df.iterrows():
    match = row['match']
    teams = match.split(" vs ")
    if len(teams) != 2: continue
    
    home_team = teams[0]
    away_team = teams[1]
    
    # Normalize names for dict lookup
    def get_prob(t):
        if t in teams_prob: return teams_prob[t]
        if t == "Czechia" and "Czech Republic" in teams_prob: return teams_prob["Czech Republic"]
        if t == "Bosnia" and "Bosnia and Herzegovina" in teams_prob: return teams_prob["Bosnia and Herzegovina"]
        return DEFAULT_PROB
        
    p_win_tournament_home = get_prob(home_team)
    p_win_tournament_away = get_prob(away_team)
    
    # Convert tournament win prob to match win prob
    # Bradley-Terry / Bradley-Terry-Luce model approximation:
    # P(A beats B) = P(A) / (P(A) + P(B))
    
    total_p = p_win_tournament_home + p_win_tournament_away
    
    if total_p == 0:
        prob_home = 0.38 # base assuming draw is 24%
        prob_away = 0.38
    else:
        # Base BT model gives win probability excluding draws
        # Let's assume a flat 24% draw rate for closely matched teams, scaling down for mismatches
        bt_home = p_win_tournament_home / total_p
        bt_away = p_win_tournament_away / total_p
        
        # Draw probability empirical model based on BT difference
        prob_draw = 0.24 * (1 - abs(bt_home - bt_away))
        
        prob_home = bt_home * (1 - prob_draw)
        prob_away = bt_away * (1 - prob_draw)
        
    # Determine the game's Favored and Underdog probabilities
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
df_ev.to_csv('final/bwc_ev_analysis_polymarket.csv', index=False)

print("\n--- TOP 5 HIGHEST EV PICKS (POLYMARKET) ---")
picks = []
for _, row in df_ev.iterrows():
    picks.append({'Match': row['Match'], 'Pick': row['Favored'], 'Tier': row['Tier'], 'EV': row['EV_Favored'], 'Prob': row['Prob_Fav']})
    picks.append({'Match': row['Match'], 'Pick': row['Underdog'], 'Tier': 'Underdog' if row['Tier'] != 'Contested' else 'Contested', 'EV': row['EV_Underdog'], 'Prob': row['Prob_Und']})
    
df_picks = pd.DataFrame(picks).sort_values(by='EV', ascending=False)
print(df_picks.head(10))

print("\n--- BIGGEST 'MIS-TIERS' (High Win Prob in Contested/Underdog Tiers) ---")
print(df_picks[(df_picks['Tier'].isin(['Contested', 'Underdog'])) & (df_picks['Prob'] > 0.45)].sort_values(by='EV', ascending=False).head(10))
