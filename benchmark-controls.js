/* Notes start collapsed, even on a reload or Back with a note in the URL (owner, 2026-11-29).
   Only a click on a note link, or a new #note in the address bar, opens what hides it. */
let pageLoading = true;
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
  const tables = new Map([...panel.querySelectorAll(".benchmark-table")].map(table => [table.id, table]));

  function render() {
    const view = controls.querySelector("[data-score-view]:checked").value;
    const capture = controls.querySelector("[data-score-capture]:checked")?.value || "pooled";
    const table = tables.get(`${prefix}-${view}-${capture}`);
    if (!table) return;
    if (active.firstElementChild !== table) active.replaceChildren(table);
    status.textContent = table.querySelector("caption").textContent;
  }

  function followLink() {
    const requested = window.location.hash.slice(1);
    const note = requested.match(/^(.*)-(?:note-\d+|reference-note)$/);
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
    const target = note && !pageLoading && reveal(requested);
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
  if (!link) return;
  // A heading's mark leads to the note in whichever view is on screen.
  const panel = link.dataset.notePanel;
  const shown = panel && document.querySelector(`[data-score-panel="${panel}"] [data-score-active] .benchmark-table`);
  if (shown) link.setAttribute("href", `#${shown.id}-reference-note`);
  // Open the note without putting it in the URL, so a reload or Back shows the notes collapsed again.
  event.preventDefault();
  reveal(link.getAttribute("href").slice(1))?.scrollIntoView({ block: "center" });
});
const revealHash = () => {
  const id = window.location.hash.slice(1);
  if (/-(?:note-\d+|reference-note)$/.test(id)) reveal(id)?.scrollIntoView({ block: "center" });
};
window.addEventListener("hashchange", revealHash);
// The browser itself opens a <details> that holds the URL's #target on load; close note boxes again.
if (/-(?:note-\d+|reference-note)$/.test(window.location.hash.slice(1))) {
  for (const box of document.querySelectorAll("details.benchmark-notes[open]")) box.open = false;
  history.replaceState(null, "", window.location.pathname + window.location.search);
}
pageLoading = false;
