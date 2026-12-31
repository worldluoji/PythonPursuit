import openpyxl  
from openpyxl.reader.excel import load_workbook  
from openpyxl.styles import PatternFill, Border, Side, Alignment, Protection, Font  

""" This demo shos how to read xlsx with styles, then save to another file
  :file_path:   where the file is
  :sheet_name:  the sheet of the excel file
  
  notification: openpyxl only supports .xlsx file to read with styles
"""
def read_xlsx_file(file_path, sheet_name, output_path='output.xlsx'):
    # 读取.xlsx文件
    wb = openpyxl.load_workbook(filename=file_path)
    try:
        print(wb.sheetnames)
        ws = wb[sheet_name]
        # 遍历工作表中的单元格并打印其内容和样式
        for row in ws.iter_rows():
            for cell in row:
                print(cell.value, cell.font, cell.fill, cell.border, cell.alignment, cell.protection)

        print(ws.max_row, ws.max_column)
        wb.save(output_path)
    finally:
        wb.close()


if __name__ == '__main__':
    read_xlsx_file('example.xlsx', 'test')