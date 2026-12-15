// Quick quiz: 5 questions, one at a time.

const form = document.getElementById("quiz");
const steps = [...document.querySelectorAll(".question")];
const backBtn = document.getElementById("back");
const nextBtn = document.getElementById("next");
const errorBox = document.getElementById("error");
let step = 1;

const checked = (name) => [...form.querySelectorAll(`input[name="${name}"]:checked`)].map((i) => i.value);

// The Free plan has 1-hour sessions only (the server checks this too).
const lengthInputs = [...form.querySelectorAll('input[name="session_length"]')];
lengthInputs.forEach((i) => { i.disabled = !BB.plan.lengths.includes(Number(i.value)); });

// Restore an unfinished quiz, or earlier answers (e.g. after "Change my answers").
const draft = BB.get(BB.DRAFT);
const saved = draft || BB.get(BB.QUIZ);
if (saved) {
  ["need_help", "can_help", "availability", "languages"].forEach((name) => {
    (saved[name] || []).forEach((v) => {
      const input = form.querySelector(`input[name="${name}"][value="${CSS.escape(v)}"]`);
      if (input) input.checked = true;
    });
  });
  [["study_style", saved.study_style], ["session_length", saved.session_length]].forEach(([name, v]) => {
    const input = v && form.querySelector(`input[name="${name}"][value="${CSS.escape(String(v))}"]`);
    if (input && !input.disabled) input.checked = true;
  });
}
const openLengths = lengthInputs.filter((i) => !i.disabled);
if (openLengths.length === 1) openLengths[0].checked = true;

function answers() {
  return {
    need_help: checked("need_help"),
    can_help: checked("can_help"),
    study_style: checked("study_style")[0] || "",
    availability: checked("availability"),
    languages: checked("languages"),
    session_length: Number(checked("session_length")[0] || 0),
  };
}

// A subject can be in only one of the two lists.
function syncSubjects() {
  const need = new Set(checked("need_help"));
  const can = new Set(checked("can_help"));
  form.querySelectorAll('input[name="can_help"]').forEach((i) => {
    i.disabled = need.has(i.value);
    i.closest(".pick").classList.toggle("is-disabled", i.disabled);
  });
  form.querySelectorAll('input[name="need_help"]').forEach((i) => {
    i.disabled = can.has(i.value);
    i.closest(".pick").classList.toggle("is-disabled", i.disabled);
  });
}
form.addEventListener("change", (e) => {
  if (e.target.name === "need_help" || e.target.name === "can_help") syncSubjects();
  errorBox.hidden = true;
  BB.set(BB.DRAFT, { ...answers(), step });
});

function problem(n) {
  if (n === 1) {
    if (!checked("need_help").length) return "Choose at least one subject you need help with.";
    if (!checked("can_help").length) return "Choose at least one subject you can help with.";
  }
  if (n === 2 && !checked("study_style").length) return "Choose how you like to study.";
  if (n === 3 && !checked("availability").length) return "Choose at least one time.";
  if (n === 4 && !checked("languages").length) return "Choose at least one language.";
  if (n === 5 && !checked("session_length").length) return "Choose a session length.";
  return "";
}

function show(n) {
  step = n;
  steps.forEach((s) => { s.hidden = Number(s.dataset.step) !== n; });
  document.getElementById("step-label").textContent = `Question ${n} of ${steps.length}`;
  document.getElementById("bar").style.width = `${(n / steps.length) * 100}%`;
  backBtn.style.visibility = n === 1 ? "hidden" : "visible";
  nextBtn.textContent = n === steps.length ? "Find my study buddy" : "Next";
  errorBox.hidden = true;
  const heading = steps[n - 1].querySelector("h1");
  if (heading && n > 1) { heading.setAttribute("tabindex", "-1"); heading.focus(); }
}

backBtn.addEventListener("click", () => show(Math.max(1, step - 1)));

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const msg = problem(step);
  if (msg) {
    errorBox.textContent = msg;
    errorBox.hidden = false;
    return;
  }
  if (step < steps.length) {
    show(step + 1);
    BB.set(BB.DRAFT, { ...answers(), step });
    return;
  }
  BB.set(BB.QUIZ, answers());
  BB.del(BB.DRAFT);
  BB.del(BB.SHOWN);
  BB.del(BB.MATCH);
  window.location.href = "/match";
});

syncSubjects();
show(draft && draft.step >= 1 && draft.step <= steps.length ? draft.step : 1);
