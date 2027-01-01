#!/usr/bin/env python3
"""Build the website into _site. Usage: site/build.py (needs: pip install -r site/requirements.txt)

The version, rules, example and instructions are all taken from the rest of the repository, so they can't fall out of date.
"""
import hashlib
import html
import io
import json
import pathlib
import re
import shutil
import sys
import tarfile
import urllib.request
import zipfile

from markdown_it import MarkdownIt

SITE = pathlib.Path(__file__).resolve().parent
ROOT = SITE.parent
OUT = ROOT / "_site"
CACHE = SITE / ".cache"
sys.path.insert(0, str(ROOT))
from check_food import LATEST, SCHEMAS

ADDRESS = "https://foodobjectmodel.org/"
REPO = "https://github.com/food-object-model/food-object-model"
VERSION = LATEST.split("/")[1]
EXAMPLE = "falafel.recipe.json"

NPM = "https://registry.npmjs.org/"
PYPI = "https://files.pythonhosted.org/packages/"
# Everything from elsewhere, at a fixed version and with its SHA-256. The site serves its own copies.
PYODIDE = (NPM + "pyodide/-/pyodide-314.0.8.tgz", "9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb")
FONTS = {
    "sans": ((NPM + "@fontsource-variable/ibm-plex-sans/-/ibm-plex-sans-6.0.3.tgz", "cab2ec74c71717b6a9b69e5d89cad9ed1edf4db0044c49ffd663f57309287a7c"),
             "ibm-plex-sans-latin-wght-normal.woff2"),
    "mono": ((NPM + "@fontsource/ibm-plex-mono/-/ibm-plex-mono-6.0.2.tgz", "6c7b9eeb8258a803a86f0bd4edcd22c573cc6079aeaf2b8683c861d5740f64a4"),
             "ibm-plex-mono-latin-400-normal.woff2"),
}
WHEELS = [
    (PYPI + "69/90/f63fb5873511e014207a475e2bb4e8b2e570d655b00ac19a9a0ca0a385ee/jsonschema-4.26.0-py3-none-any.whl", "d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce"),
    (PYPI + "64/b4/17d4b0b2a2dc85a6df63d1157e028ed19f90d4cd97c36717afef2bc2f395/attrs-26.1.0-py3-none-any.whl", "c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309"),
    (PYPI + "2c/58/ca301544e1fa93ed4f80d724bf5b194f6e4b945841c5bfd555878eea9fcb/referencing-0.37.0-py3-none-any.whl", "381329a9f99628c9069361716891d34ad94af76e461dcb0335825aecc7692231"),
    (PYPI + "41/45/1a4ed80516f02155c51f51e8cedb3c1902296743db0bbc66608a0db2814f/jsonschema_specifications-2025.9.1-py3-none-any.whl", "98802fee3a11ee76ecaca44429fda8a41bff98b00a0f2838151b113f210cc6fe"),
    (PYPI + "fd/db/775b3a34823ac6c931168c72b514dc238291a8a168c3f46baf74f205daad/rpds_py-2026.12.2-cp314-cp314-pyemscripten_2026_0_wasm32.whl", "6fc6708368acfc35278c267228c1276ad9de9e00dcc4900771984c2a4bf6f7fd"),
]

PAGES = {
    "index.html": ("Food Object Model: an open format for food and recipes",
                   "A free, open format for sharing foods, recipes and shopping lists between apps. See an example, ask an AI assistant for a recipe, or check a file."),
    "rules.html": (f"The rules: Food Object Model, draft {VERSION}",
                   f"The full rules of the Food Object Model, draft {VERSION}: how to write foods, amounts, recipes, lists, nutrition and translations as data."),
    "check.html": ("Check a recipe or food file: Food Object Model",
                   "Check whether a recipe, food or shopping list follows the Food Object Model. It is free, and your file never leaves your device."),
}
NAV = {"index.html": "Overview", "rules.html": "Rules", "check.html": "Check a file"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def download(source):
    url, digest = source
    kept = CACHE / digest
    if not kept.exists():
        CACHE.mkdir(exist_ok=True)
        with urllib.request.urlopen(url) as reply:
            kept.write_bytes(reply.read())
    content = kept.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        kept.unlink()
        sys.exit(f"{url} is not the file that was expected.")
    return content


def from_npm(source, names):
    with tarfile.open(fileobj=io.BytesIO(download(source))) as package:
        return {name: package.extractfile(f"package/{name}").read() for name in names}


def section(text, heading):
    """One section of a Markdown file, without its heading."""
    return re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)[1].strip()


def with_full_links(text):
    """Point links between files at the repository."""
    return re.sub(r"\]\((?!https?:|#)([^)]+)\)", rf"]({REPO}/blob/main/\1)", text)


