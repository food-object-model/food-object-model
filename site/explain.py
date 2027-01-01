"""Explain what check_food.py found in words that don't assume any knowledge of JSON.

The website's checker page runs this beside check_food.py, in the visitor's browser. Whether a file passes always comes
from check_food.py. This only adds an explanation to each thing it finds, and keeps its own words as well.
"""
import json
import re

import check_food
from jsonschema import Draft202012Validator

KINDS = {"Recipe": "recipe", "Product": "food", "ItemList": "list"}
FALLBACK = "This part isn’t written the way the format expects."

MISSING = {
    "schemaVersion": "The file doesn’t say which version of the format it uses. A new file says “{latest}”.",
    "@context": "The file doesn’t say what language it is in.",
    "@language": "The language is missing. It is a short code, such as en-GB or fr.",
    "@type": "The file doesn’t say what kind of thing this is, such as a recipe or a food.",
    "@id": "A recipe that isn’t included in full needs its web address.",
    "name": "The name is missing.",
    "text": "The words of this step are missing.",
    "item": "The entry doesn’t say which food it is for.",
    "supply": "The ingredients are only written as lines to read. They are also needed as data, so that an app can use the amounts.",
    "recipeIngredient": "The ingredient list that a person would read is missing.",
    "recipeInstructions": "The method is missing.",
    "recipeYield": "The number of servings is missing.",
    "itemListElement": "The entries are missing.",
    "subjectOf": "The figure doesn’t say where it came from. Every nutrient and weight must name its source.",
    "valueReference": "The figure doesn’t say what it is for, such as 100 g or one item.",
    "propertyID": "The code doesn’t say what it is for, such as which food database it comes from.",
    "value": "The number is missing.",
    "unitCode": "The unit is missing.",
}
PATTERNS = {
    "gtin14": "The barcode must be 14 digits, in quotes. Put zeros at the front of a shorter one.",
    "@language": "The language must be a short code, such as en-GB or fr, and not its name.",
    "propertyID": "A nutrient’s code must start with infoods:, such as infoods:FAT.",
    "@id": "This must be a full web address, starting with https://.",
    "url": "This must be a full web address, starting with https://.",
    "image": "This must be a full web address, starting with https://.",
    "isBasedOn": "This must be a full web address, starting with https://.",
    "servingSize": "The size of a serving must be a number, a space and g or ml, such as 350 g.",
    "calories": "Calories must be a number, a space and kcal, such as 320 kcal. Use a full stop for decimals.",
}
TIMES = ("prepTime", "cookTime", "totalTime")
DATES = ("dateCreated", "dateModified", "datePublished")
MILLIGRAMS = ("sodiumContent", "cholesterolContent")
TYPES = {"string": "text in quotes", "number": "a number without quotes", "array": "a list, in square brackets",
         "object": "a group of fields, in curly brackets"}
LISTS = {"recipeIngredient": "Ingredient line", "additionalProperty": "Nutrient", "hasMeasurement": "Weight"}
CONTAINERS = ("supply", "item", "itemListElement", *LISTS)  # the place already names these
# What check_food.py says about the rules that a schema can't express.
RULES = [
    ("gtin14 has a wrong check digit", "The barcode has a mistake in it: its last digit doesn’t match the others. Check it against the packet."),
    ("recipeIngredient and supply must", "The ingredient list and the ingredient data must have the same number of entries, in the same order."),
    ("nutrition is only allowed when", "Nutrition figures are only allowed when every ingredient has a barcode or a food code. Otherwise, take them out."),
    ("nutrition is not allowed while a drained", "Nutrition figures aren’t allowed while a drained weight isn’t known. Add the weight from the label, or take the figures out."),
    ("nutrition is not allowed while an amount", "Nutrition figures aren’t allowed while the amount of any ingredient isn’t known. Add the amount, or take the figures out."),
    ("hasMeasurement has more than one", "There is more than one weight for the same unit. Keep one."),
    ("the drained weight must be less", "The drained weight must be less than the total weight."),
    ("minValue must be less", "The range is the wrong way round, or both ends are the same. The smaller number goes in minValue."),
    ("more than one text for the same language", "There are two texts for the same language. Keep one."),
]


def quoted(value):
    return f"“{value}”"


def about_unit(word):
    """Why a unit can't be used. Plurals of tsp and tbsp are the only ones that don't need converting."""
    plain = " ".join(word.replace(".", " ").casefold().split())
    if plain.startswith(("tsp", "teaspoon")):
        return f"The unit {quoted(word)} must be written exactly as tsp."
    if plain.startswith(("tbsp", "tablespoon")):
        return f"The unit {quoted(word)} must be written exactly as tbsp."
    if plain in check_food.UNIT_CODES:
        return f"The unit {quoted(word)} must be written exactly as {plain}, in small letters and with no language."
    return (f"The unit {quoted(word)} can’t be used. Give the amount in grams, kilograms, millilitres or litres, "
            "with the unitCode GRM, KGM, MLT or LTR.")


