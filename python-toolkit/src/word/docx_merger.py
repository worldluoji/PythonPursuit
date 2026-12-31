from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
import copy
import os
import re
from typing import Any, List, Optional, Tuple


class DocxContentMerger:
    """
    Word文档合并工具
    功能：读取文件A的所有内容，插入到文件B中指定占位符位置
    占位符格式：{{ placeholder_name }}
    """

    def __init__(self, placeholder_format: str = r'\{\{\s*(\w+)\s*\}\}'):
        """
        初始化文档合并器

        参数:
        - placeholder_format: 占位符的正则表达式模式
        """
        self.placeholder_pattern = placeholder_format

    def _compile_pattern(self) -> re.Pattern:
        return re.compile(self.placeholder_pattern)

    def extract_all_content(self, file_path: str) -> List[Tuple[str, Any]]:
        """
        按文档原始顺序提取所有内容（段落、表格），返回深拷贝后的 XML 元素。

        参数:
        - file_path: 源文档路径

        返回:
        - List[Tuple[str, Any]]: 内容元素列表，每个元素是(类型, XML元素)元组
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        try:
            source_doc = Document(file_path)
            content_elements: List[Tuple[str, Any]] = []
            # iter_inner_content 按文档中的真实顺序返回段落和表格
            for block in source_doc.iter_inner_content():
                if isinstance(block, Paragraph):
                    if block.text.strip():
                        content_elements.append(('paragraph', copy.deepcopy(block._element)))
                elif isinstance(block, Table):
                    content_elements.append(('table', copy.deepcopy(block._element)))
            return content_elements
        except Exception as e:
            raise Exception(f"读取文档失败: {e}") from e

    def find_placeholder_positions(self, doc: Document) -> dict:
        """
        在文档中查找所有占位符的位置

        参数:
        - doc: Document对象

        返回:
        - dict: 占位符位置信息
        """
        positions = {
            'paragraphs': [],  # 在段落中找到的占位符
            'tables': []       # 在表格中找到的占位符
        }
        pattern = self._compile_pattern()

        # 在段落中查找
        for para_idx, paragraph in enumerate(doc.paragraphs):
            text = paragraph.text
            for match in pattern.finditer(text):
                positions['paragraphs'].append({
                    'placeholder': match.group(1) if match.groups() else match.group(0),
                    'placeholder_text': match.group(0),
                    'paragraph_idx': para_idx,
                    'paragraph': paragraph,
                    'full_text': text,
                })

        # 在表格中查找（合并单元格可能在 rows 中重复出现，按 XML 元素去重）
        seen_cell_paragraphs = set()
        for table_idx, table in enumerate(doc.tables):
            for row_idx, row in enumerate(table.rows):
                for cell_idx, cell in enumerate(row.cells):
                    for para_in_cell_idx, cell_para in enumerate(cell.paragraphs):
                        element_id = id(cell_para._element)
                        if element_id in seen_cell_paragraphs:
                            continue
                        seen_cell_paragraphs.add(element_id)
                        text = cell_para.text
                        for match in pattern.finditer(text):
                            positions['tables'].append({
                                'placeholder': match.group(1) if match.groups() else match.group(0),
                                'placeholder_text': match.group(0),
                                'table_idx': table_idx,
                                'row_idx': row_idx,
                                'cell_idx': cell_idx,
                                'para_in_cell_idx': para_in_cell_idx,
                                'paragraph': cell_para,
                                'full_text': text,
                            })

        return positions

    @staticmethod
    def _clone_paragraph_with_text(paragraph: Paragraph, text: str) -> Any:
        """克隆段落结构（保留段落格式和首个 run 的字体格式），替换文本内容。"""
        new_el = copy.deepcopy(paragraph._element)
        for child in list(new_el):
            if child.tag != qn('w:pPr'):
                new_el.remove(child)
        new_para = Paragraph(new_el, paragraph._parent)
        new_run = new_para.add_run(text)
        if paragraph.runs:
            source_rPr = paragraph.runs[0]._r.rPr
            if source_rPr is not None and new_run._r.rPr is None:
                new_run._r.insert(0, copy.deepcopy(source_rPr))
        return new_el

    def _insert_source_at_paragraph(
        self, paragraph: Paragraph, source_content: List[Tuple[str, Any]]
    ) -> bool:
        """将源内容插入到占位符所在位置，保留占位符前后的普通文本。"""
        p_element = paragraph._element
        parent = p_element.getparent()
        if parent is None:
            return False

        text = paragraph.text
        matches = list(self._compile_pattern().finditer(text))
        if not matches:
            return False

        # 按“普通文本 -> 占位符内容 -> 普通文本”顺序依次插入到原段落之前
        position = 0
        for match in matches:
            literal = text[position:match.start()]
            if literal.strip():
                p_element.addprevious(self._clone_paragraph_with_text(paragraph, literal))
            for _, content_element in source_content:
                p_element.addprevious(copy.deepcopy(content_element))
            position = match.end()
        trailing = text[position:]
        if trailing.strip():
            p_element.addprevious(self._clone_paragraph_with_text(paragraph, trailing))

        parent.remove(p_element)

        # 表格单元格要求至少保留一个段落元素
        if parent.tag == qn('w:tc') and parent.find(qn('w:p')) is None:
            parent.append(OxmlElement('w:p'))
        return True

    def replace_in_paragraph(
        self, doc: Document, placeholder_info: dict, source_content: List[Tuple[str, Any]]
    ) -> bool:
        """
        在段落中替换占位符

        参数:
        - doc: 目标文档对象
        - placeholder_info: 占位符位置信息
        - source_content: 源内容列表

        返回:
        - bool: 是否成功替换
        """
        try:
            paragraph = placeholder_info['paragraph']
            if paragraph._element.getparent() is None:
                return False
            print(f"在段落中替换占位符: {placeholder_info.get('placeholder_text', placeholder_info['placeholder'])}")
            return self._insert_source_at_paragraph(paragraph, source_content)
        except Exception as e:
            print(f"段落替换失败: {e}")
            return False

    def replace_in_table_cell(
        self, doc: Document, placeholder_info: dict, source_content: List[Tuple[str, Any]]
    ) -> bool:
        """
        在表格单元格中替换占位符

        参数:
        - doc: 目标文档对象
        - placeholder_info: 占位符位置信息
        - source_content: 源内容列表

        返回:
        - bool: 是否成功替换
        """
        try:
            cell_para = placeholder_info['paragraph']
            if cell_para._element.getparent() is None:
                return False
            return self._insert_source_at_paragraph(cell_para, source_content)
        except Exception as e:
            print(f"表格单元格替换失败: {e}")
            return False

    def merge_documents(
        self, source_file: str, target_file: str, output_file: Optional[str] = None
    ) -> str:
        """
        合并两个文档：将源文档内容插入到目标文档的占位符位置

        参数:
        - source_file: 源文档路径
        - target_file: 目标文档路径
        - output_file: 输出文件路径，默认为'merged_document.docx'

        返回:
        - str: 输出文件路径
        """
        if output_file is None:
            output_file = 'merged_document.docx'

        for file_path in [source_file, target_file]:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"文件不存在: {file_path}")

        print("正在合并文档...")
        print(f"源文档: {source_file}")
        print(f"目标文档: {target_file}")

        try:
            print("正在读取源文档内容...")
            source_content = self.extract_all_content(source_file)
            print(f"提取到 {len(source_content)} 个内容元素")

            target_doc = Document(target_file)
            placeholder_positions = self.find_placeholder_positions(target_doc)
            all_placeholders = placeholder_positions['paragraphs'] + placeholder_positions['tables']

            if not all_placeholders:
                print("警告: 未找到任何占位符，将在文档末尾添加源文档内容")
                body = target_doc.element.body
                sectPr = body.find(qn('w:sectPr'))
                for _, content_element in source_content:
                    new_el = copy.deepcopy(content_element)
                    if sectPr is not None:
                        sectPr.addprevious(new_el)
                    else:
                        body.append(new_el)
            else:
                # 从后往前处理，避免段落索引变化；同一段落只处理一次（内部会处理所有占位符）
                all_placeholders.sort(key=lambda x: (
                    x.get('paragraph_idx', -1),
                    x.get('table_idx', -1),
                    x.get('row_idx', -1),
                    x.get('cell_idx', -1),
                ), reverse=True)

                processed_paragraphs = set()
                replaced_count = 0
                for placeholder_info in all_placeholders:
                    paragraph = placeholder_info['paragraph']
                    element_id = id(paragraph._element)
                    if element_id in processed_paragraphs:
                        continue
                    processed_paragraphs.add(element_id)

                    if 'paragraph_idx' in placeholder_info:
                        if self.replace_in_paragraph(target_doc, placeholder_info, source_content):
                            replaced_count += 1
                    else:
                        if self.replace_in_table_cell(target_doc, placeholder_info, source_content):
                            replaced_count += 1

                print(f"成功替换 {replaced_count} 个占位符")

            target_doc.save(output_file)
            print(f"文档合并完成，已保存为: {output_file}")
            return output_file
        except Exception as e:
            raise Exception(f"文档合并失败: {e}") from e

    def merge_with_custom_placeholder(
        self,
        source_file: str,
        target_file: str,
        placeholder: str,
        output_file: Optional[str] = None,
    ) -> str:
        """
        使用自定义占位符合并文档

        参数:
        - source_file: 源文档路径
        - target_file: 目标文档路径
        - placeholder: 占位符名称，如"place1"
        - output_file: 输出文件路径

        返回:
        - str: 输出文件路径
        """
        original_pattern = self.placeholder_pattern
        self.placeholder_pattern = r"\{\{\s*(" + re.escape(placeholder) + r")\s*\}\}"
        try:
            return self.merge_documents(source_file, target_file, output_file)
        finally:
            self.placeholder_pattern = original_pattern
