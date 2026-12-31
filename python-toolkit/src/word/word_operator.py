from enum import Enum

from docx import Document
from docx.table import Table
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import RGBColor, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

# https://python-docx.readthedocs.io/en/latest/#

class RETUENED_STATUS(Enum):
    SUCCESS = 0
    NOT_CHANGED = 1
    FAIL_TO_SAVE = 2


# 兼容拼写错误，保留原有名称的同时提供正确拼写
RETURNED_STATUS = RETUENED_STATUS


def _replace_text_in_runs(paragraph, keyword, content) -> bool:
    """在段落的 runs 中替换文本，尽量保留原有 run 格式。

    支持关键字被拆分到多个 run 的情况；未匹配时不做修改。
    """
    if not keyword or keyword not in paragraph.text:
        return False

    runs = paragraph.runs
    if not runs:
        paragraph.text = paragraph.text.replace(keyword, content)
        return True

    tmp = ''
    for i, run in enumerate(runs):
        tmp += run.text
        if keyword in tmp:
            run.text = tmp.replace(keyword, content)
            tmp = ''
        else:
            run.text = ''
        if i == len(runs) - 1 and tmp:
            run.add_text(tmp)
    return True


'''
替换段落中的字符串,做法整体是两种:
1. 对paragraph中的文字进行替换(replace_para)。但是这有一个问题,原来整段的文字格式都会丢失。
2. 遍历paragraph.runs中,对其中的每一段文字进行判断和替换。有个漏洞,就是需要被替换的字符串可能会被拆分到多个run中,导致匹配不到

相对比较好的解决办法：
对runs中的内容进行一定程度的拼接,但是有缺点,部分文字的样式可能会消失,可以尽量让每一段文字的样式保持一致来避免这种情况。

:param doc: the word document to open
:param keyword: the keyword to be replaced
:param content: the content to replace the keyword
:param save_to: indicates where to save the modified doc
:return RETUENED_STATUS
'''
def replace_paragraph_text(doc, keyword, content, save_to=''):
    for paragraph in doc.paragraphs:
        _replace_text_in_runs(paragraph, keyword, content)

    return save(doc, save_to)


'''替换table某个cell中的text
:param doc: the word document to open
:param keyword: the keyword to be replaced
:param content: the content to replace the keyword
:param save_to: indicates where to save the modified doc
:return RETUENED_STATUS
'''
def replace_table_cell_text(doc, keyword, content, save_to=''):
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                # 逐段替换关键字，保留关键字前后文本及 run 格式
                for paragraph in cell.paragraphs:
                    _replace_text_in_runs(paragraph, keyword, content)

    return save(doc, save_to)



default_styles = {
    'font': {
        'name': '宋体',
        'color': RGBColor(0, 0, 0),
        'bold': False,
        'underline': False,
        'size': Pt(12),
    },
    'paragraph_format': {
        'alignment': WD_ALIGN_PARAGRAPH.LEFT,
        'left_indent': Pt(2),
    },
}


def _set_east_asia_font(run, name):
    """设置中文字体（eastAsia），仅设置 font.name 在 Word 中可能不生效。"""
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:eastAsia'), name)


'''set the paragraph/run font styles
    :param para: the run or style object to be set
    :param styles: a dict according to the reference: https://python-docx.readthedocs.io/en/latest/api/style.html#docx.styles.style.ParagraphStyle
'''
def set_font_styles(para, styles=None):
    styles = styles or default_styles
    font_cfg = styles.get('font') if isinstance(styles, dict) else None
    if font_cfg is None:
        return
    target = para
    if not hasattr(target, 'font'):
        target = getattr(para, 'style', None)
    if target is None or not hasattr(target, 'font'):
        return

    font = target.font
    default_font = default_styles['font']
    name = font_cfg.get('name')
    name = name if name is not None else default_font['name']
    color = font_cfg.get('color')
    color = color if color is not None else default_font['color']
    bold = font_cfg.get('bold')
    bold = bold if bold is not None else default_font['bold']
    underline = font_cfg.get('underline')
    underline = underline if underline is not None else default_font['underline']
    size = font_cfg.get('size')
    size = size if size is not None else default_font['size']

    font.name = name
    font.color.rgb = color
    font.bold = bold
    font.underline = underline
    font.size = size
    if hasattr(target, '_r'):
        _set_east_asia_font(target, name)


def set_paragraph_styles(paragraph, styles=None):
    """设置段落格式（对齐方式、缩进等）。"""
    styles = styles or default_styles
    fmt_cfg = styles.get('paragraph_format') if isinstance(styles, dict) else None
    if fmt_cfg is None:
        return
    default_fmt = default_styles['paragraph_format']
    paragraph.paragraph_format.alignment = (
        fmt_cfg.get('alignment')
        if fmt_cfg.get('alignment') is not None
        else default_fmt['alignment']
    )
    paragraph.paragraph_format.left_indent = (
        fmt_cfg.get('left_indent')
        if fmt_cfg.get('left_indent') is not None
        else default_fmt['left_indent']
    )