def about_amount(amount, version):
    unit = amount.get("unitText")
    numbers = {"value", "minValue", "maxValue"} & set(amount)
    if isinstance(unit, str) and unit.strip().casefold() == "to taste":
        if version not in check_food.FROM_0_6:
            return f"The unit “to taste” isn’t part of version {version.split('/')[1]}. It was added in 0.6."
        if numbers or "valueReference" in amount:
            return "An amount “to taste” can’t have a number as well. Keep one or the other."
        return "Write “to taste” exactly like that, in small letters."
    if not numbers:
        return "The amount has no number."
    if "value" in numbers:
        return "The amount is given both as one number and as a range. Keep one or the other."
    return "A range needs both ends: minValue and maxValue."


def about_error(error, version):
    """Explain one error from the schema."""
    rule, value = error.validator, error.instance
    names = [part for part in error.absolute_path if isinstance(part, str)]
    field = names[-1] if names else None
    at_field = bool(error.absolute_path) and error.absolute_path[-1] == field
    if rule == "required":
        missing = error.message.split("'")[1]
        return MISSING.get(missing, f"The field {missing} is missing.").format(latest=check_food.LATEST)
    if field == "schemaVersion":
        return f"The checker doesn’t know the version {quoted(value)}. A new file says “{check_food.LATEST}”."
    if field == "@context":
        return "The start of the file, @context, must give https://schema.org and then the language, such as en-GB."
    if field == "@type":
        allowed = error.validator_value if rule == "enum" else [error.validator_value]
        return f"The type {quoted(value)} isn’t right here. It can be {', '.join(map(str, allowed))}."
    if field == "unitText" and isinstance(value, str) and value.strip():
        return about_unit(value)
    if field == "requiredQuantity" and isinstance(value, dict):
        if rule == "not":
            return "The amount has two units. Keep unitCode for metric units, or unitText for any other."
        if rule == "oneOf":
            return about_amount(value, version)
    if field == "nutrition" and rule == "anyOf":
        return "There are no nutrition figures here. Add at least one, or take nutrition out."
    if field == "recipeInstructions" and rule == "anyOf":
        return "Each step needs the type HowToStep and its words in text. Steps can be grouped in a HowToSection, which has a name."
    if rule == "dependentRequired":
        return "The drained weight needs both a number and a unit, or neither if it isn’t known."
    if rule == "type" and error.validator_value in TYPES:
        if error.validator_value == "number" and isinstance(value, str):
            return f"The number {quoted(value)} must be written without quotes, and with nothing else beside it."
        if field in PATTERNS:
            return PATTERNS[field]
        return f"This should be {TYPES[error.validator_value]}."
    if rule == "exclusiveMinimum":
        return "The number must be more than zero. If the amount isn’t known, leave it out."
    if rule == "minimum":
        return "The number can’t be less than zero."
    if rule == "const" and field == "value":
        if error.validator_value == 100:
            return "Nutrients must be given for 100 g or 100 ml, and not for a serving."
        return "The weight must be for one item or one serving."
    if rule == "enum":
        if field == "propertyID":
            return f"The checker doesn’t know the food database {quoted(value)}. It can be {', '.join(error.validator_value)}."
        return f"{quoted(value)} can’t be used here. It can be {', '.join(map(str, error.validator_value))}."
    if rule in ("minItems", "maxItems"):
        return "This list has too few entries." if rule == "minItems" else "This list has too many entries."
    if rule == "pattern":
        if field in TIMES:
            return "Times must be written like PT25M for 25 minutes, or PT1H30M for an hour and a half."
        if field in DATES:
            return "Dates must be written as year, month and day, such as 2026-12-27."
        if field in PATTERNS:
            return PATTERNS[field]
        if field == "recipeYield" and error.absolute_path[-1] == 0:
            return "The number of servings must be digits in quotes and nothing else, such as \"4\"."
        if "nutrition" in names:
            return ("This must be a number, a space and " + ("mg, such as 480 mg." if field in MILLIGRAMS else "g, such as 12.5 g.")
                    + " Use a full stop for decimals.")
        return "There are no words here."
    if rule == "anyOf" and at_field and isinstance(value, list):
        return "Each translation needs its words in @value and its language in @language."
    if rule == "anyOf" and isinstance(value, str) and not value.strip():
        return "There are no words here."
    return FALLBACK


def about_rule(message):
    """Explain a problem with a rule that the schema can't express."""
    for start, text in RULES:
        if message.startswith(start):
            return text
    if unit := re.match(r"the unit '(.*)' must be", message, re.DOTALL):
        return about_unit(unit[1])
    if language := re.match(r"no text in the file's own language, (.*)", message):
        return f"The translations don’t include the file’s own language, {language[1]}."
    return FALLBACK


