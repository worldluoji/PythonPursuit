import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from openpyxl import Workbook

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from word import word_operator  # noqa: E402
from word.docx_merger import DocxContentMerger  # noqa: E402
from word.excel_to_word_table import ExcelToWordTable  # noqa: E402


def test_replace_paragraph_text_across_runs():
    doc = Document()
    para = doc.add_paragraph()
    para.add_run("Hello ")
    para.add_run("Wor")
    para.add_run("ld!")
    word_operator.replace_paragraph_text(doc, "World", "Python")
    assert para.text == "Hello Python!"


def test_replace_table_cell_text_keeps_surrounding_text():
    doc = Document()
    table = doc.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "value: 422 ok"
    word_operator.replace_table_cell_text(doc, "422", "363")
    assert table.cell(0, 0).text == "value: 363 ok"


def test_paragraph_styles_applied_to_paragraph_and_run():
    doc = Document()
    styles = {
        "font": {"name": "宋体", "bold": True, "size": Pt(14)},
        "paragraph_format": {"alignment": 1, "left_indent": Pt(5)},
    }
    word_operator.add_to_end(doc, "content", styles=styles)
    paragraph = doc.paragraphs[-1]
    assert paragraph.paragraph_format.left_indent == Pt(5)
    assert paragraph.runs[0].bold is True
    rFonts = paragraph.runs[0]._r.rPr.find(qn("w:rFonts"))
    assert rFonts.get(qn("w:eastAsia")) == "宋体"


def test_insert_table_at_placeholder_stop_false():
    doc = Document()
    doc.add_paragraph("{{ 1 }}")
    doc.add_paragraph("{{ 1 }}")
    table = doc.add_table(rows=1, cols=1)
    word_operator.insert_table_at_placeholder(doc, "{{ 1 }}", table, stop=False)
    assert len(doc.tables) == 1
    assert all(p.text != "{{ 1 }}" for p in doc.paragraphs)


def test_set_cell_background_replaces_duplicate_shading():
    doc = Document()
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    word_operator.set_cell_background(cell, (1, 2, 3))
    word_operator.set_cell_background(cell, "FF0000")
    shd_elements = cell._tc.tcPr.findall(qn("w:shd"))
    assert len(shd_elements) == 1
    assert shd_elements[0].get(qn("w:fill")) == "FF0000"


def test_docx_merger_preserves_content_order_and_inline_text(tmp_path):
    source = tmp_path / "source.docx"
    target = tmp_path / "target.docx"
    output = tmp_path / "merged.docx"

    doc_a = Document()
    doc_a.add_paragraph("first paragraph")
    table = doc_a.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.cell(0, 0).text = "table cell"
    doc_a.add_paragraph("last paragraph")
    doc_a.save(source)

    doc_b = Document()
    doc_b.add_paragraph("before {{ place1 }} after")
    doc_b.add_table(rows=1, cols=1).cell(0, 0).text = "cell {{ place1 }}"
    doc_b.save(target)

    DocxContentMerger().merge_documents(str(source), str(target), str(output))

    result = Document(output)
    assert [p.text for p in result.paragraphs] == [
        "before ",
        "first paragraph",
        "last paragraph",
        " after",
    ]
    # 表格单元格中的占位符被替换且保留前缀文本
    cell_paragraph_texts = [
        [p.text for p in table.cell(0, 0).paragraphs]
        for table in result.tables
    ]
    target_cell_paragraphs = next(
        texts for texts in cell_paragraph_texts if "cell " in texts
    )
    assert target_cell_paragraphs[0] == "cell "
    assert "first paragraph" in target_cell_paragraphs
    # 源文档中的表格保留
    body_tags = [child.tag.split('}')[-1] for child in result.element.body.iterchildren()]
    assert body_tags.count("tbl") >= 2


def test_excel_to_word_table_ragged_rows_and_width_unit(tmp_path):
    excel_path = tmp_path / "data.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(["A", "B"])
    ws.append(["C"])
    wb.save(excel_path)
    wb.close()

    tool = ExcelToWordTable(str(excel_path))
    data = tool.load_excel(sheet_name="Sheet1")
    assert data == [["A", "B"], ["C", ""]]

    tool.create_word_document()
    tool.insert_table_at_placeholder(data, placeholder="{{ t }}")
    table = tool.word_doc.tables[-1]
    assert len(table.columns) == 2
    assert table.cell(1, 1).text == ""
    assert abs(table.cell(0, 0).width - Cm(1.0)) < 1000


def test_excel_to_word_table_invalid_sheet(tmp_path):
    excel_path = tmp_path / "data.xlsx"
    wb = Workbook()
    wb.save(excel_path)
    wb.close()
    tool = ExcelToWordTable(str(excel_path))
    try:
        tool.load_excel(sheet_name="NotExist")
        assert False, "expected ValueError"
    except ValueError:
        pass
