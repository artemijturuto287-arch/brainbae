// Practice tasks for one subject (templates/_practice.html). The server asks the AI
// or uses a ready-made set; text is always set with textContent (never HTML).

async function showPractice({ subject, year, title, intro, partner }) {
  const el = (id) => document.getElementById(id);
  el("practice-title").textContent = title;
  el("practice-intro").textContent = intro;
  el("practice-body").hidden = true;
  el("practice-wait").hidden = false;
  el("practice").hidden = false;

  let set = null;
  try {
    const { ok, data } = await BB.post("/api/practice", { subject, year });
    if (ok) set = data.practice;
  } catch (e) { /* no connection */ }
  if (!set) {  // the rest of the page still works, so just leave the tasks out
    el("practice").hidden = true;
    return;
  }

  el("practice-idea").textContent = set.idea;
  el("practice-tasks").replaceChildren(...set.tasks.map((t) => {
    const li = document.createElement("li");
    const name = document.createElement("h3");
    const text = document.createElement("p");
    const hint = document.createElement("details");
    const show = document.createElement("summary");
    const hintText = document.createElement("p");
    name.textContent = t.title;
    text.textContent = t.task;
    show.textContent = "Show a hint";
    hintText.textContent = t.hint;
    hint.append(show, hintText);
    li.append(name, text, hint);
    return li;
  }));
  const check = partner ? ` Check your answers with ${partner}.` : "";
  el("practice-source").textContent = set.source === "ai"
    ? `Written by AI, which can make mistakes.${check}`
    : `Ready-made tasks by the BrainBae team.${check}`;
  el("practice-wait").hidden = true;
  el("practice-body").hidden = false;
}
