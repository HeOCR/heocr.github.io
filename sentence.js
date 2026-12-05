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
  /* Words that depend on one another: the page lists, for each value of the driving word, what the others may be.
     An impossible word moves to what the visitor last had there, or the first possible one, and flashes. */
  var block = document.getElementById("sentence-rules"), rules = block ? JSON.parse(block.textContent) : null;
  var all = {}, memory = {};
  picks.forEach(function (s) {
    all[s.name] = Array.prototype.slice.call(s.options);
    all[s.name].forEach(function (o) { o.setAttribute("data-text", o.text); });
  });
  function settle(flash) {
    if (!rules) return;
    var driver = picks.filter(function (s) { return s.name === rules.driver; })[0];
    var allowed = rules.allowed[driver.value];
    picks.forEach(function (s) {
      var can = allowed[s.name];
      if (!can) return;
      var had = s.value;
      var forms = ((rules.forms || {})[driver.value] || {})[s.name] || {};     /* a word's form can follow the driving word */
      all[s.name].forEach(function (o) { o.text = forms[o.value] || o.getAttribute("data-text"); });
      var options = all[s.name].filter(function (o) { return can.indexOf(o.value) !== -1; });
      while (s.firstChild) s.removeChild(s.firstChild);
      options.forEach(function (o) { s.appendChild(o); });
      var want = can.indexOf(had) !== -1 ? had : [memory[s.name], (rules.fallback || {})[s.name], can[0]].filter(function (v) {
        return can.indexOf(v) !== -1;
      })[0];
      s.value = want;
      show(s);
      if (want !== had) {
        if (can.indexOf(had) === -1 && had) memory[s.name] = had;
        if (flash) {
          s.parentNode.classList.remove("changed");
          void s.parentNode.offsetWidth;
          s.parentNode.classList.add("changed");
        }
      }
    });
  }
  function announce() {
    document.dispatchEvent(new CustomEvent("sentence:change", { detail: values() }));
  }
  picks.forEach(function (s) {
    var wanted = params.get(s.name);
    if (wanted && Array.prototype.some.call(s.options, function (o) { return o.value === wanted; })) s.value = wanted;
    show(s);
    s.addEventListener("change", function () {
      show(s);
      settle(true);
      var q = new URLSearchParams(values());
      history.replaceState(null, "", location.pathname + "?" + q.toString());
      announce();
    });
  });
  settle(false);
  /* pages' own scripts load after this one and call this once they listen */
  window.sentenceStart = announce;
})();
