# Open questions for version 1.0

The Food Object Model is a draft, and these questions need answers before version 1.0. Each could change the rules, so views from people who might use the format will help to settle them.

You do not need to answer them all. One answer with a real example is very useful, and so is a problem that is not listed here. **[Open an issue](https://github.com/food-object-model/food-object-model/issues/new/choose) to reply.**

## 1. Should a recipe need a method?

**Today:** `recipeInstructions` is required, so a recipe that is only a list of ingredients is not valid.

**Why it matters:** some recipes have no written steps, such as a smoothie, or a page whose method is a video. An app cannot share one without making up a step.

## 2. Which food databases should count?

**Today:** a food code can come only from `cofid` (UK), `fdc` (US) or `foodon` (international). Codes from any other database, such as Ciqual in France, are refused.

**Why it matters:** nutrition for a recipe needs a code or barcode for every ingredient, so people in most countries would have to match their foods to a British or American database. The list could grow, or the format could accept any database that is named clearly.

## 3. How should a trace of a nutrient be recorded?

**Today:** a nutrient's value is a number, and a nutrient that is left out is not known. There is no way to say "trace".

**Why it matters:** food databases often say that a food has a trace of something. Writing zero is wrong, and leaving it out loses what is known.

## 4. Should a recipe have more than one photo, author or category?

**Today:** `image`, `author`, `recipeCategory` and `recipeCuisine` each hold one value.

**Why it matters:** schema.org allows several of each, and recipe sites can publish them. An app has to drop the extra ones to write a valid file.

## 5. How should an optional ingredient be marked?

**Today:** the ingredient line can say "optional", but the data cannot.

**Why it matters:** a shopping list or a nutrition total made from the recipe cannot tell which ingredients can be left out.

## 6. Should codes be kept apart from words in linked data?

**Today:** the file's language applies to all plain text. Software that reads the files as JSON-LD therefore labels codes such as `tbsp`, `GRM` and the version number as English or French words, for example. Apps that read the files as ordinary JSON are not affected.

**Why it matters:** the same code in a French file and an English file looks like two different values to that software. Fixing it would probably mean changing the `@context` at the top of every file.

## Something else?

These are the gaps found so far. The most useful feedback may be about something that is not here: a food, recipe or list that the format cannot describe, or a rule that does not suit your language or country.

Some features are already planned for later: see [Left for later versions](../spec.md#left-for-later-versions).
