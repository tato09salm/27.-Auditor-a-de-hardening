#!/usr/bin/env python3
"""Build full and anonymous article v3 from v2 and generated v0.2 artifacts."""

import csv
from io import BytesIO
import json
import re
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt
from PIL import Image

SW = Path(__file__).resolve().parents[2]
FINAL = SW.parent
SOURCE = FINAL / "Articulo_ES_v2.docx"
FULL = FINAL / "Articulo_ES_v3.docx"
ANON = FINAL / "Articulo_ES_v3_ANONIMO.docx"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def set_paragraph(paragraph, text: str) -> None:
    runs = paragraph.runs
    if runs:
        runs[0].text = text
        for run in runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def set_cell(cell, text: str) -> None:
    cell.text = ""
    cell.paragraphs[0].add_run(str(text))


def fill_table(table, matrix: list[list[str]]) -> None:
    while len(table.rows) < len(matrix):
        table.add_row()
    while len(table.rows) > len(matrix):
        table._tbl.remove(table.rows[-1]._tr)
    for ri, row in enumerate(matrix):
        for ci, value in enumerate(row):
            set_cell(table.cell(ri, ci), str(value))


def replace_paragraphs(doc, replacements: list[tuple[str, str]]) -> None:
    for paragraph in doc.paragraphs:
        for prefix, text in replacements:
            if paragraph.text.startswith(prefix):
                set_paragraph(paragraph, text)
                break


def clean_inline_markdown(text: str) -> str:
    text = text.replace("TODO-VERIFICAR", "No verificada en este trabajo")
    text = text.replace("TODO-DOI-ZENODO", "")
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"__(.*?)__", r"\1", text)
    text = text.replace("`", "")
    return text.replace("TODO", "")


def append_markdown_appendix(doc) -> None:
    source = SW / "docs" / "APENDICE_A.md"
    csv_source = SW / "docs" / "APENDICE_A.csv"
    doc.add_page_break()
    p = doc.add_paragraph("Apéndice A. Especificación implementada de los controles", style="Heading 1")
    p.paragraph_format.keep_with_next = True

    controls = list(csv.DictReader(csv_source.open(encoding="utf-8-sig", newline="")))
    caption = doc.add_paragraph("Tabla 7. Resumen de los catorce controles especificados en el Apéndice A.")
    caption.paragraph_format.keep_with_next = True
    matrix = [["ID", "Control", "Severidad", "CIS Ubuntu 22.04", "CIS Ubuntu 24.04"]]
    for row in controls:
        matrix.append([
            row.get("ID", ""), row.get("Título", ""), row.get("Severidad", ""),
            row.get("Referencia CIS Ubuntu 22.04", ""),
            clean_inline_markdown(row.get("Ref. CIS Ubuntu 24.04", "")),
        ])
    table = doc.add_table(rows=1, cols=5)
    table.style = doc.tables[2].style
    fill_table(table, matrix)
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    run.font.size = Pt(7)
    for cell in table.rows[0].cells:
        for run in cell.paragraphs[0].runs:
            run.bold = True

    in_code = False
    code_lines = []
    source_lines = source.read_text(encoding="utf-8").splitlines()
    for line_index, raw in enumerate(source_lines):
        line = raw.rstrip()
        if line.startswith("```"):
            if in_code:
                if (not any(line.strip() for line in source_lines[line_index + 1:])
                        and len(code_lines) > 1 and code_lines[-1].strip() == ")"):
                    code_lines[-2] = code_lines[-2].rstrip() + " )"
                    code_lines.pop()
                for code_line in code_lines:
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Inches(0.18)
                    p.paragraph_format.space_after = Pt(0)
                    run = p.add_run(clean_inline_markdown(code_line))
                    run.font.name = "Consolas"
                    run.font.size = Pt(7)
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not line.strip() or line.strip() == "---":
            continue
        text = clean_inline_markdown(line.strip())
        if line.startswith("# "):
            # The article already introduced the appendix above the summary table.
            continue
        if line.startswith("## "):
            p = doc.add_paragraph(text[3:], style="Heading 2")
        elif line.startswith("### "):
            p = doc.add_paragraph(text[4:], style="Heading 3")
        elif line.startswith("> "):
            p = doc.add_paragraph(text[2:])
            for run in p.runs:
                run.italic = True
        elif line.startswith("- "):
            try:
                p = doc.add_paragraph(text[2:], style="List Bullet")
            except KeyError:
                p = doc.add_paragraph("• " + text[2:])
        elif line.startswith("|"):
            p = doc.add_paragraph(text)
        else:
            p = doc.add_paragraph(text)
        p.paragraph_format.space_after = Pt(3)


