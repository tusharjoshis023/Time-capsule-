// ---- Countdown ----
function fmt(ms, short) {
  const s = Math.max(0, Math.floor(ms / 1000));
  const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600),
        m = Math.floor(s % 3600 / 60), sec = s % 60;
  if (short) return d > 0 ? `${d}d ${h}h` : `${h}h ${m}m ${sec}s`;
  return [[d, "days"], [h, "hours"], [m, "minutes"], [sec, "seconds"]]
    .map(([n, l]) => `<span class="unit"><b>${String(n).padStart(2, "0")}</b>${l}</span>`).join("");
}

function tick() {
  document.querySelectorAll(".countdown").forEach(el => {
    const left = new Date(el.dataset.unlock) - Date.now();
    if (left <= 0) {
      if (el.dataset.reload) { location.reload(); }
      else { el.textContent = "ready"; }
      return;
    }
    const short = el.classList.contains("short");
    el[short ? "textContent" : "innerHTML"] = fmt(left, short);
  });
}
tick();
setInterval(tick, 1000);

// ---- Show dates in the visitor's own timezone ----
document.querySelectorAll(".local-date").forEach(el => {
  const d = new Date(el.getAttribute("datetime"));
  if (!isNaN(d)) el.textContent = d.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
});

// ---- Confirm before delete ----
document.querySelectorAll("form[data-confirm]").forEach(f =>
  f.addEventListener("submit", e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));

// ---- Create-capsule form: validation + local time -> UTC ----
const form = document.getElementById("capsule-form");
if (form) {
  const local = document.getElementById("unlock_local");
  const utc = document.getElementById("unlock_utc");
  const err = document.getElementById("form-error");
  const msg = form.querySelector("textarea");
  const count = document.getElementById("count");

  const pad = n => String(n).padStart(2, "0");
  const soon = new Date(Date.now() + 60000);
  local.min = `${soon.getFullYear()}-${pad(soon.getMonth() + 1)}-${pad(soon.getDate())}T${pad(soon.getHours())}:${pad(soon.getMinutes())}`;

  const updateCount = () => count.textContent = msg.value.length;
  msg.addEventListener("input", updateCount); updateCount();

  form.addEventListener("submit", e => {
    let problem = "";
    if (!form.title.value.trim()) problem = "Give your capsule a title.";
    else if (!msg.value.trim()) problem = "Write a message.";
    else if (!local.value) problem = "Pick an unlock date and time.";
    else if (new Date(local.value) <= new Date()) problem = "Pick an unlock date and time in the future.";

    if (problem) {
      e.preventDefault();
      err.textContent = problem;
      err.classList.remove("hidden");
      return;
    }
    utc.value = new Date(local.value).toISOString();
  });
}
