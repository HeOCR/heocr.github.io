/* One-big-sentence pages: each .pick shows its select's chosen words; choices live in the URL; pages listen for "sentence:change". */
(function () {
  var picks = Array.prototype.slice.call(document.querySelectorAll(".pick select"));
  if (!picks.length) return;
  var params = new URLSearchParams(location.search);
  function values() {
    var v = {};
    picks.forEach(function (s) { v[s.name] = s.value; });
    return v;
  }
  function show(s) { s.parentNode.querySelector(".pick-text").textContent = s.options[s.selectedIndex].text; }
  function announce() {
    document.dispatchEvent(new CustomEvent("sentence:change", { detail: values() }));
  }
  picks.forEach(function (s) {
    var wanted = params.get(s.name);
    if (wanted && Array.prototype.some.call(s.options, function (o) { return o.value === wanted; })) s.value = wanted;
    show(s);
    s.addEventListener("change", function () {
      show(s);
      var q = new URLSearchParams(values());
      history.replaceState(null, "", location.pathname + "?" + q.toString());
      announce();
    });
  });
  /* pages' own scripts load after this one and call this once they listen */
  window.sentenceStart = announce;
})();