def plain_name(thing):
    """A name to show, in the file's own language if that is easy to find."""
    name = thing.get("name") if isinstance(thing, dict) else None
    if isinstance(name, list) and name:
        name = name[0]
    if isinstance(name, dict):
        name = name.get("@value")
    return name if isinstance(name, str) and name.strip() else None


def step_into(thing, part):
    try:
        return thing[part]
    except (KeyError, IndexError, TypeError):
        return None


def place(data, path):
    """Say where something is, such as "Ingredient 2, onion", and name the field."""
    labels, field, parent, thing = [], None, None, data
    for part in path:
        inner = step_into(thing, part)
        if isinstance(part, int):
            number = part + 1
            if field == "supply" or (field == "itemListElement" and step_into(parent, "@type") != "HowToSection"):
                food = plain_name(step_into(inner, "item"))
                labels.append(f"{'Ingredient' if field == 'supply' else 'Item'} {number}" + (f", {food}" if food else ""))
            elif field == "itemListElement":
                labels.append(f"step {number}")
            elif field == "recipeInstructions":
                part_name = plain_name(inner) if step_into(inner, "@type") == "HowToSection" else None
                labels.append(f"Method, {part_name or f'step {number}'}")
            elif field in LISTS:
                labels.append(f"{LISTS[field]} {number}")
        else:
            parent, field = thing, part
        thing = inner
    return {"where": ": ".join(labels) or "The whole file", "field": None if field in CONTAINERS else field}


def path_in(data, where):
    """Turn check_food.py's own ways of saying where, "file entry 1" and "$.supply[0].name", into a path."""
    if where.startswith("file"):
        path, thing = [], data
        for number in re.findall(r"entry (\d+)", where):
            part = "supply" if step_into(thing, "@type") == "Recipe" else "itemListElement"
            path += [part, int(number) - 1, "item"]
            thing = step_into(step_into(step_into(thing, part), int(number) - 1), "item")
        return path[:-1]  # the entry itself, and not the food in it
    return [int(index) if index else name for name, index in re.findall(r"\.([^.\[]+)|\[(\d+)\]", where)]


def explained_problems(data):
    raw = check_food.problems(data)
    version = check_food.version_of(data)
    errors = list(Draft202012Validator(check_food.SCHEMAS[version]).iter_errors(data)) if raw else []
    if errors:
        return [{**place(data, e.absolute_path), "text": about_error(e, version), "raw": r} for e, r in zip(errors, raw, strict=True)]
    found = []
    for r in raw:
        where, message = r.split(": ", 1)
        found.append({**place(data, path_in(data, where)), "text": about_rule(message), "raw": r})
    return found


def explained_warnings(data):
    found = []
    for r in check_food.warnings(data):
        where, message = r.split(": the field ", 1)
        found.append({**place(data, path_in(data, where)), "field": None, "text": "The field " + message, "raw": r})
    return found


def not_json(err):
    """Explain a file that can't be read at all. These are the usual ways a copied file goes wrong."""
    text = "This isn’t a complete file in the right form, which is JSON. Copy all of it, from the first { to the last }, and nothing else."
    if isinstance(err, UnicodeDecodeError):
        text = "This file isn’t saved as plain text in UTF-8. Save it again in that form, or paste its contents instead."
    elif isinstance(err, json.JSONDecodeError):
        rest = err.doc[err.pos:].lstrip()
        if not err.doc.strip():
            text = "There is nothing in this file."
        elif re.search("[“”]", err.doc[max(err.pos - 1, 0):err.pos + 2]):
            text = f"Line {err.lineno} has curly quotation marks (“ ”). Replace them with straight ones (\")."
        elif err.msg == "Extra data":
            text = f"There is something after the end of the file, on line {err.lineno}. Remove everything after the last }}."
        elif err.pos and rest:
            text = f"The file goes wrong at line {err.lineno}, or just before it. Look for a missing comma, quotation mark or bracket."
        elif err.pos:
            text = "The file stops before its end. Copy all of it, down to the last }."
    return {"where": "The whole file", "field": None, "text": text, "raw": str(err)}


def report(content):
    """Check the bytes of a file, exactly as check_food.py would, and return what to show as JSON."""
    result = {"latest": check_food.LATEST, "version": None, "kind": None, "name": None, "warnings": []}
    try:
        data = json.loads(content.decode("utf-8"))
        result["problems"], result["warnings"] = explained_problems(data), explained_warnings(data)
    except ValueError as err:
        result["problems"] = [not_json(err)]
    else:
        if isinstance(data, dict):
            version, kind = data.get("schemaVersion"), data.get("@type")
            result["version"] = version if isinstance(version, str) and version in check_food.SCHEMAS else None
            result["kind"] = KINDS.get(kind) if isinstance(kind, str) else None
            result["name"] = plain_name(data)
    return json.dumps(result)
