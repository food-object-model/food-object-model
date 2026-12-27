# Food Interchange Standard

A free, open standard for moving food data between apps, recipe creators, supermarkets and health platforms. "Food Interchange Standard" is a working name.

**Status: early draft (0.3).** The format will change before version 1.0, so expect to update any files you make with it. Feedback is welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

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

## What's here

- [spec.md](spec.md): the draft specification.
- [schema/food.schema.json](schema/food.schema.json): the JSON Schema.
- [examples/](examples): three recipes (one in French and English), a food, a meal and a shopping list.
- [check_food.py](check_food.py): checks files against the schema and the rules a schema cannot express.

## Check a file

```sh
pip install jsonschema
python3 check_food.py examples/*.json
```

## Licence

[Apache License 2.0](LICENSE). Anyone can use, implement and adapt the standard, including commercially.
