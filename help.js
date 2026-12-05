/* The help page: the steps for the chosen way, and one ready package for it (another on each visit, or on request). */
(function () {
  var data = JSON.parse(document.getElementById("help-data").textContent);
  var box = document.getElementById("package"), another = document.getElementById("another");
  var get = document.getElementById("get"), upload = document.getElementById("upload");
  var name = document.getElementById("pkg-name"), none = document.getElementById("none");
  var current = null, list = [], choice = null;

  function seen(key, set) {
    try {
      if (set === undefined) return parseInt(localStorage.getItem(key), 10);
      localStorage.setItem(key, String(set));
    } catch (e) { return NaN; }
  }
  function offer(step) {
    var key = "heocr-package-" + choice.verb + "-" + choice.device + "-" + choice.size;
    var last = seen(key);
    var i = isNaN(last) ? Math.floor(Math.random() * list.length) : (last + step) % list.length;
    seen(key, i);
    current = list[i];
    get.href = current.url + "?download=true";              /* Hugging Face then sends it as a file */
    name.textContent = data.labels.package + " " + current.code + " · " + data.labels.sheets.replace("{n}", current.pages);
    another.hidden = list.length < 2;
    if (upload) {
      upload.href = data.upload + "?package=" + encodeURIComponent(current.id) + "&lang=" + data.lang;
    }
  }
  document.addEventListener("sentence:change", function (ev) {
    choice = ev.detail;
    Array.prototype.forEach.call(document.querySelectorAll("[data-steps]"), function (el) {
      el.hidden = el.getAttribute("data-steps") !== choice.verb + "-" + choice.device;
    });
    list = data.packages.filter(function (p) {
      return p.verb === choice.verb && String(p.size) === choice.size && p.devices.indexOf(choice.device) !== -1;
    });
    box.hidden = !list.length;
    none.hidden = !!list.length;
    if (list.length) offer(1);
  });
  another.addEventListener("click", function () { offer(1); });
  window.sentenceStart();
})();
