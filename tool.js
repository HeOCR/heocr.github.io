/* The tool chooser: show the table that belongs to the chosen sentence. */
(function () {
  var cases = JSON.parse(document.getElementById("tool-data").textContent);
  var none = document.getElementById("none"), near = document.getElementById("near");
  document.addEventListener("sentence:change", function (ev) {
    var v = ev.detail, c = cases[[v.doc, v.script, v.age, v.capture].join("|")];
    Array.prototype.forEach.call(document.querySelectorAll("[data-table]"), function (el) {
      el.hidden = el.getAttribute("data-table") !== c.table;
    });
    none.hidden = c.exact;
    near.hidden = c.exact || !c.table;
    var why = document.getElementById("why");
    why.textContent = c.why || "";
    why.hidden = !c.why;
  });
  window.sentenceStart();
})();
