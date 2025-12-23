import pandas as pd
import sys

file_path = "c:\\Users\\vishal\\Desktop\\SDP\\FINAL_DECEMBER_MENU_2025.xlsx"

try:
    with open("debug_output.txt", "w") as f:
        # Read first 20 rows to inspect structure
        f.write("--- First 20 rows of raw data ---\n")
        df = pd.read_excel(file_path, header=None, nrows=20)
        f.write(df.to_string() + "\n")
        
        f.write("\n\n--- Attempting to find header ---\n")
        REQUIRED_FIELDS = {'date', 'breakfast', 'lunch', 'dinner'}
        COLUMN_MAPPING = {
            'date': ['date', 'day', 'dt'],
            'breakfast': ['breakfast', 'bkfst', 'bf', 'break fast'],
            'lunch': ['lunch', 'lnch', 'lun'],
            'dinner': ['dinner', 'dnr', 'din', 'supper']
        }

        def normalize(col_name):
            col_lower = str(col_name).lower().strip()
            for standard, variants in COLUMN_MAPPING.items():
                if col_lower == standard or col_lower in variants:
                    return standard
                for var in variants:
                    if var in col_lower:
                        return standard
            return None

        for index, row in df.iterrows():
            row_values = [str(val).lower().strip() for val in row.values if pd.notna(val)]
            found_fields = set()
            for val in row_values:
                normalized = normalize(val)
                if normalized in REQUIRED_FIELDS:
                    found_fields.add(normalized)
            
            f.write(f"Row {index}: Found fields: {found_fields} | Raw: {row_values}\n")

except Exception as e:
    with open("debug_output.txt", "w") as f:
        f.write(f"Error: {e}")
