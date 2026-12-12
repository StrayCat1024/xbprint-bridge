
import openpyxl
wb = openpyxl.load_workbook(r"C:\Users\38110\Documents\deepseek_harness\xb\soft\_board_pins.xlsx", data_only=True)
for ws in wb.worksheets:
    print("=== SHEET:", ws.title, ws.max_row, ws.max_column)
    for row in ws.iter_rows(values_only=True):
        vals = [str(c) for c in row if c is not None]
        if vals:
            print(" | ".join(vals))
