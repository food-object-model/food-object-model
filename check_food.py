#!/usr/bin/env python3
"""Check food, recipe and list files against draft 0.7, or an earlier version from 0.3 on if they say so. Usage: check_food.py FILE... (needs: pip install jsonschema)"""
import difflib
import json
import pathlib
import sys

from jsonschema import Draft202012Validator

LATEST = "food-object-model/0.7"
SCHEMAS = {version: json.loads((pathlib.Path(__file__).parent / "schema" / name).read_text(encoding="utf-8"))
           for version, name in {
               LATEST: "food.schema.json",
               "foodfold/0.6": "food-0.6.schema.json",
               "foodfold/0.5": "food-0.5.schema.json",
               "food-interchange/0.4": "food-0.4.schema.json",
               "food-interchange/0.3": "food-0.3.schema.json"}.items()}
FROM_0_6 = {LATEST, "foodfold/0.6"}
FROM_0_5 = FROM_0_6 | {"foodfold/0.5"}
UNIT_CODES = {"tsp", "tbsp", "serving", "to taste"}
GRAMS = {"GRM": 1, "KGM": 1000}


def gtin_ok(code):
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(code[:13]))
    return (10 - total % 10) % 10 == int(code[13])


def entries_of(item):
    """The entries of an included recipe. A linked recipe is only a name and an address, so it has none to look at."""
    return item.get("supply", []) if "recipeIngredient" in item else []


def unit_problem(text, version):
    """The rules for unitText from 0.5 on, which hold however the unit is typed."""
    not_allowed = SCHEMAS[version]["$defs"]["unitTextNotAllowed"]["enum"]
    for value in text if isinstance(text, list) else [text]:
        word = value["@value"] if isinstance(value, dict) else value
        plain = " ".join(word.replace(".", " ").casefold().split())
        if plain in not_allowed:
            return f"the unit '{word}' must be converted, or written as tsp or tbsp"
        if plain == "to taste" and version == "foodfold/0.5":
            continue  # only a code from 0.6 on
        if plain in UNIT_CODES and value != plain:
            return f"the unit '{word}' must be written as plain text, exactly '{plain}'"
    return None


def identified(item):
    if item["@type"] == "Product":
        return bool(item.get("gtin14") or item.get("identifier"))
    return all(identified(e["item"]) for e in entries_of(item))


def drained_unknown(entry):
    drained = entry.get("requiredQuantity", {}).get("valueReference")
    if drained is not None and "value" not in drained:
        return True
    return any(drained_unknown(e) for e in entries_of(entry["item"]))


def amount_unknown(entry):
    return "requiredQuantity" not in entry or any(amount_unknown(e) for e in entries_of(entry["item"]))


def unit_names(text):
    """Each text of a unit, with its language if it has one. A whole item has no unit."""
    return {(v["@language"].lower(), v["@value"].casefold()) if isinstance(v, dict) else v and v.casefold()
            for v in (text if isinstance(text, list) else [text])}


def check_unit_weights(food, where, found, version):
    seen = set()
    for weight in food.get("hasMeasurement", []):
        unit = weight["valueReference"].get("unitText")
        if unit is not None and (problem := unit_problem(unit, version)):
            found.append(f"{where}: {problem}")
        if seen & unit_names(unit):
            found.append(f"{where}: hasMeasurement has more than one weight for the same unit")
        seen |= unit_names(unit)


