/* The tool chooser: show the table that belongs to the chosen sentence. */
(function () {
  var cases = JSON.parse(document.getElementById("tool-data").textContent);
  var none = document.getElementById("none"), near = document.getElementById("near");
  document.addEventListener("sentence:change", function (ev) {
    var v = ev.detail, c = cases[[v.doc, v.script, v.age, v.capture].join("|")];
    var shown = [c.table].concat(c.also), holder = document.getElementById("tables");
    Array.prototype.forEach.call(holder.querySelectorAll("[data-table]"), function (el) {
      el.hidden = shown.indexOf(el.getAttribute("data-table")) === -1;
    });
    shown.forEach(function (id) {          /* the case's table first, then the others offered with it */
      var el = holder.querySelector('[data-table="' + id + '"]');
      if (el) holder.appendChild(el);
    });
    var preset = document.getElementById("preset");
    preset.querySelector("span").textContent = c.preset || "";
    preset.hidden = !c.preset;
    none.hidden = c.exact;
    near.hidden = c.exact || !c.table;
    var why = document.getElementById("why");
    why.textContent = c.why || "";
    why.hidden = !c.why;
  });
  window.sentenceStart();
})();
