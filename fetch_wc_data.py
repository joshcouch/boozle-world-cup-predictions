import pandas as pd
import requests
import os

def fetch_world_cup_data():
    url = "https://raw.githubusercontent.com/jfjelstul/worldcup/master/data-csv/matches.csv"
    output_dir = "world_cup_results"
    
    print(f"Fetching data from {url}...")
    try:
        # Using pandas to read directly from URL
        df = pd.read_csv(url)
    except Exception as e:
        print(f"Error fetching data: {e}")
        return

    # List of the past 10 World Cups (tournament_id format based on research)
    tournaments = [
        "WC-1986", "WC-1990", "WC-1994", "WC-1998", "WC-2002",
        "WC-2006", "WC-2010", "WC-2014", "WC-2018", "WC-2022"
    ]

    for tournament_id in tournaments:
        print(f"Processing {tournament_id}...")
        # Filter for the specific tournament
        tournament_df = df[df['tournament_id'] == tournament_id]
        
        if tournament_df.empty:
            print(f"No data found for {tournament_id}")
            continue
            
        # Clean up filename (e.g., WC-1986 -> world_cup_1986.csv)
        year = tournament_id.split("-")[1]
        file_path = os.path.join(output_dir, f"world_cup_{year}.csv")
        
        # Save to CSV
        tournament_df.to_csv(file_path, index=False)
        print(f"Saved {file_path}")

if __name__ == "__main__":
    fetch_world_cup_data()
