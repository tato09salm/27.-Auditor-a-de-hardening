from __future__ import annotations

import copy
import json
import shutil
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

PROJECT = Path(__file__).resolve().parents[2]
ROOT = PROJECT.parent
MAIN = ROOT / "Articulo_ES.docx"
ANON = ROOT / "Articulo_ES_anonimizado.docx"
SUPP = ROOT / "Articulo_ES_material_suplementario.zip"
BOOT = PROJECT / "docs" / "tablas" / "metricas_bootstrap_por_host.json"
IMG = PROJECT / "docs" / "figuras"
CONTROLS = PROJECT / "experimento" / "controls.csv"

TITLE = ("AUDITORÍA DETERMINISTA DE SOLO LECTURA PARA EL ENDURECIMIENTO DE SERVIDORES LINUX: "
         "EVALUACIÓN CONTROLADA CON CONFIGURACIONES SINTÉTICAS")
AUTHORS = "Ricardo Bernardo Velasquez Garcia\nStiven Adrian Lopez Malca"
ABSTRACT = (
    "CIS Hardening Auditor es un motor determinista de solo lectura que evalúa 14 controles de "
    "configuración Linux y registra evidencia por control. Este estudio evalúa su concordancia con "
    "una verdad esperada generada independientemente en un experimento controlado, no en una flota "
    "real. Se ejecutaron seis rondas sobre 40 perfiles sintéticos de Ubuntu 24.04, con 3.360 filas "
    "de control; 163 filas con fallas de disponibilidad inyectadas se excluyeron de la evaluación. "
    "En las 3.197 filas restantes, la concordancia exacta fue 97,50%. Para los 3.126 casos binarios "
    "evaluables, la exactitud fue 97,44%, la precisión de hallazgo 95,55%, la sensibilidad 97,93% "
    "y F1 96,72%. El remuestreo por los 40 perfiles produjo un IC del 95% de 94,86–98,37% para F1. "
    "Se identificaron 80 discrepancias: 55 falsos positivos en permisos de /etc/shadow y 25 falsos "
    "negativos en dos controles PAM. El tiempo medio por control fue 98,9 ms. Los resultados "
    "demuestran factibilidad técnica y revelan defectos concretos del evaluador, pero no estiman "
    "desempeño en servidores reales ni cumplimiento CIS integral. No se entrenó ni evaluó un modelo "
    "de aprendizaje automático."
)
KEYWORDS = "auditoría de configuración; endurecimiento Linux; controles CIS; evaluación de software; datos sintéticos; reproducibilidad"


def set_cell(cell, text, bold=False, size=9):
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for n, line in enumerate(str(text).split("\n")):
        p = cell.paragraphs[0] if n == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        for i, part in enumerate(line.split("\t")):
            if i:
                p.add_run("\t")
            r = p.add_run(part)
            r.font.name = "Times New Roman"
            r.font.size = Pt(size)
            r.bold = bold


def shade(cell, fill="D9EAF7"):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def configure_table(table, widths=None):
    table.autofit = False
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tbl_pr = table._tbl.tblPr
    if widths:
        for j, width in enumerate(widths):
            if j < len(table._tbl.tblGrid.gridCol_lst):
                table._tbl.tblGrid.gridCol_lst[j].set(qn("w:w"), str(round(width * 1440)))
        tbl_width = tbl_pr.find(qn("w:tblW"))
        if tbl_width is not None:
            tbl_width.set(qn("w:w"), str(round(sum(widths) * 1440)))
            tbl_width.set(qn("w:type"), "dxa")
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tbl_pr.append(borders)
    for row in table.rows:
        # Keep each table row intact and repeat the header when a table spans pages.
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
        for j, cell in enumerate(row.cells):
            if widths and j < len(widths):
                cell.width = Inches(widths[j])
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                for r in p.runs:
                    r.font.name = "Times New Roman"
                    r.font.size = Pt(8)
    if table.rows:
        header_pr = table.rows[0]._tr.get_or_add_trPr()
        repeat = OxmlElement("w:tblHeader")
        repeat.set(qn("w:val"), "true")
        header_pr.append(repeat)
    for cell in table.rows[0].cells:
        shade(cell)
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True


def add_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    for j, h in enumerate(headers):
        set_cell(t.rows[0].cells[j], h, bold=True)
        shade(t.rows[0].cells[j])
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row):
            set_cell(cells[j], val)
    configure_table(t, widths)
    doc.add_paragraph(style="Body Text")
    return t


