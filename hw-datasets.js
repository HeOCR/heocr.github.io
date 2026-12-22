/* Sort the handwriting-dataset table by a clicked column (name text, numbers, or licence order). */
(function () {
  var table = document.getElementById("hw-table");
  if (!table) return;
  var body = table.tBodies[0];
  table.tHead.addEventListener("click", function (ev) {
    var btn = ev.target.closest(".hw-sort");
    if (!btn) return;
    var th = btn.closest("th");
    var idx = Array.prototype.indexOf.call(th.parentNode.children, th);
    var type = th.getAttribute("data-type");
    var dir = th.getAttribute("aria-sort") === "ascending" ? -1 : 1;
    Array.prototype.forEach.call(th.parentNode.children, function (h) { h.removeAttribute("aria-sort"); });
    th.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");
    var rows = Array.prototype.slice.call(body.rows);
    function key(r) {
      var v = r.cells[idx].getAttribute("data-v");
      return type === "s" ? v : Number(v);
    }
    rows.sort(function (a, b) {
      var x = key(a), y = key(b);
      if (type !== "s") {                       // unknown figures (-1) go last in either direction
        if (x < 0 && y >= 0) return 1;
        if (y < 0 && x >= 0) return -1;
      }
      return (x < y ? -1 : x > y ? 1 : 0) * dir;
    });
    rows.forEach(function (r) { body.appendChild(r); });
  });
})();
