// Demo copy only (made by export_demo.py, never loaded by the Flask app).
// It replaces the two server endpoints with the same rules, run in the browser
// on the sample data in demo-data.js:
//   /api/match    -> matcher.py (rule-based part)
//   /api/request  -> app.py api_request (checks + new request record)
// Requests sent here are kept in this browser (localStorage) and shown on the
// Requests page; nothing is sent to Make or Google Sheets.

(() => {
  const D = window.BB_DATA;
  if (!D || typeof BB === "undefined") return;  // BB is a global const from common.js
  const KEY = "bb_demo_requests";
  const NAME_RE = /^[A-Za-zÀ-ÖØ-öø-ÿĀ-žА-яЁё' -]{1,40}$/;

  const byId = new Map(D.students.map((s) => [s.id, s]));
  const pad = (n) => String(n).padStart(2, "0");
  const isoDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

  // Python's round(): halves go to the even number (round(12.5) == 12).
  function pyRound(x) {
    const f = Math.floor(x);
    if (Math.abs(x - f - 0.5) < 1e-9) return f % 2 === 0 ? f : f + 1;
    return Math.round(x);
  }

  function overlap(mine, theirs) {
    const m = new Set(mine.map((x) => x.toLowerCase()));
    return theirs.filter((x) => m.has(x.toLowerCase()));
  }

  function join(items) {
    if (!items.length) return "";
    return items.length === 1 ? items[0] : items.slice(0, -1).join(", ") + " and " + items[items.length - 1];
  }

  function loadLocal() {
    try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; }
  }

  function saveLocal(rows) {
    try { localStorage.setItem(KEY, JSON.stringify(rows)); return true; } catch (e) { return false; }
  }

  // ---- matcher.py -------------------------------------------------------

  function ruleScore(quiz, s) {
    const r = {
      they_help: overlap(quiz.need_help, s.can_help),
      you_help: overlap(quiz.can_help, s.need_help),
      languages: overlap(quiz.languages, s.languages),
      times: overlap(quiz.availability, s.availability),
      score: 0,
      penalty: 0,
    };
    if (!r.they_help.length || !r.languages.length) return r;
    let score = 50 * r.they_help.length / Math.max(1, quiz.need_help.length);
    score += Math.min(20, 10 * r.you_help.length);
    score += r.times.length ? 10 : 0;
    score += quiz.study_style === s.study_style ? 10 : 0;
    score += Number(quiz.session_length) === s.session_length ? 10 : 0;
    const past = D.history[s.id];
    if (past && past.confirmed + past.declined) {
      r.penalty = pyRound(10 * past.declined / (past.confirmed + past.declined));
    }
    r.score = Math.max(0, Math.min(100, pyRound(score) - r.penalty));
    return r;
  }

  function ruleReason(quiz, s, r) {
    const name = s.first_name;
    let text = `${name} is strong in ${join(r.they_help)}, which you need help with`;
    if (r.you_help.length) text += `, and you can help ${name} with ${join(r.you_help)}`;
    const shared = [];
    if (r.times.length) shared.push(r.times[0].toLowerCase());
    if (quiz.study_style === s.study_style) shared.push(quiz.study_style.toLowerCase());
    if (Number(quiz.session_length) === s.session_length) shared.push(`${s.session_length}-minute sessions`);
    if (shared.length) text += `; you both prefer ${join(shared)}`;
    return text + ".";
  }

  function findMatch(quiz, exclude) {
    const skip = new Set(exclude);
    const ranked = D.students
      .filter((s) => !skip.has(s.id))
      .map((s) => [s, ruleScore(quiz, s)])
      .filter(([, r]) => r.score > 0)
      .sort((a, b) => b[1].score - a[1].score || a[0].id - b[0].id);
    if (!ranked.length) return null;
    const [s, r] = ranked[0];
    const past = D.history[s.id] || { confirmed: 0 };
    return {
      student: { id: s.id, first_name: s.first_name, year: s.year, field: s.field },
      they_help: r.they_help,
      you_help: r.you_help,
      languages: r.languages,
      times: r.times,
      score: r.score,
      rule_score: r.score,
      reason: ruleReason(quiz, s, r),
      source: "rules",
      confirmed_sessions: past.confirmed,
      candidates_left: ranked.length - 1,
    };
  }

  // ---- app.py api_request --------------------------------------------------

  function sendRequest(data) {
    const quiz = data.quiz;
    if (!BB.validQuiz(quiz)) return { ok: false, data: { error: "Please take the quiz again." } };
    const partner = byId.get(data.partner_id);
    if (!partner) return { ok: false, data: { error: "Unknown study partner." } };

    const name = String(data.first_name || "").trim();
    const slots = (Array.isArray(data.time_slots) ? data.time_slots : []).filter(Boolean);
    const today = new Date();
    const last = new Date();
    last.setDate(last.getDate() + D.maxDaysAhead);

    const problems = [];
    if (!NAME_RE.test(name)) problems.push("Enter your first name (letters only).");
    if (!D.years.includes(data.year)) problems.push("Choose your year of study.");
    if (!D.fields.includes(data.field)) problems.push("Choose your field of study.");
    if (!partner.can_help.includes(data.subject) || !quiz.need_help.includes(data.subject)) {
      problems.push("Choose a subject this partner can help you with.");
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(data.session_date || "")) problems.push("Pick a date for the session.");
    else if (data.session_date < isoDate(today) || data.session_date > isoDate(last)) {
      problems.push(`Pick a date between today and ${D.maxDaysAhead} days from now.`);
    }
    if (slots.length < 1 || slots.length > 3 || slots.some((t) => !D.timeSlots.includes(t))) {
      problems.push("Choose one to three time slots.");
    } else if (new Set(slots).size !== slots.length) {
      problems.push("Each time slot must be different.");
    }
    if (problems.length) return { ok: false, data: { error: problems.join(" ") } };

    const rules = ruleScore(quiz, partner);
    const score = Number.isInteger(data.match_score) ? Math.max(0, Math.min(100, data.match_score)) : rules.score;
    const shown = Number.isInteger(data.matches_shown) && data.matches_shown >= 1 && data.matches_shown <= 50 ? data.matches_shown : 1;
    const sorted = [...slots].sort();
    const local = loadLocal();
    const now = new Date();
    const record = {
      request_id: "R" + String(D.nextRequestNumber + local.length).padStart(3, "0"),
      timestamp: `${isoDate(now)} ${pad(now.getHours())}:${pad(now.getMinutes())}`,
      requester_first_name: name.toLowerCase().replace(/(^|[^\p{L}])(\p{L})/gu, (m, a, b) => a + b.toUpperCase()),  // like Python str.title()
      requester_year: data.year,
      requester_field: data.field,
      partner_id: partner.id,
      partner_first_name: partner.first_name,
      subject: data.subject,
      match_score: score,
      matches_shown_before_accept: shown,
      status: "pending",
      session_date: data.session_date,
      time_slot_1: sorted[0],
      time_slot_2: sorted[1] || "",
      time_slot_3: sorted[2] || "",
      session_length: quiz.session_length,
      language: (rules.languages.length ? rules.languages : quiz.languages)[0],
      matched_by: data.matched_by === "ai" ? "ai" : "rules",
    };
    local.push(record);
    saveLocal(local);
    return { ok: true, data: { request: record, make: "demo" } };
  }

  const serverPost = BB.post;
  BB.post = async (url, body) => {
    if (url === "/api/match") return { ok: true, data: { match: findMatch(body, body.exclude || []) } };
    if (url === "/api/request") return sendRequest(body);
    return serverPost(url, body);
  };

  // ---- page tweaks -----------------------------------------------------------

  // Request page: the date range follows today's date, not the export date.
  const dateInput = document.getElementById("date");
  if (dateInput) {
    const last = new Date();
    last.setDate(last.getDate() + D.maxDaysAhead);
    dateInput.min = isoDate(new Date());
    dateInput.max = isoDate(last);
  }

  // Requests page: add the requests sent from this browser on top.
  const tbody = document.getElementById("request-rows");
  const local = loadLocal();
  if (tbody && local.length) {
    const cell = (label, ...parts) => {
      const td = document.createElement("td");
      td.dataset.l = label;
      parts.forEach((p) => td.append(p));
      return td;
    };
    const small = (text) => {
      const s = document.createElement("span");
      s.className = "muted small";
      s.textContent = text;
      return s;
    };
    [...local].reverse().forEach((r) => {
      const tr = document.createElement("tr");
      const id = document.createElement("strong");
      id.textContent = r.request_id;
      const status = document.createElement("span");
      status.className = "status-chip s-pending";
      status.textContent = r.status;
      const slots = [r.time_slot_1, r.time_slot_2, r.time_slot_3].filter(Boolean).join(" / ");
      tr.append(
        cell("ID", id),
        cell("Sent", r.timestamp),
        cell("From", r.requester_first_name, document.createElement("br"), small(`year ${r.requester_year}, ${r.requester_field}`)),
        cell("Partner", r.partner_first_name),
        cell("Subject", r.subject),
        cell("Score", String(r.match_score)),
        cell("Session", r.session_date, document.createElement("br"), small(`${slots} · ${r.session_length} min`)),
        cell("Status", status),
      );
      tr.children[1].className = "nowrap";
      tr.children[5].className = "num";
      tbody.prepend(tr);
    });

    const stats = document.querySelectorAll(".stat-row .stat strong");
    if (stats.length === 4) {
      stats[0].textContent = String(Number(stats[0].textContent) + local.length);
      stats[2].textContent = String(Number(stats[2].textContent) + local.length);
    }

    const clear = document.createElement("button");
    clear.type = "button";
    clear.className = "btn btn-outline";
    clear.textContent = `Remove my ${local.length} demo request${local.length === 1 ? "" : "s"}`;
    clear.addEventListener("click", () => {
      try { localStorage.removeItem(KEY); } catch (e) { /* storage off */ }
      window.location.reload();
    });
    tbody.closest(".card").after(clear);
  }
})();