'''add content in end of the doc
   :param doc: the word document to open
   :param content: the content to be insert
   :param font: the content's font style
   :param underline: if content with underline
   :param save_to: indicates where to save the modified doc
'''
def add_to_end(doc, content, save_to='', styles=None):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(content)
    set_font_styles(run, styles)
    set_paragraph_styles(paragraph, styles)
    if (save_to is not None) and len(save_to) > 0:
        try:
            doc.save(save_to)
        except Exception as e:
            print(e)
            return RETUENED_STATUS.FAIL_TO_SAVE.value

    return RETUENED_STATUS.SUCCESS.value

'''add content before text in doc
   :param doc: the word document to open
   :param keyword: the content to be insert before keyword
   :param content: the content to be insert
   :param stop: when found the first keyword then break if stop = True
   :param save_to: indicates where to save the modified doc
   :param styles: a dict accroding to the reference: https://python-docx.readthedocs.io/en/latest/api/style.html#docx.styles.style.ParagraphStyle
   :return RETUENED_STATUS
'''
def add_before_text(doc, keyword, content, stop=True, save_to='', styles=None):
    ret = RETUENED_STATUS.NOT_CHANGED.value
    for para in doc.paragraphs:
        if para.text == keyword:
            new_para = para.insert_paragraph_before()
            new_run = new_para.add_run(content)
            ret = RETUENED_STATUS.SUCCESS.value
            set_font_styles(new_run, styles)
            set_paragraph_styles(new_para, styles)
            if stop:
                break
    
    if (save_to is not None) and len(save_to) > 0:
        try:
            doc.save(save_to)
        except Exception as e:
            print(e)
            ret = RETUENED_STATUS.FAIL_TO_SAVE.value
    
    return ret


'''replace paragraph's content which content is equal to text
   :param doc: the word document to open
   :param keyword: the content to be insert before keyword
   :param content: the content to be insert
   :param stop: when found the first keyword then break if stop = True
   :param save_to: indicates where to save the modified doc
   :param styles: a dict accroding to the reference: https://python-docx.readthedocs.io/en/latest/api/style.html#docx.styles.style.ParagraphStyle
   :return RETUENED_STATUS
'''
def replace_para(doc, keyword, content, stop=True, save_to='', styles=None):
    ret = RETUENED_STATUS.NOT_CHANGED.value
    for para in doc.paragraphs:
        if para.text == keyword:
            para.text = content
            ret = RETUENED_STATUS.SUCCESS.value
            if para.runs:
                set_font_styles(para.runs[0], styles)
            else:
                set_font_styles(para.add_run(content), styles)
            set_paragraph_styles(para, styles)
            if stop:
                break
        
    if (save_to is not None) and len(save_to) > 0:
        try:
            doc.save(save_to)
        except Exception as e:
            print(e)
            ret = RETUENED_STATUS.FAIL_TO_SAVE.value

    return ret


def save(doc, save_to= ''):
    if (save_to is not None) and len(save_to) > 0:
        try:
            doc.save(save_to)
        except Exception as e:
            print(e)
            return RETUENED_STATUS.FAIL_TO_SAVE.value

    return RETUENED_STATUS.SUCCESS.value


'''获取Heading内容
比如“3.1.2. 测试内容”  提取到“测试内容”
目前标号'3.1.2'还获取不到。
'''
def extract_headings(doc):
    headings = []
    
    for para in doc.paragraphs:
        # 识别标题样式（如 Heading 1~4）
        if para.style.name.startswith('Heading'):
            text = para.text.strip()
            if len(text) > 0:
                headings.append({
                    "level": para.style.name,
                    "content": text
                })
    
    return headings


# 以下是表格相关
def set_cell_background(cell, color):
    """设置单元格背景颜色，color 为 RGB 元组 (r,g,b) 或十六进制字符串 '#RRGGBB'"""
    # 获取或创建 tcPr 元素
    tcPr = cell._tc.get_or_add_tcPr()
    # 移除已有的 shading，避免重复设置时产生多个 w:shd
    for existing in tcPr.findall(qn('w:shd')):
        tcPr.remove(existing)
    # 创建 shading 元素
    shd = OxmlElement('w:shd')
    # 设置属性
    if isinstance(color, tuple):
        # 将 RGB 转换为十六进制字符串
        fill = "{:02X}{:02X}{:02X}".format(color[0], color[1], color[2])
    else:
        fill = color.lstrip('#')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)

def set_cell_text_bold(cell):
    """设置单元格内所有段落的文本加粗"""
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.bold = True


def insert_table_at_placeholder(doc: Document, placeholder: str, table: Table, stop: bool = True):
    """
    将表格 table 插入到文档中第一个包含占位符文本的段落位置，并删除该段落。
    占位符通常单独占一行，例如 "{{1}}"
    """
    # 获取表格的 XML 元素
    tbl_element = table._element
    found = False

    # 遍历所有段落，查找包含占位符的段落
    for paragraph in doc.paragraphs:
        if placeholder in paragraph.text:
            found = True
            # 在段落之后插入表格元素
            paragraph._element.addnext(tbl_element)
            # 删除原段落
            paragraph._element.getparent().remove(paragraph._element)
            if stop:
                break

    if not found:
        raise ValueError(f"文档中未找到占位符 '{placeholder}'")