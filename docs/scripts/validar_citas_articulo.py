#!/usr/bin/env python3
"""Comprueba que cada cita numérica tenga referencia y viceversa."""
import argparse,re,sys
from pathlib import Path
from docx import Document
if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8")
p=argparse.ArgumentParser(description=__doc__);p.add_argument("docx",type=Path);a=p.parse_args()
d=Document(a.docx);paragraphs=[p.text for p in d.paragraphs]
idx=next((i for i,t in enumerate(paragraphs) if t.strip().lower()=="referencias"),None)
if idx is None:raise SystemExit("No se encontró el encabezado Referencias")
references={int(m.group(1)) for t in paragraphs[idx+1:] if (m:=re.match(r"^\[(\d+)\]",t.strip()))}
body="\n".join(paragraphs[:idx]+[c.text for table in d.tables for row in table.rows for c in row.cells])
citations=set()
for match in re.finditer(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]",body):
    citations.update(int(n) for n in re.findall(r"\d+",match.group(1)))
print("Citas sin referencia:",sorted(citations-references))
print("Referencias no citadas:",sorted(references-citations))
sys.exit(1 if citations-references or references-citations else 0)
