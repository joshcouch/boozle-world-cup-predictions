import pandas as pd
import requests
from bs4 import BeautifulSoup
import re
import time
import random

# Load the fixtures we extracted from the JS logic
try:
    df = pd.read_csv('final/bwc_fixtures_tiers.csv')
except FileNotFoundError:
    print("Error: final/bwc_fixtures_tiers.csv not found.")
    exit()

def format_team_name(name):
    """Format team name for Oddschecker URL (e.g., 'South Africa' -> 'south-africa')"""
    name = name.lower()
    name = name.replace(" ", "-")
    # Handling specific Oddschecker naming quirks if necessary
    name = name.replace("d.r.-congo", "dr-congo")
    name = name.replace("czechia", "czech-republic") 
    name = name.replace("south-korea", "korea-republic") # Sometimes they use this
    name = name.replace("bosnia", "bosnia-and-herzegovina")
    return name

def scrape_oddschecker(team_a, team_b):
    """Scrape odds for a specific match"""
    team_a_fmt = format_team_name(team_a)
    team_b_fmt = format_team_name(team_b)
    
    url = f"https://www.oddschecker.com/football/world-cup/{team_a_fmt}-v-{team_b_fmt}/winner"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://www.oddschecker.com/football/world-cup'
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            print(f"[{response.status_code}] Failed to fetch {url}")
            # Try alternate naming for USA/Korea etc if 404
            if "united-states" in url:
                url = url.replace("united-states", "usa")
                response = requests.get(url, headers=headers, timeout=10)
            if response.status_code != 200:
                return None, None, None

        soup = BeautifulSoup(response.text, 'lxml')
        
        # Oddschecker puts the main odds in a table with id 'oddsTableContainer' or similar classes
        # The structure is usually 3 rows for Home, Draw, Away.
        # We want to extract the fractional/decimal odds and average them.
        
        # This is a simplified extraction logic assuming a specific structure.
        # Sites like Oddschecker heavily obfuscate their odds to prevent scraping,
        # often loading them via JS or using random class names.
        
        odds_table = soup.find('div', {'id': 'oddsTableContainer'})
        if not odds_table:
            # Let's try to look for the data-best-dig attribute which holds decimal odds
            odds_elements = soup.find_all('td', attrs={'data-best-dig': True})
            if not odds_elements:
                print(f"Could not find odds data on page for {team_a} vs {team_b}")
                return None, None, None
                
        # To get the average, we'd need to map the rows (Home, Draw, Away)
        # Since scraping this is complex and fragile, let's grab the best odds first
        
        best_home = best_draw = best_away = None
        
        # Find the rows corresponding to the outcomes
        rows = soup.select('tr.diff-row.evRow')
        
        if len(rows) >= 3:
            def get_avg_from_row(row):
                # Extract all data-odig (decimal odds) from the row
                odds = []
                for td in row.select('td[data-odig]'):
                    try:
                        odds.append(float(td['data-odig']))
                    except:
                        pass
                if odds:
                    return sum(odds) / len(odds)
                return None

            avg_home = get_avg_from_row(rows[0])
            avg_draw = get_avg_from_row(rows[1])
            avg_away = get_avg_from_row(rows[2])
            
            return avg_home, avg_draw, avg_away
            
        else:
            print(f"Could not parse rows for {team_a} vs {team_b}")
            return None, None, None

    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return None, None, None

# Test with just the first match to see if the structure works
first_row = df.iloc[0]
teams = first_row['match'].split(" vs ")
print(f"Testing scraper for: {teams[0]} vs {teams[1]}")
h, d, a = scrape_oddschecker(teams[0], teams[1])

if h and d and a:
    print(f"Success! Avg Odds -> Home: {h:.2f}, Draw: {d:.2f}, Away: {a:.2f}")
else:
    print("Failed to extract odds. The site might be blocking us or the HTML structure is different.")
