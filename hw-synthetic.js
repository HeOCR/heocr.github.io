/* Shows the figures of the point under the pointer or the keyboard focus. Every value is also in the table below the charts. */
document.querySelectorAll(".hs-panel").forEach((panel) => {
  const out = panel.querySelector(".hs-read");
  const rest = out.textContent;
  panel.querySelectorAll(".hs-hit").forEach((hit) => {
    const show = () => {
      const value = document.createElement("strong");
      value.textContent = hit.dataset.value;
      out.replaceChildren(value, " ", hit.dataset.name);
    };
    const hide = () => { out.textContent = rest; };
    hit.addEventListener("pointerenter", show);
    hit.addEventListener("pointerleave", hide);
    hit.addEventListener("focus", show);
    hit.addEventListener("blur", hide);
  });
});
