import re
import json

with open("boozle_page_logic.js", "r", encoding="utf-8") as f:
    content = f.read()

# Extract _u (rankings)
u_match = re.search(r'const _u=(\{.*?\})', content)
if u_match:
    u_str = u_match.group(1)
    # Basic cleanup to make it parseable JSON
    u_str = re.sub(r'([{,])([a-zA-Z0-9_ ]+):', r'\1"\2":', u_str)
    # Remove any extra quotes added to already quoted strings
    u_str = re.sub(r'""([^"]+)""', r'"\1"', u_str)
    
    try:
        rankings = json.loads(u_str)
    except Exception as e:
        print("Failed to parse _u:", e)
        rankings = {}
else:
    print("Could not find _u")
    rankings = {}

# Extract PL (Overrides)
pl_match = re.search(r'PL=(\{.*?\})', content)
if pl_match:
    pl_str = pl_match.group(1)
    pl_str = re.sub(r'([{,])([a-zA-Z0-9_ ]+):', r'\1"\2":', pl_str)
    try:
        pl = json.loads(pl_str)
    except:
        pl = {}
else:
    pl = {}

# Extract AL (Favored team overrides)
al_match = re.search(r'AL=(\{.*?\})', content)
if al_match:
    al_str = al_match.group(1)
    al_str = re.sub(r'([{,])([a-zA-Z0-9_ ]+):', r'\1"\2":', al_str)
    try:
        al = json.loads(al_str)
    except:
        al = {}
else:
    al = {}

# Extract ML (Matches)
ml_match = re.search(r'const ML=(\[\{.*?\}\])', content)
if ml_match:
    ml_str = ml_match.group(1)
    # Clean up keys for JSON parsing
    ml_str = re.sub(r'([{,])([a-zA-Z0-9_]+):', r'\1"\2":', ml_str)
    # ML contains template literals or complex strings, which makes standard json.loads fail
    # We can just regex out the teamA and teamB
    matches = []
    for team_match in re.finditer(r'"teamA":"([^"]+)","teamB":"([^"]+)"', ml_str):
        matches.append((team_match.group(1), team_match.group(2)))
else:
    print("Could not find ML")
    matches = []

# Game Logic
def get_tier(team_a, team_b):
    match_str = " vs ".join(sorted([team_a, team_b]))
    if match_str in pl:
        return pl[match_str]
    
    rank_a = rankings.get(team_a)
    rank_b = rankings.get(team_b)
    
    if rank_a is None or rank_b is None:
        return "Unknown"
        
    diff = abs(rank_a - rank_b)
    if diff >= 45:
        return "Heavy Fave"
    elif diff >= 20:
        return "Likely"
    else:
        return "Contested"

def get_favored(team_a, team_b):
    match_str = " vs ".join(sorted([team_a, team_b]))
    if match_str in al:
        return al[match_str]
        
    rank_a = rankings.get(team_a)
    rank_b = rankings.get(team_b)
    
    if rank_a is None or rank_b is None:
        return None
        
    if rank_a <= rank_b:
        return team_a
    return team_b

# Analyze
results = []
for team_a, team_b in matches:
    tier = get_tier(team_a, team_b)
    favored = get_favored(team_a, team_b)
    underdog = team_b if favored == team_a else team_a
    
    results.append({
        'match': f"{team_a} vs {team_b}",
        'tier': tier,
        'favored': favored,
        'underdog': underdog
    })

import pandas as pd
df = pd.DataFrame(results)
df.to_csv("bwc_fixtures_tiers.csv", index=False)
print(f"Extracted {len(matches)} matches and calculated their tiers.")
print(df.head())
