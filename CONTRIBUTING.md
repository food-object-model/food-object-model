# Contributing

The standard is an early draft, so the most useful contributions are problems and gaps: a recipe, food or list that it cannot describe, a rule that is unclear, or a language or country it does not suit.

- **Report a problem or suggest a change** by opening an issue. Include an example of the food data you are trying to describe.
- **Open an issue before a large pull request**, so that the approach can be agreed first.
- **Keep changes together.** A change to the format updates `spec.md`, the schema, the checker, the examples and the tests.

Run the checks before opening a pull request:

```sh
pip install jsonschema
python3 check_food.py examples/*.json
python3 -m unittest discover tests
```

Contributions are accepted under the [Apache License 2.0](LICENSE).
