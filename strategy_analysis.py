import pandas as pd
import numpy as np

def calculate_ev(win_prob, tier):
    if tier == 'Heavy Fave':
        return win_prob * 1 + (1 - win_prob) * 0
    elif tier == 'Likely':
        return win_prob * 2 + (1 - win_prob) * -1
    elif tier == 'Contested':
        return win_prob * 3 + (1 - win_prob) * -1
    elif tier == 'Underdog':
        return win_prob * 5 + (1 - win_prob) * -1
    return 0

# Example Win Probabilities based on typical implied odds
# Heavy Fave: 75%+, Likely: 55-74%, Contested: 35-54%, Underdog: <35%
probs = np.linspace(0.05, 0.95, 19)
tiers = ['Heavy Fave', 'Likely', 'Contested', 'Underdog']

results = []
for p in probs:
    for t in tiers:
        results.append({'Win Prob': p, 'Tier': t, 'EV': calculate_ev(p, t)})

df_ev = pd.DataFrame(results)

# Find breakeven probabilities (where EV = 0)
# Heavy Fave: Always >= 0
# Likely: 2p - (1-p) = 0 => 3p = 1 => p = 0.33
# Contested: 3p - (1-p) = 0 => 4p = 1 => p = 0.25
# Underdog: 5p - (1-p) = 0 => 6p = 1 => p = 0.167

print(df_ev.pivot(index='Win Prob', columns='Tier', values='EV'))
