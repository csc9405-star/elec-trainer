#!/usr/bin/env python3
"""Apply PWA, header backup/restore, and elec-study link patches to index.html."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
p = ROOT / "index.html"
s = p.read_text(encoding="utf-8")
nl = "\r\n" if "\r\n" in s[:600] else "\n"

# 1) PWA head tags (outer head, right after viewport meta)
if 'rel="manifest"' not in s:
    meta = '<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
    assert s.count(meta) >= 1
    pwa = meta + (
        '\n<meta name="theme-color" content="#f3f5f8" media="(prefers-color-scheme: light)">'
        '\n<meta name="theme-color" content="#11151c" media="(prefers-color-scheme: dark)">'
        '\n<meta name="apple-mobile-web-app-capable" content="yes">'
        '\n<meta name="mobile-web-app-capable" content="yes">'
        '\n<meta name="apple-mobile-web-app-status-bar-style" content="default">'
        '\n<meta name="apple-mobile-web-app-title" content="실기 트레이너">'
        '\n<meta name="format-detection" content="telephone=no">'
        '\n<link rel="manifest" href="manifest.json">'
        '\n<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">'
        '\n<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">'
    )
    s = s.replace(meta, pwa, 1)

# 2) Header CSS: flex → grid (brand/tools on row 1, nav/link on row 2)
old_headin = re.search(r"\.head-in \{[^}]*\}\s*\n", s)
assert old_headin, "head-in rule not found"
new_headin = (
    ".head-in { max-width: 760px; margin: 0 auto; display: grid; grid-template-columns: auto 1fr auto;\n"
    "  grid-template-areas: \"brand . tools\" \"nav nav link\"; align-items: center; gap: 6px 12px;\n"
    "  padding-block: 8px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }\n"
)
s = s[:old_headin.start()] + new_headin + s[old_headin.end():]

s = re.sub(r"\.brand \{[^}]*\}", ".brand { grid-area: brand; font-weight: 700; display: flex; align-items: center; gap: 8px; }", s, count=1)
s = re.sub(r"\nnav \{ display: flex; [^}]*\}",
           "\nnav { grid-area: nav; display: flex; gap: 2px; overflow-x: auto; max-width: 100%; scrollbar-width: none; }", s, count=1)

if ".header-tools" not in s:
    anchor = "nav a.active { background: var(--accent-soft); color: var(--accent); font-weight: 600; }"
    assert anchor in s
    extra = anchor + (
        "\n.header-tools { grid-area: tools; justify-self: end; display: flex; align-items: center; gap: 6px; }"
        "\n.tool-btn { display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--line); background: var(--card); color: var(--text);"
        "\n  padding: 5px 11px; border-radius: 8px; font: inherit; font-size: .8rem; font-weight: 600; line-height: 1.2; min-height: 32px; cursor: pointer; white-space: nowrap; }"
        "\n.tool-btn:hover { border-color: var(--accent); color: var(--accent); }"
        "\n.tool-btn:focus-visible, .hlink:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }"
        "\n.hlink { grid-area: link; justify-self: end; color: var(--accent); background: var(--accent-soft); text-decoration: none; font-size: .8rem; font-weight: 600;"
        "\n  padding: 5px 10px; border-radius: 8px; white-space: nowrap; }"
        "\n@media (min-width: 680px) {"
        "\n  .head-in { grid-template-columns: auto auto 1fr auto auto; grid-template-areas: \"brand nav . tools link\"; }"
        "\n}"
    )
    s = s.replace(anchor, extra, 1)

# 3) Header markup: tools + elec-study link
old_header = re.search(r"  <header>\r?\n.*?</header>", s, re.S)
assert old_header, "header not found"
new_header = (
    "  <header>\n"
    "    <div class=\"head-in\">\n"
    "      <div class=\"brand\">전기기사 실기 <span id=\"sync\" class=\"sync\"></span></div>\n"
    "      <div class=\"header-tools\">\n"
    "        <button class=\"tool-btn\" id=\"btn-backup\" type=\"button\" aria-label=\"학습 기록 JSON 백업\" title=\"학습 기록을 JSON 파일로 내려받기\">백업</button>\n"
    "        <button class=\"tool-btn\" id=\"btn-restore\" type=\"button\" aria-label=\"JSON 백업에서 학습 기록 복원\" title=\"JSON 백업 파일로 학습 기록 되돌리기\">복원</button>\n"
    "        <input id=\"restore-file\" type=\"file\" accept=\".json,application/json\" hidden>\n"
    "      </div>\n"
    "      <nav>\n"
    "        <a href=\"#theory\" data-r=\"theory\">이론</a>\n"
    "        <a href=\"#past\" data-r=\"past\">기출</a>\n"
    "        <a href=\"#dd\" data-r=\"dd\">단답</a>\n"
    "        <a href=\"#wrong\" data-r=\"wrong\">오답</a>\n"
    "      </nav>\n"
    "      <a class=\"hlink\" href=\"https://csc9405-star.github.io/elec-study/\" aria-label=\"전기 실기 통합 노트(강의·쇼츠) 열기\">강의·쇼츠 ↗</a>\n"
    "    </div>\n"
    "  </header>"
)
s = s[:old_header.start()] + new_header + s[old_header.end():]

# 4) Backup/restore JS at end of the IIFE
if "btn-backup" not in s.split("</script>")[0] or "downloadBackup" not in s:
    tail = "  render();\r\n  initCloud();\r\n})();"
    if tail not in s:
        tail = "  render();\n  initCloud();\n})();"
    assert tail in s, "IIFE tail not found"
    js = (
        "  // ---------- 헤더 백업 / 복원 (localStorage ee-practical-v1) ----------\n"
        "  const btnBackup = document.getElementById('btn-backup');\n"
        "  const btnRestore = document.getElementById('btn-restore');\n"
        "  const restoreFile = document.getElementById('restore-file');\n"
        "  function backupFilename() {\n"
        "    const d = new Date(); const z = n => String(n).padStart(2, '0');\n"
        "    return `전기기사실기_트레이너_백업_${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}.json`;\n"
        "  }\n"
        "  function downloadBackup() {\n"
        "    saveLocal();\n"
        "    const data = JSON.stringify(state, null, 2);\n"
        "    const filename = backupFilename();\n"
        "    if (downloads && typeof downloads.save === 'function') {\n"
        "      downloads.save({ filename, data }).catch(() => toast('파일을 저장하지 못했습니다.'));\n"
        "      return;\n"
        "    }\n"
        "    const a = document.createElement('a');\n"
        "    const url = URL.createObjectURL(new Blob([data], { type: 'application/json' }));\n"
        "    a.href = url; a.download = filename; a.rel = 'noopener';\n"
        "    document.body.appendChild(a); a.click(); a.remove();\n"
        "    setTimeout(() => URL.revokeObjectURL(url), 1500);\n"
        "    toast('학습 기록을 백업 파일로 내려받았습니다.');\n"
        "  }\n"
        "  function parseBackup(text) {\n"
        "    const parsed = JSON.parse(text);\n"
        "    let raw = parsed;\n"
        "    if (parsed && typeof parsed === 'object') {\n"
        "      if (parsed.data && typeof parsed.data === 'object') raw = parsed.data;\n"
        "      else if (parsed[KEY] && typeof parsed[KEY] === 'object') raw = parsed[KEY];\n"
        "    }\n"
        "    if (!raw || typeof raw !== 'object' || !raw.progress || typeof raw.progress !== 'object' || Array.isArray(raw.progress)) return null;\n"
        "    const next = Object.assign(blank(), raw);\n"
        "    ['read', 'wrong', 'ddk', 'ddw'].forEach(k => { if (!next[k] || typeof next[k] !== 'object' || Array.isArray(next[k])) next[k] = {}; });\n"
        "    if (!Array.isArray(next.custom)) next.custom = [];\n"
        "    if (!Array.isArray(next.mocks)) next.mocks = [];\n"
        "    return next;\n"
        "  }\n"
        "  function restoreBackup(file) {\n"
        "    const r = new FileReader();\n"
        "    r.onload = async () => {\n"
        "      let next = null;\n"
        "      try { next = parseBackup(String(r.result)); } catch (e) { next = null; }\n"
        "      if (!next) { toast('올바른 백업 파일이 아닙니다.'); return; }\n"
        "      const ok = await ask('현재 학습 기록을 이 백업 파일의 내용으로 바꿉니다.\\n계속할까요?', '복원');\n"
        "      if (!ok) return;\n"
        "      try { localStorage.setItem(KEY, JSON.stringify(next)); } catch (e) { toast('브라우저 저장소에 기록하지 못했습니다.'); return; }\n"
        "      toast('복원 완료 — 새로고침합니다.');\n"
        "      setTimeout(() => location.reload(), 400);\n"
        "    };\n"
        "    r.readAsText(file);\n"
        "  }\n"
        "  if (btnBackup) btnBackup.addEventListener('click', downloadBackup);\n"
        "  if (btnRestore && restoreFile) {\n"
        "    btnRestore.addEventListener('click', () => { restoreFile.value = ''; restoreFile.click(); });\n"
        "    restoreFile.addEventListener('change', () => {\n"
        "      const f = restoreFile.files && restoreFile.files[0];\n"
        "      if (f) restoreBackup(f);\n"
        "    });\n"
        "  }\n\n"
    )
    s = s.replace(tail, js + tail, 1)

# 5) Service worker registration before </body>
if "serviceWorker" not in s:
    close = "</body></html>"
    assert s.rstrip().endswith(close)
    idx = s.rfind(close)
    swreg = (
        "<script>\n"
        "if ('serviceWorker' in navigator) {\n"
        "  window.addEventListener('load', function () {\n"
        "    navigator.serviceWorker.register('./sw.js').catch(function () {});\n"
        "  });\n"
        "}\n"
        "</script>\n"
    )
    s = s[:idx] + swreg + s[idx:]

p.write_text(s, encoding="utf-8")
print("patched", p, len(s))