def para(doc, text, style="Body Text", bold_prefix=None):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.keep_together = True
    if bold_prefix and text.startswith(bold_prefix):
        p.add_run(bold_prefix).bold = True
        p.add_run(text[len(bold_prefix):])
    else:
        p.add_run(text)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.keep_with_next = True
    p.add_run(text)
    return p


def caption(doc, label, text):
    p = doc.add_paragraph(style="Body Text")
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{label}. ")
    r.bold = True
    p.add_run(text)
    return p


def add_equation(doc, equation, number):
    # Editable Office Math text (OMML), not a bitmap or a dotted placeholder.
    p = doc.add_paragraph(style="Body Text")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    math = OxmlElement("m:oMath")
    run = OxmlElement("m:r")
    props = OxmlElement("m:rPr")
    sty = OxmlElement("m:sty")
    sty.set(qn("m:val"), "p")
    props.append(sty)
    run.append(props)
    txt = OxmlElement("m:t")
    txt.text = equation
    run.append(txt)
    math.append(run)
    p._p.append(math)
    p.add_run(f"     ({number})")
    return p


def add_figure(doc, path, number, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    # A fixed-height paragraph line clips inline graphics to a thin horizontal strip.
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(path), width=Inches(4.72))
    caption(doc, f"Figura {number}", text)


def reset_body_after_cover(doc, control_table_xml):
    body = doc._element.body
    cover = next(el for el in body if el.tag == qn("w:tbl"))
    sect = body.sectPr
    for el in list(body):
        if el is not cover and el is not sect:
            body.remove(el)
    body.insert(list(body).index(cover) + 1, copy.deepcopy(control_table_xml))


def configure_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10)
    body = doc.styles["Body Text"]
    body.font.name = "Times New Roman"
    body.font.size = Pt(10)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    body.paragraph_format.first_line_indent = Inches(.18)
    body.paragraph_format.space_after = Pt(3)
    body.paragraph_format.line_spacing = 1.0
    for level, size in ((1, 11), (2, 10), (3, 9.5), (4, 9)):
        st = doc.styles[f"Heading {level}"]
        st.font.name = "Arial"
        st.font.size = Pt(size)
        st.font.bold = True
        st.paragraph_format.space_before = Pt(7 if level == 1 else 4)
        st.paragraph_format.space_after = Pt(2)
        st.paragraph_format.keep_with_next = True


def replace_cover(doc, anonymous=False):
    cover = doc.tables[0]
    set_cell(cover.cell(0, 1), ("Autores omitidos para revisión doble ciego" if anonymous else AUTHORS) + "\n" + TITLE, size=11)
    set_cell(cover.cell(1, 0), "Resumen", bold=True, size=9)
    set_cell(cover.cell(1, 1), ABSTRACT, size=8.5)
    set_cell(cover.cell(2, 0), "Palabras clave", bold=True, size=9)
    set_cell(cover.cell(2, 1), KEYWORDS, size=8.5)
    set_cell(cover.cell(3, 0), "", size=8)
    set_cell(cover.cell(3, 1), "", size=8)


