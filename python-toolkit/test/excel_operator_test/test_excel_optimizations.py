import sys
from pathlib import Path

import openpyxl
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from excel import excel_operator  # noqa: E402


def test_read_successive_cells_converts_non_string_values(tmp_path):
    path = tmp_path / "data.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws["A1"] = 123
    ws["A2"] = 45.5
    wb.save(path)
    wb.close()

    assert excel_operator.read_successive_cells(str(path), "Sheet", "1:2", "A", "|") == "123|45.5"


def test_read_successive_cells_supports_non_contiguous_columns(tmp_path):
    path = tmp_path / "data.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws["A1"] = "A"
    ws["B1"] = "B"
    ws["C1"] = "C"
    wb.save(path)
    wb.close()

    assert excel_operator.read_successive_cells(str(path), "Sheet", "1", "A,C", ",") == "A,C"


def test_parse_ranges_and_validation():
    assert excel_operator.get_src_row_info("2:3") == (2, 1)
    assert excel_operator.get_src_column_info("A:C") == (3, 0)
    assert excel_operator.get_src_column_info("a,c") == (2, 0)
    assert excel_operator.excel_column_alphabet_to_num("ab") == 28
    with pytest.raises(ValueError):
        excel_operator.get_src_row_info("3:1")
    with pytest.raises(ValueError):
        excel_operator.get_src_column_info("A:")
    with pytest.raises(ValueError):
        excel_operator.excel_column_alphabet_to_num("1A")


def test_copy_sheet_non_contiguous_columns(tmp_path):
    src_path = tmp_path / "src.xlsx"
    dst_path = tmp_path / "dst.xlsx"
    out_path = tmp_path / "out.xlsx"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Src"
    ws.append(["A", "B", "C"])
    ws.append([1, 2, 3])
    wb.save(src_path)
    wb.close()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Dst"
    wb.save(dst_path)
    wb.close()

    excel_operator.copy_sheet(
        str(src_path), "Src", "1:2", "A,C",
        str(dst_path), "Dst", 1, 1, str(out_path),
    )

    result = openpyxl.load_workbook(out_path)
    try:
        ws = result["Dst"]
        assert ws.cell(1, 1).value == "A"
        assert ws.cell(1, 2).value == "C"
        assert ws.cell(2, 1).value == 1
        assert ws.cell(2, 2).value == 3
    finally:
        result.close()


def test_missing_sheet_raises_value_error(tmp_path):
    path = tmp_path / "data.xlsx"
    wb = openpyxl.Workbook()
    wb.save(path)
    wb.close()

    with pytest.raises(ValueError):
        excel_operator.read_successive_cells(str(path), "NotExist", "1", "A")


def test_save_excel_accepts_pathlike(tmp_path):
    wb = openpyxl.Workbook()
    out = tmp_path / "saved.xlsx"
    assert excel_operator.save_excel(wb, out) is True
    assert out.exists()


def test_insert_rows_invalid_arguments(tmp_path):
    path = tmp_path / "data.xlsx"
    wb = openpyxl.Workbook()
    wb.save(path)
    wb.close()
    with pytest.raises(ValueError):
        excel_operator.insert_rows(str(path), "Sheet", 0, -1, [])
