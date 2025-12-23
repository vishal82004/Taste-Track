import pandas as pd
from fastapi import UploadFile, HTTPException
from io import BytesIO
from typing import List, Optional, Dict, Any
from datetime import datetime, date
import docx
import re
from app.schemas.mess import MessMenuBase

class MenuParser:
    # Normalized column names mapped to possible variations (lowercase)
    COLUMN_MAPPING = {
        'date': ['date', 'day', 'dt'],
        'breakfast': ['breakfast', 'bkfst', 'bf', 'break fast'],
        'lunch': ['lunch', 'lnch', 'lun'],
        'dinner': ['dinner', 'dnr', 'din', 'supper']
    }

    REQUIRED_FIELDS = {'date', 'breakfast', 'lunch', 'dinner'}

    @classmethod
    async def parse_menu_file(cls, file: UploadFile) -> List[MessMenuBase]:
        filename = file.filename.lower()
        contents = await file.read()
        
        try:
            if filename.endswith('.xlsx') or filename.endswith('.xls'):
                return cls._parse_excel(contents)
            elif filename.endswith('.docx'):
                return cls._parse_docx(contents)
            else:
                raise HTTPException(status_code=400, detail="Unsupported file format. Use .xlsx, .xls or .docx")
        except Exception as e:
            # Re-raise HTTP exceptions, wrap others
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=400, detail=f"Error parsing file: {str(e)}")

    @classmethod
    def _parse_excel(cls, contents: bytes) -> List[MessMenuBase]:
        # 1. Read raw to find header AND context (Month/Year)
        try:
            df_raw = pd.read_excel(BytesIO(contents), header=None, nrows=20)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Could not read Excel content: {str(e)}")

        # 2. Extract Month/Year
        context_date = cls._extract_month_year(df_raw)
        if not context_date:
            # Default to next month if not found? Or current?
            # Let's assume current month/year if fail, but this file format relies on it.
            context_date = datetime.now()

        # 3. Find Header
        header_row_index = cls._find_header_row(df_raw)
        
        if header_row_index is None:
             raise HTTPException(status_code=400, detail="Could not find a valid menu header row (Date, Breakfast, Lunch, Dinner)")

        # 4. Read with correct header
        df = pd.read_excel(BytesIO(contents), header=header_row_index)
        
        return cls._extract_complex_data(df, context_date.month, context_date.year)

    @classmethod
    def _parse_docx(cls, contents: bytes) -> List[MessMenuBase]:
        try:
            doc = docx.Document(BytesIO(contents))
        except Exception as e:
             raise HTTPException(status_code=400, detail=f"Could not read Word document: {str(e)}")

        # Find the table that looks like a menu
        target_table = None
        header_row_idx = -1
        
        for table in doc.tables:
            # simple strategy: convert table to list of lists and check for headers
            rows_data = []
            for row in table.rows:
                rows_data.append([cell.text.strip() for cell in row.cells])
            
            # Create temporary DF to reuse header finding logic
            df_temp = pd.DataFrame(rows_data)
            idx = cls._find_header_row(df_temp)
            if idx is not None:
                target_table = table
                header_row_idx = idx
                break
        
        if not target_table:
            raise HTTPException(status_code=400, detail="No menu table found in the Word document")

        # Extract data from the found table
        data = []
        # keys will be the normalized column names
        keys = []
        
        # Get headers from the header row
        header_cells = [cell.text.strip() for cell in target_table.rows[header_row_idx].cells]
        for cell_text in header_cells:
            keys.append(cls._normalize_column_name(cell_text))

        # Extract rows
        for i in range(header_row_idx + 1, len(target_table.rows)):
            row_cells = [cell.text.strip() for cell in target_table.rows[i].cells]
            if not any(row_cells): # Skip empty rows
                continue
                
            # Map row data to keys
            row_dict = {}
            for j, key in enumerate(keys):
                if j < len(row_cells) and key:
                    row_dict[key] = row_cells[j]
            
            if 'date' in row_dict:
                data.append(row_dict)

        # Convert list of dicts to DataFrame for unified processing
        df = pd.DataFrame(data)
        return cls._extract_data_from_df(df, is_normalized=True)

    @classmethod
    def _extract_month_year(cls, df: pd.DataFrame) -> Optional[datetime]:
        """Scans the top rows for a Month-Year pattern (e.g. DECEMBER - 2025)"""
        # Regex for Month... Year
        # Matches "December - 2025", "Jan 2025", "12/2025"
        months = r"(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)"
        pattern = re.compile(rf".*?({months})[\s\-_,]*(\d{{4}}).*", re.IGNORECASE)
        
        for index, row in df.iterrows():
            for val in row.values:
                if isinstance(val, str):
                    match = pattern.match(val)
                    if match:
                        month_str = match.group(1).capitalize()
                        year_str = match.group(2)
                        try:
                            # Parse "December" or "Dec"
                            dt = datetime.strptime(f"{month_str} {year_str}", "%B %Y")
                        except ValueError:
                             try:
                                dt = datetime.strptime(f"{month_str} {year_str}", "%b %Y")
                             except ValueError:
                                continue
                        return dt
        return None

    @classmethod
    def _extract_complex_data(cls, df: pd.DataFrame, month: int, year: int) -> List[MessMenuBase]:
        # Normalize columns
        new_columns = {}
        for col in df.columns:
            norm = cls._normalize_column_name(col)
            if norm:
                new_columns[col] = norm
        df = df.rename(columns=new_columns)

        if 'date' not in df.columns:
             raise HTTPException(status_code=400, detail="Could not find 'Date' column")

        parsed_menus = []
        
        # State variables
        current_day_nums = [] # List of day integers like [1, 15, 29]
        acc_bf = []
        acc_ln = []
        acc_dn = []
        
        for index, row in df.iterrows():
            date_val = row.get('date')
            
            # If date_val is present, it *might* be a new block.
            # But sometimes it might be just noise.
            # The format "Monday 01,15,29" is distinct.
            
            is_new_block = False
            day_nums = []
            
            if pd.notna(date_val):
                # Try to parse days from this cell
                day_nums = cls._parse_complex_date_cell(str(date_val))
                if day_nums:
                    is_new_block = True
            
            if is_new_block:
                # Flush previous block
                if current_day_nums:
                    cls._create_menu_entries(parsed_menus, current_day_nums, month, year, acc_bf, acc_ln, acc_dn)
                
                # Reset
                current_day_nums = day_nums
                acc_bf = []
                acc_ln = []
                acc_dn = []

            # Always accumulate data from valid columns
            if pd.notna(row.get('breakfast')): acc_bf.append(str(row.get('breakfast')).strip())
            if pd.notna(row.get('lunch')): acc_ln.append(str(row.get('lunch')).strip())
            if pd.notna(row.get('dinner')): acc_dn.append(str(row.get('dinner')).strip())

        # Flush final block
        if current_day_nums:
            cls._create_menu_entries(parsed_menus, current_day_nums, month, year, acc_bf, acc_ln, acc_dn)
            
        if not parsed_menus:
             raise HTTPException(status_code=400, detail="No menu entries found after parsing")
             
        return parsed_menus

    @classmethod
    def _parse_complex_date_cell(cls, val: str) -> List[int]:
        """Parses 'Monday 01,15,29' into [1, 15, 29]"""
        # Look for sequences of digits separated by commas/spaces
        # Ignore letters
        val = val.lower()
        # if simple date "2025-12-01"
        # Regex to find numbers
        # Filter out numbers that look like years (2025) if present? 
        # The format is typically "Weekday dd,dd,dd"
        
        # Heuristic: find integers
        nums = re.findall(r'\b\d{1,2}\b', val)
        if not nums:
            return []
        
        # Convert to ints and filter valid days
        days = []
        for n in nums:
            d = int(n)
            if 1 <= d <= 31:
                days.append(d)
        return days

    @classmethod
    def _create_menu_entries(cls, result_list, day_nums, month, year, bf_list, ln_list, dn_list):
        bf_str = "\n".join(bf_list) if bf_list else None
        ln_str = "\n".join(ln_list) if ln_list else None
        dn_str = "\n".join(dn_list) if dn_list else None
        
        # Skip if all meals are empty
        if not bf_str and not ln_str and not dn_str:
            return

        for day in day_nums:
            try:
                menu_date = date(year, month, day)
                result_list.append(MessMenuBase(
                    date=menu_date,
                    breakfast=bf_str,
                    lunch=ln_str,
                    dinner=dn_str
                ))
            except ValueError:
                # Invalid date (e.g. Feb 30)
                continue

    @classmethod
    def _find_header_row(cls, df: pd.DataFrame) -> Optional[int]:
        """Finds the index of the row that contains the required headers"""
        for index, row in df.iterrows():
            # Convert row values to string and check matches
            row_values = [str(val).lower().strip() for val in row.values if pd.notna(val)]
            match_count = 0
            
            # Check how many required fields are present in this row
            found_fields = set()
            for val in row_values:
                normalized = cls._normalize_column_name(val)
                if normalized in cls.REQUIRED_FIELDS:
                    found_fields.add(normalized)
            
            # If we found at least Date + 2 other meal columns, assume this is header
            # (Allows for flexible layouts where maybe one meal is missing or named weirdly)
            if 'date' in found_fields and len(found_fields) >= 3:
                return index
        return None

    @classmethod
    def _normalize_column_name(cls, col_name: str) -> Optional[str]:
        col_lower = str(col_name).lower().strip()
        for standard, variants in cls.COLUMN_MAPPING.items():
            if col_lower == standard or col_lower in variants:
                return standard
            # Partial match checks
            for var in variants:
                if var in col_lower:
                    return standard
        return None

    @classmethod
    def _extract_data_from_df(cls, df: pd.DataFrame, is_normalized: bool = False) -> List[MessMenuBase]:
        # Normalize columns if coming from Excel
        if not is_normalized:
            new_columns = {}
            for col in df.columns:
                norm = cls._normalize_column_name(col)
                if norm:
                    new_columns[col] = norm
            df = df.rename(columns=new_columns)

        # Ensure required columns exist
        missing = cls.REQUIRED_FIELDS - set(df.columns)
        # We can tolerate missing columns by filling None, but 'date' is mandatory
        if 'date' not in df.columns:
             raise HTTPException(status_code=400, detail="Could not find 'Date' column in the parsed data")

        parsed_menus = []
        for index, row in df.iterrows():
            try:
                date_val = row.get('date')
                if pd.isna(date_val):
                    continue
                    
                date_obj = cls._parse_date(date_val)
                if not date_obj:
                    # Skip rows with invalid dates (maybe footer notes)
                    continue

                menu = MessMenuBase(
                    date=date_obj,
                    breakfast=str(row.get('breakfast', '')) if pd.notna(row.get('breakfast')) else None,
                    lunch=str(row.get('lunch', '')) if pd.notna(row.get('lunch')) else None,
                    dinner=str(row.get('dinner', '')) if pd.notna(row.get('dinner')) else None
                )
                parsed_menus.append(menu)
            except Exception:
                # Skip problematic rows but log?
                continue
        
        if not parsed_menus:
             raise HTTPException(status_code=400, detail="No valid menu entries found")

        return parsed_menus

    @classmethod
    def _parse_date(cls, date_val: Any) -> Optional[date]:
        if isinstance(date_val, (datetime, pd.Timestamp)):
            return date_val.date()
        
        date_str = str(date_val).strip()
        formats = [
            "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", 
            "%d-%b-%Y", "%d %b %Y", "%Y.%m.%d"
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
        return None