def add_manuscript_body(doc, control_xml, anonymous=False):
    reset_body_after_cover(doc, control_xml)
    configure_styles(doc)
    # The catalog table was inserted after the cover; move it to its first in-text citation below.
    catalog = next(t for t in doc.tables if len(t.rows) == 15 and len(t.columns) == 4)
    catalog_xml = catalog._tbl
    doc._element.body.remove(catalog_xml)
    page_break = doc.add_paragraph()
    page_break.add_run().add_break(WD_BREAK.PAGE)

    heading(doc, "1. Introducción", 1)
    para(doc, "La evaluación del endurecimiento de servidores Linux suele apoyarse en guías de configuración, perfiles de cumplimiento y herramientas que inspeccionan parámetros del sistema. El CIS Ubuntu Linux Benchmark define recomendaciones verificables, mientras que Ubuntu Security Guide (USG) permite auditar perfiles CIS en sistemas Ubuntu compatibles [1, 2]. Estas fuentes especifican qué comprobar, pero no constituyen por sí mismas un conjunto abierto de observaciones por host con estados de configuración y etiquetas independientes.")
    para(doc, "Las herramientas automatizadas pueden reducir el trabajo repetitivo, pero cada control depende de cómo se interpreten archivos, comandos, excepciones y estados no aplicables. Por ello, una cifra agregada de cumplimiento no demuestra que los evaluadores individuales estén correctamente implementados. La literatura sobre gestión de configuraciones también destaca que las configuraciones evolucionan y que sus defectos requieren análisis explícito [3, 7].")
    para(doc, "El proyecto CIS Hardening Auditor implementa un motor determinista de solo lectura con 14 controles, evidencia por verificación y cálculo separado de cumplimiento y cobertura. El repositorio contiene un experimento reproducible con perfiles sintéticos materializados en archivos de configuración y ejecución local del motor. El alcance de este estudio se limita a la evaluación de ese motor y a los artefactos reproducibles disponibles.")
    para(doc, "El objetivo de este trabajo es medir la concordancia del motor con una verdad esperada derivada del generador experimental, describir su latencia e identificar las causas de discrepancia. Se plantean dos preguntas: (RQ1) ¿qué concordancia alcanza el motor frente a la verdad esperada en configuraciones sintéticas sin fallas de disponibilidad?; y (RQ2) ¿qué latencia presenta y qué controles concentran los desacuerdos?")

    heading(doc, "2. Estado del arte y motivación", 1)
    para(doc, "Los benchmarks de configuración y las listas de verificación ofrecen criterios para definir y auditar posturas de seguridad. El programa NCP de NIST describe estas listas como instrucciones verificables y promueve su publicación y reutilización; XCCDF, dentro de SCAP, aporta una estructura legible por máquina para expresar listas, perfiles y resultados [4, 10]. En Ubuntu, USG permite aplicar y auditar perfiles CIS compatibles [2]. Estas herramientas facilitan la evaluación, pero la correspondencia entre una regla documentada y el comportamiento de un evaluador concreto debe comprobarse por separado.")
    para(doc, "La investigación sobre configuraciones muestra que los errores pueden ser sutiles y dependientes del contexto. Nadi et al. estudiaron restricciones de configuración mediante análisis estático y evidencia empírica [3]; Hu et al. detectaron configuraciones válidas pero perjudiciales en cuatro sistemas de gran escala y contrastaron su método con casos reales [11]. Estos trabajos motivan evaluar reglas individualmente y documentar fallos, aunque sus objetivos (restricciones de software y rendimiento) difieren del cumplimiento de controles Linux.")
    para(doc, "Como antecedente aplicado más cercano, un estudio de 2025 endureció Ubuntu 22.04 con recomendaciones CIS y midió cambios en la puntuación SCA de Wazuh, de 44% a 59% [12]. Ese resultado evalúa una configuración endurecida y su puntuación; el presente trabajo responde una pregunta distinta: si un prototipo propio devuelve los estados esperados en perfiles controlados. Por tanto, no se comparan directamente las puntuaciones ni se atribuye superioridad entre herramientas.")
    para(doc, "La contribución de este estudio es una evaluación controlada, reproducible y acotada de 14 verificaciones ya implementadas, junto con la localización de discrepancias concretas y la publicación de sus artefactos sintéticos. No se propone un nuevo benchmark, no se afirma cobertura completa de CIS y no se presenta el oráculo generado como anotación independiente.")

    heading(doc, "3. Contribución, sistema y métodos", 1)
    heading(doc, "3.1. Sistema evaluado y alcance de controles", 2)
    para(doc, "CIS Hardening Auditor es una aplicación web con backend FastAPI, base de datos PostgreSQL, interfaz React y conector SSH de solo lectura. El motor devuelve para cada control un estado, evidencia, valor observado y duración. Las recomendaciones generadas con IA son opcionales y no participan en el motor ni en esta evaluación. El sistema no modifica la configuración auditada.")
    para(doc, "El catálogo comprende 14 controles: 12 referencias mapeadas al CIS Ubuntu Linux 22.04 LTS Benchmark v1.0.0 y dos controles internos (SSH-KEYONLY y SERVICES). Aunque las configuraciones experimentales representan Ubuntu 24.04, el estudio no afirma que el catálogo sea una implementación integral o una certificación del benchmark para esa versión. Las referencias de CIS se conservan como correspondencias declaradas por el software y deben verificarse por versión antes de una evaluación de conformidad [1].")
    caption(doc, "Tabla 1", "Controles implementados y correspondencia declarada en el catálogo del proyecto.")
    doc._element.body.insert(len(doc._element.body)-1, copy.deepcopy(catalog_xml))
    para(doc, "Nota. “Interno” indica que el control no se presenta como una recomendación CIS numerada. La tabla describe el alcance del prototipo, no la cobertura total de CIS.")
    heading(doc, "3.2. Datos y experimento controlado", 2)
    para(doc, "El experimento incluyó 40 perfiles ficticios de Ubuntu 24.04, seis rondas por perfil, 14 verificaciones y 240 auditorías programadas. El CSV contiene 3.360 filas de control. Los perfiles se distribuyen en cuatro arquetipos generados (5 endurecidos, 16 parciales, 8 instalación predeterminada y 11 descuidados) y tres entornos nominales (16 producción, 6 staging y 18 desarrollo); estas etiquetas son sintéticas y no describen organizaciones reales. La semilla de generación fue 20261104.")
    para(doc, "Cada comando se ejecutó mediante bash dentro de un espacio de nombres de montaje con un árbol /etc superpuesto. Los archivos de configuración evaluados y operaciones como stat/sysctl se materializaron localmente. Se emularon systemctl, sshd -T, apt-get -s upgrade y la presencia de algunos ejecutables, debido a que el entorno de prueba no proporcionaba esos servicios o repositorios por host. No se estableció ninguna sesión SSH ni se auditó un servidor público o de producción.")
    para(doc, "El generador produjo la verdad esperada a partir de la configuración sembrada y de los criterios de cada control, separada de los evaluadores; se corrigió una vez tras la corrida piloto la condición de FW-DEFAULT cuando UFW no estaba disponible. Se inyectaron indisponibilidades en 3% de host-rondas y timeouts en 0,5% de comandos. Las filas afectadas se etiquetaron not_evaluated y se excluyeron de las métricas de concordancia. Por ser una verdad generada bajo los mismos criterios previstos, no equivale a anotación experta independiente.")
    add_table(doc, ["Elemento", "Diseño ejecutado"], [
        ("Perfiles y sistema", "40 perfiles sintéticos; configuración con forma de Ubuntu 24.04"),
        ("Rondas y controles", "6 rondas × 14 controles = 3.360 filas; 240 auditorías"),
        ("Ejecución", "bash en namespace/overlay; cuatro familias de comandos emuladas"),
        ("Verdad de referencia", "Estado esperado producido por el generador, no por auditores humanos"),
        ("Fallas simuladas", "163 filas no evaluadas por disponibilidad/timeout inyectados"),
        ("Sesión SSH real", "No realizada; el conector experimental ejecuta localmente")], [1.55, 3.45])

    heading(doc, "3.3. Métricas y análisis", 2)
    para(doc, "El porcentaje de cumplimiento considera únicamente controles aprobados o fallidos; la cobertura informa la fracción de los 14 controles evaluados. Los estados no aplicable y no evaluado se mantienen separados y no se cuentan como aprobados. En esta evaluación, las métricas de clasificación se calcularon con failed como positivo y passed como negativo; se excluyeron N/A y not_evaluated.")
    add_equation(doc, "Cumplimiento (%) = 100 × aprobados / (aprobados + fallidos)", 1)
    add_equation(doc, "Cobertura (%) = 100 × (aprobados + fallidos) / 14", 2)
    para(doc, "Se informan concordancia exacta sobre todas las filas sin falla inyectada, exactitud binaria, precisión, sensibilidad y F1. El IC del 95% se obtuvo con bootstrap percentil de 10.000 réplicas remuestreando perfiles host_id (40 conglomerados) y manteniendo juntas las rondas y controles de cada perfil; semilla 42. Este intervalo refleja variabilidad entre perfiles dentro del generador y no incorpora incertidumbre entre sistemas operativos, versiones o poblaciones reales. Se calculó kappa de Cohen entre el motor y la verdad sintética como medida descriptiva, sin interpretarlo como acuerdo entre personas.")
    para(doc, "La latencia se describe mediante valores por control y por auditoría. No se aplicaron pruebas de significancia ni se hicieron afirmaciones causales sobre la evolución entre rondas, porque las rondas comparten perfiles y las reparaciones/regresiones están programadas en el simulador.")

    heading(doc, "4. Experimentos y comparación", 1)
    heading(doc, "4.1. Concordancia global", 2)
    para(doc, "De 3.360 filas, 163 quedaron sin evaluación por fallas inyectadas. Entre las 3.197 filas restantes, el motor coincidió exactamente con la verdad esperada en 3.117 (97,50%). Las 3.126 filas con etiquetas binarias pasadas/fallidas produjeron 1.181 verdaderos positivos, 55 falsos positivos, 25 falsos negativos y 1.865 verdaderos negativos. Las 71 observaciones N/A se conservaron en la concordancia exacta, pero no en las métricas binarias.")
    add_table(doc, ["Métrica", "Estimación", "IC 95% bootstrap por perfil"], [
        ("Concordancia exacta", "97,50% (3117/3197)", "96,18–98,71%"),
        ("Exactitud binaria", "97,44%", "96,10–98,69%"),
        ("Precisión de hallazgo", "95,55%", "92,93–97,87%"),
        ("Sensibilidad (recall)", "97,93%", "95,41–99,83%"),
        ("F1 de hallazgo", "96,72%", "94,86–98,37%"),
        ("Kappa de Cohen vs. oráculo sintético", "0,946", "Descriptivo; sin IC reportado")], [1.7, 1.55, 1.75])
    para(doc, "Nota. Los intervalos se calcularon con remuestreo de los 40 perfiles completos, no con filas independientes. El oráculo es generado, no una etiqueta clínica o experta.")
    heading(doc, "4.2. Discrepancias por control", 2)
    para(doc, "Los 80 desacuerdos se concentraron en tres verificaciones. SHADOW-PERMS acumuló 55 falsos positivos: el comando stat representa el permiso octal 000 como “0”, mientras el evaluador compara con el texto “000”. AUTH-PWQUALITY tuvo 17 falsos negativos y AUTH-FAILLOCK tuvo 8; en ambos casos, la búsqueda basada en grep interpretó líneas PAM comentadas como si los módulos estuvieran activos. El resto de los controles no presentó desacuerdos en estas configuraciones, lo cual no demuestra ausencia de defectos fuera de los casos generados.")
    add_table(doc, ["Control", "FP", "FN", "Causa observada"], [
        ("SHADOW-PERMS", "55", "0", "Normalización del modo octal 0 frente a 000"),
        ("AUTH-PWQUALITY", "0", "17", "La búsqueda PAM no descarta líneas comentadas"),
        ("AUTH-FAILLOCK", "0", "8", "La búsqueda PAM no descarta líneas comentadas"),
        ("Otros 11 controles", "0", "0", "Sin desacuerdos en las configuraciones generadas")], [1.3, .5, .5, 2.7])
    add_figure(doc, IMG / "figura3_control_verdad.png", 1, "Tasa de aprobación por control para el motor y la verdad esperada. Los segmentos y etiquetas identifican los tres controles con desacuerdos.")
    heading(doc, "4.3. Tiempo de ejecución", 2)
    para(doc, "El tiempo medio por control fue 98,9 ms y la mediana 99 ms (percentil 95: 192 ms). La duración media por auditoría completa fue aproximadamente 1,39 s (mediana 1,40 s). Estas mediciones corresponden a ejecución local en el entorno experimental con emulación parcial; no estiman latencia de red ni rendimiento concurrente sobre servidores remotos.")
    add_figure(doc, IMG / "figura6_latencia.png", 2, "Distribución de latencias medidas por control en el experimento sintético. Los cuadros muestran el rango intercuartílico y los rombos la media.")

    heading(doc, "4.4. Interpretación", 2)
    para(doc, "Para RQ1, el motor mostró alta concordancia con los estados esperados en los perfiles generados, pero la métrica debe interpretarse como una verificación interna del evaluador ante un oráculo sintético. No mide exactitud frente a configuraciones reales etiquetadas por expertos y puede compartir supuestos con el propio generador. El kappa de 0,946 tampoco representa acuerdo entre auditores humanos.")
    para(doc, "El valor práctico más inmediato del experimento es la detección de defectos: los 80 desacuerdos quedaron explicados por tres causas de implementación acotadas y reproducibles. La normalización explícita de permisos y el análisis sintáctico que ignore comentarios PAM son correcciones prioritarias; una nueva corrida debe verificar que eliminarlas no introduzca falsos positivos ni negativos en casos de borde adicionales.")
    para(doc, "Para RQ2, la latencia local resulta compatible con una evaluación rápida de 14 controles, aunque no se midieron RTT de SSH, carga bajo concurrencia ni variabilidad de hardware. La mejora de cumplimiento entre rondas está inducida por probabilidades de reparación y regresión del generador; no debe atribuirse al software ni presentarse como efecto de remediación observado en una organización.")

    heading(doc, "4.5. Búsqueda de datos públicos y alternativas", 2)
    para(doc, "Se realizó una búsqueda exploratoria de recursos públicos sobre auditorías Linux y configuración por host. No se identificó un conjunto abierto, a nivel de host y control, con los 14 parámetros internos del catálogo, versiones de sistema y etiquetas independientes suficientes para validar este motor. CIS Benchmarks y Ubuntu Security Guide son referencias y herramientas para ejecutar evaluaciones; no son colecciones de resultados etiquetados de una flota [1, 2]. NIST SP 800-70 Rev. 5 orienta la selección y uso de listas de verificación de seguridad, no proporciona esas observaciones por servidor [4].")
    para(doc, "Censys Host Dataset es una fuente cercana para servicios y exposición observables desde Internet (por ejemplo, puertos, protocolos y banners); no revela de forma general el contenido local de /etc/shadow, PAM, configuración de firewall ni el estado interno de servicios, por lo que no sirve como verdad de referencia para los 14 controles [5]. La documentación de Tenable Host Audit Data describe análisis y resultados agregados de su estudio, pero no ofrece en esa página un dataset abierto por host que pueda descargarse y reutilizarse para esta evaluación [6]. En consecuencia, ninguno se usó para calcular las métricas del artículo.")
    add_table(doc, ["Recurso", "Qué aporta", "Uso válido en este estudio"], [
        ("CIS Ubuntu Benchmark / USG", "Reglas y perfiles de auditoría para sistemas propios", "Referencia independiente en una futura prueba con VM; no es dataset"),
        ("Censys Host Dataset", "Servicios, protocolos y banners expuestos", "Solo contexto de exposición externa; no valida controles internos"),
        ("Tenable Host Audit Data", "Documentación y agregados de auditorías", "No se encontró acceso abierto a filas por host para reproducir esta evaluación"),
        ("Experimento del proyecto", "40 perfiles sintéticos con configuración y verdad generadas", "Única fuente de las métricas reportadas; evidencia controlada")], [1.4, 1.7, 1.9])
    para(doc, "La ruta más realista para ampliar la evidencia es construir una cohorte de laboratorio con máquinas virtuales propias y autorizadas (por ejemplo, Ubuntu 22.04, Ubuntu 24.04 y Debian 12), configurar deliberadamente estados aprobados/incumplidos y comparar cada control con una segunda implementación compatible del perfil, como USG/OpenSCAP cuando corresponda [2, 8]. Se deben conservar imágenes base, comandos, versiones, configuraciones antes/después y etiquetas revisadas por una persona independiente. Esto produciría observaciones de sistemas operativos reales en laboratorio, aunque seguiría sin representar una muestra de servidores de producción.")

    heading(doc, "4.6. Amenazas a la validez", 2)
    para(doc, "Validez de constructo. La verdad esperada procede de criterios generados y no de una auditoría completa por expertos; el catálogo cubre 14 controles y no el benchmark CIS íntegro. La puntuación no certifica seguridad ni cumplimiento.")
    para(doc, "Validez interna. La ejecución usó archivos reales en un namespace local, pero emuló systemctl, sshd -T, apt-get -s upgrade y presencia de ejecutables. El conector SSH, huella de host, red, permisos remotos y fallas reales del servicio no se probaron. Los errores observados podrían cambiar en hosts con formatos, versiones o distribuciones distintas.")
    para(doc, "Validez externa. Los 40 perfiles son sintéticos, de una sola familia configuracional Ubuntu 24.04, con entornos ficticios. La búsqueda no encontró una base pública adecuada y no se dispone de servidores reales. Por ello no se generaliza a instalaciones reales, otras distribuciones, escalas de flota ni operadores.")
    para(doc, "Validez estadística. Las seis rondas de un perfil no son observaciones independientes; por eso los intervalos se remuestrearon por perfil. El número de conglomerados sigue siendo 40 y el bootstrap no corrige sesgos del generador ni reemplaza validación externa.")

    heading(doc, "5. Conclusiones", 1)
    para(doc, "Se evaluó un motor determinista de solo lectura para 14 controles de endurecimiento Linux usando 40 perfiles sintéticos y 3.360 filas de auditoría en seis rondas. La concordancia exacta fue 97,50% y el F1 binario 96,72% frente a una verdad esperada generada. El experimento halló 55 falsos positivos en SHADOW-PERMS y 25 falsos negativos en controles PAM, proporcionando objetivos concretos para corregir y volver a probar el software. La duración media fue cercana a 99 ms por control en ejecución local.")
    para(doc, "Estos resultados apoyan la factibilidad técnica del prototipo bajo condiciones controladas, no su desempeño en servidores reales ni una certificación CIS. No se encontró un dataset público abierto con datos internos y etiquetas apropiadas para validar este catálogo. La evaluación externa más defendible requiere un laboratorio propio de máquinas virtuales, perfiles CIS versionados, un evaluador independiente y revisión humana de los casos.")
    heading(doc, "Conflicto de intereses", 2)
    para(doc, "Los autores declaran no tener conflicto de intereses.")
    heading(doc, "Contribuciones de los autores", 2)
    para(doc, "CRediT: Ricardo Bernardo Velasquez Garcia: conceptualización, metodología, software, análisis formal y redacción; Stiven Adrian Lopez Malca: supervisión, validación y revisión del manuscrito." if not anonymous else "CRediT: Autor 1: conceptualización, metodología, software, análisis formal y redacción; Autor 2: supervisión, validación y revisión del manuscrito.")
    heading(doc, "Financiamiento", 2)
    para(doc, "Esta investigación no recibió financiamiento externo.")
    heading(doc, "Disponibilidad de datos y código", 2)
    para(doc, "Los archivos sintéticos servers.csv, controls.csv, audit_runs.csv, check_results.csv y evidence.jsonl, el generador y el script de bootstrap por perfil se adjuntan como material suplementario del proyecto. No contienen observaciones de servidores de terceros. Las configuraciones de origen son sintéticas; las salidas y latencias fueron medidas al ejecutar el motor en el entorno descrito.")
    heading(doc, "Referencias", 1)
    refs = [
        "[1] Center for Internet Security. CIS Ubuntu Linux Benchmark. https://www.cisecurity.org/benchmark/ubuntu_linux (consulta: 1 dic. 2026).",
        "[2] Canonical. Ubuntu Security Guide (USG), documentación de seguridad y cumplimiento. https://documentation.ubuntu.com/security/compliance/usg/ (consulta: 1 dic. 2026).",
        "[3] Nadi S., Berger T., Kästner C., Czarnecki K. Mining Configuration Constraints: Static Analyses and Empirical Results. Proc. 36th International Conference on Software Engineering (ICSE), 2014, pp. 140–151. DOI: 10.1145/2568225.2568283.",
        "[4] National Institute of Standards and Technology. National Checklist Program for IT Products: Guidelines for Checklist Users and Developers, NIST SP 800-70 Rev. 5, 2026. https://csrc.nist.gov/pubs/sp/800/70/r5/final.",
        "[5] Censys. Platform Host Dataset, documentación. https://docs.censys.com/docs/platform-host-dataset (consulta: 1 dic. 2026).",
        "[6] Tenable. Cyber Exposure Study: Host Audit Data, documentación y resultados agregados. https://docs.tenable.com/cyber-exposure-studies/host-audit-data/Content/Overview.htm (consulta: 1 dic. 2026).",
        "[7] National Institute of Standards and Technology. Guide for Security-Focused Configuration Management of Information Systems, SP 800-128, actualización 1. https://csrc.nist.gov/pubs/sp/800/128/upd1/final.",
        "[8] OpenSCAP. OpenSCAP User Manual and documentation. https://www.open-scap.org/resources/documentation/ (consulta: 1 dic. 2026).",
        "[9] CIS Hardening Auditor. Código fuente, experimento sintético y documentación del prototipo evaluado. Material del proyecto adjunto a esta entrega.",
        "[10] Prisaca D., Quinn S., Vander Pol J., Harris D. Technical Specification for the Security Content Automation Protocol (SCAP): SCAP Version 1.4. NIST SP 800-126 Rev. 4, 2026. https://csrc.nist.gov/pubs/sp/800/126/r4/final.",
        "[11] Hu Y., Huang G., Huang P. Automated Reasoning and Detection of Specious Configuration in Large Systems with Symbolic Execution. Proc. 14th USENIX Symposium on Operating Systems Design and Implementation (OSDI), 2020, pp. 719–734. https://www.usenix.org/conference/osdi20/presentation/hu.",
        "[12] Security Hardening of Ubuntu 22.04 LTS: Practical CIS Benchmark Implementation and Wazuh Monitoring. Proc. 28th International Symposium on Wireless Personal Multimedia Communications (WPMC), 2025. DOI: 10.1109/WPMC67460.2025.11351249."
    ]
    for ref in refs:
        p = para(doc, ref)
        p.paragraph_format.left_indent = Inches(.18)
        p.paragraph_format.first_line_indent = Inches(-.18)
    if not anonymous:
        heading(doc, "Afiliaciones", 1)
        para(doc, "Ricardo Bernardo Velasquez Garcia; Stiven Adrian Lopez Malca. Universidad Nacional de Trujillo, Trujillo, Perú. Correspondencia: rbvelasquezga@unitru.edu.pe.")


