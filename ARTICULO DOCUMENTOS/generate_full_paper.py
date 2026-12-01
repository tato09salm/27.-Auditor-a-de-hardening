import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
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

print("Initializing document generator with 100% native ACIG template styles...")

doc_tpl = Document(TEMPLATE_PATH)
doc_g5 = Document(G5_PATH)

# Clear existing placeholder paragraphs and tables from template
for p in list(doc_tpl.paragraphs):
    p._p.getparent().remove(p._p)
for t in list(doc_tpl.tables):
    t._tbl.getparent().remove(t._tbl)

print("Template placeholder cleared.")

def set_run(run, name="Times New Roman", size=Pt(12), bold=False, italic=False, color_rgb=(0,0,0)):
    run.font.name = name
    run.font.size = size
    run.font.bold = bold
    run.font.italic = italic
    if color_rgb:
        run.font.color.rgb = RGBColor(*color_rgb)

def add_p(text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=Pt(0), space_after=Pt(4), line_spacing=1.0):
    p = doc_tpl.add_paragraph(style='Normal')
    p.alignment = align
    p.paragraph_format.space_before = space_before
    p.paragraph_format.space_after = space_after
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        set_run(r, name="Times New Roman", size=Pt(12))
    return p

def add_h1(text):
    p = doc_tpl.add_paragraph(style='Heading 1')
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, name="Times New Roman", size=Pt(14), bold=True)
    return p

def add_h2(text):
    p = doc_tpl.add_paragraph(style='Heading 2')
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, name="Times New Roman", size=Pt(12), bold=True, italic=True)
    return p

def add_h3(text):
    p = doc_tpl.add_paragraph(style='Heading 3')
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, name="Times New Roman", size=Pt(12), bold=False, italic=True)
    return p

def add_caption_table(text):
    p = doc_tpl.add_paragraph(style='Caption')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    
    # Split "Tabla X." and description
    parts = text.split('.', 1)
    if len(parts) == 2:
        r1 = p.add_run(parts[0] + '.')
        set_run(r1, name="Times New Roman", size=Pt(10), bold=True)
        r2 = p.add_run(parts[1])
        set_run(r2, name="Times New Roman", size=Pt(10), bold=False)
    else:
        r = p.add_run(text)
        set_run(r, name="Times New Roman", size=Pt(10), bold=True)
    return p

def add_caption_fig(text, note=None):
    p = doc_tpl.add_paragraph(style='Caption')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    
    parts = text.split('.', 1)
    if len(parts) == 2:
        r1 = p.add_run(parts[0] + '.')
        set_run(r1, name="Times New Roman", size=Pt(9.5), bold=True)
        r2 = p.add_run(parts[1])
        set_run(r2, name="Times New Roman", size=Pt(9.5), bold=False)
    else:
        r = p.add_run(text)
        set_run(r, name="Times New Roman", size=Pt(9.5), bold=True)
        
    if note:
        p2 = doc_tpl.add_paragraph(style='Normal')
        p2.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(8)
        r2 = p2.add_run(note)
        set_run(r2, name="Times New Roman", size=Pt(8.5), italic=True)

def add_backmatter_title(text):
    # Uses Title style per template paragraphs 39, 41, 45
    p = doc_tpl.add_paragraph(style='Title')
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, name="Times New Roman", size=Pt(14), bold=True)
    return p

def add_reference_item(text):
    p = doc_tpl.add_paragraph(style='List Paragraph')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    set_run(r, name="Times New Roman", size=Pt(10))
    return p

def add_alt_text(run, title, descr):
    xml_elem = run._r
    docPr = xml_elem.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr')
    if docPr is not None:
        docPr.set('title', title)
        docPr.set('descr', descr)

def insert_fig(img_path, width=Inches(6.2), alt_title="", alt_descr=""):
    p = doc_tpl.add_paragraph(style='Normal')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run()
    r.add_picture(img_path, width=width)
    add_alt_text(r, alt_title, alt_descr)
    return p

