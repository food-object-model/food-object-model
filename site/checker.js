// Start Python (Pyodide) with the repository's own check_food.py. Used by the page's worker and by test.mjs.
import { loadPyodide } from "./checker/pyodide.mjs";

export async function loadChecker(packages, options) {
  const python = await loadPyodide(options);
  python.unpackArchive(packages, "zip", { extractDir: "/checker" });
  python.runPython("import sys; sys.path.insert(0, '/checker')");
  const explain = python.pyimport("explain");
  return (bytes) => {
    const content = python.toPy(bytes);
    const given = python.globals.get("bytes")(content);
    try {
      return JSON.parse(explain.report(given));
    } finally {
      given.destroy?.();
      content.destroy();
    }
  };
}
