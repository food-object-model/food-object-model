// Copy the request, or the instructions from the README, which are only fetched when they are asked for.
const status = document.getElementById("copied");
for (const button of document.querySelectorAll("[data-copy]")) {
  button.addEventListener("click", async () => {
    const source = button.dataset.copy;
    try {
      if (source.startsWith("#")) {
        await navigator.clipboard.writeText(document.querySelector(source).textContent.trim());
      } else {
        // Safari only allows copying during the click, so give it the promise instead of waiting for the file.
        const text = fetch(source).then((reply) => {
          if (!reply.ok) throw new Error(reply.status);
          return reply.blob();
        }).then((blob) => new Blob([blob], { type: "text/plain" }));
        await navigator.clipboard.write([new ClipboardItem({ "text/plain": text })]);
      }
      status.textContent = "Copied. Paste it into your assistant.";
    } catch {
      status.textContent = source.startsWith("#")
        ? "Your browser didn’t allow copying. Select the text above and copy it instead."
        : "The instructions couldn’t be copied. Check your connection and try again.";
    }
  });
}
