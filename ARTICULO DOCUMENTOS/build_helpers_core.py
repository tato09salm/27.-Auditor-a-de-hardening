import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import copy

BASE_DIR = r"c:\Users\LENOVO\Downloads\27. Auditoría de hardening\ARTICULO DOCUMENTOS"
TEMPLATE_PATH = os.path.join(BASE_DIR, "ACIG---Template-for-Authors-word-2023.docx")
G5_PATH = os.path.join(BASE_DIR, "G5_LopezMalcaStivenAdrian_VelasquezGarciaRicardoBernardo.docx")
OUTPUT_PATH = os.path.join(BASE_DIR, "ACIG_Articulo_Lopez_Malca_Stiven_Adrian.docx")

IMG_PC0 = os.path.join(BASE_DIR, "extracted_pc", "img_0.png")
IMG_G5_0 = os.path.join(BASE_DIR, "extracted_g5", "img_0.png")
IMG_G5_1 = os.path.join(BASE_DIR, "extracted_g5", "img_1.png")
IMG_G5_2 = os.path.join(BASE_DIR, "extracted_g5", "img_2.png")
IMG_G5_3 = os.path.join(BASE_DIR, "extracted_g5", "img_3.png")
IMG_G5_4 = os.path.join(BASE_DIR, "extracted_g5", "img_4.png")

print("Initializing generation script...")

# 1. Load source docx and template
doc_tpl = Document(TEMPLATE_PATH)
doc_g5 = Document(G5_PATH)

# Clear placeholder content in template while preserving styles and section properties
for p in list(doc_tpl.paragraphs):
    p._p.getparent().remove(p._p)
for t in list(doc_tpl.tables):
    t._tbl.getparent().remove(t._tbl)

print("Template cleared of placeholder content.")

def set_run_font(run, name="Times New Roman", size=Pt(12), bold=False, italic=False, color_rgb=(0,0,0)):
    run.font.name = name
    run.font.size = size
    run.font.bold = bold
    run.font.italic = italic
    if color_rgb:
        run.font.color.rgb = RGBColor(*color_rgb)

def add_p(doc, text="", style='Normal', align=WD_ALIGN_PARAGRAPH.LEFT, space_before=Pt(0), space_after=Pt(4), line_spacing=1.15):
    p = doc.add_paragraph(style=style)
    p.alignment = align
    p.paragraph_format.space_before = space_before
    p.paragraph_format.space_after = space_after
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        set_run_font(r, name="Times New Roman", size=Pt(12))
    return p

def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, name="Times New Roman", size=Pt(12), bold=True)
    return p

def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, name="Times New Roman", size=Pt(12), bold=True, italic=True)
    return p

def add_heading_3(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, name="Times New Roman", size=Pt(12), bold=False, italic=True)
    return p

def add_table_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, name="Times New Roman", size=Pt(10), bold=True)
    return p

def add_figure_caption(doc, text, note=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    set_run_font(r, name="Times New Roman", size=Pt(9.5), bold=True)
    if note:
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(8)
        r2 = p2.add_run(note)
        set_run_font(r2, name="Times New Roman", size=Pt(8.5), italic=True)

def add_alt_text(run, title, descr):
    xml_elem = run._r
    docPr = xml_elem.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr')
    if docPr is not None:
        docPr.set('title', title)
        docPr.set('descr', descr)

def insert_image_centered(doc, img_path, width=Inches(6.2), alt_title="", alt_descr=""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run()
    r.add_picture(img_path, width=width)
    add_alt_text(r, alt_title, alt_descr)
    return p

def set_cell_border_horizontal_only(cell, top=False, bottom=False, sz="8", color="000000"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="{ 'single' if top else 'none'}" w:sz="{sz if top else '0'}" w:space="0" w:color="{color if top else 'auto'}"/>
            <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:bottom w:val="{ 'single' if bottom else 'none'}" w:sz="{sz if bottom else '0'}" w:space="0" w:color="{color if bottom else 'auto'}"/>
            <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>
        </w:tcBorders>
    ''')
    tcPr.append(tcBorders)

def clone_table_from_g5(doc, g5_table_idx, col_widths=None):
    src_table = doc_g5.tables[g5_table_idx]
    n_rows = len(src_table.rows)
    n_cols = len(src_table.columns)
    
    table = doc.add_table(rows=n_rows, cols=n_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    for r_idx, src_row in enumerate(src_table.rows):
        dst_row = table.rows[r_idx]
        is_header = (r_idx == 0)
        is_last = (r_idx == n_rows - 1)
        
        for c_idx, src_cell in enumerate(src_row.cells):
            dst_cell = dst_row.cells[c_idx]
            dst_cell.text = src_cell.text.strip()
            
            # borders: horizontal only
            if is_header:
                set_cell_border_horizontal_only(dst_cell, top=True, bottom=True, sz="12")
            elif is_last:
                set_cell_border_horizontal_only(dst_cell, bottom=True, sz="12")
            else:
                set_cell_border_horizontal_only(dst_cell)
                
            p = dst_cell.paragraphs[0]
            if is_header:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            for r in p.runs:
                set_run_font(r, name="Times New Roman", size=Pt(9), bold=is_header)
                
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = w
                
    return table

def clone_equation_table(doc, g5_eq_table_idx):
    # Clones the native OMML equation table from G5
    src_tbl = doc_g5.tables[g5_eq_table_idx]._tbl
    new_tbl = copy.deepcopy(src_tbl)
    # append to doc body
    doc._body._body.append(new_tbl)

print("Setup helper functions completed.")
