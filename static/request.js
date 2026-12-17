// Session request: subject, a date and one to three possible start times.

const quiz = BB.get(BB.QUIZ);
const match = BB.get(BB.MATCH);
if (!BB.validQuiz(quiz)) window.location.replace("/quiz");
else if (!match) window.location.replace("/match");

const el = (id) => document.getElementById(id);
const slotSelects = [...document.querySelectorAll(".slot")];

function setup() {
  const s = match.student;
  const name = s.first_name;
  el("title").textContent = `Request a session with ${name}`;
  el("avatar").textContent = name.charAt(0);
  el("who").textContent = `${name}, ${BB.ordinal(s.year)} year, ${s.field}`;
  el("score").textContent = `${match.score}% match`;
  el("partner-reason").textContent = match.reason;
  el("privacy").textContent = `Only your first name, year and field of study are shared with ${name}.`;
  el("slot-hint").textContent =
    `Each session is ${quiz.session_length} minutes` +
    (match.times.length ? `. ${name} usually meets: ${match.times.join(", ").toLowerCase()}.` : ".");

  match.they_help.forEach((subject) => {
    const o = document.createElement("option");
    o.value = subject;
    o.textContent = subject;
    el("subject").appendChild(o);
  });

  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  const local = new Date(tomorrow.getTime() - tomorrow.getTimezoneOffset() * 60000);
  el("date").value = local.toISOString().slice(0, 10);

  const me = BB.get(BB.ME);
  if (me) {
    el("first-name").value = me.first_name || "";
    el("year").value = me.year || "";
    el("field").value = me.field || "";
  }
}

// Free plan: no sessions left this month.
function checkPlan() {
  if (BB.plan.left !== 0) return;
  el("plan-line").classList.add("is-empty");
  el("title").after(el("plan-line"));  // say it before the form is filled in
  el("send").disabled = true;
}

function slotsChosen() {
  return slotSelects.map((s) => s.value).filter(Boolean);
}

function problems() {
  const out = [];
  if (!el("subject").value) out.push("Choose a subject.");
  if (!el("date").value) out.push("Pick a date.");
  else if (el("date").value < el("date").min || el("date").value > el("date").max) out.push("Pick a date in the next 60 days.");
  const slots = slotsChosen();
  if (!slots.length) out.push("Choose at least one start time.");
  if (new Set(slots).size !== slots.length) out.push("Each time slot must be different.");
  if (!el("first-name").value.trim()) out.push("Enter your first name.");
  if (!el("year").value) out.push("Choose your year of study.");
  if (!el("field").value) out.push("Choose your field of study.");
  return out;
}

const SYNC_TEXT = {
  sent: "Saved in BrainBae and sent to our Make scenario, which adds it as a new row in Google Sheets.",
  not_configured: "Saved in BrainBae. The Make → Google Sheets connection is not switched on yet.",
  failed: "Saved in BrainBae, but Make did not answer, so the row was not added to Google Sheets.",
  demo: "Demo copy: saved in this browser only. In the full app this request is sent to our Make scenario, which adds it as a new row in Google Sheets.",
};

el("request-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errs = problems();
  const box = el("error");
  if (errs.length) {
    box.textContent = errs.join(" ");
    box.hidden = false;
    return;
  }
  box.hidden = true;
  const me = { first_name: el("first-name").value.trim(), year: Number(el("year").value), field: el("field").value };
  BB.set(BB.ME, me);

  el("send").disabled = true;
  el("send").textContent = "Sending…";
  try {
    const { ok, data } = await BB.post("/api/request", {
      quiz,
      partner_id: match.student.id,
      subject: el("subject").value,
      session_date: el("date").value,
      time_slots: slotsChosen(),
      first_name: me.first_name,
      year: me.year,
      field: me.field,
      match_score: match.score,
      matches_shown: match.matches_shown || 1,
      matched_by: match.source,
    });
    if (!ok) throw new Error(data.error || "The request could not be sent.");

    if (data.plan) BB.applyPlan(data.plan);
    const r = data.request;
    const times = [r.time_slot_1, r.time_slot_2, r.time_slot_3].filter(Boolean)
      .map((t) => `${t}–${BB.addMinutes(t, r.session_length)}`).join(" or ");
    el("done-title").textContent = `Session request sent to ${r.partner_first_name}!`;
    BB.summary(el("done-summary"), [
      ["Request", r.request_id],
      ["Subject", r.subject],
      ["Date", new Date(r.session_date + "T12:00").toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" })],
      ["Possible times", times],
      ["Language", r.language],
      ["Status", `${r.status} – ${r.partner_first_name} confirms one of the times`],
      ...(r.priority === "pro" ? [["Priority", "Pro request: goes ahead of Free requests"]] : []),
    ]);
    el("sync").textContent = SYNC_TEXT[data.make] || SYNC_TEXT.failed;
    el("sync").className = "sync " + (data.make === "sent" ? "ok" : "warn");
    el("request-form").hidden = true;
    el("done").hidden = false;
    BB.del(BB.MATCH);
    BB.del(BB.SHOWN);
    showPractice({
      subject: r.subject,
      year: me.year,
      partner: r.partner_first_name,
      title: `Get ready: ${r.subject}`,
      intro: `Try these on your own before you meet. The task you get stuck on is a good place to start with ${r.partner_first_name}.`,
    });
    el("done").scrollIntoView({ block: "start" });
  } catch (err) {
    box.textContent = err.message || "Could not reach BrainBae. Please try again.";
    box.hidden = false;
    el("send").disabled = false;
    el("send").textContent = "Send request";
  }
});

if (BB.validQuiz(quiz) && match) {
  setup();
  checkPlan();
}
