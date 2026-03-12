from openpyxl import load_workbook
#this v2 version is give us the input data as dictionary i.e. Key value pair
file_path= "C:/Users/arvind/Documents/aravindan work/sigtemplateupdates/newvalues.xlsx"
class inputdatavariables:
   def excel_two_cols_to_dict(sheetname):
       """
       Load the first two columns of an Excel sheet into a dictionary using openpyxl.
       Args:
           file_path (str): Path to the Excel file (.xlsx).
           sheet_name (str|None): Sheet name; if None, uses the active sheet.
           strip (bool): Strip whitespace from keys/values if True.
           ignore_blank_keys (bool): Skip rows where the key (col A) is blank/None.
           keep (str): How to handle duplicate keys: 'last' (default) or 'first'.
       Returns:
           dict: Mapping from column A (keys) to column B (values).
       """
       wb = load_workbook(filename=file_path, data_only=True)
       sheet_name = sheetname
       ws = wb[sheet_name]
       strip=True
       ignore_blank_keys=True
       keep='last'
       # Iterate rows starting from row 2 (skip header), read only first two columns
       rows = ws.iter_rows(min_row=2, max_col=2, values_only=True)
       result = {}
       for key, value in rows:
           # Optional stripping
           if strip:
               if isinstance(key, str):
                   key = key.strip()
               if isinstance(value, str):
                   value = value.strip()
           # Optionally skip blank keys
           if ignore_blank_keys and (key is None or (isinstance(key, str) and key == "")):
               continue
           # Handle duplicates based on 'keep' policy
           if keep == 'first':
               if key not in result:
                   result[key] = value
           else:  # keep == 'last'
               result[key] = value
       return result

                 # or set to a specific sheet name

# data_dict = inputdatavariables.excel_two_cols_to_dict("1.1")
# template_ids = inputdatavariables.excel_two_cols_to_dict("templateids")
