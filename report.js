(() => {
  "use strict";
  const field = id => document.getElementById(id);
  const form = field("report-form"), message = field("message"), email = field("email");
  const button = form.querySelector("button"), label = button.textContent;
  const receipt = field("receipt"), alternative = field("alternative"), feedback = field("feedback");
  function newReportId() {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    return Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
  }
  let pending = false, reportId = newReportId();

  message.addEventListener("input", () => { button.disabled = pending || !message.value.trim(); });
  button.disabled = !message.value.trim();
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const data = {id: reportId, product: "site", message: message.value.trim()};
    if (pending || form.hidden || !data.message) return;
    if (email.value.trim()) data.email = email.value.trim();
    pending = button.disabled = message.readOnly = email.readOnly = true;
    receipt.textContent = feedback.textContent = "";
    button.textContent = button.dataset.sending;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch("https://donate.heocr.org/v1/report", {
        method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data),
        signal: controller.signal, credentials: "omit", referrerPolicy: "no-referrer", redirect: "error"
      });
      if (response.status !== 201) throw Error();
      const {number} = await response.json();
      if (typeof number !== "string" || !/^[0-9A-F]{12}$/.test(number)) throw Error();
      reportId = newReportId();
      form.reset();
      form.hidden = alternative.hidden = true;
      const id = document.createElement("bdi");
      id.dir = "ltr";
      id.textContent = number;
      receipt.replaceChildren(receipt.dataset.sent + " ", id);
    } catch {
      receipt.textContent = receipt.dataset.failed;
      alternative.open = true;
    } finally {
      clearTimeout(timeout);
      pending = button.disabled = message.readOnly = email.readOnly = false;
      button.textContent = label;
      receipt.scrollIntoView({block: "nearest"});
    }
  });
  for (const copy of document.querySelectorAll("[data-copy]")) {
    copy.hidden = false;
    copy.addEventListener("click", async () => {
      const text = copy.dataset.copy === "address" ? field("address").textContent :
        message.value.trim() || field("template").textContent;
      try {
        await navigator.clipboard.writeText(text);
        feedback.textContent = feedback.dataset.copied;
      } catch {
        feedback.textContent = feedback.dataset.manual;
      }
    });
  }
  field("mail").addEventListener("click", () => { feedback.textContent = feedback.dataset.hint; });
  alternative.open = false;
  form.hidden = false;
})();
