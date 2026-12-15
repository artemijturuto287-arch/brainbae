// Shared helpers for the BrainBae screens.
// The quiz answers and the current match live in sessionStorage
// (no accounts in version 0.5).

const BB = {
  QUIZ: "bb_quiz",
  SHOWN: "bb_shown",
  MATCH: "bb_match",
  ME: "bb_me",
  DRAFT: "bb_quiz_draft",  // unfinished quiz, e.g. while the student looks at the plans

  // The visitor's plan (Free or Pro). The server decides and checks it; the page
  // only shows it: .free-only / .pro-only follow <body data-plan>.
  plan: JSON.parse(document.getElementById("plan-data").textContent),

  applyPlan(plan) {
    BB.plan = plan;
    document.body.dataset.plan = plan.id;
    const fill = (name, text) => document.querySelectorAll(`[data-plan-${name}]`)
      .forEach((e) => { e.textContent = text; });
    fill("term", plan.term ? plan.term.name : "");
    fill("until", plan.until);
    fill("left", plan.pro ? "" : plan.left
      ? `Free plan: ${plan.left} of ${plan.limit} sessions left this month.`
      : `You have used all ${plan.limit} sessions of the Free plan this month.`);
    BB.set("bb_plan", plan.id);
  },

  get(key) {
    try { return JSON.parse(sessionStorage.getItem(key)); } catch (e) { return null; }
  },
  set(key, value) {
    try { sessionStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* storage off */ }
  },
  del(key) {
    try { sessionStorage.removeItem(key); } catch (e) { /* storage off */ }
  },

  validQuiz(q) {
    return !!q && ["need_help", "can_help", "availability", "languages"]
      .every((k) => Array.isArray(q[k]) && q[k].length) && !!q.study_style && !!q.session_length;
  },

  ordinal(n) {
    const s = ["th", "st", "nd", "rd"];
    const v = n % 100;
    return n + (s[(v - 20) % 10] || s[v] || s[0]);
  },

  join(items) {
    if (!items || !items.length) return "—";
    return items.length === 1 ? items[0] : items.slice(0, -1).join(", ") + " and " + items[items.length - 1];
  },

  // Fill `el` with chips; text is always set with textContent (never HTML).
  chips(el, items, peach) {
    el.replaceChildren();
    if (!items || !items.length) {
      const none = document.createElement("span");
      none.className = "muted";
      none.textContent = "—";
      el.appendChild(none);
      return;
    }
    items.forEach((text) => {
      const chip = document.createElement("span");
      chip.className = "chip" + (peach ? " chip-peach" : "");
      chip.textContent = text;
      el.appendChild(chip);
    });
  },

  // Definition list from [label, value] pairs.
  summary(el, pairs) {
    el.replaceChildren();
    pairs.forEach(([label, value]) => {
      const wrap = document.createElement("div");
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = label;
      dd.textContent = value;
      wrap.append(dt, dd);
      el.appendChild(wrap);
    });
  },

  addMinutes(hhmm, minutes) {
    const [h, m] = hhmm.split(":").map(Number);
    const total = h * 60 + m + Number(minutes);
    return String(Math.floor(total / 60) % 24).padStart(2, "0") + ":" + String(total % 60).padStart(2, "0");
  },

  async post(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    let data = {};
    try { data = await res.json(); } catch (e) { /* not JSON */ }
    return { ok: res.ok, data };
  },
};

BB.applyPlan(BB.plan);

// A page restored by the Back button may still show the old plan.
window.addEventListener("pageshow", (e) => {
  if (e.persisted && BB.get("bb_plan") !== BB.plan.id) window.location.reload();
});
