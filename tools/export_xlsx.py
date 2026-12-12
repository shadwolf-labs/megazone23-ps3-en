"""Whole script in one workbook: script/MZ23_script.xlsx (not in git: it holds the game's text).
Sheets: Script (every story line: file, id, line, speaker, voice, Japanese, English), Choices, Movies, Credits.
  python -X utf8 tools/export_xlsx.py"""
import glob, json, os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JA = os.path.join(ROOT, "work", "script_ja"); EN = os.path.join(ROOT, "script", "en")


def sheet(wb, name, head, rows, widths):
    ws = wb.create_sheet(name); ws.append(head)
    for c in ws[1]: c.font = Font(bold=True)
    for r in rows: ws.append(r)
    for i, w in enumerate(widths): ws.column_dimensions[chr(65 + i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"; return ws


def main():
    wb = Workbook(); wb.remove(wb.active)
    rows = []; miss = 0
    for p in sorted(glob.glob(os.path.join(JA, "**", "*.json"), recursive=True)):
        rel = os.path.relpath(p, JA).replace(os.sep, "/")
        ja = json.load(open(p, encoding="utf8"))
        ep = os.path.join(EN, rel)
        en = json.load(open(ep, encoding="utf8")) if os.path.exists(ep) else {}
        for r in ja:
            e = en.get(r["id"]); miss += e is None
            rows.append([rel[:-5], r["id"], r["line"], r.get("speaker") or "", r.get("voice") or "",
                         r["ja"].strip(), e or ""])
    sheet(wb, "Script", ["File", "Id", "Line", "Speaker", "Voice", "Japanese", "English"], rows,
          [34, 6, 6, 12, 10, 60, 60])
    cj = json.load(open(os.path.join(ROOT, "work", "choices_ja.json"), encoding="utf8"))
    ce = json.load(open(os.path.join(EN, "choices.json"), encoding="utf8"))
    sheet(wb, "Choices", ["File", "Line", "Japanese", "English"],
          [[f, l, j, ce.get(str(l), "")] for f, l, j in cj if str(l) in ce], [30, 8, 50, 50])
    mv = json.load(open(os.path.join(EN, "movies.json"), encoding="utf8"))
    sheet(wb, "Movies", ["Movie", "Start s", "End s", "English (burned into the movie)"],
          [[k, a[0], a[1], a[2]] for k, v in mv.items() if not k.startswith("_") for a in v], [8, 8, 8, 70])
    cr = json.load(open(os.path.join(EN, "credits_mv06.json"), encoding="utf8"))
    sheet(wb, "Credits", ["Japanese", "English (MV06 ending credits; empty = kept as is)", "Note"],
          [[c["ja"], c.get("en") or "", c.get("note", "")] for c in cr], [40, 50, 40])
    out = os.path.join(ROOT, "script", "MZ23_script.xlsx"); wb.save(out)
    print(out, len(rows), "story lines,", miss, "without English")


if __name__ == "__main__":
    main()
