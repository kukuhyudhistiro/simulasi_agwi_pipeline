"""Write docs/05_FORMULA_MAP.md: formula -> stage -> code, from the formula registry
(frontend/src/content/formulas.json) and agwi.codemap (the same line ranges the Code
panel highlights). Line numbers change when the code changes, so the page is generated.

Usage (from python/):  python tools/make_formula_map.py [--check]
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))
from agwi import api, codemap  # noqa: E402

OUT = ROOT / "docs" / "05_FORMULA_MAP.md"
REG = json.loads((ROOT / "frontend" / "src" / "content" / "formulas.json").read_text())

STAGES = {1: "Preprocessing", 2: "Aktivitas gradien lokal ρ_L", 3: "Parameter adaptif f₀, σ",
          4: "Kernel imaginer per piksel", 5: "Konvolusi bervariasi spasial", 6: "Max-pooling dan normalisasi",
          7: "Protokol evaluasi §4.2 (bukan bagian metode)"}


def plain(tex: str) -> str:
    """Drop the colour macros \\vin{} \\vpar{} \\vmid{} \\vout{} of FormulaPanel.jsx, keep their argument."""
    out, i = [], 0
    while i < len(tex):
        for m in ("\\vin{", "\\vpar{", "\\vmid{", "\\vout{"):
            if tex.startswith(m, i):
                depth, j = 1, i + len(m)
                while depth:
                    depth += {"{": 1, "}": -1}.get(tex[j], 0)
                    j += 1
                out.append("{" + plain(tex[i + len(m):j - 1]) + "}")
                i = j
                break
        else:
            out.append(tex[i])
            i += 1
    return "".join(out)


def ref(r) -> str:
    a, b = r["lines"]
    what = f"`{r['function']}`" if r.get("function") else f"blok `[{r['marker']}]`"
    tag = "verbatim" if r["verbatim"] else "agwi"
    return f"[{r['file']}:{a}–{b}](../python/{r['file']}#L{a}-L{b}) {what} ({tag})"


lines = [
    "# 5. Peta formula → stage → kode",
    "",
    "Dibuat oleh `python/tools/make_formula_map.py` dari `frontend/src/content/formulas.json` dan",
    "`agwi.codemap` (rentang baris yang sama yang disorot panel Kode). Jangan diedit tangan;",
    "jalankan ulang skripnya setelah kode berubah (`--check` gagal bila halaman ini usang).",
    "",
    "ID: **F2.n** = Pers. (n) naskah JESA 59(9) 2495–2508; **D2.x** = definisi di teks atau",
    "Algoritma 1 tanpa nomor persamaan; **P2.x** = langkah protokol §4.2 tanpa nomor persamaan.",
    "Kolom kode: *verbatim* = `python/lga/` (salinan byte-identik `localgradientactivity-@ed5ce90`,",
    "baris dari `inspect`), *agwi* = lapisan visualisasi `python/agwi/` (blok bertanda",
    "`# [ID] begin` / `# [ID] end`) yang dicek sama dengan kode verbatim.",
    "",
]
by_stage = {}
for f in REG["formulas"]:
    by_stage.setdefault(f["stage"], []).append(f)
for n in sorted(by_stage):
    op = next(k for k, v in api.STAGE_OF.items() if v == n)
    algo = api.ALGO_LINES[n]
    lines += [f"## Stage {n}: {STAGES[n]}", "",
              f"Op API `{op}` · baris Algoritma 1: {', '.join(map(str, algo)) if algo else '–'}", "",
              "| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |", "|---|---|---|---|---|"]
    for f in by_stage[n]:
        refs = "<br>".join(ref(r) for r in codemap.refs([f["id"]]))
        note = (f.get("code_note") or {}).get("id", "").replace("|", "\\|")
        name = f"**{f['id']}** {f['title']['id']}"
        lines.append(f"| {name} | ${plain(f['latex']).replace('|', '\\vert ')}$ | {f['section']} | {refs} | {note} |")
    lines.append("")
text = "\n".join(lines)

if "--check" in sys.argv:
    if not OUT.exists() or OUT.read_text() != text:
        sys.exit(f"{OUT} is out of date: run python tools/make_formula_map.py")
    print("check: OK")
else:
    OUT.write_text(text)
    print(f"wrote {OUT} ({len(REG['formulas'])} formulas)")