def load_figures(doc) -> None:
    image_paragraphs = [p for p in doc.paragraphs if p._p.xpath('.//a:blip')]
    if len(image_paragraphs) != 2:
        raise ValueError(f"Se esperaban 2 párrafos de figura; se encontraron {len(image_paragraphs)}")
    # Word COM reinserts figures before their captions during finalization;
    # python-docx's retained drawing settings cause Word to clip these images.
    for paragraph in image_paragraphs:
        paragraph._p.getparent().remove(paragraph._p)


def build_full() -> None:
    metrics = load_json(SW / "docs/tablas/metricas.json")
    boot_v01 = load_json(SW / "docs/tablas/metricas_bootstrap_por_host.json")
    boot_v02 = load_json(SW / "docs/tablas/metricas_bootstrap_v0.2.json")
    cp = load_json(SW / "docs/tablas/intervalos_discrepancia_cp.json")
    exclusions = load_json(SW / "docs/tablas/exclusiones_v0.2.json")
    latency = load_json(SW / "docs/tablas/latencia_shim_v0.2.json")
    regression = (SW / "docs/tablas/regresion_v01_v02.md").read_text(encoding="utf-8")
    vm = (SW / "docs/ESPECIFICACIONES_VM.txt").read_text(encoding="utf-8").strip()

    # Guard against accidentally building from incomplete or mismatched result files.
    assert metrics["clean_rows"] == 3197 and metrics["exact_matches"] == 3197
    assert metrics["confusion"] == {"TP": 1206, "FP": 0, "FN": 0, "TN": 1920}
    assert "Estados distintos: **80**" in regression and "fuera de los tres controles corregidos: **0**" in regression
    assert latency["evaluations"] == 3197 and latency["n_invocation_groups"] == {"0": 1213, "1": 1095, "2": 889}

    v1 = boot_v01["point_estimates"]
    v1ci = boot_v01["ci95"]
    n_v01 = boot_v01["fault_free_rows"]
    cp_by_label = {row["label"]: row for row in cp["intervals"]}
    v1_dis = cp_by_label["v0.1 discrepancias en filas evaluables"]
    v1_bin = cp_by_label["v0.1 discrepancias binarias"]
    v2_dis = cp_by_label["v0.2 discrepancias en filas evaluables"]
    v2_bin = cp_by_label["v0.2 discrepancias binarias"]
    n_v01_fmt = f"{n_v01:,}".replace(",", ".")
    n_eval_v02 = metrics["clean_rows"]
    n_eval_v02_fmt = f"{n_eval_v02:,}".replace(",", ".")
    n_all_fmt = f"{exclusions['rows_total']:,}".replace(",", ".")
    # Exact CP for 1,206/1,206 positive predictions and actual positives.
    from scipy.stats import beta
    pos_low = float(beta.ppf(0.025, 1206, 1))
    pos_high = 1.0
    percent = lambda x: f"{100*x:.2f}%"
    cp_pct = lambda row: f"{100*row['agreement_ci95'][0]:.2f}–{100*row['agreement_ci95'][1]:.2f}%"
    rate_pct = lambda point, ci: f"{percent(point)} [{percent(ci[0])}–{percent(ci[1])}]"

    doc = Document(SOURCE)
    summary = (f"CIS Hardening Auditor evalúa 14 controles Linux mediante comandos de solo lectura y conserva evidencia por control. "
               f"Este trabajo verifica la fidelidad de implementación mediante pruebas diferenciales contra un modelo de especificación sintético generado programáticamente desde la configuración sembrada; no valida la corrección normativa de los criterios ni el desempeño en servidores reales. "
               f"En v0.1 hubo {v1_dis['disagreements']} discrepancias en {n_v01_fmt} filas evaluables ({percent(v1['exact_agreement'])} concordancia); en v0.2 hubo {v2_dis['disagreements']} de {v2_dis['trials']} ({percent(metrics['exact_rate_pct']/100)} concordancia). "
               "El cambio corrigió tres defectos de parsing: el desacuerdo pasó de 80 a 0, cambiaron 80 estados y no hubo cambios fuera de los tres controles. "
               "Las 66 pruebas de la suite completa pasaron. El 100 % se observa frente a un oráculo que comparte umbrales con el motor; demuestra la eliminación de estos defectos y ausencia de regresiones en el dataset, no conformidad en sistemas reales.")
    set_cell(doc.tables[0].cell(1, 1), summary)

    replacements = [
        ("El catálogo comprende 14 controles:", "El catálogo comprende 14 controles: 12 referencias declaradas al CIS Ubuntu Linux 22.04 LTS Benchmark v1.0.0 y dos controles internos (SSH-KEYONLY y SERVICES). Los perfiles son Ubuntu 24.04 LTS, pero este artículo no afirma correspondencia normativa completa con esa versión. La especificación ejecutada, los comandos literales y las condiciones de estado se detallan en el Apéndice A; véase también la Tabla 2."),
        ("El experimento incluyó 40 perfiles sintéticos", f"El experimento incluyó 40 perfiles sintéticos de Ubuntu 24.04 LTS, seis rondas y 14 controles, para {n_all_fmt} filas. En v0.2, {n_eval_v02_fmt} filas se evaluaron: {exclusions['host_offline_rows']} se excluyeron por 11 host-rondas offline y {exclusions['command_timeout_rows']} por timeout. La esperanza fue 7,2 host-rondas offline y {exclusions['command_timeout_expected_rows']:.2f} timeouts entre {exclusions['available_host_rounds']*14} controles disponibles; p binomiales bilaterales = {exclusions['host_offline_two_sided_binomial_p']:.4f} y {exclusions['command_timeout_two_sided_binomial_p']:.4f}. El sorteo de timeout se aplica individualmente a los 14 controles de cada host-ronda disponible. La Tabla 3 resume el diseño."),
        ("Se informan concordancia exacta", f"Se informan concordancia exacta, exactitud binaria, precisión, sensibilidad, F1 y κ de Cohen. El bootstrap percentil por host usa 10.000 réplicas y semilla 42; en v0.1, κ = {v1['cohen_kappa']:.4f} [{v1ci['cohen_kappa'][0]:.4f}; {v1ci['cohen_kappa'][1]:.4f}]. Para v0.2, cuando el bootstrap no contiene discrepancias su IC de concordancia degenera en [1,00; 1,00]; por ello se informan además intervalos exactos de Clopper–Pearson al 95 % para las tasas de discrepancia. La Tabla 4 presenta ambos métodos."),
        ("La latencia se analiza con el número", "La latencia se analiza como propiedad del arnés experimental, no del evaluador del motor. Las mediciones v0.1 (98,9 ms) y v0.2 corresponden a máquinas distintas y sus milisegundos no son comparables. Para v0.2, el modelo por evaluación fue 672,794 + 337,467 × número de invocaciones del shim (n = 3.197); hubo 1.213, 1.095 y 889 evaluaciones con 0, 1 y 2 invocaciones. Se midió en la siguiente VM: " + vm + ". La Figura 2 muestra las medias por control y el número de llamadas al shim."),
        ("De 3.360 filas, 163 quedaron", f"De {n_all_fmt} filas, {n_eval_v02_fmt} fueron evaluables; {exclusions['host_offline_rows']+exclusions['command_timeout_rows']} quedaron no evaluadas por fallas inyectadas. En las 3.197 filas restantes, el motor coincidió con el oráculo en 3.197 ({percent(metrics['exact_rate_pct']/100)}). En las 3.126 filas binarias, hubo 1.206 verdaderos positivos, 0 falsos positivos, 0 falsos negativos y 1.920 verdaderos negativos. Las 71 observaciones N/A se incluyen en la concordancia exacta, no en la métrica binaria. El IC exacto complementario de concordancia se muestra en la Tabla 4."),
        ("En v0.1 se registraron 80 discrepancias:", "En v0.1 se registraron 80 discrepancias: 55 falsos positivos de SHADOW-PERMS y 25 falsos negativos en AUTH-PWQUALITY (17) y AUTH-FAILLOCK (8). En v0.2 no quedaron discrepancias. El parche normalizó modos octales y descartó texto comentado de las directivas PAM. La Tabla 5 resume la corrección y la Figura 1 compara la aprobación por control del motor y del oráculo sintético."),
        ("En v0.1 hubo 80 discrepancias;", "La regresión v0.1–v0.2 redujo las discrepancias de 80 a 0. Cambiaron exactamente 80 estados y todos correspondieron a SHADOW-PERMS, AUTH-PWQUALITY y AUTH-FAILLOCK; los otros 11 controles no cambiaron. Por tanto, el cambio quedó acotado a los tres evaluadores corregidos."),
        ("El baseline registró 98,9 ms por control", "La medición histórica v0.1 fue 98,9 ms por control en otro equipo y no es comparable con v0.2. En la VM de Ubuntu 24.04.5 LTS, el modelo lineal de v0.2 fue 672,794 ms de base + 337,467 ms por invocación del shim, para 3.197 evaluaciones. Los grupos de 0/1/2 llamadas contaron 1.213/1.095/889 evaluaciones. El valor caracteriza el arnés con `unshare`, bash y los shims; no estima el rendimiento del evaluador Python."),
        ("Para RQ1, v0.1 mostró 80 discrepancias", "RQ1: v0.1 tuvo 80 discrepancias en 3.197 filas evaluables (97,50 % de concordancia; IC exacto CP de concordancia 96,90–98,01 %); v0.2 tuvo 0/3.197 (100 %; IC CP 99,88–100,00 %). En las 3.126 filas binarias v0.2, también hubo 0 discrepancias (IC CP de exactitud 99,88–100,00 %). Esta evidencia comprueba el arreglo de los defectos de parsing y la ausencia de regresiones en los datos observados, frente a un oráculo generado que comparte umbrales con el motor; no valida los umbrales en sistemas reales."),
        ("Las pruebas aisladas reprodujeron los defectos", "El conjunto de regresión confirma 80 estados distintos entre v0.1 y v0.2, todos en los tres controles corregidos, y cero cambios en los otros once. La suite completa pasó con 66 pruebas."),
        ("RQ2 se limita a la latencia", "RQ2 caracteriza el arnés en la VM: 672,794 ms de base y 337,467 ms por llamada de shim (n = 3.197; grupos de 0/1/2 llamadas: 1.213/1.095/889). La medición histórica de v0.1, 98,9 ms, se obtuvo en otro equipo; los milisegundos no son comparables. No se midieron RTT de SSH ni concurrencia en hosts remotos."),
        ("Validez de constructo.", "Validez de constructo. El oráculo comparte umbrales con el motor: el 100 % muestra que los defectos de parsing se corrigieron y que no hubo regresiones en el dataset, pero no demuestra corrección normativa ni funcionamiento correcto en sistemas reales. El catálogo de 14 controles no equivale a certificación CIS; el criterio «0640 o más restrictivo» no está cubierto. Una primera ejecución del arnés sin aislamiento de PATH obtuvo 75,8 % de concordancia porque binarios reales del anfitrión sustituyeron shims; el arnés depende de PATH aislado y shims ejecutables."),
        ("Validez interna.", "Validez interna. La ejecución usó archivos en un namespace local y emuló systemctl, `sshd -T`, apt-get y varios ejecutables. El emulador y el fallback no resuelven las directivas SSH `Include` ni `Match`. No se validaron el conector SSH real ni el uso de sudo sobre los hosts auditados."),
        ("Validez externa.", "Validez externa. Los perfiles son sintéticos y modelan Ubuntu 24.04; las referencias declaradas corresponden al benchmark Ubuntu 22.04 v1.0.0 y no se presenta una equivalencia no verificada para 24.04. No hubo validación comparativa en VM contra OpenSCAP/USG; se propone como trabajo futuro según el protocolo de validación externa."),
        ("Se verificó una implementación de 14 controles", "Se verificó la implementación de 14 controles frente a un modelo sintético. Las discrepancias pasaron de 80/3.197 en v0.1 a 0/3.197 en v0.2; se modificaron 80 estados, todos dentro de los tres controles corregidos. La suite completa aprobó 66 pruebas. El resultado de concordancia perfecta se limita al oráculo construido, que comparte umbrales con el motor; no equivale a validar los criterios CIS ni el desempeño en servidores reales. La latencia v0.2 caracteriza la VM y el arnés, y no es comparable con los 98,9 ms históricos de otro equipo."),
        ("Estos resultados apoyan la factibilidad técnica", "Estos resultados muestran la corrección de los tres defectos de parsing y la ausencia de regresiones fuera de esos controles en el dataset v0.2. No acreditan conformidad CIS ni validez en sistemas reales. El trabajo futuro requiere una cohorte autorizada, conexión SSH real, evaluación con privilegios apropiados y comparación independiente con perfiles OpenSCAP/USG conforme al protocolo externo."),
        ("Los archivos sintéticos servers.csv", "Los archivos sintéticos de v0.1 y v0.2, incluidos `check_results.csv`, `servers.csv`, `controls.csv`, `audit_runs.csv`, `evidence.jsonl`, los registros de invocaciones shim, generadores y análisis, se conservan como material reproducible. No contienen observaciones de servidores de terceros."),
    ]
    replace_paragraphs(doc, replacements)

    # Replace result table values while retaining the article's table styling.
    ci01 = boot_v01["ci95"]
    metrics_table = [
        ["Métrica", "v0.1", "IC 95 % v0.1", "v0.2", "IC 95 % v0.2"],
        ["Concordancia exacta", percent(v1["exact_agreement"]), cp_pct(v1_dis), percent(1-v2_dis["rate"]), cp_pct(v2_dis)],
        ["Exactitud binaria", percent(v1["binary_accuracy"]), cp_pct(v1_bin), percent(1-v2_bin["rate"]), cp_pct(v2_bin)],
        ["Precisión", percent(v1["precision_failed"]), f"{100*ci01['precision_failed'][0]:.2f}–{100*ci01['precision_failed'][1]:.2f}%*", "100,00 %", f"{100*pos_low:.2f}–100,00 %†"],
        ["Sensibilidad", percent(v1["recall_failed"]), f"{100*ci01['recall_failed'][0]:.2f}–{100*ci01['recall_failed'][1]:.2f}%*", "100,00 %", f"{100*pos_low:.2f}–100,00 %†"],
        ["F1", percent(v1["f1_failed"]), f"{100*ci01['f1_failed'][0]:.2f}–{100*ci01['f1_failed'][1]:.2f}%*", "100,00 %", "1,00–1,00*"],
        ["κ de Cohen", f"{v1['cohen_kappa']:.4f}", f"{ci01['cohen_kappa'][0]:.4f}–{ci01['cohen_kappa'][1]:.4f}*", "1,0000", "1,00–1,00*"],
    ]
    old_metrics_table = doc.tables[4]
    new_metrics_table = doc.add_table(rows=1, cols=3)
    new_metrics_table.style = old_metrics_table.style
    compact_matrix = [["Métrica", "v0.1 (IC 95 %)" , "v0.2 (IC 95 %)"],
        ["Concordancia exacta", f"{percent(v1['exact_agreement'])} [{cp_pct(v1_dis)}]", f"{percent(1-v2_dis['rate'])} [{cp_pct(v2_dis)}]"],
        ["Exactitud binaria", f"{percent(v1['binary_accuracy'])} [{cp_pct(v1_bin)}]", f"{percent(1-v2_bin['rate'])} [{cp_pct(v2_bin)}]"],
        ["Precisión", f"{percent(v1['precision_failed'])} [{100*ci01['precision_failed'][0]:.2f}–{100*ci01['precision_failed'][1]:.2f}%]*", f"100,00 % [{100*pos_low:.2f}–100,00 %†]"],
        ["Sensibilidad", f"{percent(v1['recall_failed'])} [{100*ci01['recall_failed'][0]:.2f}–{100*ci01['recall_failed'][1]:.2f}%]*", f"100,00 % [{100*pos_low:.2f}–100,00 %†]"],
        ["F1", f"{percent(v1['f1_failed'])} [{100*ci01['f1_failed'][0]:.2f}–{100*ci01['f1_failed'][1]:.2f}%]*", f"100,00 % [1,00–1,00*]"],
        ["κ de Cohen", f"{v1['cohen_kappa']:.4f} [{ci01['cohen_kappa'][0]:.4f}–{ci01['cohen_kappa'][1]:.4f}]*", "1,0000 [1,00–1,00*]"]]
    fill_table(new_metrics_table, compact_matrix)
    for row in new_metrics_table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    run.font.size = Pt(7)
    old_metrics_table._tbl.addprevious(new_metrics_table._tbl)
    old_metrics_table._tbl.getparent().remove(old_metrics_table._tbl)
    fill_table(doc.tables[5], [
        ["Control", "FP v0.1", "FN v0.1", "FP v0.2", "FN v0.2", "Estados cambiados"],
        ["SHADOW-PERMS", "55", "0", "0", "0", "55"],
        ["AUTH-PWQUALITY", "0", "17", "0", "0", "17"],
        ["AUTH-FAILLOCK", "0", "8", "0", "0", "8"],
        ["Otros 11 controles", "0", "0", "0", "0", "0"],
        ["Total", "55", "25", "0", "0", "80"],
    ])
    caption_replacements = {
        "Tabla 4.": "Tabla 4. Resultados principales y sus intervalos de confianza al 95 %.",
        "Tabla 5.": "Tabla 5. Discrepancias por control y estados corregidos en la regresión v0.1–v0.2.",
        "Figura 1.": "Figura 1. Tasa de aprobación por control: motor frente al oráculo sintético en v0.1 y v0.2.",
        "Figura 2.": "Figura 2. Latencia media por control en v0.2, anotada con el número de invocaciones del shim.",
    }
    for paragraph in doc.paragraphs:
        for prefix, caption in caption_replacements.items():
            if paragraph.text.startswith(prefix):
                set_paragraph(paragraph, caption)
                if prefix == "Tabla 5.":
                    paragraph.paragraph_format.page_break_before = True
                    paragraph.paragraph_format.keep_with_next = True
                break
    # Make the methods behind the confidence intervals explicit below Table 4.
    note = next(p for p in doc.paragraphs if p.text.startswith("Nota. Los intervalos"))
    set_paragraph(note, "Nota. Los IC para concordancia y exactitud binaria son Clopper–Pearson bilateral exacto al 95 %; precisión y sensibilidad v0.2 son Clopper–Pearson exactos (†, n=1.206 positivos). Los IC marcados * son bootstrap percentil por host (40 perfiles, 10.000 réplicas, semilla 42). Con cero discrepancias, el bootstrap por host da IC de concordancia degenerado [1,00; 1,00]; el intervalo binomial exacto conserva la incertidumbre muestral.")

    # Update references using the supplied bibliographic metadata and remove unpublished DOI placeholder.
    for paragraph in doc.paragraphs:
        if paragraph.text.startswith("[9]"):
            set_paragraph(paragraph, "[9] CIS Hardening Auditor. Repositorio del proyecto: código, pruebas y artefactos del experimento.")
        elif paragraph.text.startswith("[12]"):
            set_paragraph(paragraph, "[12] Doynov R., Nenova M., Sotirov G. Security Hardening of Ubuntu 22.04 LTS: Practical CIS Benchmark Implementation and Wazuh Monitoring. Proc. 28th International Symposium on Wireless Personal Multimedia Communications (WPMC), 2025. DOI: 10.1109/WPMC67460.2025.11351249.")
        elif "DOI de Zenodo: TODO-DOI-ZENODO" in paragraph.text:
            set_paragraph(paragraph, paragraph.text.replace("; DOI de Zenodo: TODO-DOI-ZENODO", ""))

    load_figures(doc)
    append_markdown_appendix(doc)
    doc.core_properties.last_modified_by = ""
    doc.save(FULL)


