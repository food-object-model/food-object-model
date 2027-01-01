// Check that the website's checker gives the same answers as check_food.py. Usage: node site/test.mjs (after site/build.py)
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { loadChecker } from "../_site/checker.js";

const root = join(import.meta.dirname, "..");
const files = ["examples", "samples/valid", "samples/invalid"].flatMap((folder) =>
  readdirSync(join(root, folder)).filter((name) => name.endsWith(".json")).map((name) => join(folder, name)));
const expected = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
from check_food import problems, warnings
print(json.dumps([[problems(d), warnings(d)] for d in (json.load(open(f, encoding="utf-8")) for f in sys.argv[1:])]))`, ...files],
{ cwd: root, encoding: "utf8" }));

const check = await loadChecker(new Uint8Array(readFileSync(join(root, "_site/checker/packages.zip"))));
let different = 0;
files.forEach((file, i) => {
  const { problems, warnings } = check(new Uint8Array(readFileSync(join(root, file))));
  const actual = JSON.stringify([problems.map((p) => p.raw), warnings.map((w) => w.raw)]);
  if (actual !== JSON.stringify(expected[i])) {
    different += 1;
    console.error(`${file}\n  website:       ${actual}\n  check_food.py: ${JSON.stringify(expected[i])}`);
  }
});
console.log(`${files.length - different} of ${files.length} files get the same answers.`);
process.exit(different ? 1 : 0);
