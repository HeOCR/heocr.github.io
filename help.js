/* The help page: the steps for the chosen way, and one ready package for it (another on each visit, or on request). */
(function () {
  var data = JSON.parse(document.getElementById("help-data").textContent);
  var box = document.getElementById("package"), another = document.getElementById("another");
  var get = document.getElementById("get"), upload = document.getElementById("upload");
  var name = document.getElementById("pkg-name"), none = document.getElementById("none");
  var fonts = document.getElementById("pack-fonts");
  var current = null, list = [], choice = null;
  var packs = data.packages.filter(function (p) { return !p.manifest_sha256; });
  var staged = data.packages.filter(function (p) { return p.manifest_sha256; });
  var startSearch = location.search, downloadLabel = get.textContent;
  var printPrivacy = document.getElementById("print-privacy");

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
    var download = new URL(current.url);
    if (download.hostname === "huggingface.co") download.searchParams.set("download", "true");
    get.href = download.href;
    var sheets = current.manifest_sha256 ? data.labels.capture_sheets : data.labels.sheets;
    name.textContent = data.labels.package + " " + current.code + " · " + sheets.replace("{n}", current.pages);
    if (fonts) fonts.hidden = !["fill_form", "scan_form"].includes(current.verb);
    another.hidden = list.length < 2;
    if (upload) {
      var intake = new URL(data.upload);
      intake.searchParams.set("package", current.id);
      intake.searchParams.set("lang", data.lang);
      if (current.manifest_sha256) intake.searchParams.set("manifest", current.manifest_sha256);
      upload.href = intake.href;
    }
  }
  document.addEventListener("sentence:change", function (ev) {
    choice = ev.detail;
    Array.prototype.forEach.call(document.querySelectorAll("[data-steps]"), function (el) {
      el.hidden = el.getAttribute("data-steps") !== choice.verb + "-" + choice.device;
    });
    // Only Review can draw fresh pages against the signed-in writer's history.
    var writing = choice.verb === "write";
    if (printPrivacy) printPrivacy.hidden = writing;
    get.toggleAttribute("download", !writing);
    get.textContent = writing ? get.dataset.genre : downloadLabel;
    if (writing) {
      var picker = new URL(data.writing);
      picker.searchParams.set("lang", data.lang);
      picker.searchParams.set("size", choice.size);
      get.href = picker.href;
      if (upload) upload.href = picker.href;
      name.textContent = "";
      box.hidden = false;
      none.hidden = another.hidden = true;
      if (fonts) fonts.hidden = true;
      list = [];
      return;
    }
    list = packs.filter(function (p) {
      return p.verb === choice.verb && String(p.size) === choice.size && p.devices.indexOf(choice.device) !== -1;
    });
    box.hidden = !list.length;
    none.hidden = !!list.length;
    if (list.length) offer(1);
  });
  another.addEventListener("click", function () { if (list.length) offer(1); });
  window.sentenceStart();

  if (staged.length && data.upload) {
    fetch(new URL("/contribute/packs.json", data.upload), { credentials: "omit" })
      .then(function (response) { return response.ok ? response.json() : null; })
      .then(function (publication) {
        if (!publication || !Array.isArray(publication.packs)) return;
        var announced = new Map(publication.packs.map(function (pack) { return [pack.id, pack]; }));
        var available = staged.filter(function (pack) {
          var live = announced.get(pack.id);
          return live && live.manifest_sha256 === pack.manifest_sha256 &&
            live.admission_sha256 === pack.admission_sha256 && live.pdf_sha256 === pack.pdf_sha256;
        });
        var verb = document.querySelector(".pick select[name=verb]");
        Object.keys(data.new_verbs).forEach(function (kind) {
          var group = staged.filter(function (pack) { return pack.verb === kind; });
          if (group.length && group.every(function (pack) { return available.includes(pack); })) {
            verb.add(new Option(data.new_verbs[kind], kind));
            packs.push.apply(packs, group);
          }
        });
        if (location.search !== startSearch) return;
        var requested = new URLSearchParams(startSearch);
        var wanted = requested.get("verb");
        if (!Object.hasOwn(data.new_verbs, wanted) ||
            !Array.from(verb.options).some(function (option) { return option.value === wanted; })) return;
        verb.value = wanted;
        verb.dispatchEvent(new Event("change"));
        var size = document.querySelector(".pick select[name=size]");
        if (Array.from(size.options).some(function (option) { return option.value === requested.get("size"); })) {
          size.value = requested.get("size");
          size.dispatchEvent(new Event("change"));
        }
      }).catch(function () { /* Leave the legacy choices available if Review is unreachable. */ });
  }
})();
