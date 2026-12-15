// Plans page: choose a term, show its price, go to the checkout, or go back to Free.

const goPro = document.getElementById("go-pro");
const checkoutUrl = goPro.getAttribute("href");
const radios = [...document.querySelectorAll('input[name="term"]')];

function showTerm() {
  const t = radios.find((r) => r.checked);
  document.getElementById("per-month").textContent = t.dataset.month;
  document.getElementById("term-total").textContent =
    t.dataset.months === "1" ? "$" + t.dataset.price + " for 1 month" : `$${t.dataset.price} for ${t.dataset.name}`;
  goPro.setAttribute("href", `${checkoutUrl}?term=${t.value}`);
}

radios.forEach((r) => r.addEventListener("change", showTerm));
if (BB.plan.term) {
  const mine = radios.find((r) => r.value === BB.plan.term.id);
  if (mine) mine.checked = true;
}
showTerm();

document.getElementById("cancel").addEventListener("click", async (e) => {
  e.target.disabled = true;
  try {
    const { ok, data } = await BB.post("/api/cancel", {});
    if (ok) BB.applyPlan(data.plan);
  } finally {
    e.target.disabled = false;
  }
});
