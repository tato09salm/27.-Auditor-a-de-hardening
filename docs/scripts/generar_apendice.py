#!/usr/bin/env python3
"""Genera el Apéndice A leyendo catálogo, comandos y evaluadores del código."""
import ast,csv,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"backend"))
from app.reference_data import CONTROLS
from app.services.checks import CHECKS

source_path=ROOT/"backend"/"app"/"services"/"checks.py"
tree=ast.parse(source_path.read_text(encoding="utf-8"))
functions={n.name:ast.get_source_segment(source_path.read_text(encoding="utf-8"),n) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith("eval_")}
notes={
 "FW-ENABLED":"FW-ENABLED devuelve FAIL si UFW no está instalado.",
 "FW-DEFAULT":"FW-DEFAULT devuelve N/A si UFW no está instalado. Con UFW activo evalúa Default (incoming) de ufw status verbose; con UFW inactivo evalúa la política efectiva de INPUT de iptables -S INPUT. Sin evidencia parseable falla con No se puede demostrar la política efectiva de entrada. DEFAULT_* es informativo y no basta para aprobar.",
 "AUTH-FAILLOCK":"pam_tally2 se recolecta, pero el evaluador solo acepta pam_faillock.",
 "SSH-KEYONLY":"Control interno sin referencia CIS directa.",
 "SERVICES":"Control interno sin referencia CIS directa.",
 "UPDATES":"La actualización es recomendación manual en CIS; aquí se automatiza como criterio propio.",
}
rows=[]
for c in CONTROLS:
    spec=CHECKS[c["check_key"]]
    evaluator=spec.evaluator.__name__
    ref=c.get("cis_reference") or "Control interno"
    cfg=json.dumps(c.get("config") or {},ensure_ascii=False,sort_keys=True)
    rows.append({"ID":c["code"],"Título":c["title"],"Severidad":str(c["severity"]),
      "Referencia CIS Ubuntu 22.04":ref,"Versión declarada":"CIS Ubuntu Linux 22.04 LTS v1.0.0" if c.get("cis_reference") else "No aplica (control interno)",
      "Ref. CIS Ubuntu 24.04":"TODO-VERIFICAR","Comando literal":spec.command,
      "PASS / FAIL / N/A / not_evaluated":functions.get(evaluator,"TODO-VERIFICAR"),
      "Valor observado y evidencia":"En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.",
      "Expresión y umbrales":"config="+cfg+"; evaluar con "+evaluator,
      "Notas":notes.get(c["code"],"")})
out=ROOT/"docs"
with (out/"APENDICE_A.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
lines=["# Apéndice A. Especificación implementada de los controles","",
"Generado desde `CONTROLS`, `CHECKS`, las constantes de comandos y las funciones `eval_*`. Las condiciones completas PASS/FAIL/N/A/not_evaluated se reproducen desde el código del evaluador para mantener la especificación trazable. Los valores observados dependen de una ejecución; no se sustituyen por ejemplos inventados.","",
"> La numeración declarada corresponde a CIS Ubuntu 22.04 LTS v1.0.0, mientras los perfiles del experimento representan Ubuntu 24.04 LTS. No se asigna numeración de 24.04 sin verificarla.",""]
for r in rows:
    lines += [f"## {r['ID']} — {r['Título']}","",f"- Severidad: {r['Severidad']}",f"- Referencia 22.04: {r['Referencia CIS Ubuntu 22.04']} ({r['Versión declarada']})",f"- Ref. CIS Ubuntu 24.04: {r['Ref. CIS Ubuntu 24.04']}",f"- Umbrales: `{r['Expresión y umbrales']}`",f"- Valor/evidencia en ejecución: {r['Valor observado y evidencia']}",f"- Nota: {r['Notas'] or 'Sin nota adicional.'}","- Comando literal:","```sh",r["Comando literal"],"```","- Condiciones de estado (función fuente):","```python",r["PASS / FAIL / N/A / not_evaluated"],"```",""]
(out/"APENDICE_A.md").write_text("\n".join(lines),encoding="utf-8")
print(f"Generados {len(rows)} controles en docs/APENDICE_A.md y APENDICE_A.csv")