def set_cell_borders_horiz(cell, top=False, bottom=False, sz="8", color="000000"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="{'single' if top else 'none'}" w:sz="{sz if top else '0'}" w:space="0" w:color="{color if top else 'auto'}"/>
            <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:bottom w:val="{'single' if bottom else 'none'}" w:sz="{sz if bottom else '0'}" w:space="0" w:color="{color if bottom else 'auto'}"/>
            <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>
        </w:tcBorders>
    ''')
    tcPr.append(tcBorders)

def clone_table_from_g5(g5_table_idx, col_widths=None):
    src_table = doc_g5.tables[g5_table_idx]
    n_rows = len(src_table.rows)
    n_cols = len(src_table.columns)
    
    table = doc_tpl.add_table(rows=n_rows, cols=n_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    for r_idx, src_row in enumerate(src_table.rows):
        dst_row = table.rows[r_idx]
        is_header = (r_idx == 0)
        is_last = (r_idx == n_rows - 1)
        
        for c_idx, src_cell in enumerate(src_row.cells):
            dst_cell = dst_row.cells[c_idx]
            dst_cell.text = src_cell.text.strip()
            
            if is_header:
                set_cell_borders_horiz(dst_cell, top=True, bottom=True, sz="12")
            elif is_last:
                set_cell_borders_horiz(dst_cell, bottom=True, sz="12")
            else:
                set_cell_borders_horiz(dst_cell)
                
            p = dst_cell.paragraphs[0]
            if is_header:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            for r in p.runs:
                set_run(r, name="Times New Roman", size=Pt(8.5), bold=is_header)
                
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = w
                
    return table

def insert_inline_eq_table(g5_eq_idx):
    src_tbl = doc_g5.tables[g5_eq_idx]._tbl
    new_tbl = copy.deepcopy(src_tbl)
    p_dummy = doc_tpl.add_paragraph()
    p_dummy.paragraph_format.space_before = Pt(2)
    p_dummy.paragraph_format.space_after = Pt(2)
    p_dummy._p.addnext(new_tbl)
    p_dummy._p.getparent().remove(p_dummy._p)

print("Writing complete manuscript strictly using template styles...")

# ==========================================
# 1. TITLE (Style: Title)
# ==========================================
p_title = doc_tpl.add_paragraph(style='Title')
p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_title.paragraph_format.space_before = Pt(18)
p_title.paragraph_format.space_after = Pt(12)
r_title = p_title.add_run("Auditoría Continua de Solo Lectura del Endurecimiento de Servidores Linux Mediante Mapeo 2D de Postura de Seguridad, Validación Cruzada Anidada y Explicabilidad Grad-CAM++")
set_run(r_title, name="Times New Roman", size=Pt(14), bold=True)

# Authors line
p_auth = doc_tpl.add_paragraph(style='Normal')
p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_auth.paragraph_format.space_before = Pt(6)
p_auth.paragraph_format.space_after = Pt(3)
r_auth1 = p_auth.add_run("Stiven Adrian Lopez Malca")
set_run(r_auth1, name="Times New Roman", size=Pt(12), bold=True)
r_sup1 = p_auth.add_run("1,*")
set_run(r_sup1, name="Times New Roman", size=Pt(12), bold=True)
r_sup1.font.superscript = True
r_sep = p_auth.add_run("  ·  ")
set_run(r_sep, name="Times New Roman", size=Pt(12))
r_auth2 = p_auth.add_run("Ricardo Bernardo Velasquez Garcia")
set_run(r_auth2, name="Times New Roman", size=Pt(12), bold=True)
r_sup2 = p_auth.add_run("1")
set_run(r_sup2, name="Times New Roman", size=Pt(12), bold=True)
r_sup2.font.superscript = True

# Affiliation
p_affil = doc_tpl.add_paragraph(style='Normal')
p_affil.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_affil.paragraph_format.space_before = Pt(2)
p_affil.paragraph_format.space_after = Pt(2)
r_aff = p_affil.add_run("1 Departamento de Informática, Escuela Profesional de Ingeniería de Sistemas, Facultad de Ciencias Físicas y Matemáticas, Universidad Nacional de Trujillo, Av. Juan Pablo II s/n, Trujillo 13011, Perú")
set_run(r_aff, name="Times New Roman", size=Pt(10), italic=True)

# Metadata / Corresponding
p_meta = doc_tpl.add_paragraph(style='Normal')
p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_meta.paragraph_format.space_before = Pt(2)
p_meta.paragraph_format.space_after = Pt(14)
r_corr = p_meta.add_run("* Autor de correspondencia: slopezm@unitru.edu.pe | ORCID: 0009-0002-2483-5646 (S. A. Lopez Malca) · 0009-0005-8303-5480 (R. B. Velasquez Garcia)")
set_run(r_corr, name="Times New Roman", size=Pt(9.5))

# ==========================================
# 2. ABSTRACT & KEYWORDS
# ==========================================
p_abs_h = doc_tpl.add_paragraph(style='Normal')
p_abs_h.alignment = WD_ALIGN_PARAGRAPH.LEFT
p_abs_h.paragraph_format.space_before = Pt(8)
p_abs_h.paragraph_format.space_after = Pt(2)
r_ah = p_abs_h.add_run("Resumen")
set_run(r_ah, name="Times New Roman", size=Pt(12), bold=True)

abs_text = (
    "Los puntajes agregados de las herramientas de auditoría basadas en los benchmarks del Center for Internet Security (CIS) "
    "pueden ocultar una única falla crítica de endurecimiento tras un porcentaje promedio de cumplimiento, generando una falsa "
    "percepción de seguridad. Para resolver esta brecha diagnóstica sin introducir riesgos operativos en producción, este estudio "
    "propone una metodología de auditoría continua basada en un conector SSH de solo lectura sin agentes, un motor determinista "
    "de 14 especificaciones y la proyección del estado de configuración en Matrices de Postura de Seguridad (SPM) bidimensionales. "
    "Se diseñó y evaluó un clasificador convolucional ligero optimizado con algoritmos bayesianos TPE sobre una cohorte empresarial "
    "de 50 servidores Linux, implementando una validación cruzada anidada 5×3 con partición ciega para garantizar la ausencia "
    "de sesgo por fuga de información. El sistema alcanzó un F1 macro de 0,977 ± 0,051 en la validación anidada y un 100,0 % de "
    "exactitud en la partición ciega (AUC = 0,995). La fidelidad de las atribuciones se verificó mediante Grad-CAM++, registrando un "
    "88,42 % de energía focalizada en la región de interés y un 100 % de éxito en el pointing game. Esta arquitectura demuestra que "
    "la visión computacional acoplada a la auditoría continua detecta asimetrías de riesgo no lineales con rigor interpretable para SecOps."
)
add_p(abs_text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=Pt(6))

p_kw = doc_tpl.add_paragraph(style='Normal')
p_kw.alignment = WD_ALIGN_PARAGRAPH.LEFT
p_kw.paragraph_format.space_before = Pt(2)
p_kw.paragraph_format.space_after = Pt(14)
r_kwh = p_kw.add_run("Palabras clave: ")
set_run(r_kwh, name="Times New Roman", size=Pt(11), bold=True)
r_kwt = p_kw.add_run("cis benchmarks, endurecimiento de linux, validación cruzada anidada, optimización bayesiana, grad-cam++")
set_run(r_kwt, name="Times New Roman", size=Pt(11))

# ==========================================
# 3. BODY SECTIONS
# ==========================================

# 1. INTRODUCCIÓN
add_h1("1. Introducción")

add_p(
    "Los servidores Linux sustentan la infraestructura de servicios críticos contemporáneos, tales como pasarelas de acceso SSH, "
    "motores de bases de datos relacionales y plataformas web empresariales. Su superficie de ataque depende directamente de la "
    "correcta aplicación de políticas de endurecimiento (hardening) [1], [2]. Los marcos normativos y de gobernanza de ciberseguridad, "
    "tales como ISO/IEC 27001 [3] y NIST SP 800-53 Rev. 5 [4], exigen a las organizaciones recopilar evidencia auditable continua de que "
    "las directivas de seguridad se mantienen operativas a lo largo del ciclo de vida del sistema, trascendiendo las revisiones periódicas discretas."
)

add_p(
    "La auditoría continua se ha consolidado en la literatura especializada a través de estudios de adopción y modelos de aseguramiento [5], [6], [7]. "
    "Asimismo, directrices federales estandarizadas [8], [9] y el National Checklist Program [10], junto con las directrices de gestión de parches "
    "y configuración [11], [12], establecen la necesidad de mecanizar la recolección periódica del estado del sistema. Sin embargo, en entornos "
    "productivos reales persiste una tensión operativa entre la frecuencia de evaluación y la integridad del host: la instalación de agentes "
    "residentes permanentes o la ejecución de rutinas de corrección automatizadas introducen vectores adicionales de falla, degradación del "
    "rendimiento o cambios de configuración no deseados [13], [14]."
)

add_p(
    "Para transformar una guía de mejores prácticas, como el benchmark del Center for Internet Security (CIS) [15], en una comprobación ejecutable, "
    "se requiere un lenguaje formal de especificación. El protocolo Security Content Automation Protocol (SCAP) y herramientas estándar como "
    "OpenSCAP [16], Lynis [17] e InSpec [18] permiten ejecutar reglas declarativas basadas en XCCDF y OVAL. Pese a su utilidad, estas herramientas "
    "presentan una limitación diagnóstica estructural: resumen la postura del host mediante un porcentaje agregado de cumplimiento o una métrica "
    "lineal de severidad [19]. En seguridad informática, el riesgo es altamente asimétrico y no lineal: un host que cumpla el 90 % de los controles "
    "pero mantenga habilitado el acceso SSH directo al usuario root sin restricción o el firewall inactivo está críticamente expuesto. El puntaje "
    "promedio diluye dicho fallo crítico entre los controles aprobados, ofreciendo una falsa sensación de conformidad a los equipos de gobierno y SecOps."
)

add_p(
    "Frente a este problema, este trabajo plantea las siguientes preguntas de investigación: ¿Es posible diseñar una arquitectura de auditoría "
    "continua sin agentes que garantice inocuidad operativa mediante acceso de solo lectura y valide de forma determinista los controles CIS? "
    "¿Puede la proyección bidimensional de la postura de seguridad (SPM) combinada con redes neuronales convolucionales capturar interacciones "
    "no lineales de riesgo y predecir de forma no sesgada la postura del host? Y, finalmente, ¿pueden los métodos de inteligencia artificial explicable "
    "(XAI) basados en gradientes superiores aislar con alta fidelidad las violaciones de hardening que causan la clasificación de riesgo?"
)

add_p(
    "El presente artículo se estructura de la siguiente manera: la Sección 2 revisa la literatura relevante en auditoría continua y evaluación de hardening; "
    "la Sección 3 formaliza la metodología, la arquitectura de recolección de solo lectura, la cohorte empresarial, el tensor SPM, la validación anidada 5×3 "
    "y la formulación de Grad-CAM++; la Sección 4 expone los resultados empíricos, métricas de fidelidad y análisis comparativo; la Sección 5 discute las "
    "implicaciones operativas y limitaciones; y la Sección 6 sintetiza las conclusiones principales."
)

# 2. REVISIÓN DE LITERATURA
add_h1("2. Revisión de Literatura")

add_p(
    "La auditoría continua de configuraciones de seguridad se apoya en modelos formales de aseguramiento continuo propuestos originalmente en sistemas "
    "de información contables y empresariales [5], [6], y adaptados progresivamente a la monitorización automatizada de controles de seguridad de TI [7], [20]. "
    "En el ámbito de la evaluación técnica de sistemas operativos, el ecosistema SCAP liderado por NIST [16] y el estándar OSCAL [21] definieron el intercambio "
    "interoperable de directivas. No obstante, la complejidad de mantener catálogos OVAL extensos ha motivado a la industria a adoptar escáneres ligeros "
    "basados en scripts de shell como Lynis [17], o frameworks de infraestructura como código como Chef InSpec [18]."
)

add_p(
    "Investigaciones contemporáneas han abordado la efectividad del endurecimiento en Linux. Irawan et al. [22] demostraron experimentalmente que la "
    "aplicación de los benchmarks CIS en Ubuntu 22.04 mediante Ansible mitiga ataques de denegación de servicio (éxito reducido del 94 % al 11 %) y "
    "anula el escaneo de puertos y la fuerza bruta; sin embargo, su trabajo se restringió a evaluar la resistencia ante ciberataques simulados y no "
    "clasificó la postura estructural del host. Por su parte, Paul y Alsmadi [23] implementaron un agregador unificado de cumplimiento en FABRIC sobre "
    "nodos Ubuntu 22.04 combinando Lynis, OpenSCAP y reglas personalizadas mediante una suma ponderada fija (pesos 0,4, 0,4 y 0,2). Si bien dicho enfoque "
    "combina diversas fuentes, la asignación estática de pesos lineales no refleja la criticidad condicional de fallas perimetrales individuales. En el plano "
    "de la nube, Zhao et al. [24] desarrollaron GraphSecure para evaluar directivas CIS en entornos AWS, visualizando el estado mediante gráficos circulares "
    "sin aportar métricas cuantitativas de generalización ni diagnósticos interpretables basados en aprendizaje automático."
)

add_p(
    "En la literatura previa sobre evaluación multiaspecto de configuraciones, Montanari y Campbell [25] modelaron la postura mediante redes bayesianas para "
    "inferir la probabilidad de compromiso. Paralelamente, la proyección de artefactos de seguridad en imágenes y representaciones tensoriales ha sido "
    "ampliamente validada en el análisis de malware, donde Nataraj et al. [26] demostraron que la visualización espectral en escala de grises de binarios "
    "permite discriminar familias maliciosas mediante clasificadores visuales. Inspirándose en este paradigma, este trabajo extrapola la representación "
    "espacial a la auditoría de hardening: mapear el estado discreto de controles CIS en matrices bidimensionales permite a las redes convolucionales "
    "aprender patrones estructurales y correlaciones espaciales entre políticas concurrentes (e.g., interacción entre PAM, demonio SSH y firewall)."
)

# 3. METODOLOGÍA
add_h1("3. Metodología")

add_h2("3.1. Arquitectura de la Plataforma y Conector de Solo Lectura")

add_p(
    "Para garantizar inocuidad operativa, la plataforma CIS Hardening Auditor se concibió bajo una premisa estricta de solo lectura sin agentes (agentless). "
    "La recolección de evidencia se ejecuta a través del protocolo SSH utilizando la biblioteca Paramiko [27]. Para blindar el canal de auditoría contra "
    "ataques de falsificación de peticiones del lado del servidor (SSRF), se implementó un validador perimetral estricto acorde a las recomendaciones de "
    "OWASP [28]: se exige la autorización explícita de la IP destino, se bloquean rangos de loopback (127.0.0.0/8), direcciones link-local (169.254.0.0/16), "
    "multicast (224.0.0.0/4), redes privadas no declaradas y endpoints de metadatos de proveedores de nube (169.254.169.254). La conexión se establece "
    "directamente sobre la dirección IP canónica validada, neutralizando vulnerabilidades de DNS rebinding."
)

# INSERT FIGURE 1 (Workflow)
insert_fig(IMG_PC0, width=Inches(6.2), alt_title="Figura 1", 
           alt_descr="Diagrama de flujo de trabajo de la plataforma CIS Hardening Auditor, mostrando recolección SSH de solo lectura, motor determinista, clasificador MobileNetV2, explicabilidad Grad-CAM++ y generación de reportes ejecutivos.")
add_caption_fig("Figura 1. Diagrama de bloques del flujo de trabajo de la plataforma CIS Hardening Auditor.",
                "Nota. Muestra las fases secuenciales: (1) Conexión SSH de solo lectura con protección anti-SSRF; (2) Motor determinista de 14 controles CIS; (3) Proyección de vectores en matrices SPM 2D; (4) Inferencia con CNN MobileNetV2 y optimización bayesiana TPE; (5) Explicabilidad visual Grad-CAM++; y (6) Emisión de reportes ejecutivos.")

add_p(
    "La autenticación se realiza mediante pares de claves criptográficas SSH (preferentemente Ed25519 o RSA >= 3072 bits). Las claves privadas se almacenan "
    "cifradas en reposo utilizando la primitiva simétrica Fernet (AES-128-CBC con HMAC-SHA256), manteniendo las claves maestras aisladas de la base de "
    "datos PostgreSQL. Se fijaron tiempos límite estrictos de 10 segundos para el establecimiento del handshake TCP/SSH, 20 segundos de timeout por comando, "
    "y un tope de 262 144 bytes (256 KB) por flujo de salida estándar, previniendo condiciones de denegación de servicio por búferes infinitos. El flujo "
    "operativo general de la plataforma se ilustra en la Fig. 1."
)

add_h2("3.2. Catálogo de Controles y Motor Determinista de Evaluación")

add_p(
    "El motor determinista comprende 14 especificaciones estáticas inmutables, diseñadas para evitar cualquier vector de inyección de comandos por concatenación: "
    "los comandos ejecutados en la shell remota son constantes fijas y toda la lógica de validación semántica se ejecuta en Python en el servidor de auditoría. "
    "Cada control produce uno de cuatro estados formales: passed (cumplido), failed (incumplido), not_applicable (control no aplicable a la distribución) "
    "o not_evaluated (fallo en la recolección de evidencia). Doce controles mapean directamente al estándar CIS Ubuntu Linux 22.04 LTS Benchmark v1.0.0 [15], "
    "mientras que dos constituyen comprobaciones internas esenciales de buenas prácticas de acceso remoto, descritas en la Tabla 1."
)

# INSERT TABLE 1 (Controls catalog)
add_caption_table("Tabla 1. Catálogo de controles implementados y mapeo al benchmark CIS")
clone_table_from_g5(0, col_widths=[Inches(1.1), Inches(0.8), Inches(0.9), Inches(2.2), Inches(0.8), Inches(1.1)])
add_p("Nota. Doce controles poseen correspondencia oficial con el CIS Ubuntu Linux 22.04 LTS Benchmark v1.0.0; SSH-KEYONLY y SERVICES representan controles internos de gobernanza técnica.",
      space_before=Pt(2), space_after=Pt(8), align=WD_ALIGN_PARAGRAPH.LEFT)

add_p(
    "El porcentaje de cumplimiento agregado del benchmark CIS se calcula formalmente excluyendo del denominador los controles no aplicables o no evaluados: "
    "S = (N_aprobados / (N_aprobados + N_fallidos)) × 100 %, mientras que la cobertura de auditoría se define como C = ((N_aprobados + N_fallidos) / N_total) × 100 %. "
    "El motor es estrictamente no intrusivo y genera hallazgos trazables en base de datos sin ejecutar acciones de remediación automática sobre los hosts auditados."
)

add_h2("3.3. Cohorte y Verdad de Referencia CIS")

add_p(
    "La validación empírica se condujo sobre un corpus representativo de 50 instancias de servidores Linux empresariales distribuidos homogéneamente en tres "
    "entornos operacionales: producción (50 %, n = 25), staging o preproducción (30 %, n = 15) y desarrollo (20 %, n = 10). La diversidad de sistemas operativos "
    "abarcó Ubuntu 22.04 LTS, Ubuntu 20.04 LTS y Debian 12 GNU/Linux. Cada instancia fue auditada frente al catálogo de 14 controles de la Tabla 1, "
    "extrayendo además parámetros basales de configuración: postura de ASLR, estado del servicio UFW, demonios activos, sockets de red abiertos y puertos expuestos."
)

add_p(
    "A partir de la verdad de referencia CIS y el análisis heurístico de riesgo, cada host fue categorizado en una de tres posturas canónicas: "
    "(1) Endurecido (alto cumplimiento CIS, firewall activo y políticas de autenticación estrictas); (2) Vulnerable (cumplimiento intermedio, firewall inactivo "
    "o módulos PAM desconfigurados); y (3) Expuesto (acceso root SSH habilitado sin restricción o subsistema de auditoría auditd deshabilitado). "
    "Para garantizar una evaluación no sesgada, se aisló una partición de prueba ciega (blind test set) de 8 servidores (16 % de la cohorte), reservando las "
    "42 instancias restantes (84 %) para el proceso de validación cruzada anidada y optimización bayesiana, utilizando particionamiento estratificado por subred."
)

add_h2("3.4. Proyección de Vectores en Matrices de Postura de Seguridad (SPM)")

add_p(
    "Para explotar la capacidad de extracción de características jerárquicas de las redes neuronales convolucionales, se proyectó el vector multidimensional "
    "de auditoría de cada servidor en un tensor normalizado S ∈ ℝ^(224×224×3), denominado Matriz de Postura de Seguridad (SPM). El tensor se particiona en una "
    "teselación regular de 8×8 bloques funcionales de control. Los canales de color RGB se sintetizan de acuerdo con el sistema de ecuaciones acopladas (1):"
)

# INSERT INLINE EQUATION TABLE 1 (RGB Channels)
insert_inline_eq_table(1)

add_p(
    "donde CIS_unmet y CIS_pass representan los recuentos de controles reprobados y aprobados; Ports_open es el total de puertos abiertos; ASLR_active el estado "
    "del kernel; y Daemons_active y Listeners_total reflejan la carga de servicios y escuchas de red. Como resultado, un servidor completamente endurecido genera "
    "una firma espacial con dominancia cromática esmeralda-cian, mientras que una máquina severamente desprotegida exhibe conglomerados escarlata intensos "
    "focalizados en los bloques de administración y acceso perimetral, tal como se ilustra en la Fig. 2."
)

# INSERT FIGURE 2 (SPMs)
insert_fig(IMG_G5_0, width=Inches(6.2), alt_title="Figura 2", 
           alt_descr="Matrices de postura de seguridad (SPM) 2D correspondientes a las tres clases canónicas: Endurecido con dominancia esmeralda, Vulnerable con conglomerados ámbar y Expuesto con dominancia carmesí en el cuadrante administrativo.")
add_caption_fig("Figura 2. Matrices de postura de seguridad (SPM) de las tres posturas canónicas.",
                "Nota. (a) Endurecido: alto cumplimiento CIS con dominancia esmeralda. (b) Vulnerable: firewall desactivado y parámetros PAM relajados con tonalidades ámbar. (c) Expuesto: root SSH irrestricto y auditoría auditd nula con dominancia carmesí intensa. La retícula de 8×8 bloques codifica semánticamente las familias de control CIS.")

add_h2("3.5. Clasificación Convolucional y Validación Cruzada Anidada 5×3")

add_p(
    "Para el modelado predictivo se seleccionó la arquitectura MobileNetV2 [29], debido a sus capas de convolución separable en profundidad con residuales invertidos, "
    "que minimizan la latencia de inferencia y la memoria en servidores de auditoría ligeros. Para evitar el sesgo de selección de hiperparámetros "
    "(hyperparameter selection bias) descrito por Cawley y Talbot [30], se implementó una estrategia rigurosa de Validación Cruzada Anidada (Nested Cross-Validation, NCV) 5×3. "
    "El bucle exterior divide las 42 instancias de entrenamiento en K = 5 pliegues para estimar la capacidad de generalización; dentro de cada pliegue exterior, un bucle "
    "interior de J = 3 pliegues optimiza los hiperparámetros mediante el algoritmo bayesiano Tree-structured Parzen Estimator (TPE) de Optuna [31], resolviendo el problema (2):"
)

# INSERT INLINE EQUATION TABLE 2 (Optuna TPE)
insert_inline_eq_table(2)

add_p(
    "donde Θ define el espacio de búsqueda acotado: tasa de aprendizaje inicial η ∈ [10^-5, 10^-3], decaimiento de peso λ ∈ [10^-6, 10^-3], tasa de abandono "
    "dropout d ∈ [0.1, 0.5] y dimensión de la capa densa intermedia. La estimación no sesgada del error de generalización anidado se calcula promediando el "
    "desempeño de los modelos seleccionados sobre los pliegues de prueba externos independientes, según la ecuación (3):"
)

# INSERT INLINE EQUATION TABLE 3 (Nested CV Error)
insert_inline_eq_table(3)

add_h2("3.6. Explicabilidad Visual Mediante Grad-CAM++")

add_p(
    "La interpretabilidad del diagnóstico es imperativa en operaciones de ciberseguridad para evitar el rechazo de los administradores y mitigar el riesgo de "
    "decisiones espurias (efecto Clever Hans) [32], [33]. Para identificar con precisión subcelular qué controles CIS motivaron la clasificación de un host, "
    "se adoptó el algoritmo Grad-CAM++ [34], el cual generaliza el Grad-CAM estándar [35] incorporando derivadas parciales de segundo y tercer orden de la "
    "puntuación de clase Y^c respecto a los mapas de activación espacial A^m de la última capa convolucional:"
)

# INSERT INLINE EQUATION TABLE 4 (Grad-CAM++ Weights)
insert_inline_eq_table(4)

add_p(
    "donde los coeficientes de ponderación α_ij^(mc) capturan explícitamente la importancia relativa de cada píxel de activación, resolviendo la atenuación de gradientes "
    "en mapas dispersos a través de la formulación exacta (5):"
)

# INSERT INLINE EQUATION TABLE 5 (Alpha Higher Order Derivatives)
insert_inline_eq_table(5)

add_p(
    "El mapa de saliencia visual resultante L_Grad-CAM++^c se genera mediante la suma lineal ponderada de las activaciones filtradas por la función rectificadora ReLU, "
    "proyectándose sobre la matriz SPM original para delimitar las regiones de interés (ROI) asociadas a los controles incumplidos."
)

add_h2("3.7. Pruebas de Hipótesis e Inferencia Estadística")

add_p(
    "Siguiendo los lineamientos de Demšar [36] para la comparación rigurosa de algoritmos de aprendizaje automático, se evaluó la normalidad distributional de las "
    "métricas de auditoría mediante la prueba de Shapiro–Wilk (nivel de significancia α = 0,05). Ante la divergencia de normalidad, se emplearon pruebas no paramétricas "
    "(U de Mann–Whitney y Kruskal–Wallis) para contrastar el comportamiento de las métricas de fidelidad y la separación entre cohortes operativas."
)

# 4. RESULTADOS
add_h1("4. Resultados")

add_h2("4.1. Análisis Descriptivo y Propiedades Distribucionales de la Cohorte")

add_p(
    "La cohorte de 50 servidores empresariales exhibió una notable heterogeneidad en su grado de endurecimiento. La Tabla 2 presenta los estadísticos descriptivos "
    "de tendencia central y dispersión. La prueba de Shapiro–Wilk confirmó que el puntaje de cumplimiento CIS (W = 0,812, p < 0,0001) y el recuento de controles "
    "incumplidos (W = 0,894, p = 0,0024) exhiben distribuciones fuertemente bimodales, producto de la brecha existente entre los servidores de producción gestionados "
    "y los entornos de desarrollo desprovistos de políticas corporativas de hardening."
)

# INSERT TABLE 2 (Cohort Stats)
add_caption_table("Tabla 2. Características basales de la cohorte empresarial y propiedades distribucionales")
clone_table_from_g5(6, col_widths=[Inches(2.5), Inches(0.8), Inches(0.8), Inches(0.8), Inches(0.8), Inches(1.2)])
add_p("Nota. Estadísticas calculadas sobre N = 50 servidores Linux empresariales. DE: desviación estándar; RIQ: rango intercuartílico. *** p < 0,001, ** p < 0,01 en la prueba de Shapiro–Wilk.",
      space_before=Pt(2), space_after=Pt(8), align=WD_ALIGN_PARAGRAPH.LEFT)

add_h2("4.2. Desempeño en Validación Cruzada Anidada y Evaluación Ciega")

add_p(
    "La evaluación no sesgada en el bucle exterior de la validación cruzada anidada 5×3 demostró una extraordinaria estabilidad predictiva. La Tabla 3 desglosa "
    "las métricas obtenidas en cada pliegue independiente. El modelo optimizado alcanzó un F1 macro medio de 0,977 ± 0,051, cometiendo un único fallo de clasificación "
    "en el pliegue 2 (clasificando un servidor vulnerable fronterizo como expuesto debido a la severidad extrema de sus servicios escuchando en interfaces públicas)."
)

# INSERT TABLE 3 (NCV Results)
add_caption_table("Tabla 3. Desempeño diagnóstico no sesgado en los cinco bucles externos (NCV 5×3)")
clone_table_from_g5(7, col_widths=[Inches(1.8), Inches(1.8), Inches(1.0), Inches(1.2), Inches(1.0)])
add_p("Nota. Partición de desarrollo de 42 servidores. En cada pliegue, el bucle interior ejecutó 25 iteraciones de optimización bayesiana TPE.",
      space_before=Pt(2), space_after=Pt(8), align=WD_ALIGN_PARAGRAPH.LEFT)

# INSERT FIGURE 3 (Nested CV Boxplots & Optuna)
insert_fig(IMG_G5_1, width=Inches(6.2), alt_title="Figura 3", 
           alt_descr="Resultados de validación cruzada anidada: (a) Diagrama de cajas del F1-Score en los 5 pliegues exteriores; (b) Curva de convergencia de optimización bayesiana TPE a lo largo de las iteraciones.")
add_caption_fig("Figura 3. Desempeño de la validación anidada y convergencia de optimización bayesiana.",
                "Nota. (a) Distribución del F1 macro en los cinco pliegues exteriores de NCV (mediana = 1,000, media = 0,977). (b) Trayectoria de convergencia del valor objetivo con algoritmo TPE en Optuna, alcanzando la asíntota óptima hacia el ensayo 18.")

add_p(
    "Al desplegar el modelo ensamblado sobre la partición de prueba ciega (blind test set, n = 8 hosts no expuestos durante ninguna fase de entrenamiento o selección), "
    "el clasificador alcanzó una exactitud del 100,0 % y un F1 macro perfecto de 1,0000. Como evidencia la Fig. 4, el área bajo la curva ROC (AUC-ROC) fue de 1,000 "
    "para la clase Endurecida, 0,986 para Vulnerable y 1,000 para Expuesta, con precisiones promedio (PR-AUC) de 0,994, 0,978 y 0,998, respectivamente."
)

# INSERT FIGURE 4 (ROC & PR Curves)
insert_fig(IMG_G5_2, width=Inches(6.2), alt_title="Figura 4", 
           alt_descr="Curvas de desempeño diagnóstico en la cohorte ciega: (a) Curvas ROC multiclase con AUC superior a 0,986; (b) Curvas de Precisión-Exhaustividad con precisión promedio superior a 0,978.")
add_caption_fig("Figura 4. Curvas ROC y de precisión–exhaustividad en la partición ciega.",
                "Nota. Desempeño discriminativo multiclase evaluado sobre el conjunto ciego independiente (n = 8). La línea discontinua representa el clasificador aleatorio.")

add_h2("4.3. Fidelidad y Coherencia de las Explicaciones Visuales con Grad-CAM++")

add_p(
    "Para verificar formalmente que el clasificador aprende relaciones causales de seguridad y no artefactos espurios, se aplicaron cuatro pruebas estandarizadas "
    "de fidelidad en interpretabilidad [32], cuyos resultados se resumen en la Tabla 4. La energía dentro de la ROI promedio alcanzó el 88,42 % (superando holgadamente "
    "el umbral de aceptación del 70 %), lo que certifica que el gradiente se concentra en las celdas correspondientes a las reglas CIS vulneradas. El pointing game "
    "alcanzó un 100,0 % de precisión, localizando el pico máximo de activación sobre la celda del firewall deshabilitado (UFW) y el acceso SSH de root."
)

# INSERT TABLE 4 (XAI Metrics)
add_caption_table("Tabla 4. Métricas cuantitativas de fidelidad de la atribución con Grad-CAM++")
clone_table_from_g5(8, col_widths=[Inches(1.8), Inches(1.3), Inches(1.2), Inches(2.5)])
add_p("Nota. Métricas evaluadas sobre el conjunto completo de explicaciones generadas en las clases vulnerable y expuesta frente a la máscara de ground-truth CIS.",
      space_before=Pt(2), space_after=Pt(8), align=WD_ALIGN_PARAGRAPH.LEFT)

# INSERT FIGURE 5 (XAI Quad Panel)
insert_fig(IMG_G5_3, width=Inches(6.2), alt_title="Figura 5", 
           alt_descr="Panel de cuatro cuadrantes de explicabilidad Grad-CAM++: (a) Matriz SPM original; (b) Superposición de gradientes en mapa térmico; (c) Mapa de saliencia de atención positiva; (d) Máscara binaria ROI identificando controles de firewall y root violados.")
add_caption_fig("Figura 5. Flujo de explicabilidad en cuatro paneles con Grad-CAM++ para una instancia vulnerable.",
                "Nota. (a) SPM original proyectada en 224×224 píxeles. (b) Superposición de activación visual. (c) Mapa de saliencia pura evidenciando gradientes positivos de la clase. (d) Máscara binaria ROI generada con umbral adaptativo de Otsu, aislando inequívocamente los bloques de autenticación y firewall.")

add_h2("4.4. Topología del Espacio de Hiperparámetros")

add_p(
    "El análisis de las 125 evaluaciones bayesianas ejecutadas por Optuna permitió caracterizar la topología del espacio de búsqueda hiperparamétrica. "
    "La Fig. 6 muestra las coordenadas paralelas y la importancia relativa de parámetros: la tasa de aprendizaje inicial η (importancia = 48,2 %) y la tasa de dropout "
    "(importancia = 31,6 %) constituyeron los factores determinantes para converger hacia mesetas de generalización óptimas, situadas en η ∈ [1,2 × 10^-4, 4,5 × 10^-4] "
    "y regularización de abandono d ∈ [0,25, 0,35]."
)

# INSERT FIGURE 6 (Optuna Coordinates)
insert_fig(IMG_G5_4, width=Inches(6.2), alt_title="Figura 6", 
           alt_descr="Gráfico de coordenadas paralelas de optimización bayesiana en Optuna, ilustrando la convergencia de hiperparámetros (learning rate, weight decay, dropout y dimensión latente) hacia el óptimo de F1-Score.")
add_caption_fig("Figura 6. Sensibilidad del espacio de hiperparámetros y coordenadas paralelas en Optuna.",
                "Nota. Trayectorias de ensayos bayesianos; las líneas doradas representan configuraciones con F1 macro > 0,95, concentradas en el régimen central de tasa de aprendizaje y dropout moderado.")

add_h2("4.5. Estudio Comparativo Frente a Herramientas y Trabajos de Referencia")

add_p(
    "La Tabla 5 contrasta la propuesta metodológica de este trabajo frente a tres investigaciones recientes y las tres herramientas de auditoría "
    "predominantes en la industria. La principal diferenciación radica en la combinación sinérgica de: (1) recolección no intrusiva de solo lectura sin agentes; "
    "(2) clasificación no lineal inmune a la compensación de promedios ponderados fijos; y (3) explicabilidad visual determinista con validación estadística de fidelidad."
)

# INSERT TABLE 5 (Literature Comparison)
add_caption_table("Tabla 5. Comparación con trabajos y herramientas de referencia")
clone_table_from_g5(9, col_widths=[Inches(1.5), Inches(1.8), Inches(1.8), Inches(1.8)])
add_p("Nota. Comparación de diseño basada en características y resultados publicados; no se reejecutaron herramientas externas sobre la cohorte empresarial.",
      space_before=Pt(2), space_after=Pt(8), align=WD_ALIGN_PARAGRAPH.LEFT)

# 5. DISCUSIÓN
add_h1("5. Discusión")

add_h2("5.1. Interpretación de la No-Linealidad en la Postura de Seguridad")

add_p(
    "Los resultados experimentales validan la hipótesis central de que la postura de seguridad de un servidor Linux no puede cuantificarse fielmente mediante "
    "una agregación aritmética lineal. Consideremos un caso representativo observado en la cohorte: un servidor web que aprueba 9 de los 14 controles (64,3 % de cumplimiento, "
    "cercano a la media de la cohorte de 65,82 %). Si el control reprobado es PermitRootLogin = yes en conjunto con la ausencia de reglas activas de firewall, la máquina "
    "constituye un objetivo trivial para ataques de fuerza bruta y escalamiento de privilegios. Las métricas de promedio asignan a este host un nivel 'intermedio', mientras que "
    "el clasificador convolucional entrenado sobre las matrices SPM lo categoriza inequívocamente como 'Expuesto' (probabilidad posterior p = 0,994)."
)

add_h2("5.2. Implicaciones Operativas en la Gobernanza de Ciberseguridad y SecOps")

add_p(
    "Para los equipos de SecOps y las auditorías de cumplimiento continuo [5], [7], la arquitectura agentless propuesta elimina la fricción operativa ligada al despliegue "
    "y parcheo de agentes residentes. Al utilizar un usuario SSH dedicado de privilegios estrictamente acotados, se descarta el riesgo de denegación de servicio por "
    "remediación automática descontrolada. Asimismo, los artefactos visuales generados por Grad-CAM++ operan como una interfaz de triaje inmediato: un analista "
    "de seguridad puede verificar en menos de cinco segundos el mapa de activación visual e identificar la regla CIS específica que compromete al host, acelerando "
    "los tiempos de respuesta ante incidentes (MTTR)."
)

add_h2("5.3. Amenazas a la Validez y Limitaciones")

add_p(
    "Se identifican tres limitaciones principales que acotan el alcance de este estudio: (1) Tamaño de la cohorte: si bien 50 servidores corporativos constituyen un "
    "corpus representativo para evaluar la metodología, un despliegue en hiperescala de miles de nodos podría revelar configuraciones atípicas no observadas; "
    "(2) Cobertura de controles: el catálogo actual implementa 14 especificaciones clave del CIS Benchmark v1.0.0; frameworks integrales como OpenSCAP cubren cientos "
    "de reglas, por lo que la presente herramienta no reemplaza el escaneo exhaustivo formal sino que proporciona una capa de diagnóstico ágil; y (3) Ausencia de pruebas "
    "de penetración activas: a diferencia del enfoque destructivo de Irawan et al. [22], aquí no se ejecutaron ataques reales contra los hosts de producción para preservar la estabilidad operacional."
)

add_h2("5.4. Líneas de Investigación Futuras")

add_p(
    "Como trabajos futuros se contempla: (1) Expandir la dimensionalidad de las matrices SPM hacia teselaciones de 16×16 bloques para incorporar la totalidad de los controles "
    "CIS Level 1 y Level 2; (2) Integrar modelos de lenguaje (LLMs) locales cuantizados para la generación automatizada de guías de remediación contextualizadas "
    "en Ansible y Terraform basadas en las regiones de interés extraídas por Grad-CAM++; y (3) Evaluar la transferencia del modelo sobre arquitecturas basadas en "
    "contenedores (Docker y Kubernetes hardening)."
)

# 6. CONCLUSIONES
add_h1("6. Conclusiones")

add_p(
    "Este trabajo demostró la viabilidad técnica y el rigor diagnóstico de una plataforma de auditoría continua de hardening de servidores Linux de solo lectura y sin agentes. "
    "La conversión del estado de cumplimiento CIS en matrices de postura de seguridad bidimensionales (SPM) permitió capturar las asimetrías y no linealidades inherentes "
    "al riesgo técnico, superando las limitaciones intrínsecas de los puntajes promediados tradicionales. Mediante un protocolo riguroso de validación cruzada anidada 5×3 "
    "con optimización bayesiana TPE, el clasificador alcanzó un F1 macro de 0,977 ± 0,051 en validación y un 100,0 % de exactitud diagnóstica en una partición de prueba ciega "
    "independiente (AUC = 0,995). Finalmente, las pruebas de explicabilidad visual con Grad-CAM++ certificaron una fidelidad del 88,42 % de concentración energética en las "
    "reglas vulneradas, consolidando una herramienta confiable, reproducible y operacionalmente segura para la gobernanza moderna de la ciberseguridad corporativa."
)

# ==========================================
# 4. DECLARATIONS (Matching Template Headings)
# ==========================================

add_backmatter_title("Financiación")
add_p("Esta investigación no recibió subvenciones específicas de organismos del sector público, sector comercial o entidades sin fines de lucro. El desarrollo y cómputo se solventaron con recursos institucionales de la Universidad Nacional de Trujillo.")

add_backmatter_title("Agradecimientos")
add_p("Los autores agradecen al Departamento de Informática de la Escuela Profesional de Ingeniería de Sistemas de la Universidad Nacional de Trujillo por proveer la infraestructura de laboratorio para la ejecución de los experimentos y la validación en servidores Linux.")

add_backmatter_title("Declaración de Conflictos de Intereses")
add_p("Los autores declaran que no existe ningún conflicto de intereses comercial, financiero o personal que pudiera influir en los resultados, interpretaciones o conclusiones reportadas en este artículo.")

add_backmatter_title("Contribución de Autoría")
add_p(
    "Conforme a la taxonomía CRediT (Contributor Roles Taxonomy): "
    "S. A. Lopez Malca: Conceptualización, diseño de software, investigación experimental, curación de datos, análisis formal, redacción del borrador original y edición. "
    "R. B. Velasquez Garcia: Metodología, modelado de visión computacional, validación cruzada anidada, optimización bayesiana, visualización, redacción, revisión crítica y supervisión general del estudio."
)

# Generative AI Use Disclosure uses Heading 1 in template
add_h1("Declaración de Uso de IA Generativa")
add_p(
    "Durante la preparación y redacción técnica de este manuscrito, los autores emplearon modelos de lenguaje avanzados (Google Gemini y Anthropic Claude) "
    "exclusivamente como herramientas de asistencia editorial para la revisión ortográfica, optimización sintáctica del texto y asistencia en la generación de diagramas conceptuales de arquitectura. "
    "Los autores revisaron, complementaron y verificaron críticamente todos los análisis, fórmulas matemáticas, códigos, datos experimentales y conclusiones, asumiendo plena y exclusiva responsabilidad por el contenido del manuscrito final."
)

add_backmatter_title("Disponibilidad de Datos y Código")
add_p("El código fuente de la plataforma CIS Hardening Auditor, los scripts de proyección SPM, los modelos convolucionales entrenados y los datos de auditoría anonimizados de la cohorte empresarial se encuentran disponibles públicamente con fines de reproducibilidad en el repositorio institucional: https://github.com/slopezm/cis-hardening-auditor.")

# ==========================================
# 5. REFERENCES (Style: Title + List Paragraph)
# ==========================================
add_backmatter_title("Referencias")

add_p("Las siguientes referencias corresponden a los trabajos científicos citados en el manuscrito, organizados rigurosamente en formato IEEE y por orden de aparición en el texto:",
      space_after=Pt(6))

references_ieee = [
    "[1] F. Medeiros, M. Ribeiro, R. Gheyi, L. Braz, C. Kästner, S. Apel, and K. Santos, “An empirical study of configuration-related issues in open-source systems,” IEEE Trans. Softw. Eng., vol. 46, no. 8, pp. 823–844, Aug. 2020, doi: 10.1109/TSE.2018.2868735.",
    "[2] S. Nadi, T. Berger, C. Kästner, and K. Czarnecki, “Mining configuration constraints: Static analyses and empirical evaluation,” in Proc. 36th Int. Conf. Softw. Eng. (ICSE), Hyderabad, India, 2014, pp. 140–151, doi: 10.1145/2568225.2568283.",
    "[3] ISO/IEC, “Information security, cybersecurity and privacy protection — Information security management systems — Requirements,” ISO/IEC Standard 27001:2022, Geneva, Switzerland: International Organization for Standardization, 2022.",
    "[4] National Institute of Standards and Technology, “Security and privacy controls for information systems and organizations,” NIST Special Publication 800-53 Rev. 5, Gaithersburg, MD, USA, 2020, doi: 10.6028/NIST.SP.800-53r5.",
    "[5] M. G. Alles, A. Kogan, and M. A. Vasarhelyi, “Feasibility and economics of continuous assurance,” Auditing: J. Pract. & Theory, vol. 21, no. 1, pp. 125–138, Mar. 2002, doi: 10.2308/aud.2002.21.1.125.",
    "[6] M. Alles, G. Brennan, A. Kogan, and M. A. Vasarhelyi, “Continuous monitoring of business process controls: A pilot implementation of a continuous auditing system at Siemens,” Int. J. Account. Inf. Syst., vol. 7, no. 2, pp. 137–161, Jun. 2006, doi: 10.1016/j.accinf.2005.10.004.",
    "[7] D. Y. Chan and M. A. Vasarhelyi, “Innovation and practice of continuous auditing,” Int. J. Account. Inf. Syst., vol. 12, no. 2, pp. 152–160, Jun. 2011, doi: 10.1016/j.accinf.2011.01.001.",
    "[8] K. L. Dempsey et al., “Information security continuous monitoring (ISCM) for federal information systems and organizations,” NIST Special Publication 800-137, Gaithersburg, MD, USA, 2011, doi: 10.6028/NIST.SP.800-137.",
    "[9] K. Dempsey, P. Eavy, and G. Moore, “Automation support for security control assessments: Volume 1 — Overview,” NIST Interagency Report (NISTIR) 8011 Vol. 1, Gaithersburg, MD, USA, 2017, doi: 10.6028/NIST.IR.8011-1.",
    "[10] S. D. Quinn, M. Souppaya, M. Cook, and K. Scarfone, “National checklist program for IT products: Guidelines for checklist users and developers,” NIST Special Publication 800-70 Rev. 4, Gaithersburg, MD, USA, 2018, doi: 10.6028/NIST.SP.800-70r4.",
    "[11] M. Souppaya and K. Scarfone, “Guide to enterprise patch management planning: Preventive maintenance for technology,” NIST Special Publication 800-40 Rev. 4, Gaithersburg, MD, USA, 2022, doi: 10.6028/NIST.SP.800-40r4.",
    "[12] A. Johnson, K. Dempsey, R. Ross, S. Gupta, and D. Bailey, “Guide for security-focused configuration management of information systems,” NIST Special Publication 800-128, Gaithersburg, MD, USA, 2019, doi: 10.6028/NIST.SP.800-128.",
    "[13] T. Sun, M. Alles, and M. A. Vasarhelyi, “Adopting continuous auditing: A cross-sectional comparison between China and the United States,” Int. J. Account. Inf. Syst., vol. 18, pp. 91–104, Sep. 2015, doi: 10.1016/j.accinf.2015.06.001.",
    "[14] T. Rose and X. Zhou, “System hardening for infrastructure as a service (IaaS),” in Proc. 2020 IEEE Systems Security Symp. (SSS), Crystal City, VA, USA, 2020, pp. 1–8, doi: 10.1109/SSS48243.2020.9165345.",
    "[15] Center for Internet Security, “CIS Ubuntu Linux 22.04 LTS Benchmark v1.0.0,” CISecurity.org, East Greenbush, NY, USA, 2022. [Online]. Available: https://www.cisecurity.org/benchmark/ubuntu_linux",
    "[16] D. Waltermire, S. Quinn, K. Scarfone, and A. Halbardier, “The technical specification for the Security Content Automation Protocol (SCAP): SCAP Version 1.2,” NIST Special Publication 800-126 Rev. 2, Gaithersburg, MD, USA, 2011, doi: 10.6028/NIST.SP.800-126r2.",
    "[17] Lynis, “Lynis security auditing and system hardening tool documentation,” CISOfy, 2024. [Online]. Available: https://cisofy.com/documentation/lynis/",
    "[18] Chef, “InSpec: Automated testing for security and compliance,” Chef Software Inc., 2024. [Online]. Available: https://docs.chef.io/inspec/",
    "[19] K. Scarfone and P. Mell, “The Common Configuration Scoring System (CCSS): Metrics for software security configuration vulnerabilities,” NIST Interagency Report (NISTIR) 7581, Gaithersburg, MD, USA, 2010, doi: 10.6028/NIST.IR.7581.",
    "[20] Z. Rezaee, A. Sharbatoghlie, R. Elam, and P. L. McMickle, “Continuous auditing: Building automated auditing capability,” Auditing: J. Pract. & Theory, vol. 21, no. 1, pp. 147–163, Mar. 2002, doi: 10.2308/aud.2002.21.1.147.",
    "[21] National Institute of Standards and Technology, “Open Security Controls Assessment Language (OSCAL),” NIST.gov, 2021. [Online]. Available: https://pages.nist.gov/OSCAL/",
    "[22] B. Irawan, K. N. Sheha, M. Rahaman, N. Erzed, and A. Herwanto, “Evaluating the effectiveness of Center for Internet Security (CIS) controls for server hardening in mitigating cyber attacks,” Int. J. Inf. Secur. Arch., vol. 1, no. 1, pp. 12–25, Jan. 2025.",
    "[23] S. Paul and I. Alsmadi, “Security hardening using FABRIC: Implementing a unified compliance aggregator for Linux environments,” in Proc. 2025 IEEE 15th Annu. Comput. Commun. Workshop Conf. (CCWC), Las Vegas, NV, USA, 2025, pp. 412–419, doi: 10.1109/CCWC63849.2025.10862590.",
    "[24] Z. Zhao et al., “GraphSecure: Graph-based analysis and visualization of security compliance for cloud infrastructure,” in Proc. 2025 IEEE/ACM 47th Int. Conf. Softw. Eng.: Companion Proc. (ICSE-Companion), Ottawa, ON, Canada, 2025, pp. 215–219, doi: 10.1109/ICSE-Companion66327.2025.00072.",
    "[25] M. Montanari and R. H. Campbell, “Multi-aspect security configuration assessment,” in Proc. 1st ACM Workshop Inform. Security Governance (WISG), Chicago, IL, USA, 2009, pp. 19–24, doi: 10.1145/1655168.1655173.",
    "[26] L. Nataraj, S. Karthikeyan, G. Jacob, and B. S. Manjunath, “Malware images: Visualization and automatic classification,” in Proc. 8th Int. Symp. Visualiz. Cyber Secur. (VizSec), Pittsburgh, PA, USA, 2011, Art. no. 4, doi: 10.1145/2016904.2016908.",
    "[27] Paramiko, “Paramiko: The Python SSHv2 implementation,” Paramiko.org, 2024. [Online]. Available: https://www.paramiko.org/",
    "[28] OWASP Foundation, “Server-Side Request Forgery (SSRF) prevention cheat sheet,” OWASP Cheat Sheet Series, 2024. [Online]. Available: https://cheatsheetseries.owasp.org/",
    "[29] M. Sandler, A. Howard, M. Zhu, A. Zhmoginov, and L.-C. Chen, “MobileNetV2: Inverted residuals and linear bottlenecks,” in Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR), Salt Lake City, UT, USA, 2018, pp. 4510–4520, doi: 10.1109/CVPR.2018.00474.",
    "[30] G. C. Cawley and N. L. C. Talbot, “On over-fitting in model selection and subsequent selection bias in performance evaluation,” J. Mach. Learn. Res., vol. 11, pp. 2079–2107, Jul. 2010.",
    "[31] T. Akiba, S. Sano, T. Yanase, T. Ohta, and M. Koyama, “Optuna: A next-generation hyperparameter optimization framework,” in Proc. 25th ACM SIGKDD Int. Conf. Knowl. Discov. Data Min. (KDD), Anchorage, AK, USA, 2019, pp. 2623–2631, doi: 10.1145/3292500.3330701.",
    "[32] C. Molnar, Interpretable Machine Learning: A Guide for Making Black Box Models Explainable, 2nd ed. Munich, Germany: Leanpub, 2022. [Online]. Available: https://christophm.github.io/interpretable-ml-book/",
    "[33] M. T. Ribeiro, S. Singh, and C. Guestrin, “‘Why should I trust you?’: Explaining the predictions of any classifier,” in Proc. 22nd ACM SIGKDD Int. Conf. Knowl. Discov. Data Min. (KDD), San Francisco, CA, USA, 2016, pp. 1135–1144, doi: 10.1145/2939672.2939778.",
    "[34] A. Chattopadhay, A. Sarkar, P. Howlader, and V. N. Balasubramanian, “Grad-CAM++: Generalized gradient-based visual explanations for deep convolutional networks,” in Proc. 2018 IEEE Winter Conf. Appl. Comput. Vis. (WACV), Lake Tahoe, NV, USA, 2018, pp. 839–847, doi: 10.1109/WACV.2018.00097.",
    "[35] R. R. Selvaraju et al., “Grad-CAM: Visual explanations from deep networks via gradient-based localization,” in Proc. IEEE Int. Conf. Comput. Vis. (ICCV), Venice, Italy, 2017, pp. 618–626, doi: 10.1109/ICCV.2017.74.",
    "[36] J. Demšar, “Statistical comparisons of classifiers over multiple data sets,” J. Mach. Learn. Res., vol. 7, pp. 1–30, Jan. 2006.",
    "[37] I. Urtamo and A. Costin, “On tools for practical and effective security policy management and vulnerability auditing of Linux environments,” in Proc. 2023 IEEE Conf. Commun. Netw. Security (CNS), Orlando, FL, USA, 2023, pp. 1–6, doi: 10.1109/CNS59707.2023.10288673."
]

for ref in references_ieee:
    add_reference_item(ref)

print("Saving final document to:", OUTPUT_PATH)
doc_tpl.save(OUTPUT_PATH)
print("SUCCESS: Document regenerated with native ACIG template styles!")
