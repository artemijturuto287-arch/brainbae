// Checkout: order summary for the chosen term, then start Pro (no payment in early access).

const el = (id) => document.getElementById(id);
const termSelect = el("term");

const wanted = new URLSearchParams(window.location.search).get("term");
if ([...termSelect.options].some((o) => o.value === wanted)) termSelect.value = wanted;

function showOrder() {
  const t = termSelect.selectedOptions[0].dataset;
  el("o-name").textContent = `BrainBae Pro, ${t.name}`;
  el("o-price").textContent = `$${t.price}`;
  el("o-month").textContent = `$${t.month}`;
  el("o-save-row").hidden = t.discount === "0";
  el("o-save").textContent = `$${t.saves} (${t.discount}%)`;
  el("o-early").textContent = `−$${t.price}`;
}
termSelect.addEventListener("change", showOrder);
showOrder();

el("start").addEventListener("click", async () => {
  const button = el("start");
  el("error").hidden = true;
  button.disabled = true;
  button.textContent = "Starting…";
  try {
    const { ok, data } = await BB.post("/api/subscribe", { term: termSelect.value });
    if (!ok) throw new Error(data.error || "Pro could not be started. Please try again.");
    BB.applyPlan(data.plan);
    el("checkout").hidden = true;
    el("done").hidden = false;
    window.scrollTo(0, 0);
    el("done-title").focus();
  } catch (err) {
    el("error").textContent = err instanceof TypeError ? "Could not reach BrainBae. Please try again." : err.message;
    el("error").hidden = false;
    button.disabled = false;
    button.textContent = "Start Pro";
  }
});
