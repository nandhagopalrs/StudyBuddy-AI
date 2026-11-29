/* Shared helpers and small features used on every page. */

// Make an element quickly: el("div", "msg ai")
function el(tag, className) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  return node;
}

// Turns the AI's plain text into safe HTML (bold, bullets, headings). Text is escaped first.
function renderText(raw) {
  const escaped = String(raw).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const inline = (s) => s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");
  let html = "";
  let inList = false;
  for (const line of escaped.split("\n")) {
    const bullet = line.match(/^\s*[-*\u2022]\s+(.*)/);
    const heading = line.match(/^\s*#{1,6}\s+(.*)/);
    if (bullet) {
      if (!inList) { html += "<ul>"; inList = true; }
      html += "<li>" + inline(bullet[1]) + "</li>";
      continue;
    }
    if (inList) { html += "</ul>"; inList = false; }
    if (heading) html += "<h4>" + inline(heading[1]) + "</h4>";
    else if (line.trim()) html += "<p>" + inline(line) + "</p>";
  }
  if (inList) html += "</ul>";
  return html;
}

document.addEventListener("DOMContentLoaded", () => {
  // Mobile menu
  const toggle = document.querySelector(".nav-toggle");
  const links = document.getElementById("nav-links");
  if (toggle && links) {
    toggle.addEventListener("click", () => {
      const open = links.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open);
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });
  }

  // Upload form on the home page
  const form = document.getElementById("upload-form");
  if (form) {
    const fileInput = document.getElementById("pdf-input");
    const textInput = document.getElementById("text-input");
    const label = document.getElementById("file-label");
    const button = document.getElementById("upload-btn");

    form.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mode = btn.dataset.mode;
        form.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        form.querySelector('[data-pane="pdf"]').hidden = mode !== "pdf";
        textInput.hidden = mode !== "text";
        // Only one input is used at a time
        if (mode === "pdf") textInput.value = "";
        else { fileInput.value = ""; label.textContent = "Choose a PDF (up to 10 MB)"; }
      });
    });

    fileInput.addEventListener("change", () => {
      label.textContent = fileInput.files.length ? fileInput.files[0].name : "Choose a PDF (up to 10 MB)";
    });

    form.addEventListener("submit", () => {
      button.disabled = true;
      button.textContent = "Reading your notes...";
    });
  }
});
