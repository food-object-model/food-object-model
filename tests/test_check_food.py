import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from check_food import problems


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


def as_0_3(data):
    data["schemaVersion"] = "food-interchange/0.3"


def as_0_4(data):
    data["schemaVersion"] = "food-interchange/0.4"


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
            "version not released": (SOUP, lambda d: d.update(schemaVersion="foodfold/0.6")),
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
            "old name with the new number": (SOUP, lambda d: d.update(schemaVersion="food-interchange/0.5")),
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
            "unknown type": (SOUP, lambda d: d.update({"@type": "Food"})),
        }
        for name, (base, change) in cases.items():
            with self.subTest(name):
                self.check(base, change, False)

    def test_readme_example_is_the_soup_file(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        blocks = [b.split("```")[0] for b in readme.split("```json\n")[1:]]
        self.assertIn(SOUP, [json.loads(b) for b in blocks])


if __name__ == "__main__":
    unittest.main()
