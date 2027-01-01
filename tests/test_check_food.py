import copy
import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from check_food import problems, warnings


def load(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


SOUP = load("tomato-soup.recipe.json")
TAHINI = load("tahini.food.json")
LUNCH = load("lunch.list.json")
RATATOUILLE = load("ratatouille.recipe.json")
CHICKPEAS = load("chickpeas-and-spinach.recipe.json")
EMBEDDED_RATATOUILLE = {k: v for k, v in RATATOUILLE.items() if k not in ("@context", "schemaVersion")}
EMBEDDED_SOUP = {k: v for k, v in SOUP.items() if k not in ("@context", "schemaVersion")}


def amount(recipe):
    return recipe["supply"][0]["requiredQuantity"]


def drained(recipe):
    return amount(recipe)["valueReference"]


def without_to_taste(data):
    """Write "to taste" as versions before 0.6 did, with no amount."""
    for entry in data.get("supply", []):
        if entry.get("requiredQuantity", {}).get("unitText") == "to taste":
            del entry["requiredQuantity"]


def as_0_3(data):
    without_to_taste(data)
    data["schemaVersion"] = "food-interchange/0.3"


def as_0_4(data):
    without_to_taste(data)
    data["schemaVersion"] = "food-interchange/0.4"


def as_0_5(data):
    without_to_taste(data)
    data["schemaVersion"] = "foodfold/0.5"


def as_0_6(data):
    data["schemaVersion"] = "foodfold/0.6"


def to_taste(**extra):
    """Make the soup's oil "to taste", plus anything extra in the amount."""
    return lambda d: d["supply"][0].update(
        requiredQuantity={"@type": "QuantitativeValue", "unitText": "to taste", **extra})


def unit_weight(data, i=0):
    return data["hasMeasurement"][i]


def nutrition(**figures):
    return {"@type": "NutritionInformation", **figures}


def with_nutrition(**figures):
    return lambda d: (identify_all(d), d.update(nutrition=nutrition(**figures)))


def identify_all(recipe):
    for entry in recipe["supply"]:
        entry["item"]["identifier"] = [{"@type": "PropertyValue", "propertyID": "cofid", "value": "1"}]
    recipe["nutrition"] = nutrition(calories="320 kcal")


class CheckFood(unittest.TestCase):
    def check(self, base, change, valid):
        data = copy.deepcopy(base)
        change(data)
        self.assertEqual(problems(data) == [], valid, problems(data))

    def test_examples_are_valid(self):
        for path in sorted((ROOT / "examples").glob("*.json")):
            with self.subTest(path.name):
                self.assertEqual(problems(json.loads(path.read_text(encoding="utf-8"))), [])

    def test_accepts(self):
        cases = {
            "recipe embedded in a list": (LUNCH, lambda d: d["itemListElement"][0].update(item=copy.deepcopy(EMBEDDED_SOUP))),
            "valid barcode": (TAHINI, lambda d: d.update(gtin14="04006381333931")),
            "embedded recipe in its own language": (LUNCH, lambda d: d["itemListElement"][0].update(
                item={"@context": {"@language": "fr"}, **EMBEDDED_RATATOUILLE})),
            "name in another language": (SOUP, lambda d: d.update(name={"@value": "Gazpacho", "@language": "es"})),
            "drained weight not known": (CHICKPEAS, lambda d: (drained(d).pop("value"), drained(d).pop("unitCode"))),
            "nutrition with a known drained weight": (CHICKPEAS, identify_all),
            "0.3 file": (SOUP, as_0_3),
            "0.3 file, where a drained weight has no meaning": (CHICKPEAS, lambda d: (
                as_0_3(d), identify_all(d), drained(d).update(value=1, unitCode="KGM"))),
            "0.3 file with an unknown drained weight": (CHICKPEAS, lambda d: (
                as_0_3(d), identify_all(d), drained(d).pop("value"), drained(d).pop("unitCode"))),
            "0.4 file": (CHICKPEAS, as_0_4),
            "0.4 file with nutrition that 0.4 did not define": (SOUP, lambda d: (
                with_nutrition(calories="lots")(d), as_0_4(d))),
            "0.4 file with a unit that 0.4 did not catch": (SOUP, lambda d: (as_0_4(d), amount(d).update(unitText="quart"))),
            "every nutrition figure": (SOUP, with_nutrition(
                servingSize="350 g", calories="320 kcal", fatContent="12.5 g", saturatedFatContent="2 g",
                unsaturatedFatContent="10 g", transFatContent="0 g", carbohydrateContent="40 g", sugarContent="9 g",
                fiberContent="6 g", proteinContent="14 g", sodiumContent="480 mg", cholesterolContent="0.5 mg")),
            "unit word that only contains a unit": (SOUP, lambda d: amount(d).update(unitText="cupful")),
            "unknown property with its own context": (SOUP, lambda d: d.update(
                video={"@context": "https://schema.org", "@type": "VideoObject"},
                audio={"@context": ["https://schema.org"], "@type": "AudioObject"},
                keywords=[{"@value": "soup"}])),
            "0.5 file with an unknown amount and nutrition": (SOUP, lambda d: (
                as_0_5(d), identify_all(d), d["supply"][0].pop("requiredQuantity"))),
            "0.5 file, where to taste is an ordinary unit word": (SOUP, lambda d: (
                as_0_5(d), amount(d).update(unitText="To taste"))),
            "0.5 file, where a unit weight has no meaning": (TAHINI, lambda d: (
                as_0_5(d), d.update(hasMeasurement="heavy"))),
            "0.6 file": (SOUP, as_0_6),
            "0.6 file with a unit weight": (TAHINI, as_0_6),
            "to taste": (SOUP, to_taste()),
            "amount not known": (SOUP, lambda d: d["supply"][0].pop("requiredQuantity")),
            "nutrition with an ingredient to taste": (SOUP, lambda d: (to_taste()(d), identify_all(d))),
            "weight of a whole item": (TAHINI, lambda d: unit_weight(d)["valueReference"].pop("unitText")),
            "volume of a serving": (TAHINI, lambda d: unit_weight(d).update(unitCode="MLT")),
            "weight of a translated unit": (TAHINI, lambda d: unit_weight(d)["valueReference"].update(
                unitText=[{"@value": "jar", "@language": "en-GB"}, {"@value": "pot", "@language": "fr"}])),
            "unknown property": (TAHINI, lambda d: d.update(color="white")),
        }
        for name, (base, change) in cases.items():
            with self.subTest(name):
                self.check(base, change, True)

    def test_rejects(self):
        def break_embedded(d):
            soup = copy.deepcopy(EMBEDDED_SOUP)
            soup["supply"].pop()
            d["itemListElement"][0]["item"] = soup

        cases = {
            "embedded recipe with a missing entry": (LUNCH, break_embedded),
            "linked recipe without an address": (LUNCH, lambda d: d["itemListElement"][0]["item"].pop("@id")),
            "entry without a food": (SOUP, lambda d: d["supply"][0].pop("item")),
            "amount as text": (SOUP, lambda d: amount(d).update(value="1")),
            "cups": (SOUP, lambda d: amount(d).update(unitText="cup")),
            "both kinds of unit": (SOUP, lambda d: amount(d).update(unitCode="MLT")),
            "backwards range": (SOUP, lambda d: (amount(d).pop("value"), amount(d).update(minValue=3, maxValue=2))),
            "nutrition without identified foods": (SOUP, lambda d: d.update(nutrition=nutrition(calories="320 kcal"))),
            "duration as words": (SOUP, lambda d: d.update(prepTime="10 minutes")),
            "nutrient without a source": (TAHINI, lambda d: d["additionalProperty"][0].pop("subjectOf")),
            "nutrient per serving": (TAHINI, lambda d: d["additionalProperty"][0]["valueReference"].update(value=30)),
            "wrong barcode check digit": (TAHINI, lambda d: d.update(gtin14="05000000000001")),
            "version before 0.3": (SOUP, lambda d: d.update(schemaVersion="food-interchange/0.2")),
            "version not released": (SOUP, lambda d: d.update(schemaVersion="food-object-model/0.8")),
            "0.3 file with a backwards range": (SOUP, lambda d: (
                as_0_3(d), amount(d).pop("value"), amount(d).update(minValue=3, maxValue=2))),
            "0.3 file with cups": (SOUP, lambda d: (as_0_3(d), amount(d).update(unitText="cup"))),
            "no language": (SOUP, lambda d: d.update({"@context": "https://schema.org"})),
            "language as a word": (SOUP, lambda d: d["@context"][1].update({"@language": "English"})),
            "translation without a language": (TAHINI, lambda d: d["name"][1].pop("@language")),
            "two texts for one language": (TAHINI, lambda d: d["name"][1].update({"@language": "en-GB"})),
            "translations without the file's language": (TAHINI, lambda d: d["name"].pop(0)),
            "embedded French-only names in an English file": (LUNCH, lambda d: d["itemListElement"][1]["item"].update(
                name=[{"@value": "pain pita", "@language": "fr"}])),
            "drained weight above the total": (CHICKPEAS, lambda d: drained(d).update(value=1, unitCode="KGM")),
            "drained weight without a unit": (CHICKPEAS, lambda d: drained(d).pop("unitCode")),
            "nutrition with an unknown drained weight": (CHICKPEAS, lambda d: (
                identify_all(d), drained(d).pop("value"), drained(d).pop("unitCode"))),
            "first name with the number of the second": (SOUP, lambda d: d.update(schemaVersion="food-interchange/0.5")),
            "old name with the new number": (SOUP, lambda d: d.update(schemaVersion="foodfold/0.7")),
            "new name with an old number": (SOUP, lambda d: d.update(schemaVersion="food-object-model/0.6")),
            "0.4 file with cups": (SOUP, lambda d: (as_0_4(d), amount(d).update(unitText="cup"))),
            "0.4 file with a drained weight above the total": (CHICKPEAS, lambda d: (
                as_0_4(d), drained(d).update(value=1, unitCode="KGM"))),
            "nutrition with no figures": (SOUP, with_nutrition()),
            "nutrition with only a serving size": (SOUP, with_nutrition(servingSize="350 g")),
            "calories as words": (SOUP, with_nutrition(calories="lots")),
            "calories as a number": (SOUP, with_nutrition(calories=320)),
            "sodium in grams": (SOUP, with_nutrition(sodiumContent="0.5 g")),
            "decimal comma": (SOUP, with_nutrition(fatContent="12,5 g")),
            "unit in capitals": (SOUP, lambda d: amount(d).update(unitText="Cup")),
            "unit with full stops": (SOUP, lambda d: amount(d).update(unitText="fl. oz.")),
            "quarts": (SOUP, lambda d: amount(d).update(unitText="quart")),
            "tagged cups": (SOUP, lambda d: amount(d).update(unitText={"@value": "cups", "@language": "en-GB"})),
            "tsp in capitals": (SOUP, lambda d: amount(d).update(unitText="Tsp")),
            "tsp tagged with a language": (SOUP, lambda d: amount(d).update(unitText={"@value": "tsp", "@language": "en-GB"})),
            "linked recipe with a damaged supply": (LUNCH, lambda d: d["itemListElement"][0]["item"].update(supply=["2 onions"])),
            "0.5 file with quarts": (SOUP, lambda d: (as_0_5(d), amount(d).update(unitText="quart"))),
            "0.5 file with an amount but no number": (SOUP, lambda d: (as_0_5(d), to_taste()(d))),
            "0.6 file with quarts": (SOUP, lambda d: (as_0_6(d), amount(d).update(unitText="quart"))),
            "0.6 file with an unknown amount and nutrition": (SOUP, lambda d: (
                as_0_6(d), identify_all(d), d["supply"][0].pop("requiredQuantity"))),
            "0.6 file with two weights for one unit": (TAHINI, lambda d: (
                as_0_6(d), unit_weight(d)["valueReference"].update(unitText="tbsp"))),
            "to taste with a number": (SOUP, to_taste(value=1)),
            "to taste with a range": (SOUP, to_taste(minValue=1, maxValue=2)),
            "to taste with a drained weight": (SOUP, to_taste(
                valueReference={"@type": "PropertyValue", "propertyID": "drainedWeight"})),
            "to taste in capitals": (SOUP, to_taste(unitText="To taste")),
            "to taste in capitals with a number": (SOUP, to_taste(unitText="To taste", value=1)),
            "to taste tagged with a language": (SOUP, to_taste(unitText={"@value": "to taste", "@language": "en-GB"})),
            "another unit with no number": (SOUP, to_taste(unitText="pinch")),
            "amount with nothing in it": (SOUP, lambda d: amount(d).clear()),
            "nutrition with an unknown amount": (SOUP, lambda d: (
                identify_all(d), d["supply"][0].pop("requiredQuantity"))),
            "unit weight without a source": (TAHINI, lambda d: unit_weight(d).pop("subjectOf")),
            "unit weight that does not say what it is for": (TAHINI, lambda d: unit_weight(d).pop("valueReference")),
            "weight of two servings": (TAHINI, lambda d: unit_weight(d)["valueReference"].update(value=2)),
            "unit weight of zero": (TAHINI, lambda d: unit_weight(d).update(value=0)),
            "unit weight in ounces": (TAHINI, lambda d: unit_weight(d).update(unitCode="ONZ")),
            "weight of a cup": (TAHINI, lambda d: unit_weight(d)["valueReference"].update(unitText="Cup")),
            "weight of to taste": (TAHINI, lambda d: unit_weight(d)["valueReference"].update(unitText="to taste")),
            "weight of 1 gram": (TAHINI, lambda d: unit_weight(d)["valueReference"].update(unitCode="GRM")),
            "two weights for one unit": (TAHINI, lambda d: unit_weight(d)["valueReference"].update(unitText="tbsp")),
            "two weights for a whole item": (TAHINI, lambda d: [
                unit_weight(d, i)["valueReference"].pop("unitText") for i in (0, 1)]),
            "unit weight without a source inside a recipe": (SOUP, lambda d: d["supply"][1]["item"].update(
                hasMeasurement=[{"@type": "QuantitativeValue", "value": 150, "unitCode": "GRM",
                                 "valueReference": {"@type": "QuantitativeValue", "value": 1}}])),
            "unknown type": (SOUP, lambda d: d.update({"@type": "Food"})),
        }
        for name, (base, change) in cases.items():
            with self.subTest(name):
                self.check(base, change, False)

    def test_samples(self):
        index = json.loads((ROOT / "samples" / "index.json").read_text(encoding="utf-8"))
        files = {p.relative_to(ROOT / "samples").as_posix() for p in (ROOT / "samples").glob("*/*.json")}
        self.assertEqual(sorted(s["file"] for s in index), sorted(files))
        headings = re.findall(r"^#+ (.+)$", (ROOT / "spec.md").read_text(encoding="utf-8"), re.M)
        sections = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in headings}
        for sample in index:
            with self.subTest(sample["file"]):
                data = json.loads((ROOT / "samples" / sample["file"]).read_text(encoding="utf-8"))
                self.assertEqual(problems(data) == [], sample["valid"], problems(data))
                self.assertEqual(sample["file"].startswith("valid/"), sample["valid"])
                self.assertEqual([f"{w.split(': ')[0]}.{w.split(chr(39))[1]}" for w in warnings(data)],
                                 sample.get("unrecognised", []))
                self.assertIn(sample["spec"], sections)

    def test_examples_have_no_warnings(self):
        for path in sorted((ROOT / "examples").glob("*.json")):
            with self.subTest(path.name):
                self.assertEqual(warnings(json.loads(path.read_text(encoding="utf-8"))), [])

    def test_warnings(self):
        def rename(holder, old, new):
            holder[new] = holder.pop(old)

        ignored = "is not defined here, so apps will ignore it."
        cases = {
            "misspelt amount": (SOUP, lambda d: rename(d["supply"][0], "requiredQuantity", "requiredQuantitty"), [
                f"$.supply[0]: the field 'requiredQuantitty' {ignored} Did you mean 'requiredQuantity'?"]),
            "misspelt required field, which is also a problem": (SOUP, lambda d: rename(d, "recipeYield", "recipeYeild"), [
                f"$: the field 'recipeYeild' {ignored} Did you mean 'recipeYield'?"]),
            "unknown field, without looking inside it": (TAHINI, lambda d: d.update(review={"stars": 5}), [
                f"$: the field 'review' {ignored}"]),
            "inside an included recipe": (LUNCH, lambda d: d["itemListElement"][0].update(
                item={**copy.deepcopy(EMBEDDED_SOUP), "cooktime": "PT1M"}), [
                f"$.itemListElement[0].item: the field 'cooktime' {ignored}"]),
            "field of a section in a step": (SOUP, lambda d: d["recipeInstructions"][0].update(itemListElement=[]), [
                f"$.recipeInstructions[0]: the field 'itemListElement' {ignored}"]),
            "0.3 file with a drained weight": (CHICKPEAS, as_0_3, [
                f"$.supply[{i}].requiredQuantity: the field 'valueReference' {ignored}"
                for i, e in enumerate(CHICKPEAS["supply"]) if "valueReference" in e.get("requiredQuantity", {})]),
            "0.4 file, where nutrition is left open": (SOUP, lambda d: (identify_all(d), as_0_4(d)), []),
            "unknown type, which is only a problem": (SOUP, lambda d: d.update({"@type": "Food"}), []),
            "amount without a type, which is only a problem": (SOUP, lambda d: amount(d).pop("@type"), []),
        }
        for name, (base, change, expected) in cases.items():
            with self.subTest(name):
                data = copy.deepcopy(base)
                change(data)
                self.assertEqual(warnings(data), expected)
        for data in ([], None, 3, {}, {"@type": ["Recipe"]}, {"@type": "Recipe", "supply": {"a": 1}}):
            with self.subTest(data):
                self.assertEqual(warnings(data), [])

    def test_a_warning_does_not_fail_the_file(self):
        sample = ROOT / "samples" / "valid" / "misspelt-field.json"
        run = subprocess.run([sys.executable, ROOT / "check_food.py", sample], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(run.stdout.startswith("OK "))
        self.assertIn("Warning: $.supply[0]: the field 'requiredQuantitty'", run.stdout)

    def test_readme_example_is_the_soup_file(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        blocks = [b.split("```")[0] for b in readme.split("```json\n")[1:]]
        self.assertIn(SOUP, [json.loads(b) for b in blocks])


if __name__ == "__main__":
    unittest.main()
