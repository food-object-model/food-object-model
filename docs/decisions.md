# Food Object Model: decisions to date

As of 1 January 2027

## Purpose and principles

The goal is a free, open standard for moving food data between apps, creators, supermarkets and health platforms. The idea matters more than any one app built on it.

- **Free to read and implement.** Nothing the standard depends on may cost money to access. Paid standards are excluded on principle.
- **Complementary, not competing.** Build alongside existing work, reuse its terms where they fit, and stay out of its scope. No formal partnership is required.
- **Language-agnostic by design.** Not tied to any one language or country.
- **No hurry.** Quality and adoption matter more than speed.
- **Separate from the app.** The app is one consumer of the standard among many, and a reference implementation of it.

## Scope: a family of modules

The standard is a family of modules under one umbrella name. Adopters can take up one module without the rest, which makes uptake easier.

| Module | Covers | Likely adopters |
| --- | --- | --- |
| Product | Barcoded items and manufacturer data | Manufacturers, retailers, food databases |
| Nutrition | Nutrient profiles, referenced by the other modules | Health apps, food databases |
| Recipe | Ingredients, quantities and steps | Recipe creators and sites |
| List | Shopping lists and basket hand-off to retailers | Supermarkets, list apps |
| Diary | What was eaten, for health apps to consume | Health and tracking apps |

Product data supplied by the manufacturer takes priority, with generic core foods (a standard carrot, onion or pepper) alongside.

## Naming

The name is **Food Object Model**, with a plain line beside it: "an open format for sharing foods, recipes and lists between apps". It was chosen on 1 January 2027 and first used in version 0.7. Versions 0.5 and 0.6 used the name Foodfold, and "Food Interchange Standard" was the working name before that.

A plain, technical name was chosen over an invented word, so that the name itself says what the standard is: a model for describing food. The name follows these rules:

- Write the name **in full**. The abbreviation FOM has other meanings.
- The umbrella name centres on **food**, not nutrition. Nutrition becomes one module within it.
- The standard gets its own name, separate from the app, so adopters don't see it as one vendor's format.
- In descriptions, prefer **"interchange"** over "exchange". "Food exchange" already means the exchange lists dietitians use for diabetes meal planning.
- Avoid the **"Open Food"** prefix, which Open Food Facts and the Open Food Network already use.
- Collisions only matter **within food, health or retail**, and as file extensions. Clashes in unrelated fields are acceptable.

Ruled out: FDX (Financial Data Exchange), OFX (Open Financial Exchange), PFF (Outlook's Personal Folder File), GFI (Good Food Institute, same domain).

Also considered: **Universal Food Interchange (UFI)**, which clashes with the [unique formula identifier](https://en.wikipedia.org/wiki/Unique_formula_identifier) printed on hazardous products in Europe, **Common Food Interchange (CFI)**, and **Food Data Interchange Format (FDIF)**, which is too close to the title of EN 16104, "Food data - Structure and interchange format".

## Format and technical approach

Documents are **JSON-LD**, validated with **JSON Schema**.

- **JSON-LD** (JSON for Linked Data) is still plain JSON, so developers who ignore linked data can treat it as ordinary JSON. It can also reference existing vocabularies, such as schema.org and the Data Food Consortium's terms, rather than redefining them.
- **JSON Schema** gives validation, and powers the conformance tests.
- **Multilingual values.** Every human-readable value (food names, recipe steps) carries a BCP 47 language tag (for example `en-GB`, `ja`), and one item can hold many translations.
- **International conventions.** Units, dates and numbers use international formats rather than English ones.
- **Versioned.** The spec is versioned, with worked examples and a conformance test suite anyone can run against their own implementation.
- **Translatable spec.** The spec document itself can be translated over time.

## Relationship to existing work

The **Data Food Consortium** is the closest existing work, and the standard should complement it. Its free, open standard makes food platforms interoperable, focusing on short supply chains and local producers. It is built on a semantic web ontology.

| Existing work | Relationship |
| --- | --- |
| [Data Food Consortium](https://github.com/datafoodconsortium/standard) | Complement it: reuse its terms where they overlap (Product, ordering), stay out of its scope, no formal partnership needed |
| schema.org Recipe | Reference it; recipe sites already publish it in JSON-LD |
| [FoodJSON](https://foodjson.org) | A similar open format for foods, recipes and diaries: see [How it compares](../README.md#how-it-compares) |
| GS1 | Owns barcodes and the product data supermarkets exchange; study before designing Product |
| Open Food Facts | Open food database; study its data model |
| HL7 FHIR | Healthcare interoperability standard with nutrition resources; study for Nutrition and Diary |
| EN 16104 | Excluded: a paid CEN standard (about £348), with modest uptake since 2012 |

The likely gap, and so the standard's real contribution, is the consumer side: Recipe, List, Diary and the hand-off to health apps.

## Repository

The standard lives in its **own versioned repository on GitHub**, separate from the app. GitHub is chosen because a standard succeeds by being found, forked and discussed by people you'll never meet, and that's where they already are.

The repository holds:

- the written spec
- JSON Schema definitions and JSON-LD contexts
- worked examples
- a conformance test suite

## Open questions

- [x] Choose the name: Food Object Model
- [x] Check the name for trademarks and web domains: on 1 January 2027, a search of the UK, EU and US registers found no close live trademark, and a web domain was registered. This was not a legal opinion
- [ ] Read the Data Food Consortium standard: what it models and where it stops
- [ ] Decide how the standard covers supermarkets, given the Data Food Consortium's focus on local producers
- [x] Choose licences for the spec and the code: Apache License 2.0 for everything
- [x] Decide how the standard is governed and how changes are proposed: see [CONTRIBUTING.md](../CONTRIBUTING.md#who-decides)

## Sources

- [Data Food Consortium standard (GitHub)](https://github.com/datafoodconsortium/standard)
- [Data Food Consortium (FAO AgriTech Observatory)](https://agritechobservatory.review.fao.org/ru/data-food-consortium)
- [EN 16104 (DIN Media)](https://www.dinmedia.de/en/standard/din-en-16104/154349426)
- [Food exchange system (Encyclopedia.com)](https://www.encyclopedia.com/food/news-wires-white-papers-and-books/exchange-system)
