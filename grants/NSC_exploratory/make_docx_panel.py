#!/usr/bin/env python3
"""request_panel_draft.md -> request_panel_draft.docx (letter format, 11 pt, 0.75 in margins) for the NSC Exploratory Fund. env `tierpsy`."""
import re, docx
from docx.shared import Pt, Inches
md = open("request_panel_draft.md").read().split("\n## Notes for Serhat")[0]
d = docx.Document(); st = d.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10.5)
for s in d.sections: s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(0.75)
def add_runs(par, text):
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if part.startswith("**"): par.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 1: par.add_run(part[1:-1]).italic = True
        elif part: par.add_run(part)
table_rows = []
for line in md.split("\n"):
    if line.startswith("# "): continue
    if line.startswith("|"):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not set("".join(cells)) <= set("-: "): table_rows.append(cells)
        continue
    if table_rows:
        t = d.add_table(rows=len(table_rows), cols=len(table_rows[0])); t.style = "Table Grid"
        for i, r in enumerate(table_rows):
            for j, c in enumerate(r): add_runs(t.cell(i, j).paragraphs[0], c)
        table_rows = []
    if line.strip() == "---": d.add_page_break(); continue
    if not line.strip(): continue
    if line.startswith("## "): p = d.add_paragraph(); add_runs(p, "**" + line[3:] + "**"); continue
    if line.startswith("- "): p = d.add_paragraph(style="List Bullet"); add_runs(p, line[2:]); continue
    p = d.add_paragraph(); add_runs(p, line)
    p.paragraph_format.space_after = Pt(4)
d.save("request_panel_draft.docx"); print("ok")
