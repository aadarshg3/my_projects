import pandas as pd
import difflib
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from datetime import datetime
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
def compare_files_to_excel():
   """
   Compares two text files and exports the differences to an Excel file.
   Differences are highlighted with colors.
   """
   file1 = "C:/Users/xxx/Documents/runningconfig.txt"
   file2 = "C:/Users/xxx/Documents/newconfigtobepushed.txt"
   output_excel_path = f"C:/Users/xxx/Documents/Comparision_report_{timestamp}.xlsx"
   with open(file1, 'r') as f1, open(file2, 'r') as f2:
       lines1 = f1.readlines()
       lines2 = f2.readlines()
   # Use difflib to generate the differences
   differ = difflib.Differ()
   diffs = list(differ.compare(lines1, lines2))
   # Prepare data for pandas DataFrame
   data = []
   for line in diffs:
       # The first character of the line indicates the change type
       # '-': line unique to the first file (deleted)
       # '+': line unique to the second file (added)
       # ' ': line common to both files (no change)
       change_type = line[0]
       content = line[2:].strip('\n')
       data.append({'Change Type': change_type, 'Content': content})
   df = pd.DataFrame(data)
   # Export to Excel
   writer = pd.ExcelWriter(output_excel_path, engine='openpyxl')
   df.to_excel(writer, sheet_name='File Differences', index=False)
   # Apply conditional formatting for better visualization
   workbook = writer.book
   worksheet = writer.sheets['File Differences']
   # Define colors
   red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid") # Red for deletions
   green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid") # Green for additions
   # Apply formatting
   for row_num, value in enumerate(df['Change Type'], 2): # Start from row 2 because of header
       if value == '-':
           for cell in worksheet[row_num]:
               cell.fill = red_fill
       elif value == '+':
           for cell in worksheet[row_num]:
               cell.fill = green_fill
   writer.close()
   print(f"Review the Comparison report saved to {output_excel_path}")
