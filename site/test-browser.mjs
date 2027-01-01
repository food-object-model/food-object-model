// Check the built site in a real browser: accessibility, keyboard use, the checker page, and Lighthouse.
// Usage: node site/test-browser.mjs (after site/build.py, and npm ci in site)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import lighthouse, { desktopConfig } from "lighthouse";
import { chromium } from "playwright";
import { serve } from "./serve.mjs";

const axe = readFileSync(createRequire(import.meta.url).resolve("axe-core/axe.min.js"), "utf8");
const debugPort = 9333;
const server = await serve(0);
const site = `http://localhost:${server.address().port}/`;
const browser = await chromium.launch({ args: [`--remote-debugging-port=${debugPort}`] });
const pages = ["index.html", "rules.html", "check.html"];

/** Fail on anything that axe finds against WCAG 2.2 AA or its own best practice, and on sideways scrolling. */
async function accessible(page, name) {
  await page.evaluate(axe);
  const { violations } = await page.evaluate(() => window.axe.run({
    runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] }));
  assert.deepEqual(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`), [], name);
  const extra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  assert.ok(extra <= 0, `${name} scrolls sideways by ${extra} pixels`);
}

/** Press Tab until something with this text has the focus. */
async function tabTo(page, text) {
  for (let i = 0; i < 60; i += 1) {
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => {
      const e = document.activeElement;
      return { name: e.getAttribute("aria-label") ?? (e.labels?.[0] ?? e).textContent.trim(), outline: getComputedStyle(e).outlineStyle };
    });
    if (focused.name === text) return focused;
  }
  throw new Error(`The keyboard can’t reach “${text}”`);
}

for (const colorScheme of ["light", "dark"]) {
  for (const width of [320, 1280]) {
    const page = await browser.newPage({ colorScheme, viewport: { width, height: 800 }, reducedMotion: "reduce" });
    for (const name of pages) {
      await page.goto(site + name);
      await accessible(page, `${name}, ${colorScheme}, ${width} pixels wide`);
    }
    for (const [button, heading] of [["an example that passes", "This file passes"], ["one with a mistake", "1 problem"]]) {
      await page.getByRole("button", { name: button }).click();
      await page.getByRole("heading", { name: heading }).waitFor();
      await accessible(page, `check.html after ${button}, ${colorScheme}, ${width} pixels wide`);
    }
    await page.close();
  }
}
console.log("No accessibility problems found by axe, in light and dark, at 320 and 1280 pixels wide.");

{
  const page = await browser.newPage();
  const requests = [];
  page.on("request", (request) => requests.push(request));
  await page.goto(`${site}check.html`);
  await page.keyboard.press("Tab");
  assert.equal(await page.evaluate(() => document.activeElement.textContent), "Skip to the content");
  await page.keyboard.press("Enter");
  await tabTo(page, "Paste the whole file here");
  await page.keyboard.insertText(readFileSync(new URL("../samples/valid/misspelt-field.json", import.meta.url), "utf8"));
  const button = await tabTo(page, "Check the file");
  assert.notEqual(button.outline, "none", "The focus can’t be seen");
  await page.keyboard.press("Enter");
  await page.getByRole("heading", { name: "1 warning" }).waitFor();
  assert.match(await page.evaluate(() => document.activeElement.textContent), /This file passes/);
  await tabTo(page, "Technical detail");
  // An opened file is checked as its exact bytes.
  await page.getByLabel("Open a file").setInputFiles({ name: "x.json", mimeType: "application/json", buffer: Buffer.from("\ufeff{}") });
  await page.getByText("The whole file", { exact: true }).waitFor();
  assert.match(await page.locator("#result").textContent(), /BOM/);
  // Text from a file is never treated as HTML.
  await page.getByLabel("Paste the whole file here").fill('{"@type": "<img src=x onerror=alert(1)>"}');
  await page.getByRole("button", { name: "Check the file" }).click();
  await page.getByText("isn’t right here").waitFor();
  assert.equal(await page.locator("#result img").count(), 0);
  // Nothing is sent anywhere: every request only fetches, and only from this site.
  for (const request of requests) {
    assert.ok(request.method() === "GET" && !request.postData() && request.url().startsWith(site), request.url());
  }
  await page.close();
  console.log("The checker page works with only a keyboard, and sends nothing.");
}

{
  // The buttons work as soon as they can be seen, even while other files are still on their way.
  const page = await browser.newPage();
  await page.route(/\.(js|woff2)$/, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    await route.continue();
  });
  await page.goto(`${site}check.html`, { waitUntil: "commit" });
  await page.getByRole("button", { name: "one with a mistake" }).click();
  await page.getByRole("heading", { name: "1 problem" }).waitFor({ timeout: 15000 });
  await page.close();
  console.log("The checker page works on a slow connection.");
}

const lowest = { performance: 95, accessibility: 100, "best-practices": 100, seo: 100 };
for (const name of pages) {
  for (const [kind, config] of [["phone", undefined], ["desktop", desktopConfig]]) {
    const { lhr } = await lighthouse(site + (name === "index.html" ? "" : name), { port: debugPort, logLevel: "error" }, config);
    const scores = Object.fromEntries(Object.keys(lowest).map((id) => [id, Math.round(lhr.categories[id].score * 100)]));
    const numbers = ["largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift", "total-byte-weight"]
      .map((id) => `${id} ${lhr.audits[id].displayValue}`).join(", ");
    console.log(`${name}, ${kind}: ${JSON.stringify(scores)}, ${numbers}`);
    const failed = Object.values(lhr.audits).filter((a) => a.score !== null && a.score < 0.9 && a.scoreDisplayMode !== "informative")
      .map((a) => `${a.id}: ${a.displayValue ?? a.title}`);
    if (failed.length) console.log(`  ${failed.join("\n  ")}`);
    for (const [id, score] of Object.entries(lowest)) assert.ok(scores[id] >= score, `${name}, ${kind}: ${id} is ${scores[id]}, and must be ${score}`);
  }
}
await browser.close();
server.close();