def build_anonymous() -> None:
    doc = Document(FULL)
    for paragraph in list(doc.paragraphs):
        if paragraph.text.strip() == "Afiliaciones":
            p = paragraph._p
            p.getparent().remove(p)
            following = p.getnext()
            if following is not None and following.tag.endswith("}p"):
                following.getparent().remove(following)
    for paragraph in doc.paragraphs:
        text = paragraph.text
        if text.startswith("[9]"):
            set_paragraph(paragraph, "[9] Repositorio anónimo del proyecto (código, pruebas y artefactos del experimento; enlace facilitado en la plataforma de envío).")
            continue
        text = text.replace("Ricardo Bernardo Velasquez Garcia", "Autor 1")
        text = text.replace("Stiven Adrian Lopez Malca", "Autor 2")
        text = text.replace("TODO-VERIFICAR", "No verificada en este trabajo").replace("TODO-DOI-ZENODO", "")
        if "Universidad Nacional de Trujillo" in text or "rbvelasquezga@unitru.edu.pe" in text:
            set_paragraph(paragraph, "")
        elif text != paragraph.text:
            set_paragraph(paragraph, text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    text = paragraph.text.replace("Ricardo Bernardo Velasquez Garcia", "Autor 1")
                    text = text.replace("Stiven Adrian Lopez Malca", "Autor 2")
                    if "Universidad Nacional de Trujillo" in text or "rbvelasquezga@unitru.edu.pe" in text:
                        text = ""
                    if text != paragraph.text:
                        set_paragraph(paragraph, text)
                text = cell.text.replace("TODO-VERIFICAR", "No verificada en este trabajo").replace("TODO-DOI-ZENODO", "")
                if "Universidad Nacional de Trujillo" in text or "rbvelasquezga@unitru.edu.pe" in text:
                    text = ""
                if text != cell.text:
                    set_cell(cell, text)
    # Remove any residual literal TODO placeholder from copied metadata text.
    for paragraph in doc.paragraphs:
        if "TODO" in paragraph.text:
            set_paragraph(paragraph, re.sub(r"TODO(?:-VERIFICAR|-DOI-ZENODO)?", "No verificado", paragraph.text))
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if "TODO" in cell.text:
                    set_cell(cell, re.sub(r"TODO(?:-VERIFICAR|-DOI-ZENODO)?", "No verificado", cell.text))
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.core_properties.title = ""
    doc.core_properties.subject = ""
    doc.save(ANON)


def main() -> None:
    build_full()
    build_anonymous()
    for path in (FULL, ANON):
        doc = Document(path)
        all_text = "\n".join([p.text for p in doc.paragraphs]
                             + [cell.text for table in doc.tables for row in table.rows for cell in row.cells])
        if "TODO" in all_text:
            raise ValueError(f"Quedó un marcador TODO en {path}")
        if path == ANON and re.search(r"Ricardo Bernardo|Stiven Adrian|rbvelasquezga@|Universidad Nacional de Trujillo|27\.-Auditor-a-de-hardening", all_text, re.I):
            raise ValueError("La versión anónima conserva información identificable del repositorio o autoría")
        print(f"{path}: {len(doc.paragraphs)} párrafos, {len(doc.tables)} tablas, {len(doc.inline_shapes)} figuras")


if __name__ == "__main__":
    main()