def make_supplement():
    files = [
        PROJECT / "experimento" / "README.md",
        PROJECT / "experimento" / "servers.csv",
        PROJECT / "experimento" / "controls.csv",
        PROJECT / "experimento" / "audit_runs.csv",
        PROJECT / "experimento" / "check_results.csv",
        PROJECT / "experimento" / "evidence.jsonl",
        PROJECT / "experimento" / "findings.csv",
        PROJECT / "docs" / "scripts" / "bootstrap_by_host.py",
        PROJECT / "docs" / "tablas" / "metricas_bootstrap_por_host.json",
    ]
    SUPP_TMP = SUPP.with_suffix(".tmp.zip")
    with zipfile.ZipFile(SUPP_TMP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            if f.exists():
                z.write(f, f.relative_to(PROJECT).as_posix())
        z.writestr("NOTA_DE_USO.txt", "Material suplementario para reproducir el artículo. Los 40 perfiles y etiquetas son sintéticos; no corresponden a servidores reales ni a un dataset público. Las salidas y tiempos se midieron al ejecutar el motor local. No ejecutar pruebas contra sistemas sin autorización.\n")
    SUPP_TMP.replace(SUPP)


def main():
    original = Document(MAIN)
    control_xml = copy.deepcopy(original.tables[1]._tbl)
    make_supplement()
    replace_cover(original, anonymous=False)
    add_manuscript_body(original, control_xml, anonymous=False)
    original.save(MAIN)
    anon = Document(MAIN)
    replace_cover(anon, anonymous=True)
    body_paras = list(anon.paragraphs)
    for idx, p in enumerate(body_paras):
        if p.text.startswith("CRediT:"):
            p.text = "CRediT: Autor 1: conceptualización, metodología, software, análisis formal y redacción; Autor 2: supervisión, validación y revisión del manuscrito."
        if p.text.startswith("[9] CIS Hardening Auditor."):
            p.text = "[9] Prototipo evaluado. La información de acceso al código se proporcionará de forma compatible con la revisión doble ciego."
        if p.text.strip() == "Afiliaciones":
            p._element.getparent().remove(p._element)
            if idx + 1 < len(body_paras):
                body_paras[idx + 1]._element.getparent().remove(body_paras[idx + 1]._element)
        if "CIS Hardening Auditor" in p.text:
            p.text = p.text.replace("CIS Hardening Auditor", "el prototipo de auditoría")
    for table in anon.tables:
        for row in table.rows:
            for cell in row.cells:
                if "CIS Hardening Auditor" in cell.text:
                    cell.text = cell.text.replace("CIS Hardening Auditor", "el prototipo de auditoría")
    # Anonymize structural metadata and remove personal properties in the blind-review file.
    anon.core_properties.author = ""
    anon.core_properties.last_modified_by = ""
    anon.core_properties.title = ""
    anon.core_properties.subject = ""
    anon.save(ANON)
    print(json.dumps({"main": str(MAIN), "anonymous": str(ANON), "supplement": str(SUPP), "tables": len(Document(MAIN).tables), "paras": len(Document(MAIN).paragraphs)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
