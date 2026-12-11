// Ask BrainBae: send a question to /api/ask and show the answer.
// All text is set with textContent, so nothing in a message or an answer
// can become HTML on the page.

(function () {
  const chat = document.getElementById("chat");
  if (!chat || chat.hidden) return;

  const log = document.getElementById("chat-log");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const send = document.getElementById("chat-send");
  const count = document.getElementById("chat-count");
  const suggest = document.getElementById("chat-suggest");
  const max = Number(chat.dataset.max) || 500;
  const KEY = "bb_chat_id";
  let busy = false;

  function bubble(text, who) {
    const div = document.createElement("div");
    div.className = "bubble " + who;
    div.textContent = text;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
    return div;
  }

  function updateCount() {
    count.textContent = input.value.length + " / " + max;
  }

  async function ask(text) {
    text = text.trim();
    if (!text || busy) return;
    busy = true;
    send.disabled = true;
    suggest.hidden = true;
    bubble(text, "me");
    input.value = "";
    updateCount();
    const waiting = bubble("Thinking…", "bot wait");

    const res = await BB.post("/api/ask", { conversation_id: BB.get(KEY), message: text })
      .catch(() => ({ ok: false, data: {} }));
    waiting.remove();
    if (res.ok && res.data.reply) {
      BB.set(KEY, res.data.conversation_id);
      bubble(res.data.reply, "bot");
    } else {
      bubble(res.data.error || "Something went wrong. Please try again.", "bot error");
    }
    busy = false;
    send.disabled = false;
    input.focus();
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    ask(input.value);
  });
  input.addEventListener("input", updateCount);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      ask(input.value);
    }
  });
  suggest.querySelectorAll("button").forEach((b) =>
    b.addEventListener("click", () => ask(b.textContent)));
  updateCount();
})();
