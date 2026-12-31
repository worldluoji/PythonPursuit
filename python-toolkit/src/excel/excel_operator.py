import os
from typing import List

import openpyxl
from openpyxl.utils import column_index_from_string


""" copy sheet partly from src_dir to dst_dir
  :param src_dir: source excel file
  :param src_sheetname: source excel's sheetname
  :param src_copy_row: the source cell's rows, e.g. "1:3" or "1,3"
  :param src_copy_column: the source cell's columns, e.g. "A:E" or "A,C"

  :param dst_dir: dst excel file
  :param dst_sheetname: dest excel's sheetname
  :param dst_start_row: dest start row to input content
  :param dst_start_column: dest start column to input content
  :param export_file_name: the file to save the result

  :return: None
"""
def copy_sheet(src_dir, src_sheetname, src_copy_row, src_copy_column,
               dst_dir, dst_sheetname, dst_start_row, dst_start_column,
               export_file_name="demo.xlsx"):
    if dst_start_row < 1 or dst_start_column < 1:
        raise ValueError("dst_start_row 和 dst_start_column 必须大于等于 1")

    src_rows = _parse_row_indexes(src_copy_row)
    src_cols = _parse_column_indexes(src_copy_column)
    nrows, ncolumns = len(src_rows), len(src_cols)

    wbSrc = openpyxl.load_workbook(filename=src_dir)
    wbDst = openpyxl.load_workbook(filename=dst_dir)
    try:
        wsSrc = _get_sheet(wbSrc, src_sheetname)
        wsDst = _get_sheet(wbDst, dst_sheetname)

        last_row = dst_start_row + nrows - 1
        last_columns = dst_start_column + ncolumns - 1
        rd, cd = wsDst.max_row, wsDst.max_column
        if rd < last_row:
            wsDst.insert_rows(rd + 1, last_row - rd)  # 在第rd 行之后插入last_row - rd 行
        if cd < last_columns:
            wsDst.insert_cols(cd + 1, last_columns - cd)

        for r_offset, src_row in enumerate(src_rows):
            for c_offset, src_col in enumerate(src_cols):
                wsDst.cell(
                    row=dst_start_row + r_offset,
                    column=dst_start_column + c_offset,
                ).value = wsSrc.cell(row=src_row, column=src_col).value

        wbDst.save(export_file_name)
    finally:
        wbSrc.close()
        wbDst.close()


""" read successive cells and combine their contents by separator
  :param filepath: target excel file
  :param sheetname: excel's sheetname
  :param rows: the target cell's rows, e.g. "1:3" or "1,3"
  :param columns: the target cell's columns, e.g. "A:E" or "A,C"
  :param seperator: use to connect each content in cells
  :return: the content combined by separator
"""
def read_successive_cells(filepath, sheetname, rows, columns, seperator="\r\n"):
    row_indexes = _parse_row_indexes(rows)
    column_indexes = _parse_column_indexes(columns)

    wb = openpyxl.load_workbook(filename=filepath)
    try:
        ws = _get_sheet(wb, sheetname)
        values = []
        for row in row_indexes:
            for column in column_indexes:
                value = ws.cell(row=row, column=column).value
                if value is not None:
                    values.append(str(value))
        return seperator.join(values)
    finally:
        wb.close()


"""
    :param source: the excel file path or workbook
    :param sheetname: excel's sheetname
    :cell_values: the list of the cells to be modified, for example: [(1, 'B', 'A'), (3, 'D', 'B')]
    :return: the workbook of source if succeed else None
"""
def write_to_cells(source, sheetname, cell_values, save_to=''):
    wb = openpyxl.load_workbook(filename=source) if isinstance(source, (str, os.PathLike)) else source
    ws = _get_sheet(wb, sheetname)

    r, c = ws.max_row, ws.max_column
    for v in cell_values:
        row = int(v[0])
        column = excel_column_alphabet_to_num(v[1])
        if row < 1 or column < 1:
            raise ValueError(f"row {row} or column {column} must be >= 1")
        if row > r or column > c:
            raise ValueError("row {0} or column {1} out of bounds".format(row, column))
        # 在Openpyxl中，行和列的编号都是从1开始的，而不是从0开始
        ws.cell(row=row, column=column).value = v[2]

    return wb if save_excel(wb, save_to) else None


