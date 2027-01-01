# Food Object Model: draft 0.7

An open format for sharing foods, recipes and lists between apps.

1 January 2027

The standard describes any food, and wraps it in an entry that says how much of it. Recipes, meals and shopping lists are all collections of those entries, and a recipe is itself a food, so it can sit inside another entry.

## The building blocks

| Block | What it is | Written as |
| --- | --- | --- |
| Food | A carrot, a branded jar of tahini, anything you can eat or cook with | `Product` |
| Entry | An amount of one food | `HowToSupply`, with `requiredQuantity` and `item` |
| Recipe | A food made from a collection of entries, plus a method | `Recipe`, with its entries in `supply` |
| List | Any other collection of entries, such as a meal or a shopping list | `ItemList`, with its entries in `itemListElement` |

An entry has the same shape wherever it appears. This one is a serving of soup, where the food is a recipe:

```json
{
  "@type": "HowToSupply",
  "requiredQuantity": { "@type": "QuantitativeValue", "value": 1, "unitText": "serving" },
  "item": {
    "@type": "Recipe",
    "@id": "https://example.com/recipes/tomato-soup",
    "name": "Simple tomato soup"
  }
}
```

All of these are [existing schema.org terms](https://raw.githubusercontent.com/schemaorg/schemaorg/main/data/schema.ttl). `HowToSupply` is an awkward name for something on a shopping list, but it is the schema.org list entry that carries a quantity, and using it avoids inventing a vocabulary.

A file holds one food, recipe or list. It starts with a `@context` that gives the vocabulary and the [language](#languages), and `schemaVersion` set to `food-object-model/0.7`.

## Languages

Every file states its language, as a [BCP 47](https://www.rfc-editor.org/info/bcp47) tag such as `en-GB`, `fr` or `ja`. All plain text in the file is in that language.

```json
"@context": ["https://schema.org", { "@language": "en-GB" }]
```

Text in another language, or in several, is written as tagged values:

```json
"name": [
  { "@value": "tahini", "@language": "en-GB" },
  { "@value": "tahin", "@language": "fr" },
  { "@value": "タヒニ", "@language": "ja" }
]
```

- A set of translations has one text per language, and includes the file's own language.
- Translations are allowed for names, descriptions, preparations, steps, categories, equipment and unit words such as `clove`.
- `recipeIngredient` stays in the file's language. A translated ingredient line goes in the `name` of the matching entry.
- `tsp`, `tbsp`, `serving`, `to taste` and the unit codes are codes, so they are never translated. An app shows its own word for them.
- Names of people and brands are not translated.
- A recipe or food included inside another file can state a different language with its own `@context`, such as `{ "@language": "fr" }`.
- An app shows the reader's language if it is there, and otherwise the file's own.
- A file in one language should use plain text, because simple recipe apps may not understand tagged values.

## Identifying a food

Every food has a `name`. The more precisely it is identified, the more an app can do with it.

| Identified by | Field | What it allows |
| --- | --- | --- |
| Barcode | `gtin14`, padded to 14 digits | One exact product |
| Food database code | `identifier`, with `cofid`, `fdc` or `foodon` | One generic food, such as raw carrot |
| Brand and name | `brand` and `name` | A likely match, for the user to confirm |
| Name only | `name` | A search |

A food code goes in `identifier`, which is a list because a food can have a code in more than one database. `propertyID` says which database, and `value` is the code as text. The code here is invented:

```json
{
  "@type": "Product",
  "name": "carrot, raw",
  "identifier": [
    { "@type": "PropertyValue", "propertyID": "fdc", "value": "0000000" }
  ]
}
```

| `propertyID` | Database |
| --- | --- |
| `cofid` | McCance and Widdowson's Composition of Foods Integrated Dataset, from the UK |
| `fdc` | FoodData Central, from the US Department of Agriculture |
| `foodon` | FoodOn, an international food ontology |

A recipe is identified by its web address in `@id`. Inside another entry, it is either included whole or given as a name and address.

## Nutrition of a food

A food can carry its nutrients in `additionalProperty`. Each value has an [INFOODS](https://www.fao.org/infoods/infoods/standards-guidelines/food-component-identifiers-tagnames/en/) code, is given per 100 g or 100 ml, and must name its source.

```json
{
  "@type": "PropertyValue",
  "propertyID": "infoods:FAT",
  "name": "Fat",
  "value": 5,
  "unitCode": "GRM",
  "valueReference": { "@type": "QuantitativeValue", "value": 100, "unitCode": "GRM" },
  "subjectOf": { "@type": "CreativeWork", "name": "Manufacturer label", "datePublished": "2026-12-01" }
}
```

The value is a number, and `unitCode` is one of these:

| Code | Unit |
| --- | --- |
| `KJO` | Kilojoules |
| `E14` | Kilocalories |
| `GRM` | Grams |
| `MGM` | Milligrams |
| `MC` | Micrograms |

## The weight of one item or serving

A food can say how much one of it weighs, in `hasMeasurement`. An app can then turn 2 onions, or 1 serving, into grams. The figure here is invented:

```json
{
  "@type": "Product",
  "name": "onion",
  "hasMeasurement": [
    {
      "@type": "QuantitativeValue",
      "value": 150,
      "unitCode": "GRM",
      "valueReference": { "@type": "QuantitativeValue", "value": 1 },
      "subjectOf": { "@type": "CreativeWork", "name": "Example food table" }
    }
  ]
}
```

- `valueReference` says what the weight is for. Its `value` is always 1. With no `unitText` it means one whole item, and with one it means one of that unit, such as `serving`, `clove`, `slice` or `tbsp`.
- `unitCode` is `GRM`, or `MLT` for a liquid measured by volume, such as a 200 ml serving of juice.
- It is the weight of the part that is eaten, without peel, stones or packaging, because nutrition figures are for that part.
- It must name its source in `subjectOf`, as nutrients do. That can be a label, a food database, or the recipe itself if it says "2 onions (about 300 g)". Never estimate a weight.
- A food can have several weights, but only one for each unit.
- The weight applies to an amount with the same unit, so write the unit in the same way in both places. The amount stays as the recipe gives it: 2 onions are still 2, and not 300 `GRM`.
- If an amount has no matching weight, an app can use its own data, or treat the weight as not known.

This is for a `Product`. A serving of a recipe is the whole recipe divided by the servings in `recipeYield`, and its weight can go in [`servingSize`](#nutrition-of-a-recipe).

## Nutrition of a recipe

A recipe's nutrition is always calculated from its foods. It can be included only when every ingredient has a barcode or food code, or is a linked recipe.

It goes in `nutrition`, and every figure is for one serving: the total for all the ingredients, divided by the number of servings in `recipeYield`. The figures here are invented:

```json
"nutrition": {
  "@type": "NutritionInformation",
  "servingSize": "350 g",
  "calories": "320 kcal",
  "fatContent": "12.5 g",
  "proteinContent": "14 g",
  "sodiumContent": "480 mg"
}
```

| Field | Written as |
| --- | --- |
| `calories` | Kilocalories, such as `320 kcal` |
| `fatContent`, `saturatedFatContent`, `unsaturatedFatContent`, `transFatContent`, `carbohydrateContent`, `sugarContent`, `fiberContent`, `proteinContent` | Grams, such as `12.5 g` |
| `sodiumContent`, `cholesterolContent` | Milligrams, such as `480 mg` |
| `servingSize` | Optional: how much one serving weighs or measures, such as `350 g` or `250 ml` |

- Each value is text: a number with a full stop for any decimals, one space, then the unit. schema.org defines these fields as text, unlike the amounts elsewhere in a file.
- Include at least one figure. Leave out any that is not known, because a missing figure means unknown and not zero.
- `servingSize` does not change what the figures are for. They are for one serving, never per 100 g.
- An ingredient to taste is not counted. If a recipe has salt to taste, leave out `sodiumContent`.
- A recipe cannot include nutrition while the amount of any ingredient is not known.

## Amounts

- `value` is a number. A range uses `minValue` and `maxValue`.
- Metric amounts use `unitCode`: `GRM`, `KGM`, `MLT` or `LTR`.
- Other amounts use `unitText`: `tsp` (5 ml), `tbsp` (15 ml), `serving`, or a word such as `clove` or `slice`. The first three, and `to taste`, are written exactly like that, in small letters. An amount never has both `unitCode` and `unitText`.
- A whole item, such as 2 onions, has only a `value`.
- An amount left to the cook has the `unitText` `to taste` and no number. An amount that is not known has no `requiredQuantity` (see below).
- `unitText` never holds any other unit of weight or volume, however it is spelled or capitalised. Cups, ounces, fluid ounces, pounds, pints, quarts and gallons are converted to metric, because several of them differ between countries. Metric units without a code are converted to one that has one, so 2 dl is 200 `MLT`.
- Tins and packs of a known size give their total weight: two 400 g tins are 800 `GRM`.
- If liquid is drained off before use, as with tinned beans, the amount is still the total weight, and `valueReference` gives the drained weight (see below).
- Preparation, such as `finely chopped`, goes in the entry's `description`, because it describes this use of the food and not the food itself.
- Words that change which food it is stay in the food's `name`, such as fresh, dried, tinned, frozen, smoked or ground. `fresh parsley` and `dried parsley` are different foods, with different weights and nutrition. If the ingredient line has such a word, the `name` has it too.

### To taste, and not known

These are different, so they are written differently:

| The recipe says | It means | Written as |
| --- | --- | --- |
| Salt, to taste | The cook decides how much | `"requiredQuantity": { "@type": "QuantitativeValue", "unitText": "to taste" }` |
| Bay leaves | There is an amount, but the recipe does not give it | No `requiredQuantity` |

- Use `to taste` for any amount left to the cook or the person eating, such as chillies to serve.
- `to taste` is a code, so it is the same in every language. An app shows its own words for it.
- It has no `value`, `minValue`, `maxValue` or `valueReference`, and it does not change with the number of servings.
- An app can ask the user for an amount that is not known. It should never treat one as zero.

### Drained weight

A 400 g tin of chickpeas holds about 240 g of chickpeas. The total weight is what a shopper buys, and the drained weight is what goes in the dish, so an amount can hold both:

```json
"requiredQuantity": {
  "@type": "QuantitativeValue",
  "value": 400,
  "unitCode": "GRM",
  "valueReference": { "@type": "PropertyValue", "propertyID": "drainedWeight", "value": 240, "unitCode": "GRM" }
}
```

- The drained weight is for the whole amount, so two of these tins are 800 `GRM` with a drained weight of 480 `GRM`.
- Take the drained weight from the label. If it is not known, leave out its `value` and `unitCode`, and never guess. What is left still says that the liquid is drained off.
- Without a `valueReference`, the whole amount is used, as with chopped tomatoes.
- Shopping lists use the total weight. Nutrition uses the drained weight, so a recipe cannot include nutrition while a drained weight is unknown.
- An app that changes the number of servings scales both weights.

## Recipe fields

| Field | Required | Holds |
| --- | --- | --- |
| `name` | Yes | The recipe's name |
| `recipeYield` | Yes | A list: the number of servings as digits in quotes, then an optional description such as `12 muffins` |
| `recipeIngredient` | Yes | Ingredient lines as a person would read them, which existing recipe apps look for |
| `supply` | Yes | The same ingredients as entries, in the same order |
| `recipeInstructions` | Yes | Steps (`HowToStep`), optionally grouped into named parts (`HowToSection`) |
| `author`, `description`, `recipeCategory`, `recipeCuisine` | No | Credit and descriptive text |
| `prepTime`, `cookTime`, `totalTime` | No | Durations such as `PT25M` |
| `dateCreated`, `dateModified` | No | Dates such as `2026-12-27` |
| `isBasedOn`, `image` | No | Web addresses of the original recipe and a photo |
| `tool` | No | List of equipment names |
| `nutrition` | No | Figures for one serving: see [Nutrition of a recipe](#nutrition-of-a-recipe) |

## Rules for writers and readers

**Writers** (people, apps and AI assistants)

- Never guess a barcode, a food code or a nutrition figure. A plain name is enough.
- Do not claim that a food is safe for an allergy.
- Credit the source when a recipe is adapted, and write the method in your own words.

**Readers** (apps that open a file)

- Ignore fields they do not recognise, so later versions can add to the format.
- Ask the user to confirm any uncertain food match.
- Accept ordinary schema.org recipes with no `supply`, and treat their ingredients as text still to be interpreted.

## Checking a file

The seven example files (four recipes, a food, a meal and a shopping list) pass the checker, `check_food.py`, which uses the schema in `schema/food.schema.json`. Run it with `python3 check_food.py examples/*.json`.

The checker also accepts files marked `foodfold/0.6`, `foodfold/0.5`, `food-interchange/0.4` or `food-interchange/0.3`, and checks each against the rules of its own version. Versions 0.5 and 0.6 used the name Foodfold, and versions 0.3 and 0.4 used the working name, Food Interchange Standard. [CHANGELOG.md](CHANGELOG.md) lists what changed in each version.

## Left for later versions

- Diary entries: who ate a list or entry, and when
- Marking ingredients as optional, or as belonging to one part of the dish, in the data as well as the text
- Linking each step to the ingredients it uses
