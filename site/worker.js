// Runs the checker away from the page, so that the page still responds while it loads.
import { loadChecker } from "./checker.js";

const ready = fetch(new URL("checker/packages.zip", import.meta.url))
  .then((reply) => {
    if (!reply.ok) throw new Error(reply.status);
    return reply.arrayBuffer();
  })
  .then((packages) => loadChecker(packages));
ready.catch(() => postMessage({ failed: "load" }));

onmessage = async ({ data }) => {
  const check = await ready.catch(() => null);
  if (!check) return;
  try {
    postMessage({ report: check(data) });
  } catch {
    postMessage({ failed: "check" });
  }
};