""" write content to a single cell
  :param source: the excel file path or workbook
  :param sheetname: excel's sheetname
  :param row: the target cell's row
  :param column: the target cell's column
  :return: the workbook of source if succeed else None
"""
def write_to_single_cell(source, sheetname, row, column, content, save_to=''):
    return write_to_cells(source, sheetname, [(row, column, content)], save_to)


""" insert rows into source excel sheet from start_row to next count row
  :param source: the excel file path or workbook
  :param sheetname: excel's sheetname
  :param start_row: the row where insertion starts
  :param count: how many rows to insert
  :param cell_values: the list of cells to be written after insertion
  :return: the workbook of source if succeed else None
"""
def insert_rows(source, sheetname, start_row, count, cell_values, save_to=''):
    if start_row < 1 or count < 0:
        raise ValueError("start_row must be >= 1 and count must be >= 0")
    wb = openpyxl.load_workbook(filename=source) if isinstance(source, (str, os.PathLike)) else source
    ws = _get_sheet(wb, sheetname)
    try:
        ws.insert_rows(start_row, count)
    except Exception as e:
        print(e)
        return None

    return write_to_cells(wb, sheetname, cell_values, save_to)


'''save workbook wb to the dest_path
    :param wb: workbook to be save
    :param dest_path: where to save the workbook
    :return True if no error happened
'''
def save_excel(wb, dest_path):
    if dest_path is not None:
        path = os.fspath(dest_path)
        if len(path) > 0:
            try:
                wb.save(path)
            except Exception as e:
                print(e)
                return False
    return True


def _get_sheet(wb, sheetname):
    if sheetname not in wb.sheetnames:
        raise ValueError(f"工作表不存在: {sheetname}")
    return wb[sheetname]


def _parse_indexes(spec: str, converter, name: str) -> List[int]:
    """解析行/列表达式，支持单个值、范围及逗号分隔的多个部分。"""
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError(f"{name} 不能为空")
    indexes: List[int] = []
    for part in spec.split(','):
        part = part.strip()
        if not part:
            raise ValueError(f"{name} 表达式格式错误: {spec}")
        bounds = part.split(':')
        if len(bounds) == 1:
            start = end = converter(bounds[0])
        elif len(bounds) == 2:
            start = converter(bounds[0])
            end = converter(bounds[1])
        else:
            raise ValueError(f"{name} 表达式格式错误: {part}")
        if start < 1 or end < 1:
            raise ValueError(f"{name} 必须从 1 开始: {part}")
        if end < start:
            raise ValueError(f"{name} 范围结束值不能小于起始值: {part}")
        indexes.extend(range(start, end + 1))
    return indexes


def _parse_row_indexes(rows: str) -> List[int]:
    return _parse_indexes(rows, int, "行")


def _parse_column_indexes(columns: str) -> List[int]:
    return _parse_indexes(columns, excel_column_alphabet_to_num, "列")


""" parse the row info
  :param src_copy_row: which rows to be parsed.
  :return nrows: the num of rows
  :return src_copy_row_start - 1: the start index of row
  for example: input "1:2" would return 2,0
"""
def get_src_row_info(src_copy_row):
    rows = _parse_row_indexes(src_copy_row)
    return len(rows), rows[0] - 1


""" parse the column info
  :param src_copy_column: which columns to be parsed.
  :return total: the num of columns
  :return start: the start index of column
  for example: input "A:C" would return 3,0
"""
def get_src_column_info(src_copy_column):
    columns = _parse_column_indexes(src_copy_column)
    return len(columns), columns[0] - 1


def excel_column_alphabet_to_num(s):
    if isinstance(s, int):
        return s
    if not isinstance(s, str):
        raise ValueError("s is not int or str")
    s = s.strip().upper()
    if not s:
        raise ValueError("列名不能为空")
    try:
        return column_index_from_string(s)
    except ValueError as e:
        raise ValueError(f"无效的列名: {s}") from e