def check(thing, where, found, version):
    has_drained_weight = version != "food-interchange/0.3"  # 0.3 ignores valueReference in an amount
    kind = thing["@type"]
    if kind == "Product":
        if "gtin14" in thing and not gtin_ok(thing["gtin14"]):
            found.append(f"{where}: gtin14 has a wrong check digit")
        if version in FROM_0_6:
            check_unit_weights(thing, where, found, version)
        return
    if kind == "Recipe":
        entries = entries_of(thing)
        if len(thing.get("recipeIngredient", [])) != len(entries) or (thing.get("supply") and not entries):
            found.append(f"{where}: recipeIngredient and supply must have the same number of entries, in the same order")
        if "nutrition" in thing and not all(identified(e["item"]) for e in entries):
            found.append(f"{where}: nutrition is only allowed when every ingredient has a food code or barcode")
        if has_drained_weight and "nutrition" in thing and any(drained_unknown(e) for e in entries):
            found.append(f"{where}: nutrition is not allowed while a drained weight is unknown")
        if version in FROM_0_6 and "nutrition" in thing and any(amount_unknown(e) for e in entries):
            found.append(f"{where}: nutrition is not allowed while an amount is unknown")
    else:
        entries = thing["itemListElement"]
    for i, entry in enumerate(entries):
        q = entry.get("requiredQuantity", {})
        if version in FROM_0_5 and "unitText" in q and (problem := unit_problem(q["unitText"], version)):
            found.append(f"{where} entry {i + 1}: {problem}")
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
        # Fields the standard does not define can hold any @context, so look only for a language.
        context = node.get("@context")
        for part in context if isinstance(context, list) else [context]:
            if isinstance(part, dict) and isinstance(part.get("@language"), str):
                language = part["@language"]
        for key, value in node.items():
            check_languages(value, language, f"{where}.{key}", found)
    elif isinstance(node, list):
        if node and all(isinstance(v, dict) and "@value" in v and isinstance(v.get("@language"), str) for v in node):
            tags = [v["@language"].lower() for v in node]
            if len(set(tags)) != len(tags):
                found.append(f"{where}: more than one text for the same language")
            if language.lower() not in tags:
                found.append(f"{where}: no text in the file's own language, {language}")
        else:
            for i, value in enumerate(node):
                check_languages(value, language, f"{where}[{i}]", found)


def version_of(data):
    version = data.get("schemaVersion") if isinstance(data, dict) else None
    return version if isinstance(version, str) and version in SCHEMAS else LATEST


def problems(data):
    version = version_of(data)
    found = [f"{e.json_path}: {e.message}" for e in Draft202012Validator(SCHEMAS[version]).iter_errors(data)]
    if not found:
        check(data, "file", found, version)
        check_languages(data, None, "$", found)
    return found


def parts(schema, value, root):
    """Each part of a schema that describes this value."""
    if not isinstance(schema, dict):
        return
    yield schema
    if "$ref" in schema:
        yield from parts(root["$defs"][schema["$ref"].removeprefix("#/$defs/")], value, root)
    for key in ("allOf", "anyOf", "oneOf"):
        for part in schema.get(key, []):
            yield from parts(part, value, root)
    if "if" in schema:
        branch = "then" if Draft202012Validator(schema["if"]).is_valid(value) else "else"
        yield from parts(schema.get(branch), value, root)


def check_fields(value, schemas, where, found, root):
    """Find fields that the schema does not define. Anything inside one is not looked at."""
    applying = [part for schema in schemas for part in parts(schema, value, root)]
    if isinstance(value, list):
        for i, item in enumerate(value):
            inner = []
            for part in applying:
                first = part.get("prefixItems", [])
                inner.append(first[i] if i < len(first) else part.get("items"))
            check_fields(item, inner, f"{where}[{i}]", found, root)
    elif isinstance(value, dict):
        # Only the parts for this @type count, so that a field of a section is not accepted in a step.
        fields = [part["properties"] for part in applying if "properties" in part and Draft202012Validator(
            part["properties"].get("@type", True)).is_valid(value.get("@type"))]
        known = {name for part in fields for name in part}
        # With a missing or wrong @type, which is a problem of its own, nothing says which fields belong here.
        # Where only @type is defined, as in the nutrition of 0.3 and 0.4, the version leaves the rest open.
        if "@type" not in known or known == {"@type"}:
            return
        for name, inner in value.items():
            if name in known:
                check_fields(inner, [part[name] for part in fields if name in part], f"{where}.{name}", found, root)
                continue
            close = difflib.get_close_matches(name, sorted(known - set(value)), n=1, cutoff=0.75)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            found.append(f"{where}: the field {name!r} is not defined here, so apps will ignore it.{hint}")


def warnings(data):
    """Fields that the file's version does not define. They are allowed, but can be spelling mistakes."""
    found = []
    schema = SCHEMAS[version_of(data)]
    check_fields(data, [schema], "$", found, schema)
    return found


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = False
    for path in sys.argv[1:]:
        notes = []
        try:
            data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
            result, notes = problems(data), warnings(data)
        except (OSError, ValueError) as err:
            result = [str(err)]
        bad |= bool(result)
        print(f"{'FAIL' if result else 'OK  '} {path}")
        for r in result:
            print("     " + r)
        for note in notes:
            print("     Warning: " + note)
    sys.exit(bad)
