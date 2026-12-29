#!/bin/bash
# 26-dic-2026. Pasa el borrador de la regla de la negativa a PDF (pandoc -> HTML -> Chrome sin ventana).
set -e
B="/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13"
SRC="$B/para_renxi/Answer_refusal_rule_simulated_G1_2026-12-25.md"
W="$B/refusal_rule_2026-12-25/pdf"
OUT="$B/para_renxi/Refusal_rule_simulated_G1_answers_from_dated_files_2026-12-26.pdf"
mkdir -p "$W"
/usr/bin/python3 -I -B - "$SRC" "$W/envio.md" <<'PY'
import io, sys
t = io.open(sys.argv[1], encoding="utf-8").read()
L = t.split("\n")
assert L[0].startswith("# Refusal rule on the simulated G1")
assert L[2].startswith("DRAFT for Renxi")
L[0] = "# Experiment 2 - refusal rule on the simulated G1"
L[2] = "<p class=\"sub\">26 December 2026 - Adri&aacute;n Lend&iacute;nez - for Renxi - answers from the dated files and logs</p>\n\nNothing was rerun or re-evaluated. No model text was opened: the four trials are described from the harness's own codes."
io.open(sys.argv[2], "w", encoding="utf-8").write("\n".join(L))
PY
cat > "$W/estilo.css" <<'CSS'
@page { size: A4; margin: 13mm 16mm 12mm 16mm; }
* { box-sizing: border-box; }
body { font: 9.9pt/1.38 "Helvetica Neue", Helvetica, Arial, sans-serif; color: #191919; margin: 0; }
h1 { font-size: 16pt; margin: 0 0 2pt; letter-spacing: -0.2pt; }
.sub { color: #666; font-size: 9.6pt; margin: 0 0 9pt; }
h2 { font-size: 11.2pt; margin: 9pt 0 3pt; padding-top: 5pt; border-top: 1px solid #ddd; break-after: avoid; }
p { margin: 0 0 5pt; } ul { margin: 0 0 5pt; padding-left: 14pt; } li { margin-bottom: 2.5pt; }
table { border-collapse: collapse; margin: 3pt 0 6pt; font-size: 9.2pt; width: 100%; break-inside: avoid; }
th, td { padding: 2.4pt 7pt; border-bottom: 1px solid #e2e2e2; text-align: left; vertical-align: top; }
thead th { border-bottom: 1px solid #888; font-weight: 600; color: #444; font-size: 9pt; }
blockquote { margin: 3pt 0 6pt; padding: 5pt 9pt; border-left: 3px solid #999; background: #f7f7f7; }
blockquote ul { margin: 0; }
code { font: 8.8pt Menlo, monospace; background: #f1f1f1; padding: 0 2pt; border-radius: 2px; }
li, p { orphans: 3; widows: 3; }
CSS
/opt/homebrew/bin/pandoc "$W/envio.md" -f gfm -t html5 -s --metadata title="Experiment 2 - refusal rule on the simulated G1" -c "$W/estilo.css" -o "$W/envio.html"
# pandoc -s repite el título como cabecera: se quita
/usr/bin/python3 -I -B - "$W/envio.html" <<'PY'
import io, re, sys
p = sys.argv[1]
t = io.open(p, encoding="utf-8").read()
t2 = re.sub(r'<header id="title-block-header">.*?</header>', '', t, flags=re.S)
io.open(p, "w", encoding="utf-8").write(t2)
print("cabecera quitada:", t != t2)
PY
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$OUT" "file://$W/envio.html" > "$W/chrome.log" 2>&1
ls -la "$OUT"
