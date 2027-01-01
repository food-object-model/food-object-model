# Sample files for testing an app

These files show what is valid and what is not, so that you can test your own reader, writer or checker in any language. Each is as small as possible and shows one rule.

- [valid/](valid): files that an app should accept.
- [invalid/](invalid): files that break one rule each.
- [index.json](index.json): a list of every file, for your tests to loop over.

Each entry in the index has these fields:

| Field | Holds |
| --- | --- |
| `file` | The file's path inside this folder |
| `valid` | `true` if the file follows the standard, and `false` if it does not |
| `reason` | Why, in one or two sentences |
| `spec` | The section of [spec.md](../spec.md) that the rule belongs to |
| `unrecognised` | Only on some files: the paths of fields that the file's version does not define. The file is still valid, and a checker should only warn about them |

## Good to know

- Files whose names begin with a number, such as `0.4-`, use an earlier version. Skip them if your app reads only the current one.
- An app does not have to refuse an invalid file. It can read what it understands, as long as it does not guess the rest. A checker should report it.
- Error messages are not part of the standard, so yours can say something different.
- All the food codes and figures are invented. Do not use them as food data.
- A few rules, such as the barcode check digit, are in the schema or the checker but are not spelt out in the spec yet.
- Larger, more realistic files are in [examples/](../examples).

If you think a file is in the wrong folder, or a rule has no sample, please [open an issue](https://github.com/food-object-model/food-object-model/issues/new/choose).