def slug(text):
    """The anchor that GitHub gives a heading."""
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def rules():
    """The spec as HTML, with the same anchors as on GitHub, and a list of its sections."""
    markdown = MarkdownIt().enable("table")
    tokens = markdown.parse(with_full_links(read("spec.md")))
    contents = []
    for token, inline in zip(tokens, tokens[1:]):
        if token.type == "heading_open":
            text = "".join(t.content for t in inline.children)
            token.attrSet("id", slug(text))
            if token.tag == "h2":
                contents.append(f'<li><a href="#{slug(text)}">{html.escape(text)}</a></li>')
        if token.type == "fence":
            token.info = ""
    body = markdown.renderer.render(tokens, markdown.options, {})
    body = body.replace("<table>", '<div class="wide" tabindex="0" role="group" aria-label="Table"><table>').replace("</table>", "</table></div>")
    body = body.replace("<pre>", '<pre tabindex="0" role="group" aria-label="Example">')
    sections = f'<nav class="contents" aria-label="Sections"><p>Sections</p><ul>{"".join(contents)}</ul></nav>'
    return f"<article>{body.replace('</h1>', '</h1>' + sections, 1)}</article>", sections


def amount(entry):
    """An amount as a person would read it."""
    quantity = entry.get("requiredQuantity")
    if quantity is None:
        return "Not known"
    unit = {"GRM": "g", "KGM": "kg", "MLT": "ml", "LTR": "litres"}.get(quantity.get("unitCode")) or quantity.get("unitText", "")
    if unit == "to taste":
        return "To taste"
    number = quantity["value"] if "value" in quantity else f"{quantity['minValue']} to {quantity['maxValue']}"
    if unit not in ("g", "kg", "ml", "litres", "tsp", "tbsp") and unit and number != 1:
        unit += "s"
    return f"{number} {unit}".strip()


def food(entry):
    brand = entry["item"].get("brand")
    return entry["item"]["name"] + (f" ({brand['name']})" if brand else "")


def code(field, value):
    """One field of a file, with everything that isn't JSON's own punctuation or a type marked."""
    text = html.escape(json.dumps({field: value} if field else value, ensure_ascii=False, indent=2), quote=False)
    if field:
        text = re.sub(r"^  ", "", text[2:-2], flags=re.MULTILINE)
    text = re.sub(r'((?:^|(?<=: ))(?:"(?!QuantitativeValue|Product)[^"]*"|[\d.]+))(?=,?$)', r"<mark>\1</mark>", text, flags=re.MULTILINE)
    return f"<pre><code>{text}</code></pre>"


def label(recipe):
    """The first ingredient, taken apart: each part in words, beside the same part of the file."""
    entry, line = recipe["supply"][0], recipe["recipeIngredient"][0]
    rows = (("As people read it", line, code(None, line)), ("Amount", amount(entry), code("requiredQuantity", entry["requiredQuantity"])),
            ("Food", food(entry), code("item", entry["item"])),
            ("Preparation", entry["description"], code("description", entry["description"])))
    return ('<figure class="parts"><figcaption>One ingredient in words, and how the file holds it</figcaption><dl>'
            + "".join(f"<div><dt><b>{name}</b> <span>{html.escape(words)}</span></dt><dd>{data}</dd></div>" for name, words, data in rows)
            + "</dl></figure>")


def ingredients(recipe):
    rows = ""
    for line, entry in zip(recipe["recipeIngredient"], recipe["supply"], strict=True):
        cells = (("Amount", amount(entry)), ("Food", food(entry)), ("Preparation", entry.get("description", "")))
        rows += f'<tr><th scope="row">{html.escape(line)}</th>' + "".join(
            f'<td data-l="{name}">{html.escape(value)}</td>' if value else '<td class="none"></td>'
            for name, value in cells) + "</tr>"
    return ('<table class="stack"><thead><tr><th scope="col">As a person reads it</th><th scope="col">Amount</th>'
            f'<th scope="col">Food</th><th scope="col">Preparation</th></tr></thead><tbody>{rows}</tbody></table>')


