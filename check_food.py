#!/usr/bin/env python3
"""Check food, recipe and list files against draft 0.4, or 0.3 if they say so. Usage: check_food.py FILE... (needs: pip install jsonschema)"""
import json
import pathlib
import sys

from jsonschema import Draft202012Validator

LATEST = "food-interchange/0.4"
SCHEMAS = {version: json.loads((pathlib.Path(__file__).parent / "schema" / name).read_text(encoding="utf-8"))
           for version, name in {LATEST: "food.schema.json", "food-interchange/0.3": "food-0.3.schema.json"}.items()}
GRAMS = {"GRM": 1, "KGM": 1000}


def gtin_ok(code):
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(code[:13]))
    return (10 - total % 10) % 10 == int(code[13])


def identified(item):
    if item["@type"] == "Product":
        return bool(item.get("gtin14") or item.get("identifier"))
    return all(identified(e["item"]) for e in item["supply"]) if "supply" in item else True


def drained_unknown(entry):
    drained = entry.get("requiredQuantity", {}).get("valueReference")
    if drained is not None and "value" not in drained:
        return True
    return any(drained_unknown(e) for e in entry["item"].get("supply", []))


def check(thing, where, found, version):
    has_drained_weight = version != "food-interchange/0.3"  # 0.3 ignores valueReference in an amount
    kind = thing["@type"]
    if kind == "Product":
        if "gtin14" in thing and not gtin_ok(thing["gtin14"]):
            found.append(f"{where}: gtin14 has a wrong check digit")
        return
    if kind == "Recipe":
        entries = thing.get("supply", [])
        if len(thing.get("recipeIngredient", [])) != len(entries):
            found.append(f"{where}: recipeIngredient and supply must have the same number of entries, in the same order")
        if "nutrition" in thing and not all(identified(e["item"]) for e in entries):
            found.append(f"{where}: nutrition is only allowed when every ingredient has a food code or barcode")
        if has_drained_weight and "nutrition" in thing and any(drained_unknown(e) for e in entries):
            found.append(f"{where}: nutrition is not allowed while a drained weight is unknown")
    else:
        entries = thing["itemListElement"]
    for i, entry in enumerate(entries):
        q = entry.get("requiredQuantity", {})
        drained = q.get("valueReference", {}) if has_drained_weight else {}
        total = q.get("value", q.get("minValue"))
        if "value" in drained and q.get("unitCode") in GRAMS and (
                drained["value"] * GRAMS[drained["unitCode"]] >= total * GRAMS[q["unitCode"]]):
            found.append(f"{where} entry {i + 1}: the drained weight must be less than the total weight")
        if "minValue" in q and q["minValue"] >= q["maxValue"]:
            found.append(f"{where} entry {i + 1}: minValue must be less than maxValue")
        check(entry["item"], f"{where} entry {i + 1}", found, version)


def check_languages(node, language, where, found):
    """Each set of translations needs one text per language, including the language in force."""
    if isinstance(node, dict):
        context = node.get("@context")
        if isinstance(context, list):
            context = context[1]
        if context:
            language = context["@language"]
        for key, value in node.items():
            check_languages(value, language, f"{where}.{key}", found)
    elif isinstance(node, list):
        if node and all(isinstance(v, dict) and "@value" in v for v in node):
            tags = [v["@language"].lower() for v in node]
            if len(set(tags)) != len(tags):
                found.append(f"{where}: more than one text for the same language")
            if language.lower() not in tags:
                found.append(f"{where}: no text in the file's own language, {language}")
        else:
            for i, value in enumerate(node):
                check_languages(value, language, f"{where}[{i}]", found)


def problems(data):
    version = data.get("schemaVersion") if isinstance(data, dict) else None
    if not isinstance(version, str) or version not in SCHEMAS:
        version = LATEST
    found = [f"{e.json_path}: {e.message}" for e in Draft202012Validator(SCHEMAS[version]).iter_errors(data)]
    if not found:
        check(data, "file", found, version)
        check_languages(data, None, "$", found)
    return found


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = False
    for path in sys.argv[1:]:
        try:
            result = problems(json.loads(pathlib.Path(path).read_text(encoding="utf-8")))
        except (OSError, ValueError) as err:
            result = [str(err)]
        bad |= bool(result)
        print(f"{'FAIL' if result else 'OK  '} {path}")
        for r in result:
            print("     " + r)
    sys.exit(bad)
