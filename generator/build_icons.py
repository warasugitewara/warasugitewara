"""icons.json を作り直す（言語を足すときだけ使う）。

    npm install simple-icons
    python3 generator/build_icons.py node_modules/simple-icons

ここに無い言語は、画像では頭文字になる。
"""
import json
import subprocess
import sys
from pathlib import Path

# GitHub の言語名 -> simple-icons の名前
LANGUAGES = {
    "Astro": "Astro", "C": "C", "C++": "Cplusplus", "CMake": "Cmake", "CSS": "Css", "Dart": "Dart", "Dockerfile": "Docker",
    "Elixir": "Elixir", "Go": "Go", "Groovy": "Apachegroovy", "HCL": "Hcl", "HTML": "Html5", "Haskell": "Haskell",
    "JavaScript": "Javascript", "Jupyter Notebook": "Jupyter", "Kotlin": "Kotlin", "Less": "Less", "Lua": "Lua", "MDX": "Mdx",
    "Nix": "Nixos", "Nushell": "Nushell", "PHP": "Php", "Perl": "Perl", "Python": "Python", "R": "R", "Ruby": "Ruby",
    "Rust": "Rust", "SCSS": "Sass", "Scala": "Scala", "Shell": "Gnubash", "Svelte": "Svelte", "Swift": "Swift", "TeX": "Latex",
    "TypeScript": "Typescript", "Vim Script": "Vim", "Vue": "Vuedotjs", "Zig": "Zig",
}

# simple-icons に無いものの代わり（24×24）。どちらも公式のロゴではない
PROMPT = ["F1F3F7", "M2.6 4.4 4.7 2.3 14.4 12l-9.7 9.7-2.1-2.1L10.2 12zM13 18.7h9v3h-9z"]
OWN = {
    # org-stats の自作のコーヒーカップと同じもの。2 つ目からは湯気で、画像の中で動く
    "Java": [
        "F6F3EA",
        "M1.5 9h16v7.5a5 5 0 0 1-5 5h-6a5 5 0 0 1-5-5zM17 10.5h1.7a3.8 3.8 0 0 1 0 7.6H16.5v-2.1h2.2a1.7 1.7 0 0 0 0-3.4H17z",
        "M5.7 2c-1.7 1.9 1.7 3.2 0 5.2h1.9c1.7-2-1.7-3.3 0-5.2z",
        "M11 2c-1.7 1.9 1.7 3.2 0 5.2h1.9c1.7-2-1.7-3.3 0-5.2z",
    ],
    "PowerShell": PROMPT,
    "Batchfile": PROMPT,
}

SCRIPT = (
    "const s=require(process.argv[1]),o={};for(const [k,v] of Object.entries(JSON.parse(process.argv[2]))){"
    "const i=s['si'+v];if(!i)throw Error(v);o[k]=[i.hex,i.path]}console.log(JSON.stringify(o))"
)
found = json.loads(subprocess.run(
    ["node", "-e", SCRIPT, str(Path(sys.argv[1]).resolve()), json.dumps(LANGUAGES)],
    check=True, capture_output=True, text=True,
).stdout)
rows = [f"{json.dumps(name)}:{json.dumps(icon, separators=(',', ':'))}" for name, icon in sorted({**found, **OWN}.items())]
(Path(__file__).parent / "icons.json").write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")
print(len(rows), "件")
