import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

def evaluate_host_performance():
    # Load data
    matches = pd.read_csv('matches.csv')
    hosts = pd.read_csv('host_countries.csv')
    tournaments = pd.read_csv('tournaments.csv')
    
    # Filter for Men's World Cup only
    mens_tournaments = tournaments[tournaments['tournament_name'].str.contains("Men's")]['tournament_id'].tolist()
    matches = matches[matches['tournament_id'].isin(mens_tournaments)]
    hosts = hosts[hosts['tournament_id'].isin(mens_tournaments)]

    # List to store results
    results = []

    # Get all unique host teams across all tournaments
    unique_hosts = hosts[['team_id', 'team_name']].drop_duplicates()

    for _, host_row in unique_hosts.iterrows():
        team_id = host_row['team_id']
        team_name = host_row['team_name']
        
        # Get tournaments where this team was a host
        host_tournament_ids = hosts[hosts['team_id'] == team_id]['tournament_id'].tolist()
        
        for t_id in host_tournament_ids:
            # Performance as host
            host_matches = matches[
                (matches['tournament_id'] == t_id) & 
                ((matches['home_team_id'] == team_id) | (matches['away_team_id'] == team_id))
            ]
            
            if host_matches.empty:
                continue
                
            def calc_points(row, tid):
                if row['home_team_id'] == tid:
                    if row['home_team_win'] == 1: return 3
                    if row['draw'] == 1: return 1
                    return 0
                else:
                    if row['away_team_win'] == 1: return 3
                    if row['draw'] == 1: return 1
                    return 0

            host_pts = host_matches.apply(lambda r: calc_points(r, team_id), axis=1).sum()
            host_ppm = host_pts / len(host_matches)
            
            # Performance in OTHER world cups
            other_matches = matches[
                (matches['tournament_id'] != t_id) & 
                ((matches['home_team_id'] == team_id) | (matches['away_team_id'] == team_id))
            ]
            
            if not other_matches.empty:
                other_pts = other_matches.apply(lambda r: calc_points(r, team_id), axis=1).sum()
                other_ppm = other_pts / len(other_matches)
            else:
                other_ppm = 0 # Or NaN
                
            results.append({
                'Team': team_name,
                'Tournament': t_id,
                'Year': int(t_id.split('-')[1]),
                'Home PPM': host_ppm,
                'Other PPM': other_ppm,
                'Diff': host_ppm - other_ppm
            })

    df_results = pd.DataFrame(results).sort_values('Year')
    
    # Save the analysis result to CSV
    df_results.to_csv('host_performance_analysis.csv', index=False)
    print("Saved host_performance_analysis.csv")

    # Plotting
    plt.figure(figsize=(14, 8))
    
    # Melting for seaborn
    df_plot = df_results.melt(id_vars=['Team', 'Year', 'Tournament'], 
                               value_vars=['Home PPM', 'Other PPM'],
                               var_name='Location', value_name='Points Per Match')
    
    # Create labels for X axis: "Team (Year)"
    df_plot['Label'] = df_plot['Team'] + " (" + df_plot['Year'].astype(str) + ")"
    
    sns.set_theme(style="whitegrid")
    ax = sns.barplot(data=df_plot, x='Label', y='Points Per Match', hue='Location')
    
    plt.xticks(rotation=45, ha='right')
    plt.title('Host Nation Performance: Home Tournament vs. All Other World Cups', fontsize=16)
    plt.ylabel('Average Points Per Match (3=Win, 1=Draw)', fontsize=12)
    plt.xlabel('Host Team (Year)', fontsize=12)
    plt.tight_layout()
    
    plt.savefig('host_performance_comparison.png')
    print("Saved host_performance_comparison.png")

if __name__ == "__main__":
    evaluate_host_performance()
