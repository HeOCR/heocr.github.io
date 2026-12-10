/* Enhance the static downloads page with device selection and the copy control. */
(() => {
  const ua = navigator.userAgent;
  const platform = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? "ios"
    : /Android/.test(ua) ? "android" : /Windows/.test(ua) ? "win" : /Macintosh|Mac OS X/.test(ua) ? "mac" : null;
  const phone = window.matchMedia("(max-width: 760px)");
  const list = document.querySelector(".dl-apps");
  const cards = [...list.children];
  const current = cards.find((card) => card.dataset.os === platform);
  if (current) {
    const hero = document.querySelector(`#dl-go [data-for="${platform}"]`);
    if (hero) {
      hero.hidden = false;
      document.querySelector("#dl-go [data-choose]").hidden = true;
    }
    current.classList.add("is-yours");
    const moveCard = () => {
      if (phone.matches) list.prepend(current);
      else if (current !== cards[0]) list.insertBefore(current, cards[cards.indexOf(current) + 1] ?? null);
    };
    moveCard();
    phone.addEventListener("change", moveCard);
  }

  const dev = document.getElementById("dev");
  dev.open = !phone.matches;
  const revealLink = () => {
    const id = location.hash.slice(1);
    const target = document.getElementById(id);
    if (!target) return;
    let opened = false;
    for (let parent = target; parent; parent = parent.parentElement) {
      if (parent instanceof HTMLDetailsElement && !parent.open) {
        parent.open = true;
        opened = true;
      }
    }
    if (opened) target.scrollIntoView();
  };
  revealLink();
  window.addEventListener("hashchange", revealLink);

  const copy = document.querySelector("[data-copy]");
  if (navigator.clipboard && copy) {
    const label = copy.querySelector("span");
    const original = label.textContent;
    let timer;
    copy.hidden = false;
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(copy.dataset.copy);
        label.textContent = copy.dataset.copied;
        clearTimeout(timer);
        timer = setTimeout(() => { label.textContent = original; }, 1600);
      } catch {
        const range = document.createRange();
        range.selectNodeContents(copy.previousElementSibling);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });
  }
})();
