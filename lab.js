(() => {
  "use strict";
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const lang = document.querySelector(".lang-toggle a");
  const rtl = document.documentElement.dir === "rtl";
  const motion = document.getElementById("motion");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  let active, selected, observer, paths = [];
  function setMotion(paused) {
    document.querySelector(".lab").classList.toggle("still", paused);
    motion.textContent = paused ? "▶ " + motion.dataset.play : "Ⅱ " + motion.dataset.pause;
  }
  setMotion(reduce.matches);
  motion.onclick = () => setMotion(!document.querySelector(".lab").classList.contains("still"));
  reduce.addEventListener("change", () => setMotion(reduce.matches));

  const nodes = () => [...active.querySelectorAll(".node")];
  const ns = "http://www.w3.org/2000/svg";
  function draw() {
    const map = active.querySelector(".map");
    const svg = map.querySelector("svg");
    const box = svg.getBoundingClientRect();
    const stacked = getComputedStyle(map).getPropertyValue("--stack").trim() === "yes";
    svg.replaceChildren();
    paths = [];
    const bounds = el => el.getBoundingClientRect();
    const items = nodes();
    for (const from of items) {
      for (const id of from.dataset.to.split(" ").filter(Boolean)) {
        const to = items.find(n => n.dataset.id === id);
        const a = bounds(from), b = bounds(to);
        // On phones route around the outside edges of each two-column
        // group. A wire leaving an upper row must never run behind a card.
        const side = rect => rect.left < box.left + box.width / 2 - 4 ? -1 : 1;
        const last = to.closest(".lane").matches(":last-child");
        const x = (stacked ? (side(a) < 0 ? a.left : a.right) : rtl ? a.left : a.right) - box.left;
        const y = (stacked ? a.top + a.height * .65 : a.top + a.height / 2) - box.top;
        const u = (stacked ? (last ? b.left + b.width / 2 : side(b) < 0 ? b.left : b.right) : rtl ? b.right : b.left) - box.left;
        const v = (stacked ? (last ? b.top : b.top + b.height * .35) : b.top + b.height / 2) - box.top;
        const mx = (x + u) / 2, my = (y + v) / 2;
        const exit = x + side(a) * (7 + items.indexOf(from) % 3 * 3);
        const enter = last ? u : u + side(b) * 8;
        const base = bounds(from.parentElement).bottom - box.top + 10;
        const end = bounds(to.parentElement).top - box.top - 30;
        const d = stacked ? `M${x},${y} Q${exit},${y} ${exit},${y+6} V${base} C${exit},${end} ${enter},${base} ${enter},${end+10} V${v-5} Q${enter},${v} ${u},${v}`
                          : `M${x},${y} C${mx},${y} ${mx},${v} ${u},${v}`;
        const line = document.createElementNS(ns, "g");
        line.style.color = getComputedStyle(from).getPropertyValue("--ink");
        for (const kind of ["rail", "pulse"]) {
          const p = document.createElementNS(ns, "path");
          p.setAttribute("d", d);
          p.setAttribute("class", kind);
          line.append(p);
        }
        for (const [cx, cy] of [[x, y], [u, v]]) {
          const dot = document.createElementNS(ns, "circle");
          dot.setAttribute("cx", cx);
          dot.setAttribute("cy", cy);
          dot.setAttribute("r", 3);
          line.append(dot);
        }
        svg.append(line);
        paths.push({from, to, line});
      }
    }
    show(selected);
  }
  function show(item) {
    // Walk upstream and downstream separately so siblings sharing a hub stay dim.
    const lit = new Set([item]);
    for (const reverse of [true, false]) {
      const visit = node => {
        for (const {from, to} of paths) {
          if ((reverse ? to : from) === node) {
            const next = reverse ? from : to;
            lit.add(next);
            visit(next);
          }
        }
      };
      visit(item);
    }
    for (const {from, to, line} of paths) {
      line.classList.toggle("faint", !!item && !(lit.has(from) && lit.has(to)));
    }
    for (const node of nodes()) {
      node.classList.toggle("lit", lit.has(node));
      node.setAttribute("aria-pressed", node === selected);
    }
    const detail = active.querySelector(".readout");
    const source = item || active.querySelector('[data-id="out"]');
    detail.textContent = source.querySelector("b").textContent + "  ·  " + source.dataset.info;
  }
  function switchTo(hash) {
    const [key, view] = hash.slice(1).split("/");
    const current = tabs.find(t => t.id === "tab-" + key) || tabs[0];
    for (const tab of tabs) {
      tab.tabIndex = tab === current ? 0 : -1;
      tab.setAttribute("aria-selected", tab === current);
      document.getElementById(tab.getAttribute("aria-controls")).hidden = tab !== current;
    }
    const panel = document.getElementById(current.getAttribute("aria-controls"));
    const variants = [...panel.querySelectorAll("article")];
    active = variants.find(x => x.dataset.model === view) || variants[0];
    for (const article of variants) article.hidden = article !== active;
    for (const button of panel.querySelectorAll("[data-view]")) {
      button.setAttribute("aria-pressed", button.dataset.view === active.dataset.model);
      button.onclick = () => choose(current, button.dataset.view);
    }
    lang.hash = hash;
    const strip = current.parentElement;
    if (strip.scrollWidth > strip.clientWidth) {
      const rect = current.getBoundingClientRect();
      strip.scrollLeft += rect.left + rect.width / 2 - strip.getBoundingClientRect().left - strip.clientWidth / 2;
    }
    selected = null;
    observer?.disconnect();
    observer = new ResizeObserver(draw);
    observer.observe(active.querySelector(".map"));
    for (const node of nodes()) {
      observer.observe(node);
      node.onpointerenter = event => { if (event.pointerType === "mouse") show(node); };
      node.onpointerleave = () => show(selected);
      node.onfocus = () => show(node);
      node.onblur = () => show(selected);
      node.onclick = () => {
        selected = selected === node ? null : node;
        show(selected);
      };
    }
    draw();
  }
  function choose(tab, model) {
    const hash = "#" + tab.id.slice(4) + (model ? "/" + model : "");
    history.replaceState(null, "", hash);
    switchTo(hash);
  }
  tabs.forEach((tab, index) => {
    tab.onclick = () => choose(tab);
    tab.onkeydown = event => {
      const delta = rtl ? -1 : 1;
      const to = {ArrowRight: index + delta, ArrowLeft: index - delta, Home: 0, End: tabs.length - 1}[event.key];
      if (to === undefined) return;
      event.preventDefault();
      const next = tabs[(to + tabs.length) % tabs.length];
      choose(next);
      next.focus();
    };
  });
  switchTo(location.hash);
  addEventListener("hashchange", () => { if (!["#main", "#data-map"].includes(location.hash)) switchTo(location.hash); });
  new MutationObserver(draw).observe(document.documentElement, {attributes: true, attributeFilter: ["data-theme"]});
  document.fonts.ready.then(draw);
})();
