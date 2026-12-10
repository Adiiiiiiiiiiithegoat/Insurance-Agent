/* Insurance Agent chat.
   Floating bubble on any site:  <script src="https://YOUR-SITE/widget.js" defer></script>
   Full-page chat:               <div id="insurance-agent"></div> + the same script tag */
(() => {
  const API = new URL(document.currentScript.src).origin;
  let state = null;  // signed conversation state from the server; a page reload starts a new chat

  const css = `
    :host { all: initial; }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, "Segoe UI", Tahoma, sans-serif; }
    .fab { position: fixed; bottom: 20px; right: 20px; width: 56px; height: 56px; border-radius: 50%;
      border: 0; background: #0f5c4d; color: #fff; font-size: 24px; cursor: pointer;
      box-shadow: 0 4px 14px rgba(0,0,0,.25); z-index: 2147483000; }
    .fab:focus-visible, button:focus-visible, input:focus-visible { outline: 3px solid #f2b705; outline-offset: 2px; }
    .panel { position: fixed; bottom: 88px; right: 20px; width: min(380px, calc(100vw - 40px));
      height: min(560px, calc(100vh - 120px)); background: #fff; border-radius: 14px; display: flex;
      flex-direction: column; overflow: hidden; box-shadow: 0 10px 40px rgba(0,0,0,.25); z-index: 2147483000; }
    .panel[hidden] { display: none; }
    .panel.inline { position: static; width: 100%; height: 100%; border-radius: 0; box-shadow: none; }
    .panel.inline .close { display: none; }
    .panel.inline .log { padding: 16px max(16px, calc((100% - 760px) / 2)); }
    .panel.inline .msg { font-size: 15px; }
    .panel.inline .chips, .panel.inline form { padding-left: max(12px, calc((100% - 760px) / 2));
      padding-right: max(12px, calc((100% - 760px) / 2)); }
    header { background: #0f5c4d; color: #fff; padding: 12px 14px; font-weight: 600; display: flex;
      justify-content: space-between; align-items: center; }
    header button { background: none; border: 0; color: #fff; font-size: 22px; cursor: pointer; line-height: 1; }
    .log { flex: 1; overflow-y: auto; padding: 12px; background: #f5f7f6; display: flex; flex-direction: column; gap: 8px; }
    .msg { max-width: 85%; padding: 9px 12px; border-radius: 12px; white-space: pre-wrap; line-height: 1.45;
      font-size: 14px; color: #1b1b1b; overflow-wrap: anywhere; }
    .bot { background: #fff; border: 1px solid #dde3e1; align-self: flex-start; }
    .user { background: #0f5c4d; color: #fff; align-self: flex-end; }
    .typing { color: #6b7570; font-style: italic; }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; padding: 8px 12px 0; background: #f5f7f6; }
    .chips button { border: 1px solid #0f5c4d; background: #fff; color: #0f5c4d; border-radius: 999px;
      padding: 4px 10px; font-size: 13px; cursor: pointer; }
    form { display: flex; gap: 6px; padding: 10px; border-top: 1px solid #dde3e1; background: #fff; }
    input { flex: 1; border: 1px solid #c5cecb; border-radius: 8px; padding: 9px 10px; font-size: 14px; color: #1b1b1b; }
    form button { border: 0; background: #0f5c4d; color: #fff; border-radius: 8px; padding: 0 14px; cursor: pointer; font-size: 14px; }
    form button:disabled { opacity: .5; cursor: default; }`;

  function mount() {
    const inline = document.getElementById("insurance-agent");
    const host = document.createElement("div");
    if (inline) host.style.height = "100%";
    (inline || document.body).appendChild(host);
    const root = host.attachShadow({ mode: "open" });  // styles can't leak in or out of the host site
    root.innerHTML = `<style>${css}</style>
      <button class="fab" aria-label="Open insurance assistant" aria-expanded="false">💬</button>
      <div class="panel" role="dialog" aria-label="Insurance assistant" hidden>
        <header><span>Insurance Assistant · المساعد التأميني</span>
          <button class="close" aria-label="Close chat">×</button></header>
        <div class="log" aria-live="polite"></div>
        <div class="chips"></div>
        <form><input name="q" autocomplete="off" dir="auto" maxlength="2000"
          aria-label="Your message" placeholder="Ask anything… / اكتب سؤالك…">
          <button type="submit">Send</button></form>
      </div>`;
    const $ = (s) => root.querySelector(s);
    if (inline) { $(".fab").remove(); $(".panel").classList.add("inline"); $(".panel").hidden = false; }
    const fab = $(".fab"), panel = $(".panel"), log = $(".log"), form = $("form"),
      input = $("input"), send = $("form button"), chips = $(".chips");

    // Text only (never innerHTML) so model output can't inject markup; **bold** becomes <b>.
    function add(cls, text) {
      const div = document.createElement("div");
      div.className = "msg " + cls;
      div.dir = "auto";
      text.split(/\*\*(.+?)\*\*/g).forEach((part, i) => {
        if (i % 2) { const b = document.createElement("b"); b.textContent = part; div.appendChild(b); }
        else div.appendChild(document.createTextNode(part));
      });
      log.appendChild(div);
      log.scrollTop = log.scrollHeight;
      return div;
    }

    async function ask(text) {
      text = text.trim();
      if (!text || send.disabled) return;
      chips.remove();
      add("user", text);
      input.value = "";
      send.disabled = true;
      const typing = add("bot typing", "…");
      try {
        const r = await fetch(API + "/api/chat", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, state }),
        });
        const data = await r.json();
        if (r.status === 429) { typing.remove(); add("bot", data.detail); return; }
        if (!r.ok) throw new Error(r.status);
        state = data.state;
        typing.remove();
        add("bot", data.reply);
      } catch (e) {
        typing.remove();
        add("bot", "Sorry, I couldn't reach the server. Please try again.");
      } finally {
        send.disabled = false;
        input.focus();
      }
    }

    ["Motor", "Life", "Home", "Health", "Travel"].forEach((t) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = t;
      b.onclick = () => ask(t);
      chips.appendChild(b);
    });
    add("bot", "Hi! I can quote motor, life, home, health and travel insurance, or answer policy questions. " +
      "Pick one below or just ask.\nمرحباً! يمكنني مساعدتك بالعربية أيضاً.");

    function toggle(open) {
      panel.hidden = !open;
      fab.setAttribute("aria-expanded", open);
      fab.textContent = open ? "×" : "💬";
      if (open) input.focus();
    }
    form.onsubmit = (e) => { e.preventDefault(); ask(input.value); };
    if (inline) { input.focus(); return; }
    fab.onclick = () => toggle(panel.hidden);
    $(".close").onclick = () => { toggle(false); fab.focus(); };
    panel.addEventListener("keydown", (e) => { if (e.key === "Escape") { toggle(false); fab.focus(); } });
  }

  document.body ? mount() : document.addEventListener("DOMContentLoaded", mount);
})();
