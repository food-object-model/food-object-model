# Contributing

The standard is an early draft, so the most useful contributions are problems and gaps: a recipe, food or list that it cannot describe, a rule that is unclear, or a language or country it does not suit.

- **Report a problem or suggest a change** by opening an issue. Include an example of the food data you are trying to describe.
- **Answer an open question.** [Open questions for version 1.0](docs/open-questions.md) lists the rules that are not settled yet.
- **Open an issue before a large pull request**, so that the approach can be agreed first.
- **Keep changes together.** A change to the format updates `spec.md`, the schema, the checker, the examples, the [samples](samples) and the tests.

## Who decides

For now, the founder of the standard, who runs the GitHub organisation that holds this repository, decides what goes into the standard. This will be looked at again before version 1.0, or sooner if other people and organisations come to depend on the format.

1. **Propose.** Open an issue that says what the format cannot do today, with an example.
2. **Discuss.** Anyone can comment. The founder accepts or declines the proposal in the issue, and gives the reason.
3. **Change.** An accepted proposal becomes a pull request. Any change to what a valid file can contain, or to what a field means, gets a new version number and an entry in [CHANGELOG.md](CHANGELOG.md).
4. **Keep.** The rules of a released version never change.

## Run the checks

Run the checks before opening a pull request:

```sh
pip install jsonschema
python3 check_food.py examples/*.json
python3 -m unittest discover tests
```

Contributions are accepted under the [Apache License 2.0](LICENSE).
