/* Playbook view tracking for Columbia Baseball.
   Sends one line per event to the "Playbook Tracker" Google script, which writes it
   to the PlaybookLog tab of the CHS Baseball App spreadsheet.

   To connect it: paste the script's web app URL (ends in /exec) between the quotes below.
   With no URL, the playbook works normally and nothing is tracked. */
(function () {
  const LOG_URL = "https://script.google.com/macros/s/AKfycbz7DuBFTTv7De2eq5lkuyQoRBUizUPs55M7N_egM3GOLIJ79lGZNY9qPn5vRcn1ahfS/exec";

  const KEY = "pb_player";
  const qs = new URLSearchParams(location.search);
  const session = Math.random().toString(36).slice(2, 9) + Date.now().toString(36);
  const device = /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent) ? "Phone" : "Computer";

  const store = {
    get() { try { return localStorage.getItem(KEY) || ""; } catch (e) { return ""; } },
    set(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  };

  let player = (qs.get("p") || "").trim();
  // The app's Demo account opens the playbook with ?p=Demo: nothing is logged or remembered on the device.
  const isDemo = n => n.toLowerCase() === "demo";
  if (player) { if (!isDemo(player)) store.set(player); } else player = store.get();

  const queue = [];
  let lastView = "", lastKey = "", lastAt = 0;
  let started = false;
  let current = "";           // play currently on screen
  let visibleSince = Date.now(), activeMs = 0;

  function send(e, c, d) {
    if (!LOG_URL || !player || isDemo(player)) return;
    const body = new URLSearchParams({
      action: "log", player, event: e, component: c || "", detail: d == null ? "" : String(d),
      session, device
    });
    try { if (navigator.sendBeacon && navigator.sendBeacon(LOG_URL, body)) return; } catch (err) {}
    fetch(LOG_URL, { method: "POST", mode: "no-cors", body, keepalive: true }).catch(() => {});
  }

  function log(e, c, d) {
    if (c && e === "Viewed") {
      current = c;
      if (c === lastView) return;          // same play re-selected (e.g. switching runner chips)
      lastView = c;
    }
    const k = e + "|" + c + "|" + d, now = Date.now();
    if (k === lastKey && now - lastAt < 2000) return;
    lastKey = k; lastAt = now;
    if (!player || !started) { queue.push([e, c, d]); return; }
    send(e, c, d);
  }

  function flushTime() {
    if (document.visibilityState === "visible") { activeMs += Date.now() - visibleSince; visibleSince = Date.now(); }
    const secs = Math.round(activeMs / 1000);
    activeMs = 0;
    if (secs >= 5) send("Time", current, secs);
  }
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") flushTime(); else visibleSince = Date.now();
  });
  window.addEventListener("pagehide", flushTime);

  function setPlayer(name) {
    player = name; store.set(name); started = true;
    send("Opened", "", "");
    queue.splice(0).forEach(([e, c, d]) => send(e, c, d));
    renderChip();
  }

  // ---------- "Who are you?" screen ----------
  const css = `
  .pb-ov{position:fixed;inset:0;background:rgba(0,0,0,.82);z-index:999;display:flex;align-items:center;justify-content:center;padding:18px}
  .pb-box{background:#161616;border:1px solid #2c2c2c;border-top:3px solid #c8102e;border-radius:14px;padding:22px;max-width:380px;width:100%;color:#f5f5f5;font-family:Inter,system-ui,sans-serif}
  .pb-box h2{font-family:Oswald,sans-serif;text-transform:uppercase;letter-spacing:.04em;margin:0 0 6px;font-size:24px}
  .pb-box p{color:#a3a3a3;font-size:14px;line-height:1.45;margin:0 0 14px}
  .pb-box select,.pb-box input{width:100%;padding:12px;border-radius:9px;border:1px solid #2c2c2c;background:#1e1e1e;color:#f5f5f5;font-size:16px;margin-bottom:12px;font-family:inherit}
  .pb-box button{width:100%;padding:12px;border-radius:9px;border:0;background:#c8102e;color:#fff;font-weight:700;font-size:15px;cursor:pointer;font-family:inherit}
  .pb-box button:disabled{opacity:.4;cursor:default}
  .pb-chip{position:fixed;left:12px;bottom:12px;z-index:50;background:#161616;border:1px solid #2c2c2c;color:#a3a3a3;border-radius:999px;padding:6px 12px;font:600 12px Inter,system-ui,sans-serif;cursor:pointer}
  .pb-chip b{color:#f5f5f5}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  function ask() {
    const ov = document.createElement("div"); ov.className = "pb-ov";
    ov.innerHTML = `<div class="pb-box" role="dialog" aria-label="Pick your name">
      <h2>Who's studying?</h2>
      <p>Pick your name so Coach knows you've been in the playbook. You'll only do this once on this device.</p>
      <select id="pb-sel"><option value="">Loading names…</option></select>
      <input id="pb-txt" placeholder="Type your full name" style="display:none">
      <button id="pb-go" disabled>That's me</button></div>`;
    document.body.appendChild(ov);
    const sel = ov.querySelector("#pb-sel"), txt = ov.querySelector("#pb-txt"), go = ov.querySelector("#pb-go");
    const useText = () => { sel.style.display = "none"; txt.style.display = ""; txt.focus(); };
    const ready = () => { go.disabled = !(sel.style.display === "none" ? txt.value.trim() : sel.value); };
    sel.onchange = ready; txt.oninput = ready;
    go.onclick = () => {
      const name = sel.style.display === "none" ? txt.value.trim() : sel.value;
      if (!name) return;
      ov.remove(); setPlayer(name);
    };
    const timer = setTimeout(useText, 8000);
    fetch(LOG_URL + "?action=roster").then(r => r.json()).then(names => {
      clearTimeout(timer);
      if (!Array.isArray(names) || !names.length) return useText();
      sel.innerHTML = '<option value="">Select your name</option>' +
        names.map(n => `<option></option>`).join("") +
        '<option value="Guest">Coach / parent / just looking</option>';
      names.forEach((n, i) => { const o = sel.options[i + 1]; o.value = n; o.textContent = n; });
      sel.style.display = ""; txt.style.display = "none"; ready();
    }).catch(() => { clearTimeout(timer); useText(); });
  }

  let chip = null;
  function renderChip() {
    if (!player) return;
    if (!chip) {
      chip = document.createElement("button"); chip.className = "pb-chip";
      chip.title = "Not you? Tap to switch";
      chip.onclick = () => { if (confirm("Switch to a different player on this device?")) { player = ""; store.set(""); chip.remove(); chip = null; ask(); } };
      document.body.appendChild(chip);
    }
    chip.innerHTML = "Studying as <b></b>";
    chip.querySelector("b").textContent = player;
  }

  window.PBTrack = { log };

  function start() {
    if (!LOG_URL) return;
    started = true;
    if (player) { send("Opened", "", ""); queue.splice(0).forEach(([e, c, d]) => send(e, c, d)); renderChip(); }
    else ask();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
