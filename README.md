# Food Object Model

**An open format for sharing foods, recipes and lists between apps.**

The Food Object Model is a free standard for moving food data between apps, recipe creators, supermarkets and health platforms. It was called Foodfold in versions 0.5 and 0.6, and the Food Interchange Standard before that.

**Website:** [foodobjectmodel.org](https://foodobjectmodel.org/)

**Status: early draft (0.7).** The format will change before version 1.0, so expect to update any files you make with it. Feedback is welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

## How it works

The standard describes any food, and wraps it in an entry that says how much of it. Recipes, meals and shopping lists are all collections of those entries. This one is 500 g of tomatoes:

```json
{
  "@type": "HowToSupply",
  "requiredQuantity": { "@type": "QuantitativeValue", "value": 500, "unitCode": "GRM" },
  "description": "chopped",
  "item": { "@type": "Product", "name": "tomato" }
}
```

- **Built on schema.org.** Files are JSON-LD and use existing schema.org terms.
- **Any language.** Every file states its language, and text can carry translations.
- **No guessed nutrition.** Nutrient values name their source, and a recipe's nutrition is calculated from its foods.

The plan is a family of modules that can be adopted separately: Product, Nutrition, Recipe, List and Diary. Diary is not drafted yet. The reasons behind the design are in [docs/decisions.md](docs/decisions.md).

## How it compares

Several open formats describe food and recipes. This is what each is for and what it covered on 1 January 2027:

| Format | What it is for | What it covers |
| --- | --- | --- |
| Food Object Model (draft 0.7) | Moving foods, recipes and lists between apps | Foods, recipes, meals and shopping lists, written in schema.org terms. Amounts as data, total and drained weights, and translated names and recipe steps |
| [FoodJSON](https://foodjson.org) (draft 0.3) | Exchanging foods, recipes and eating events between nutrition apps and people | Foods, recipes, and a diary of what was eaten or planned, in its own terms with an export to schema.org. Nutrients for each ingredient, allergens, optional ingredients and translated names |
| [schema.org Recipe](https://schema.org/Recipe) | Describing recipes on web pages | Ingredients as lines of text, a method, times, servings and nutrition for one serving |
| [Cooklang](https://cooklang.org) | Writing recipes as plain text that people and software can both read | Ingredients, amounts, equipment and timers, marked within the text of the method |

If something here is wrong or out of date, please open an issue.

## Write a recipe file

This section is enough for a person, an app or an AI assistant to write a valid recipe. [spec.md](spec.md) has the full rules, including foods, meals, shopping lists and translations.

Every new file says `"schemaVersion": "food-object-model/0.7"`. Older files say `foodfold/` or `food-interchange/` instead. They are still valid, but do not use those names in a new file.

A complete recipe looks like this:

```json
{
  "@context": [
    "https://schema.org",
    { "@language": "en-GB" }
  ],
  "@type": "Recipe",
  "schemaVersion": "food-object-model/0.7",
  "name": "Simple tomato soup",
  "author": {
    "@type": "Person",
    "name": "Example Cook"
  },
  "recipeYield": [
    "4"
  ],
  "prepTime": "PT10M",
  "cookTime": "PT25M",
  "recipeIngredient": [
    "1 tbsp olive oil",
    "2 onions, finely chopped",
    "2 x 400 g tins chopped tomatoes",
    "500 ml vegetable stock",
    "Salt, to taste"
  ],
  "supply": [
    {"@type": "HowToSupply", "requiredQuantity": {"@type": "QuantitativeValue", "value": 1, "unitText": "tbsp"}, "item": {"@type": "Product", "name": "olive oil"}},
    {"@type": "HowToSupply", "requiredQuantity": {"@type": "QuantitativeValue", "value": 2}, "description": "finely chopped", "item": {"@type": "Product", "name": "onion"}},
    {"@type": "HowToSupply", "requiredQuantity": {"@type": "QuantitativeValue", "value": 800, "unitCode": "GRM"}, "item": {"@type": "Product", "name": "chopped tomatoes, tinned"}},
    {"@type": "HowToSupply", "requiredQuantity": {"@type": "QuantitativeValue", "value": 500, "unitCode": "MLT"}, "item": {"@type": "Product", "name": "vegetable stock"}},
    {"@type": "HowToSupply", "requiredQuantity": {"@type": "QuantitativeValue", "unitText": "to taste"}, "item": {"@type": "Product", "name": "salt"}}
  ],
  "recipeInstructions": [
    {
      "@type": "HowToStep",
      "text": "Heat the oil in a large pan and cook the onions gently for 10 minutes, until soft."
    },
    {
      "@type": "HowToStep",
      "text": "Add the tomatoes and stock, bring to the boil, then simmer for 15 minutes."
    },
    {
      "@type": "HowToStep",
      "text": "Blend until smooth and season with salt to taste."
    }
  ]
}
```

1. Always include `@context`, `@type`, `schemaVersion`, `name`, `recipeYield`, `recipeIngredient`, `supply` and `recipeInstructions`. Copy `@type` and `schemaVersion` exactly.
2. Set `@language` to the language the recipe is written in, such as `en-GB` or `fr`.
3. `recipeYield` is a list. Its first entry is the number of servings, as digits in quotes.
4. `recipeIngredient` is the ingredient list as a person would read it. `supply` is the same list as data, with the same number of entries in the same order.
5. In each `supply` entry, `item` names only the food. Keep words that change which food it is, such as fresh, dried, tinned, frozen, smoked or ground: `fresh parsley`, not `parsley`. Preparation done while cooking, such as `finely chopped`, goes in `description`, and the amount goes in `requiredQuantity`. For "to taste", "to serve" and other amounts left to the cook, write `"requiredQuantity": { "@type": "QuantitativeValue", "unitText": "to taste" }`, with no `value`, and do not repeat it in `description`. Leave out `requiredQuantity` only when the amount is not known, and ask for the amount if you can.
6. `value` is a number, such as `0.5`. A range uses `minValue` and `maxValue` instead.
7. Grams, kilograms, millilitres and litres use `unitCode`: `GRM`, `KGM`, `MLT` or `LTR`. Other units use `unitText`: `tsp`, `tbsp`, or a singular word such as `clove`. Never use both. Whole items, such as 2 onions, have only a `value`. If the recipe or a real source gives the weight of one item, keep the count and add `"hasMeasurement": [{ "@type": "QuantitativeValue", "value": 150, "unitCode": "GRM", "valueReference": { "@type": "QuantitativeValue", "value": 1 }, "subjectOf": { "@type": "CreativeWork", "name": "Name of the source" } }]` inside `item`. [spec.md](spec.md#the-weight-of-one-item-or-serving) has the details. Never estimate a weight.
8. Convert cups, ounces, fluid ounces, pounds, pints, quarts and any other unit of weight or volume to grams or millilitres. Give the total weight of tins and packs. If the liquid is drained off, as with tinned beans, add `"valueReference": { "@type": "PropertyValue", "propertyID": "drainedWeight", "value": 240, "unitCode": "GRM" }` inside `requiredQuantity`, with the drained weight from the label. If that weight is not known, leave out its `value` and `unitCode`.
9. Times are written like `PT25M` or `PT1H30M`. Leave out a time that is not known.
10. Never guess. Include `nutrition` only when it is calculated from identified foods, as [spec.md](spec.md#nutrition-of-a-recipe) describes. Its figures are for one serving. Leave out barcodes and food codes unless a real source gives them, and ask for the number of servings if it is missing. Never claim that a recipe is safe for an allergy.

Save the file as `name-of-recipe.recipe.json`.

## What's here

- [spec.md](spec.md): the draft specification.
- [CHANGELOG.md](CHANGELOG.md): what changed in each version, and whether older files are still valid.
- [schema/food.schema.json](schema/food.schema.json): the JSON Schema for 0.7. Earlier versions are in [schema/food-0.6.schema.json](schema/food-0.6.schema.json), [schema/food-0.5.schema.json](schema/food-0.5.schema.json), [schema/food-0.4.schema.json](schema/food-0.4.schema.json) and [schema/food-0.3.schema.json](schema/food-0.3.schema.json).
- [examples/](examples): four recipes (one in French and English), a food, a meal and a shopping list.
- [samples/](samples): small files that should pass or fail, with the reason for each, for testing your own app in any language.
- [check_food.py](check_food.py): checks files against the schema and the rules a schema cannot express.
- [site/](site): the website, which is built from the files above.
- [docs/open-questions.md](docs/open-questions.md): what needs settling before version 1.0. Your views are welcome.

## Check a file

[Check a file on the website](https://foodobjectmodel.org/check.html), where it never leaves your device, or run the checker yourself:

```sh
pip install jsonschema
python3 check_food.py examples/*.json
```

Each file is checked against the rules of the version in its `schemaVersion`, which can be 0.3, 0.4, 0.5, 0.6 or 0.7.

The checker also warns about any field that the version does not define, because a misspelt field name would otherwise go unnoticed. The file still passes, since files are allowed to carry other fields.

[spec.md](spec.md) defines the standard. If the checker disagrees with it, the spec is right.

## Licence

[Apache License 2.0](LICENSE). Anyone can use, implement and adapt the standard, including commercially.
