import pandas as pd
import os

files = ['WorldCup.xlsx', 'worldcup.xlsx', 'WorldCup2026.csv']
for f in files:
    if os.path.exists(f):
        print(f"--- Inspecting {f} ---")
        if f.endswith('.xlsx'):
            try:
                xl = pd.ExcelFile(f)
                print("Sheets:", xl.sheet_names)
                for sheet in xl.sheet_names:
                    df = xl.parse(sheet)
                    print(f"Sheet '{sheet}' head:")
                    print(df.head())
            except Exception as e:
                print(f"Error reading {f}: {e}")
        else:
            try:
                df = pd.read_csv(f)
                print(f"CSV columns: {df.columns.tolist()}")
                print(df.head(2))
            except Exception as e:
                print(f"Error reading {f}: {e}")
    else:
        print(f"{f} does not exist")
