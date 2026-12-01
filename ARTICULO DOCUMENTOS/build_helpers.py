import os
import re
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

WORKSPACE_DIR = r"c:\Users\LENOVO\Downloads\27. Auditoría de hardening\ARTICULO DOCUMENTOS"
TEMPLATE_PATH = os.path.join(WORKSPACE_DIR, "ACIG---Template-for-Authors-word-2023.docx")
OUTPUT_PATH = os.path.join(WORKSPACE_DIR, "ACIG_Articulo_Lopez_Malca_Stiven_Adrian.docx")

G5_DOCX_PATH = os.path.join(WORKSPACE_DIR, "G5_LopezMalcaStivenAdrian_VelasquezGarciaRicardoBernardo.docx")
PC_IMG0_PATH = os.path.join(WORKSPACE_DIR, "extracted_pc", "img_0.png")
G5_IMG0_PATH = os.path.join(WORKSPACE_DIR, "extracted_g5", "img_0.png")
G5_IMG1_PATH = os.path.join(WORKSPACE_DIR, "extracted_g5", "img_1.png")
G5_IMG2_PATH = os.path.join(WORKSPACE_DIR, "extracted_g5", "img_2.png")
G5_IMG3_PATH = os.path.join(WORKSPACE_DIR, "extracted_g5", "img_3.png")
G5_IMG4_PATH = os.path.join(WORKSPACE_DIR, "extracted_g5", "img_4.png")

def set_cell_borders(cell, top=False, bottom=False, left=False, right=False, sz="8", val="single", color="000000"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="{val if top else 'none'}" w:sz="{sz if top else '0'}" w:space="0" w:color="{color if top else 'auto'}"/>
            <w:left w:val="{val if left else 'none'}" w:sz="{sz if left else '0'}" w:space="0" w:color="{color if left else 'auto'}"/>
            <w:bottom w:val="{val if bottom else 'none'}" w:sz="{sz if bottom else '0'}" w:space="0" w:color="{color if bottom else 'auto'}"/>
            <w:right w:val="{val if right else 'none'}" w:sz="{sz if right else '0'}" w:space="0" w:color="{color if right else 'auto'}"/>
        </w:tcBorders>
    ''')
    tcPr.append(tcBorders)

def add_alt_text_to_shape(shape_element, title, description):
    docPr = shape_element.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr')
    if docPr is not None:
        docPr.set('title', title)
        docPr.set('descr', description)

def create_table_horizontal_borders(doc, headers, data, col_widths=None):
    table = doc.add_table(rows=len(data) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Header Row
    hdr_cells = table.rows[0].cells
    for i, title in enumerate(headers):
        hdr_cells[i].text = title
        set_cell_borders(hdr_cells[i], top=True, bottom=True, sz="12")
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(9.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0, 0, 0)

    # Data Rows
    num_rows = len(data)
    for r_idx, row_data in enumerate(data):
        row_cells = table.rows[r_idx + 1].cells
        is_last = (r_idx == num_rows - 1)
        for c_idx, val in enumerate(row_data):
            row_cells[c_idx].text = str(val)
            if is_last:
                set_cell_borders(row_cells[c_idx], bottom=True, sz="12")
            else:
                set_cell_borders(row_cells[c_idx])
            p = row_cells[c_idx].paragraphs[0]
            if c_idx == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(9)
                r.font.color.rgb = RGBColor(0, 0, 0)

    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = w

    return table

print("Helper script written successfully.")
