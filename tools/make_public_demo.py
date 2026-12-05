#!/usr/bin/env python3
# =============================================================================
# GitHub Actions Monitor - tools/make_public_demo.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D)
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Builds a static copy of the demo monitor (invented data only) and a page that checks a workflow file in the browser.

    python tools/make_public_demo.py OUT_FOLDER [--port 18766] [--pyodide 0.28.3]

It starts tools/demo_monitor.py --rich on 127.0.0.1, reads the page and the GET routes of the frozen contract, and writes them as files. The page then answers every request from those files:
nothing can be changed (every POST is refused), there is no login, and no request leaves for any other address than the ones of the static site. Publishing the folder is a separate step that
a person takes; this tool publishes nothing. It refuses to start when an address that is not on this computer is asked for.

OUT_FOLDER/lint/ runs the workflow linter of the monitor with Pyodide (Python in the browser): the file typed or chosen stays in the browser. The files of Pyodide are copied into
OUT_FOLDER/lint/pyodide/ while the site is built (from its public CDN, or from --pyodide-dir), each one only when its SHA-256 is the one written here; the page loads nothing from another address."""
import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PRODUCT = REPO / "monitor"
PYODIDE = "0.28.3"
PYODIDE_FILES = {"0.28.3": {      # every file of the engine that the page loads, with its SHA-256, for each version this tool may publish
    "pyodide.js": "24a458425dcb4ea9836eb5ce26701d18cb769374e2b79247602ba605bf093278",
    "pyodide.asm.js": "b22e5831eade9ff10e6fe2c811c68688cd91f10154377b4f80debcf5bafa1e56",
    "pyodide.asm.wasm": "5effb6a1a6cc4a1a85bec4622701aa797c031e1de923cbbaf2ad47abdc4ab325",
    "python_stdlib.zip": "71fee17f88a6260ec8c9c7c063533ee59c021fdc88a1ce76247378d3c4a35f4c",
    "pyodide-lock.json": "f6e6f42f451f42affbbcddb00e8c9a3278dcbf399f57aab9f3f568839a7ff4a6",
}}
PYODIDE_CDN = "https://cdn.jsdelivr.net/pyodide/v{version}/full/{name}"      # read only while the site is built; the page loads its own copy
PYODIDE_NOTICE = """Pyodide {version} (https://github.com/pyodide/pyodide), Mozilla Public License 2.0: https://www.mozilla.org/MPL/2.0/
It contains CPython and its standard library (Python Software Foundation License, https://docs.python.org/3/license.html), built with Emscripten (MIT or University of Illinois/NCSA).
The files are copied unchanged; their source code is at the address above, tag {version}.
"""
FORBIDDEN = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")

SHIM = """<script>
/* the static demo: requests are answered from the files of this site; nothing can be written */
(function(){
  const base=location.pathname.replace(/[^/]*$/,""),real=window.fetch.bind(window),INDEX=%s;
  const reply=(body,status)=>Promise.resolve(new Response(JSON.stringify(body),{status:status,headers:{"Content-Type":"application/json"}}));
  window.fetch=function(input,init){
    const url=new URL(typeof input==="string"?input:input.url,location.origin);
    if(url.origin!==location.origin)return reply({ok:false,error:"demo"},403);
    if(init&&init.method&&init.method.toUpperCase()!=="GET")return reply({ok:false,error:"demo",status:"demo"},403);
    const at=url.pathname.indexOf("/api/");
    if(at<0)return real(input,init);
    const file=INDEX[url.pathname.slice(at)];
    return file?real(base+file):reply({ok:false,error:"demo"},404);
  };
  window.EventSource=function(){this.close=function(){};this.addEventListener=function(){}};
  if(navigator.serviceWorker)navigator.serviceWorker.register=()=>Promise.reject(new Error("demo"));
})();
</script>"""

LINT_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Workflow check</title>
<style>body{font-family:system-ui,sans-serif;max-width:60rem;margin:0 auto;padding:16px;background:#0d1117;color:#e6edf3}textarea{width:100%%;height:22rem;background:#161b22;color:#e6edf3;font-family:monospace}td,th{border:1px solid #30363d;padding:4px;text-align:left}table{border-collapse:collapse;width:100%%}</style>
</head>
<body>
<h1>Check a GitHub Actions workflow in your browser</h1>
<p>The checks of GitHub Actions Monitor run here with Pyodide. What you paste stays in your browser: nothing is uploaded.</p>
<textarea id="text" aria-label="workflow file" placeholder="Paste a workflow file"></textarea>
<p><button id="go" type="button" disabled>Loading Python...</button></p>
<div id="out" role="status"></div>
<script src="pyodide/pyodide.js"></script>
<script>
(async function(){
  const go=document.getElementById("go"),out=document.getElementById("out");
  const py=await loadPyodide({indexURL:"pyodide/"});
  const zip=await (await fetch("monitor.zip")).arrayBuffer();
  py.unpackArchive(zip,"zip",{extractDir:"/home/pyodide/monitor"});
  py.runPython("import sys,json;sys.path.insert(0,'/home/pyodide/monitor/src');from github_actions_monitor.cli import lint_workflows");
  go.disabled=false;go.textContent="Check";
  go.onclick=()=>{
    py.globals.set("WORKFLOW",document.getElementById("text").value);
    const found=JSON.parse(py.runPython("json.dumps(lint_workflows.lint_text(WORKFLOW))"));
    out.textContent="";
    if(!found.length){out.textContent="No findings.";return}
    const t=document.createElement("table");
    [["line","rule","severity","detail"]].concat(found.map(f=>[f.line,f.rule,f.severity,f.detail])).forEach(row=>{const tr=document.createElement("tr");row.forEach(x=>{const td=document.createElement("td");td.textContent=x;tr.append(td)});t.append(tr)});
    out.append(t);
  };
})().catch(e=>{document.getElementById("out").textContent="Could not load: "+e});
</script>
</body>
</html>
"""


def routes():
    """The GET routes that the page may ask for: the frozen contract and the parts."""
    sys.path.insert(0, str(PRODUCT / "src"))
    from github_actions_monitor import families
    contract = json.loads((PRODUCT / "docs" / "schemas" / "api_contract.json").read_text(encoding="utf-8"))
    found = [row["path"] for row in contract["endpoints"]] + [row["path"] for row in contract.get("unfrozen", []) if not row["path"].endswith("/")]
    found += [route.path for route in families.routes() if route.method == "GET"]
    return sorted({path.split("?")[0] for path in found if "{" not in path and "stream" not in path})


def check_local(url):
    if not re.fullmatch(r"http://127\.0\.0\.1:\d{2,5}(/.*)?", url):
        raise SystemExit("make_public_demo: only the demo on this computer is read, not " + url)
    return url


def read(url, timeout=30):
    with urllib.request.urlopen(check_local(url), timeout=timeout) as answer:      # noqa: S310 - checked above: loopback http only
        return answer.headers.get("Content-Type", ""), answer.read()


def static_page(page, index):
    shim = SHIM % json.dumps(index, sort_keys=True)
    return page.replace("<head>", "<head>\n" + shim, 1)


def scrub(text):
    """The folders of the computer that built the site are not part of the demo: each one becomes "demo"."""
    for folder in (str(PRODUCT), str(REPO), str(Path.home()), tempfile.gettempdir()):
        for form in (json.dumps(folder)[1:-1], folder, folder.replace(chr(92), "/")):
            text = text.replace(form, "demo")
    return text


def fetch_engine(version, name, source=None):
    """The bytes of one file of Pyodide, only when they are the ones written in PYODIDE_FILES: from the folder `source`, else from the public CDN of Pyodide."""
    if source:
        data = (Path(source) / name).read_bytes()
    else:
        with urllib.request.urlopen(PYODIDE_CDN.format(version=version, name=name), timeout=120) as answer:      # noqa: S310 - a fixed https address; the sum below decides
            data = answer.read()
    if hashlib.sha256(data).hexdigest() != PYODIDE_FILES[version][name]:
        raise SystemExit("make_public_demo: the sum of " + name + " is not the expected one; nothing is published from it")
    return data


def engine_site(target, version, source=None):
    target.mkdir(parents=True, exist_ok=True)
    for name in PYODIDE_FILES[version]:
        (target / name).write_bytes(fetch_engine(version, name, source))
    (target / "NOTICE.txt").write_text(PYODIDE_NOTICE.format(version=version), encoding="utf-8", newline="\n")


def lint_site(target, version, source=None):
    target.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder in (PRODUCT / "src" / "github_actions_monitor", PRODUCT / "assets" / "locales"):
            for path in sorted(folder.rglob("*")):
                if path.is_file() and path.suffix in (".py", ".json"):
                    archive.write(path, path.relative_to(PRODUCT).as_posix())
    (target / "monitor.zip").write_bytes(buffer.getvalue())
    engine_site(target / "pyodide", version, source)
    (target / "index.html").write_text(LINT_PAGE.replace("%%", "%"), encoding="utf-8", newline="\n")


def build(out, port, version=PYODIDE, wait=90, source=None):
    out = Path(out)
    (out / "data").mkdir(parents=True, exist_ok=True)
    base = f"http://127.0.0.1:{int(port)}"
    demo = subprocess.Popen([sys.executable, str(REPO / "tools" / "demo_monitor.py"), str(int(port)), "--rich"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        limit = time.time() + wait
        while True:
            try:
                _kind, page = read(base + "/", 5)
                break
            except OSError:
                if time.time() > limit or demo.poll() is not None:
                    raise SystemExit("make_public_demo: the demo did not start")
                time.sleep(1)
        time.sleep(3)
        index = {}
        for path in routes():
            try:
                kind, body = read(base + path)
            except OSError:
                continue
            if not kind.startswith("application/json"):
                continue
            name = "data/" + re.sub(r"[^a-z0-9]+", "_", path[5:].lower()).strip("_") + ".json"
            (out / name).write_text(scrub(body.decode("utf-8")), encoding="utf-8", newline="\n")
            index[path] = name
        (out / "index.html").write_text(static_page(scrub(page.decode("utf-8")), index), encoding="utf-8", newline="\n")
    finally:
        demo.terminate()
        demo.wait(timeout=20)
    lint_site(out / "lint", version, source)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    for path in out.rglob("*"):
        if path.is_file() and path.suffix in (".json", ".html") and path.parent.name != "pyodide" and FORBIDDEN.search(path.read_text(encoding="utf-8", errors="replace")):
            raise SystemExit("make_public_demo: something that looks like a token is in " + path.name)
    return index


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out")
    parser.add_argument("--port", type=int, default=18766)
    parser.add_argument("--pyodide", default=PYODIDE)
    parser.add_argument("--pyodide-dir", help="a folder that already holds the files of Pyodide (the sums are checked the same way)")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"\d+\.\d+\.\d+", args.pyodide):
        raise SystemExit("make_public_demo: the version of Pyodide is X.Y.Z")
    if args.pyodide not in PYODIDE_FILES:
        raise SystemExit("make_public_demo: add the sums of the files of that version to PYODIDE_FILES first")
    index = build(args.out, args.port, args.pyodide, source=args.pyodide_dir)
    print(f"DEMO_SITE=WRITTEN {args.out} ({len(index)} answers)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
