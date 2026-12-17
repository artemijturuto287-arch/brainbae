// Match screen: ask the server (AI or rules) for a partner, show it,
// let the student ask for another one or go on to the session request.

const quiz = BB.get(BB.QUIZ);
if (!BB.validQuiz(quiz)) window.location.replace("/quiz");

const el = (id) => document.getElementById(id);
let shown = BB.get(BB.SHOWN) || [];

function view(state) {
  el("loading").hidden = state !== "loading";
  el("empty").hidden = state !== "empty";
  el("result").hidden = state !== "result";
}

function renderSummary() {
  BB.summary(el("summary"), [
    ["Need help with", quiz.need_help.join(", ")],
    ["Can help with", quiz.can_help.join(", ")],
    ["Study style", quiz.study_style],
    ["When", quiz.availability.join(", ")],
    ["Languages", quiz.languages.join(", ")],
    ["Session length", `${quiz.session_length} min`],
  ]);
}

function render(match) {
  const s = match.student;
  el("avatar").textContent = s.first_name.charAt(0);
  el("who").textContent = `${s.first_name}, ${BB.ordinal(s.year)} year, ${s.field}`;
  el("score").textContent = `${match.score}% match`;
  el("sessions").textContent = match.confirmed_sessions
    ? `· ${match.confirmed_sessions} confirmed session${match.confirmed_sessions === 1 ? "" : "s"}`
    : "· new on BrainBae";
  el("they-title").textContent = `${s.first_name} can help you with`;
  el("you-title").textContent = `You can help ${s.first_name} with`;
  BB.chips(el("they-help"), match.they_help, false);
  BB.chips(el("you-help"), match.you_help, true);
  el("langs").textContent = match.languages.join(", ");
  el("times").textContent = match.times.length ? match.times.join(", ") : "No shared time yet – suggest one in your request";
  el("reason").textContent = match.reason;
  el("source").textContent = match.source === "ai"
    ? "Suggested by AI from our student data. Nothing happens until you send a request."
    : "Suggested by BrainBae's matching rules (AI not connected). Nothing happens until you send a request.";
  el("demand").hidden = !match.in_demand;
  el("demand-text").textContent = `${s.first_name} gets more requests than most students.`;
  el("another").disabled = match.candidates_left === 0;
  el("another").title = match.candidates_left === 0 ? "This is the last student who fits your answers" : "";
  const card = el("match-card");
  card.classList.remove("pop");
  void card.offsetWidth;
  card.classList.add("pop");
  view("result");
}

function empty(title, text, upgrade = false) {
  el("empty-upgrade").hidden = !upgrade;
  el("empty-title").textContent = title;
  el("empty-text").textContent = text;
  view("empty");
}

async function loadMatch() {
  view("loading");
  try {
    const { ok, data } = await BB.post("/api/match", { ...quiz, exclude: shown });
    if (!ok && data.upgrade) return empty("This session length needs Pro", data.error, true);
    if (!ok) return empty("Something is missing", data.error || "Please check your answers.");
    if (!data.match) {
      const me = BB.get(BB.ME);
      showPractice({
        subject: quiz.need_help[0],
        year: me ? me.year : null,
        title: `Practise on your own: ${quiz.need_help[0]}`,
        intro: "You can do these three tasks without a partner.",
      });
      return empty(
        shown.length ? "No more matches right now" : "No match yet",
        shown.length
          ? "You have seen every student who fits your answers. Try other times or languages."
          : "No student in our data can help with these subjects in your languages yet. Try adding a language or another subject."
      );
    }
    shown.push(data.match.student.id);
    BB.set(BB.SHOWN, shown);
    BB.set(BB.MATCH, { ...data.match, matches_shown: shown.length });
    render(data.match);
  } catch (e) {
    empty("Connection problem", "Could not reach BrainBae. Please try again.");
  }
}

el("another").addEventListener("click", loadMatch);

if (BB.validQuiz(quiz)) {
  renderSummary();
  const current = BB.get(BB.MATCH);
  if (current && shown.length) render(current); else loadMatch();
}
