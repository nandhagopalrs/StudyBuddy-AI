/* AI chat page. The conversation is kept in the browser and sent with each message. */
(function () {
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const log = document.getElementById("chat-log");
  const sendBtn = document.getElementById("chat-send");
  const note = form.dataset.note || "";
  const history = [];
  let busy = false;

  function addMessage(kind, text) {
    const box = el("div", "msg " + kind);
    if (kind === "ai") box.innerHTML = renderText(text);
    else box.textContent = text;
    log.append(box);
    log.scrollTop = log.scrollHeight;
    return box;
  }

  async function send(text) {
    if (busy) return;
    busy = true;
    sendBtn.disabled = true;
    addMessage("user", text);
    const typing = el("div", "msg ai typing");
    typing.innerHTML = "<i></i><i></i><i></i>";
    log.append(typing);
    log.scrollTop = log.scrollHeight;

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history: history.slice(-8), note }),
      });
      const json = await res.json();
      typing.remove();
      if (!res.ok) throw new Error(json.error || "Something went wrong.");
      addMessage("ai", json.reply);
      history.push({ role: "user", content: text }, { role: "assistant", content: json.reply });
    } catch (err) {
      typing.remove();
      addMessage("ai err", err.message || "Could not reach the server.");
    } finally {
      busy = false;
      sendBtn.disabled = false;
      input.focus();
    }
  }

  function submit() {
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    input.style.height = "auto";
    send(text);
  }

  form.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); }
  });
  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
  });
  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => send(chip.textContent));
  });
})();
