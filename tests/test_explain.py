import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "site")]
import check_food
import explain

SAMPLES = json.loads((ROOT / "samples/index.json").read_text(encoding="utf-8"))
SOUP = (ROOT / "examples/tomato-soup.recipe.json").read_text(encoding="utf-8")


def report(text):
    return json.loads(explain.report(text.encode()))


class Explain(unittest.TestCase):
    def test_says_the_same_as_the_checker(self):
        files = [ROOT / "samples" / s["file"] for s in SAMPLES] + sorted((ROOT / "examples").glob("*.json"))
        for path in files:
            with self.subTest(path.name):
                data = json.loads(path.read_text(encoding="utf-8"))
                result = json.loads(explain.report(path.read_bytes()))
                self.assertEqual([p["raw"] for p in result["problems"]], check_food.problems(data))
                self.assertEqual([w["raw"] for w in result["warnings"]], check_food.warnings(data))

    def test_every_sample_problem_has_an_explanation(self):
        for sample in SAMPLES:
            with self.subTest(sample["file"]):
                for problem in json.loads(explain.report((ROOT / "samples" / sample["file"]).read_bytes()))["problems"]:
                    self.assertNotEqual(problem["text"], explain.FALLBACK)

    def test_says_where(self):
        result = report(SOUP.replace('"unitText": "tbsp"', '"unitText": "cup"'))
        self.assertEqual(result["problems"][0]["where"], "Ingredient 1, olive oil")
        self.assertIn("“cup”", result["problems"][0]["text"])
        result = report(SOUP.replace('"unitText": "tbsp"', '"unitText": "Cup"'))
        self.assertEqual(result["problems"][0]["where"], "Ingredient 1, olive oil")

    def test_files_that_are_not_json(self):
        for text, words in {
            "": "nothing in this file",
            "Here is your recipe:\n" + SOUP: "from the first {",
            SOUP + "\nEnjoy!": "after the end",
            SOUP[:-20]: "goes wrong|stops before",
            SOUP.replace('"name"', "“name”", 1): "curly",
            SOUP.replace(",", "", 1): "missing comma",
        }.items():
            with self.subTest(words):
                result = report(text)
                self.assertEqual(len(result["problems"]), 1)
                self.assertRegex(result["problems"][0]["text"], words)
        self.assertIn("UTF-8", json.loads(explain.report("é".encode("latin-1")))["problems"][0]["text"])

    def test_things_that_are_not_objects(self):
        for text in ("[]", "1", '"soup"', "null", '{"@type": [], "schemaVersion": {}}'):
            with self.subTest(text):
                self.assertEqual([p["raw"] for p in report(text)["problems"]], check_food.problems(json.loads(text)))


if __name__ == "__main__":
    unittest.main()
