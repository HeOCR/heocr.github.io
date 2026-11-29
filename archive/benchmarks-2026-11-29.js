/* Notes start collapsed. A link to one opens everything that hides it. */
function reveal(id) {
  const target = id && document.getElementById(id);
  if (!target) return null;
  for (let box = target.closest("details"); box; box = box.parentElement.closest("details")) box.open = true;
  return target;
}

/* The HTML carries every view. Enhance the native disclosures into controls
   and keep just the selected score table in each panel. */
for (const panel of document.querySelectorAll("[data-score-panel]")) {
  const prefix = panel.dataset.scorePanel;
  const controls = panel.querySelector("[data-score-controls]");
  const active = panel.querySelector("[data-score-active]");
  const fallback = panel.querySelector(":scope > details");
  const status = panel.querySelector("[data-score-status]");
  const notes = document.querySelectorAll(`[data-score-owner="${prefix}"][data-score-note]`);
  const captureNotes = document.querySelectorAll(`[data-score-owner="${prefix}"][data-score-capture-note]`);
  const tables = new Map([...panel.querySelectorAll(".benchmark-table")].map(table => [table.id, table]));

  function render() {
    const view = controls.querySelector("[data-score-view]:checked").value;
    const capture = controls.querySelector("[data-score-capture]:checked")?.value || "pooled";
    const table = tables.get(`${prefix}-${view}-${capture}`);
    if (!table) return;
    if (active.firstElementChild !== table) active.replaceChildren(table);
    for (const note of notes) note.hidden = note.dataset.scoreNote !== view;
    for (const note of captureNotes) note.hidden = note.dataset.scoreCaptureNote !== capture;
    status.textContent = table.querySelector("caption").textContent;
  }

  function followLink() {
    const requested = window.location.hash.slice(1);
    const note = requested.match(/^(.*)-note-\d+$/);
    const fragment = (note ? note[1] : requested)
      .replace(/^(p-mod-open-(?:all|filtered)-phone)-[ab]$/, "$1");
    const table = tables.get(fragment) || tables.get(`${fragment}-pooled`);
    if (!table) return;
    const suffix = table.id.slice(prefix.length + 1);
    const separator = suffix.indexOf("-");
    const view = suffix.slice(0, separator);
    const capture = suffix.slice(separator + 1);
    for (const radio of controls.querySelectorAll("[data-score-view]")) radio.checked = radio.value === view;
    for (const radio of controls.querySelectorAll("[data-score-capture]")) radio.checked = radio.value === capture;
    render();
    const target = note && reveal(requested);
    if (target) target.scrollIntoView({ block: "center" });
    else table.scrollIntoView();
  }

  render();
  controls.addEventListener("change", render);
  window.addEventListener("hashchange", followLink);
  fallback.remove();
  controls.hidden = false;
  panel.classList.add("is-enhanced");
  followLink();
}

document.addEventListener("click", event => {
  const link = event.target.closest(".benchmark-note-mark a");
  if (link) reveal(link.getAttribute("href").slice(1));
});
const revealHash = () => {
  const id = window.location.hash.slice(1);
  if (/-note-\d+$/.test(id)) reveal(id)?.scrollIntoView({ block: "center" });
};
window.addEventListener("hashchange", revealHash);
revealHash();