def page(name, body, sections=""):
    title, description = PAGES[name]
    address = ADDRESS + ("" if name == "index.html" else name)
    about = {"@context": "https://schema.org", "@type": "WebSite" if name == "index.html" else "WebPage", "name": title.split(":")[0]
             if name == "index.html" else title, "url": address, "description": description, "inLanguage": "en-GB",
             "license": "https://www.apache.org/licenses/LICENSE-2.0"}
    links = "".join(f'<li><a href="{"./" if to == "index.html" else to}"{" aria-current=page" if to == name else ""}>{text}</a></li>' for to, text in NAV.items())
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<meta name="viewport" content="width=device-width">
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{address}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{address}">
<meta property="og:site_name" content="Food Object Model">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<link rel="preload" href="sans.woff2" as="font" type="font/woff2" crossorigin>
<style>{re.sub(r"\s*\n\s*", "", (SITE / "style.css").read_text(encoding="utf-8"))}</style>
<script type="application/ld+json">{json.dumps(about)}</script>
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<div class="frame">
<header><a class="brand" href="./">Food Object Model</a><p class="version">draft {VERSION}</p>
<nav aria-label="Main"><ul class="links">{links}<li><a href="{REPO}">GitHub</a></li></ul></nav>{sections}</header>
<main id="main" tabindex="-1">
{body}
</main>
<footer><p>Food Object Model, draft {VERSION}. Free to use under the <a href="{REPO}/blob/main/LICENSE">Apache License 2.0</a>.</p>
<ul class="links"><li><a href="{REPO}">Repository</a></li><li><a href="{REPO}/blob/main/CHANGELOG.md">What has changed</a></li><li><a href="{REPO}/blob/main/CONTRIBUTING.md">How to contribute</a></li><li><a href="licences.txt">Software used by this site</a></li></ul></footer>
</div>
</body>
</html>
"""


def fill(name, values):
    text = (SITE / name).read_text(encoding="utf-8")
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], text)
    # Put each page's script in the page, so that its buttons work as soon as they can be seen.
    return re.sub(r'<script src="([\w.]+)"></script>', lambda m: f"<script>\n{{\n{(SITE / m[1]).read_text(encoding='utf-8')}}}\n</script>", text)


def checker():
    """The repository's checker and the Python packages it needs, in one archive. Returns the packages' licences."""
    folder, licences = OUT / "checker", []
    folder.mkdir()
    names = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
    for name, content in from_npm(PYODIDE, names).items():
        (folder / name).write_bytes(content)
    with zipfile.ZipFile(folder / "packages.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("check_food.py", read("check_food.py"))
        archive.write(SITE / "explain.py", "explain.py")
        for path in (ROOT / "schema").glob("*.json"):
            archive.write(path, f"schema/{path.name}")
        for wheel in WHEELS:
            with zipfile.ZipFile(io.BytesIO(download(wheel))) as package:
                for name in package.namelist():
                    if "/licenses/" in name:
                        licences.append(f"{wheel[0].rsplit('/', 1)[1].split('-')[0]}\n\n{package.read(name).decode()}")
                    if not re.search(r"/(tests|benchmarks)/|\.pyi$", name):
                        archive.writestr(name, package.read(name))
    return licences


def build():
    recipe = json.loads(read(f"examples/{EXAMPLE}"))
    readme = read("README.md")
    values = {
        "version": VERSION, "oldest": min(v.split("/")[1] for v in SCHEMAS), "repo": REPO,
        "tagline": re.search(r"^\*\*(An open format .*)\*\*$", readme, re.MULTILINE)[1],
        "label": label(recipe), "recipe_name": html.escape(recipe["name"].lower()),
        "ingredients": ingredients(recipe), "recipe_file": html.escape(read(f"examples/{EXAMPLE}")),
    }
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    for name in PAGES:
        (OUT / name).write_text(page(name, *(rules() if name == "rules.html" else [fill(name, values)])), encoding="utf-8")
    for name in ("checker.js", "worker.js", "icon.svg"):
        shutil.copy(SITE / name, OUT)
    shutil.copy(ROOT / "examples" / EXAMPLE, OUT / "example.json")
    shutil.copy(ROOT / "samples/invalid/amount-in-cups.json", OUT / "mistake.json")
    (OUT / "instructions.md").write_text(with_full_links(section(readme, "Write a recipe file")) + "\n", encoding="utf-8")
    licences = []
    for name, (source, file) in FONTS.items():
        font = from_npm(source, [f"files/{file}", "LICENSE"])
        (OUT / f"{name}.woff2").write_bytes(font[f"files/{file}"])
        licences.append(f"{file.split('-latin')[0]}\n\n{font['LICENSE'].decode()}")
    licences += ["Pyodide, which includes Python\n\nMozilla Public License 2.0. Source and licences: https://github.com/pyodide/pyodide",
                 *checker()]
    (OUT / "licences.txt").write_text(("\n\n" + "-" * 72 + "\n\n").join(licences), encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {ADDRESS}sitemap.xml\n", encoding="utf-8")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{ADDRESS}{'' if n == 'index.html' else n}</loc></url>" for n in PAGES) + "</urlset>\n", encoding="utf-8")


if __name__ == "__main__":
    build()
