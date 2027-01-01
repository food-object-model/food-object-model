const find = (id) => document.getElementById(id);
const [form, text, file, status, result] = ["form", "text", "file", "status", "result"].map(find);
let worker;
let opened = null; // the bytes of an opened file, until its text is edited

function start() {
  if (worker) return;
  worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
  worker.onmessage = ({ data }) => (data.report ? show(data.report) : fail(data.failed));
  worker.onerror = () => fail("load");
}

function fail(why) {
  worker?.terminate();
  worker = null; // the next check starts again
  status.textContent = why === "load"
    ? "The checker couldn’t load. Check your connection and try again."
    : "The checker couldn’t finish with this file, so it can’t say whether it passes.";
}

function check(bytes) {
  result.replaceChildren();
  status.textContent = "Checking…";
  start();
  worker.postMessage(bytes);
}

/** Make an element. Strings become text and never HTML, because they can come from anyone's file. */
function make(tag, props, ...children) {
  const element = Object.assign(document.createElement(tag), props);
  element.append(...children);
  return element;
}

const list = (tag, items) => make(tag, {}, ...items.map((item) => make("li", {},
  make("h3", {}, item.where),
  make("p", {}, item.text, ...(item.field ? [" (", make("code", {}, item.field), ")"] : [])),
  make("details", {}, make("summary", {}, "Technical detail"), make("code", {}, item.raw)))));

const count = (number, one, many) => (number === 1 ? `1 ${one}` : `${number} ${many}`);

function show({ problems, warnings, version, latest, kind, name }) {
  status.textContent = "";
  const passes = problems.length === 0;
  const heading = make("h2", { tabIndex: -1, className: passes ? "pass" : "fail" },
    passes ? "✓ This file passes" : `✗ This file doesn’t pass: ${count(problems.length, "problem", "problems")}`);
  const parts = [heading];
  if (kind && version) {
    const number = version.split("/")[1];
    parts.push(make("p", {}, name ? `“${name}” is a ${kind} in version ${number}.` : `This is a ${kind} in version ${number}.`,
      version === latest ? "" : ` It was checked against the rules of that version. The latest is ${latest.split("/")[1]}.`));
  }
  if (!passes) {
    parts.push(list("ol", problems));
    const copy = make("button", { type: "button" }, "Copy the problems");
    const copied = make("p", {});
    copied.setAttribute("role", "status");
    copy.addEventListener("click", async () => {
      const lines = problems.map((p, i) => `${i + 1}. ${p.where}: ${p.text} [${p.raw}]`);
      try {
        await navigator.clipboard.writeText(`This Food Object Model file doesn’t pass the checker. Fix these problems without guessing anything, and give me the whole file again.\n\n${lines.join("\n")}`);
        copied.textContent = "Copied.";
      } catch {
        copied.textContent = "Your browser didn’t allow copying. Select the problems and copy them instead.";
      }
    });
    parts.push(make("p", {}, "If an AI assistant wrote the file, copy the problems and ask it to fix them."),
      make("p", { className: "actions" }, copy), copied);
  }
  if (warnings.length) {
    parts.push(make("h2", { style: "margin-top:28px" }, count(warnings.length, "warning", "warnings")),
      make("p", {}, "Warnings don’t stop a file from passing, but they can be spelling mistakes."), list("ul", warnings));
  }
  result.replaceChildren(...parts);
  heading.focus();
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!opened && !text.value.trim()) {
    result.replaceChildren();
    status.textContent = "Paste a file or open one first.";
    text.focus();
    return;
  }
  check(opened ?? new TextEncoder().encode(text.value));
});

text.addEventListener("input", () => {
  opened = null;
  start(); // download the checker while the person gets ready
});

async function open(blob) {
  opened = new Uint8Array(await blob.arrayBuffer());
  text.value = new TextDecoder().decode(opened);
  check(opened);
}

file.addEventListener("change", () => {
  if (file.files[0]) open(file.files[0]);
  file.value = ""; // so that the same file can be opened again after a change
});

for (const button of document.querySelectorAll("[data-example]")) {
  button.addEventListener("click", async () => {
    try {
      const reply = await fetch(button.dataset.example);
      if (!reply.ok) throw new Error(reply.status);
      await open(await reply.blob());
    } catch {
      status.textContent = "The example couldn’t load. Check your connection and try again.";
    }
  });
}
