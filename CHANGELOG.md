# Changelog

Any change to what a valid file can contain, or to what a field means, gets a new version number.

## 0.7 (1 January 2027)

- **New name: Food Object Model.** It replaces Foodfold. `schemaVersion` is now `food-object-model/0.7`, where 0.5 and 0.6 began with `foodfold/`. Nothing else has changed.

**Older files:** files marked `foodfold/0.6`, `foodfold/0.5`, `food-interchange/0.4` or `food-interchange/0.3` are still valid, and the checker still checks each against the rules of its own version. To move a 0.6 file to 0.7, set `schemaVersion` to `food-object-model/0.7`.

Added since, with no change to the rules: the checker warns about fields that a version does not define, and [samples/](samples) has files that should pass or fail.

## 0.6 (1 January 2027)

- **Added the weight of one item or serving.** A food can say what one of it weighs in `hasMeasurement`, so that an app can turn 2 onions into grams. Each weight is for the part that is eaten, and must name its source. See [The weight of one item or serving](spec.md#the-weight-of-one-item-or-serving).
- **Separated "to taste" from "amount not known".** "To taste" is now an amount with the `unitText` `to taste` and no number. An entry with no `requiredQuantity` now means only that the amount is not known. See [To taste, and not known](spec.md#to-taste-and-not-known).
- A recipe cannot include nutrition while the amount of any ingredient is not known.

**Older files:** files marked `foodfold/0.5`, `food-interchange/0.4` or `food-interchange/0.3` are still valid, and the checker still checks each against the rules of its own version. In those versions an entry with no `requiredQuantity` can mean either "to taste" or "not known". To move a 0.5 file to 0.6, set `schemaVersion` to `foodfold/0.6`, and mark an entry `to taste` if its ingredient line says so. If any amount is still not known, remove the recipe's `nutrition`.

## 0.5 (1 January 2027)

- **New name: Foodfold.** It replaces the working name, Food Interchange Standard. `schemaVersion` is now `foodfold/0.5`, where earlier versions began with `food-interchange/`.
- **Defined a recipe's nutrition.** The figures are for one serving, and each field has a fixed unit, such as `"calories": "320 kcal"`. At least one figure is required. Earlier versions allowed `nutrition` but did not say what goes in it. See [Nutrition of a recipe](spec.md#nutrition-of-a-recipe).
- **No other units of weight or volume in `unitText`.** Fluid ounces, quarts, gallons, centilitres and decilitres are now converted too, and so is any unit in capitals or tagged with a language. `tsp`, `tbsp` and `serving` are written exactly like that.
- **Words that change the food stay in its name.** If an ingredient line says fresh, dried or tinned, the food's `name` says so too. The checker cannot test this.
- The spec now lists the units a food's nutrients can use. The schema already had them, so this changes no rule.

**Older files:** files marked `food-interchange/0.4` or `food-interchange/0.3` are still valid, and the checker still checks each against the rules of its own version. To move a 0.4 file to 0.5, set `schemaVersion` to `foodfold/0.5`, convert any units listed above, and rewrite or remove the recipe's `nutrition`.

The checker also no longer stops with an error on a field that the standard does not define, or on a linked recipe with a damaged `supply`. That applies to every version.

## 0.4 (31 December 2026)

- **Added the drained weight of tinned foods.** When liquid is drained off before use, `valueReference` inside `requiredQuantity` can hold the drained weight, or say that it is not known. See [Drained weight](spec.md#drained-weight).
- The drained weight must be less than the total weight.
- Nutrition uses the drained weight, so a recipe cannot include nutrition while a drained weight is unknown.

**Older files:** files marked `food-interchange/0.3` are still valid, and the checker still checks them against the rules of 0.3. To use a drained weight, set `schemaVersion` to `food-interchange/0.4`.

The drained weight was first added to 0.3 on 27 December 2026 without a new number. That has been undone, so 0.3 has no drained weight. A 0.3 file that contains one is still valid, but the drained weight is ignored, like any field that 0.3 does not define.

## 0.3 (27 December 2026)

- The first draft in this repository: foods, amounts, recipes, lists, languages and nutrition. Its text is the [spec.md of that date](https://github.com/food-object-model/food-object-model/blob/4bbec53/spec.md), and its schema is [schema/food-0.3.schema.json](schema/food-0.3.schema.json).
