/* HeOCR open leaderboard: sorting, filters, the per-system notes. No framework, no network.
   The table is complete in the HTML (it works and reads fine without this script); this only reorders and hides.
   Markup it expects: table.lb-table; one <tbody class="lb-entry" data-type="open|restricted|free-closed|paid" data-run="local|cloud"> per system,
   holding tr.lb-row (cells with data-k="<column key>" and data-v="<number>") and tr.lb-note-row;
   sortable <th data-k> with a button.lb-sort; filter buttons [data-filter]; select#lb-sortsel; .lb-count. */
(function () {
  "use strict";
  var root = document.querySelector(".lb"); if (!root) return;
  var table = root.querySelector(".lb-table"); if (!table) return;
  var entries = Array.prototype.slice.call(table.querySelectorAll("tbody.lb-entry"));
  var L = root.dataset; // data-best-label, data-count ("{n}" of "{t}"), data-notes-open / data-notes-closed are not needed
  var defaultSort = root.dataset.defaultSort || "avg";
  var state = { k: defaultSort, dir: 1, filters: {} };
  var bestLabel = L.bestLabel || "";

  // notes: collapsed behind the small icon; open by default without the script
  entries.forEach(function (tb) {
    var btn = tb.querySelector(".lb-notes-btn"), row = tb.querySelector(".lb-note-row");
    if (!btn || !row) return;
    row.hidden = true; btn.hidden = false; btn.setAttribute("aria-expanded", "false");
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") !== "true";
      btn.setAttribute("aria-expanded", String(open)); row.hidden = !open; tb.classList.toggle("has-open", open);
    });
  });

  function cell(tb, k) { return tb.querySelector('[data-k="' + k + '"]'); }
  function val(tb, k) { var c = cell(tb, k); if (!c || c.dataset.v === "" || c.dataset.v == null) return null; var n = Number(c.dataset.v); return isNaN(n) ? c.dataset.v : n; }
  function ineligible(tb, k) { var c = cell(tb, k); return c && c.dataset.eligible === "false"; }
  function visible() { return entries.filter(function (tb) { return !tb.hidden; }); }

  function apply() {
    // filter
    entries.forEach(function (tb) {
      var f = state.filters, t = tb.dataset.type, r = tb.dataset.run;
      tb.hidden = (f.open && t !== "open") || (f.local && r !== "local") || (f.nopaid && t === "paid");
    });
    // sort: missing values always last; date and size can go either way
    var k = state.k, dir = state.dir;
    entries = entries.slice().sort(function (a, b) {
      var x = val(a, k), y = val(b, k);
      if (x === null && y === null) return 0; if (x === null) return 1; if (y === null) return -1;
      if (Boolean(ineligible(a, k)) !== Boolean(ineligible(b, k))) return ineligible(a, k) ? 1 : -1;
      return (x < y ? -1 : x > y ? 1 : 0) * dir;
    });
    entries.forEach(function (tb) { table.appendChild(tb); });
    // The rank uses scores, even when the table is sorted by date or size.
    var shown = visible();
    var setSort = table.querySelector('thead th[data-set][data-k="' + k + '"]');
    var rankKey = setSort ? k : defaultSort;
    var scores = shown.filter(function (tb) { return !ineligible(tb, rankKey); })
      .map(function (tb) { return val(tb, rankKey); }).filter(function (v) { return v !== null; });
    shown.forEach(function (tb) {
      var v = val(tb, rankKey), rank = null;
      if (v !== null && !ineligible(tb, rankKey)) {
        var lower = scores.filter(function (score) { return score < v; }).length;
        var tied = scores.filter(function (score) { return score === v; }).length;
        rank = lower + (rankKey === "avg" ? 1 : (tied + 1) / 2);
      }
      var p = tb.querySelector(".lb-pos span"); if (p) p.textContent = rank === null ? "–" : String(rank);
      tb.querySelector(".lb-pos").classList.toggle("top", rank !== null && rank <= 3);
    });
    // the best in each column, among the systems shown
    table.querySelectorAll("thead th[data-set]").forEach(function (th) {
      var key = th.dataset.k, min = null;
      shown.forEach(function (tb) { var c = tb.querySelector('[data-k="' + key + '"]'), v = val(tb, key); if (c && c.dataset.eligible !== "false" && typeof v === "number" && (min === null || v < min)) min = v; });
      entries.forEach(function (tb) {
        var c = tb.querySelector('[data-k="' + key + '"]'); if (!c) return; var s = c.querySelector(".lb-v"); if (!s) return;
        var best = !tb.hidden && c.dataset.eligible !== "false" && min !== null && val(tb, key) === min;
        s.classList.toggle("benchmark-best", best);
        var sr = s.querySelector(".benchmark-sr-only"); if (best && !sr && bestLabel) { sr = document.createElement("span"); sr.className = "benchmark-sr-only"; sr.textContent = " (" + bestLabel + ")"; s.appendChild(sr); }
        if (!best && sr) sr.remove();
      });
    });
    // headers, the sorted column, the select, the count
    table.querySelectorAll("thead th[data-k]").forEach(function (th) {
      if (th.dataset.k === k) th.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending"); else th.removeAttribute("aria-sort");
    });
    table.querySelectorAll("td.sorted").forEach(function (c) { c.classList.remove("sorted"); });
    table.querySelectorAll('td[data-k="' + k + '"]').forEach(function (c) { c.classList.add("sorted"); });
    var sel = root.querySelector("#lb-sortsel"); if (sel) sel.value = k + (dir === 1 ? "" : ":desc");
    var cnt = root.querySelector(".lb-count");
    if (cnt) cnt.textContent = (cnt.dataset.tpl || "{n} / {t}").replace("{n}", shown.length).replace("{t}", entries.length);
    var live = root.querySelector(".lb-live"); if (live) live.textContent = cnt ? cnt.textContent : "";
  }

  // sort by any column: a click on its header; again to reverse (numbers that are errors start lowest-first)
  table.querySelectorAll("thead th[data-k] .lb-sort").forEach(function (b) {
    b.addEventListener("click", function () {
      var k = b.closest("th").dataset.k, start = b.closest("th").dataset.first === "desc" ? -1 : 1;
      if (state.k === k) state.dir = -state.dir; else { state.k = k; state.dir = start; }
      apply();
    });
  });
  var sel = root.querySelector("#lb-sortsel");
  if (sel) sel.addEventListener("change", function () { var p = sel.value.split(":"); state.k = p[0]; state.dir = p[1] === "desc" ? -1 : 1; apply(); });
  root.querySelectorAll("[data-filter]").forEach(function (b) {
    b.addEventListener("click", function () { var on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", String(on)); state.filters[b.dataset.filter] = on; apply(); });
  });
  root.querySelectorAll("[data-js]").forEach(function (el) { el.hidden = false; });
  root.classList.add("is-enhanced");
  apply();
  window.HeOCRLeaderboard = { state: state, apply: apply };
})();
