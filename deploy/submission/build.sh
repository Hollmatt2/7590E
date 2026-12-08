#!/usr/bin/env bash
# Builds the final submission for the eLC dropbox "Final Presentation Video and Binder":
#   dist/binder.pdf                   the 13 binder sections as one PDF (diagrams drawn, screenshots included)
#   dist/Holliday_MIST7590E_Final.zip the PDF plus the binder sources, logs, evaluations and scripts
# Run from the repo root:  bash deploy/submission/build.sh
# Needs google-chrome-stable and an internet connection (marked and mermaid load from a CDN).
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=dist
mkdir -p "$OUT"
HTML="$OUT/binder.html"

python3 - "$HTML" <<'EOF'
import json, pathlib, sys, html
binder = pathlib.Path("docs/binder")
sections = sorted(p for p in binder.glob("[0-9][0-9]-*.md") if p.name != "00-index.md")
parts = [json.dumps(p.read_text()) for p in sections]
page = """<!doctype html><html><head><meta charset="utf-8"><title>Binder: Vendor Agreement Review Assistant</title>
<base href="../docs/binder/">
<style>
 @page { size: Letter; margin: 0.8in 0.75in; }
 body { font-family: Georgia, serif; font-size: 11pt; line-height: 1.45; color: #111; }
 h1, h2, h3 { font-family: Helvetica, Arial, sans-serif; color: #000; }
 h1 { border-bottom: 2px solid #BA0C2F; padding-bottom: 4px; }
 .section { break-before: page; }
 .title { text-align: center; padding-top: 2.5in; }
 .title h1 { border: none; font-size: 26pt; }
 table { border-collapse: collapse; width: 100%; font-size: 9.5pt; margin: 8px 0; }
 th, td { border: 1px solid #bbb; padding: 4px 6px; text-align: left; vertical-align: top; }
 th { background: #eee; }
 img { max-width: 100%; border: 1px solid #ccc; margin: 6px 0; }
 code { font-size: 9.5pt; background: #f3f3f3; padding: 0 2px; }
 pre { white-space: pre-wrap; background: #f6f6f6; padding: 8px; font-size: 9pt; }
 .mermaid { text-align: center; margin: 10px 0; background: none; }
 .mermaid svg { max-width: 100%; height: auto; }
 tr, img, .mermaid, pre { break-inside: avoid; }
</style></head><body>
<div class="title"><h1>Vendor Agreement Review Assistant</h1>
<p>Project binder for Calder Industrial Supply</p>
<p>MIST 7590E AI Technology Capstone, Fall 2026<br>Matt Holliday (solo team)</p></div>
<div id="out"></div>
<script src="https://cdn.jsdelivr.net/npm/marked@15/marked.min.js"></script>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
const parts = [""" + ",".join(parts) + """];
const renderer = new marked.Renderer();
const baseCode = renderer.code.bind(renderer);
renderer.code = (tok) => tok.lang === "mermaid"
  ? `<pre class="mermaid">${tok.text.replace(/</g, "&lt;")}</pre>` : baseCode(tok);
document.getElementById("out").innerHTML =
  parts.map(md => `<div class="section">${marked.parse(md, { renderer })}</div>`).join("");
mermaid.initialize({ startOnLoad: false, theme: "neutral" });
try { await mermaid.run({ querySelector: ".mermaid" }); } catch (e) { document.title += " (diagram error: " + e.message + ")"; }
await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => i.onload = i.onerror = r)));
document.title += " (ready)";
</script></body></html>"""
pathlib.Path(sys.argv[1]).write_text(page)
EOF

PROFILE="$(mktemp -d)"
google-chrome-stable --headless=new --user-data-dir="$PROFILE" --remote-debugging-port=9334 about:blank 2>/dev/null &
CHROME=$!
trap 'kill $CHROME 2>/dev/null; rm -rf "$PROFILE"' EXIT
until curl -s -o /dev/null http://127.0.0.1:9334/json/version; do sleep 0.2; done
node deploy/submission/print.mjs 9334 "file://$PWD/$HTML" "$OUT/binder.pdf"
echo "Wrote $OUT/binder.pdf"

python3 - "$OUT" <<'EOF2'
import glob, pathlib, sys, zipfile
out = pathlib.Path(sys.argv[1])
files = ["README.md", *sorted(glob.glob("docs/binder/[0-9][0-9]-*.md")), *sorted(glob.glob("docs/binder/screenshots/*.png")),
  "docs/ambiguity-log.md", "docs/risk-log.md", "docs/provenance-log.md", "docs/change-log.md", "docs/known-issues.md",
  "docs/verification.md", "docs/threshold-note.md", "docs/usability-sessions.md", "docs/playbook-selection.md",
  "docs/requirements-checklist.md", *sorted(glob.glob("docs/evaluation-*.md")), "docs/cuad-category-counts.md",
  "docs/deployment-runbook.md", "docs/playbook-maintenance.md", "docs/code-walkthrough.md",
  "docs/final-practice-slides.html", "docs/final-video-script.md", "docs/managerial-presentation-script.md",
  "docs/ingestion-trial-2026-12-08.md", "docs/clause-library-check-2026-12-08.md",
  "docs/question-box-check-2026-12-08.md", "docs/question-box-check-2026-12-08-first-run.md"]
files = [f for f in files if not f.endswith("00-index.md")]
zpath = out / "Holliday_MIST7590E_Final.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(out / "binder.pdf", "Holliday_MIST7590E_Binder.pdf")
    for f in files:
        z.write(f, "supporting-documents/" + f.removeprefix("docs/"))
    for v in sorted(glob.glob(str(out / "*.mp4"))):  # put the final video in dist/ to include it
        z.write(v, pathlib.Path(v).name)
print(f"Wrote {zpath} ({len(z.namelist())} files)")
EOF2
