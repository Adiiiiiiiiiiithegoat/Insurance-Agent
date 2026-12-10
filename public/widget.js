/* Insurance Agent chat.
   Floating bubble on any site:  <script src="https://YOUR-SITE/widget.js" defer></script>
   Full-page chat:               <div id="insurance-agent"></div> + the same script tag */
(() => {
  const API = new URL(document.currentScript.src).origin;

  // ── Text ───────────────────────────────────────────────────────────────────
  const T = {
    en: {
      title: "Insurance Assistant", sub: "Instant quotes · Oman", other: "عربي", otherLabel: "التبديل إلى العربية",
      newQuote: "New quote", close: "Close chat", open: "Open insurance assistant",
      badge: "AI insurance assistant", heroTitle: "Get an insurance quote in under a minute",
      heroText: "Answer a few quick questions. Every price comes from clear pricing rules, never guessed by AI.",
      askTitle: "Or ask about your cover",
      suggestions: ["Is theft covered under comprehensive cover?", "How does the no-claims discount work?",
        "What does third party cover include?"],
      trust: ["Transparent pricing", "5% VAT included", "English & العربية"],
      placeholder: "Type your answer or ask a question…", send: "Send",
      note: "Indicative quotes, not a policy offer. Prices include 5% VAT.",
      step: (s, n) => `Question ${s} of ${n}`, quoteOf: (p) => `${p} quote`,
      total: "Total premium", range: "Estimated range", perYear: "per year, VAT included",
      perTrip: "for this trip, VAT included", monthly: (m) => `About ${m} a month`,
      breakdown: "How we priced it", details: "Your details", instant: "Instant quote",
      footer: "Want to compare? Ask “what if…”, or tell me what to change.",
      error: "Sorry, I couldn't reach the server. Please try again.",
      products: {
        motor: ["Motor", "Comprehensive or third party", "Motor insurance"],
        life: ["Life", "Term, whole or universal", "Life insurance"],
        home: ["Home", "Building and belongings", "Home insurance"],
        health: ["Health", "For you or your family", "Health insurance"],
        travel: ["Travel", "Cover for any trip", "Travel insurance"],
      },
      whatif: { motor: "What if I had 1 accident?", life: "What if I didn't smoke?",
        home: "What if I had a security alarm?", health: "What if I chose the premium plan?",
        travel: "What if we went worldwide?" },
    },
    ar: {
      title: "المساعد التأميني", sub: "عروض أسعار فورية · عُمان", other: "English", otherLabel: "Switch to English",
      newQuote: "عرض جديد", close: "إغلاق المحادثة", open: "فتح المساعد التأميني",
      badge: "مساعد تأمين ذكي", heroTitle: "احصل على عرض سعر تأمين في أقل من دقيقة",
      heroText: "أجب عن بضعة أسئلة سريعة. كل سعر يُحسب بقواعد تسعير واضحة، ولا يخمّنه الذكاء الاصطناعي.",
      askTitle: "أو اسأل عن التغطية",
      suggestions: ["هل السرقة مغطاة في التأمين الشامل؟", "كيف يعمل خصم عدم المطالبة؟", "ماذا يشمل تأمين ضد الغير؟"],
      trust: ["تسعير واضح", "شامل ضريبة 5%", "العربية و English"],
      placeholder: "اكتب إجابتك أو اسأل سؤالاً…", send: "إرسال",
      note: "عروض أسعار استرشادية وليست عرض وثيقة. الأسعار شاملة ضريبة 5%.",
      step: (s, n) => `السؤال ${s} من ${n}`, quoteOf: (p) => `عرض ${p}`,
      total: "إجمالي القسط", range: "النطاق التقديري", perYear: "سنوياً، شامل الضريبة",
      perTrip: "لهذه الرحلة، شامل الضريبة", monthly: (m) => `حوالي ${m} شهرياً`,
      breakdown: "كيف حسبنا السعر", details: "بياناتك", instant: "عرض فوري",
      footer: "تريد المقارنة؟ اسأل «ماذا لو…»، أو أخبرني بما تريد تغييره.",
      error: "عذراً، تعذّر الاتصال بالخادم. يرجى المحاولة مرة أخرى.",
      products: {
        motor: ["سيارة", "شامل أو ضد الغير", "تأمين السيارات"],
        life: ["حياة", "مؤقت أو مدى الحياة", "تأمين الحياة"],
        home: ["منزل", "المبنى والمحتويات", "تأمين المنزل"],
        health: ["صحي", "لك أو لعائلتك", "التأمين الصحي"],
        travel: ["سفر", "تغطية لأي رحلة", "تأمين السفر"],
      },
      whatif: { motor: "ماذا لو كان لدي حادث واحد؟", life: "ماذا لو كنت لا أدخن؟",
        home: "ماذا لو كان لدي جهاز إنذار؟", health: "ماذا لو اخترت الخطة المتميزة؟",
        travel: "ماذا لو سافرنا إلى جميع أنحاء العالم؟" },
    },
  };

  // ── Icons (static markup, stroke style) ────────────────────────────────────
  const I = {
    shield: '<path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    motor: '<path d="M3 13l2.2-5.2A2 2 0 0 1 7 6.5h10a2 2 0 0 1 1.8 1.3L21 13v4a1 1 0 0 1-1 1h-1M3 13v4a1 1 0 0 0 1 1h1M3 13h18M9 18h6"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    life: '<path d="M12 20s-7-4.4-9-9a4.8 4.8 0 0 1 9-3 4.8 4.8 0 0 1 9 3c-2 4.6-9 9-9 9z"/>',
    home: '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
    health: '<path d="M3 12h4l2-5 4 10 2-5h6"/>',
    travel: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    send: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>',
    chat: '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    ask: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.5V14M12 17h.01"/>',
    check: '<path d="M5 12l4 4 10-10"/>',
  };
  const svg = (name) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
    stroke-linecap="round" stroke-linejoin="round">${I[name] || I.shield}</svg>`;

  // ── Styles ─────────────────────────────────────────────────────────────────
  const css = `
  :host { all: initial; }
  .app { --bg:#f3f6f5; --surface:#fff; --surface-2:#f8faf9; --ink:#0e1b17; --muted:#5b6b66; --line:#e1e8e5;
    --brand:#0a6a59; --brand-2:#13907a; --soft:#e6f3ef; --good:#0f7b4f; --ring:rgba(10,106,89,.35);
    --shadow:0 1px 2px rgba(16,24,22,.05), 0 6px 20px rgba(16,24,22,.06);
    font:15px/1.5 "Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue","Noto Sans Arabic",Tahoma,sans-serif;
    color:var(--ink); background:var(--bg); display:flex; flex-direction:column; height:100%; min-height:0;
    -webkit-font-smoothing:antialiased; }
  @media (prefers-color-scheme: dark) { .app { --bg:#0b1210; --surface:#131c19; --surface-2:#0f1714; --ink:#e6eeeb;
    --muted:#95a6a0; --line:#24322d; --brand:#1a9a80; --brand-2:#2bb596; --soft:#143029; --good:#4cc38a;
    --ring:rgba(43,181,150,.45); --shadow:0 1px 2px rgba(0,0,0,.4), 0 8px 24px rgba(0,0,0,.3); } }
  .app.inline { background: radial-gradient(1100px 420px at 50% -180px, var(--soft), transparent 70%), var(--bg); }
  *, *::before, *::after { box-sizing:border-box; }
  [dir=rtl] * { letter-spacing:0 !important; }
  button { font:inherit; color:inherit; }
  :focus-visible { outline:3px solid var(--ring); outline-offset:2px; }
  .ic { display:inline-grid; flex:none; } .ic svg { width:20px; height:20px; display:block; }

  .top { display:flex; align-items:center; gap:12px; padding:12px 16px; border-bottom:1px solid var(--line);
    background:color-mix(in srgb, var(--surface) 88%, transparent); backdrop-filter:blur(12px); }
  .logo, .av { display:grid; place-items:center; color:#fff; flex:none;
    background:linear-gradient(135deg, var(--brand-2), var(--brand)); }
  .logo { width:38px; height:38px; border-radius:11px; box-shadow:0 4px 12px color-mix(in srgb, var(--brand) 30%, transparent); }
  .brand { flex:1; min-width:0; }
  .brand b { display:block; font-size:15.5px; font-weight:650; letter-spacing:-.01em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .brand small { display:flex; align-items:center; gap:6px; color:var(--muted); font-size:12.5px; }
  .brand small::before { content:""; width:7px; height:7px; border-radius:50%; background:#22c55e; box-shadow:0 0 0 3px rgba(34,197,94,.18); }
  .tbtn { border:1px solid var(--line); background:var(--surface); border-radius:999px; padding:6px 12px; font-size:13px;
    font-weight:600; cursor:pointer; display:inline-flex; gap:6px; align-items:center; white-space:nowrap; }
  .tbtn .ic svg { width:16px; height:16px; }
  .tbtn:hover { border-color:var(--brand); color:var(--brand); }
  .tbtn.x { padding:7px; } .tbtn[hidden] { display:none; }

  .progress { padding:10px 16px 0; } .progress[hidden] { display:none; }
  .progress .wrap, .inner, .dock .wrap { max-width:760px; margin:0 auto; }
  .progress .lbl { display:flex; justify-content:space-between; font-size:12.5px; color:var(--muted); font-weight:600; margin-bottom:6px; }
  .bar { height:6px; border-radius:99px; background:var(--line); overflow:hidden; }
  .bar i { display:block; height:100%; border-radius:inherit; background:linear-gradient(90deg, var(--brand-2), var(--brand)); transition:width .4s ease; }

  .scroll { flex:1; overflow-y:auto; position:relative; overscroll-behavior:contain; }
  .inner { padding:20px 16px 8px; display:flex; flex-direction:column; gap:14px; }

  .hero { text-align:center; padding:28px 4px 4px; }
  .badge { display:inline-flex; gap:6px; align-items:center; font-size:12.5px; font-weight:600; color:var(--brand);
    background:var(--soft); padding:4px 11px 4px 9px; border-radius:999px; }
  .badge .ic svg { width:15px; height:15px; }
  .hero h1 { font-size:clamp(25px, 4.4vw, 36px); line-height:1.15; letter-spacing:-.025em; margin:14px auto 10px; font-weight:700; max-width:600px; text-wrap:balance; }
  .hero p { color:var(--muted); max-width:500px; margin:0 auto; font-size:15.5px; text-wrap:pretty; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(132px, 1fr)); gap:10px; margin-top:24px; }
  .card { text-align:start; background:var(--surface); border:1px solid var(--line); border-radius:16px; padding:14px;
    cursor:pointer; display:flex; flex-direction:column; gap:10px; box-shadow:var(--shadow);
    transition:transform .15s ease, border-color .15s ease; }
  .card:hover { transform:translateY(-2px); border-color:color-mix(in srgb, var(--brand) 50%, var(--line)); }
  .ci { width:38px; height:38px; border-radius:11px; display:grid; place-items:center; background:var(--soft); color:var(--brand); flex:none; }
  .card b { font-size:15px; font-weight:650; display:block; } .card small { font-size:12.5px; color:var(--muted); line-height:1.35; display:block; margin-top:2px; }
  .label { font-size:12px; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); font-weight:700; margin:26px 2px 8px; }
  .sugg { display:grid; gap:8px; }
  .sugg button { text-align:start; display:flex; align-items:center; gap:10px; padding:11px 14px; border-radius:12px;
    border:1px solid var(--line); background:var(--surface); cursor:pointer; font-size:14.5px; }
  .sugg button .ic { color:var(--muted); } .sugg button:hover { border-color:var(--brand); }
  .sugg button:hover .ic { color:var(--brand); }
  .trust { display:flex; flex-wrap:wrap; justify-content:center; gap:6px 18px; margin:22px 0 4px; color:var(--muted); font-size:12.5px; }
  .trust span { display:inline-flex; align-items:center; gap:5px; } .trust .ic { color:var(--brand); } .trust .ic svg { width:15px; height:15px; }

  .row { display:flex; gap:10px; align-items:flex-end; animation:in .25s ease both; }
  .row.user { justify-content:flex-end; }
  .av { width:30px; height:30px; border-radius:9px; } .av .ic svg { width:17px; height:17px; }
  .bubble { max-width:min(82%, 600px); padding:10px 14px; border-radius:18px; white-space:pre-wrap; overflow-wrap:anywhere; }
  .bot .bubble { background:var(--surface); border:1px solid var(--line); border-end-start-radius:6px; box-shadow:var(--shadow); }
  .user .bubble { background:var(--brand); color:#fff; border-end-end-radius:6px; }
  .bubble b { font-weight:650; }
  .typing .bubble { display:flex; gap:4px; padding:15px 16px; }
  .typing i { width:7px; height:7px; border-radius:50%; background:var(--muted); animation:blink 1.2s infinite; }
  .typing i:nth-child(2) { animation-delay:.15s; } .typing i:nth-child(3) { animation-delay:.3s; }

  .quote { width:min(100% - 40px, 520px); margin-inline-start:40px; background:var(--surface); border:1px solid var(--line);
    border-radius:20px; overflow:hidden; box-shadow:var(--shadow); animation:in .3s ease both; }
  .q-head { display:flex; align-items:center; gap:10px; padding:14px 16px; }
  .q-head b { flex:1; font-weight:650; }
  .tag { font-size:11.5px; font-weight:700; color:var(--brand); background:var(--soft); padding:3px 9px; border-radius:999px; white-space:nowrap; }
  .q-total { padding:4px 16px 18px; }
  .q-total .lbl { font-size:12.5px; color:var(--muted); font-weight:600; }
  .amt { display:flex; align-items:baseline; gap:8px; direction:ltr; margin-top:2px; }
  [dir=rtl] .amt { justify-content:flex-end; }
  .amt .cur { font-size:16px; font-weight:700; color:var(--muted); }
  .amt .num { font-size:40px; font-weight:750; letter-spacing:-.03em; font-variant-numeric:tabular-nums; line-height:1.1; }
  .amt.rng .num { font-size:30px; }
  .per { font-size:13px; color:var(--muted); margin-top:4px; }
  .per b { color:var(--ink); font-weight:600; }
  details { border-top:1px solid var(--line); }
  summary { list-style:none; cursor:pointer; padding:12px 16px; font-weight:600; font-size:14px; display:flex; justify-content:space-between; align-items:center; }
  summary::-webkit-details-marker { display:none; }
  summary::after { content:""; width:7px; height:7px; border-right:2px solid var(--muted); border-bottom:2px solid var(--muted);
    transform:rotate(45deg) translateY(-2px); transition:transform .2s; }
  details[open] summary::after { transform:rotate(225deg) translateY(-2px); }
  .lines { padding:0 16px 14px; display:grid; gap:7px; font-size:14px; }
  .line { display:flex; justify-content:space-between; gap:16px; }
  .line span:first-child { color:var(--muted); }
  .line span:last-child { font-variant-numeric:tabular-nums; font-weight:600; direction:ltr; unicode-bidi:isolate; text-align:end; white-space:nowrap; }
  .line.neg span:last-child { color:var(--good); }
  .line.sum { border-top:1px dashed var(--line); padding-top:9px; margin-top:2px; }
  .line.sum span { color:var(--ink); font-weight:700; }
  .q-foot { padding:12px 16px; font-size:12.5px; color:var(--muted); background:var(--surface-2); border-top:1px solid var(--line); }

  .dock { padding:8px 16px calc(10px + env(safe-area-inset-bottom)); }
  .chips { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:10px; } .chips:empty { display:none; }
  .chip { border:1px solid color-mix(in srgb, var(--brand) 40%, var(--line)); background:var(--surface); color:var(--brand);
    border-radius:999px; padding:7px 15px; font-size:14px; font-weight:600; cursor:pointer; animation:in .2s ease both; }
  .chip:hover { background:var(--soft); } .chip.ghost { color:var(--ink); border-color:var(--line); }
  .composer { display:flex; align-items:center; gap:8px; background:var(--surface); border:1px solid var(--line);
    border-radius:999px; padding:5px; padding-inline-start:18px; box-shadow:var(--shadow); transition:border-color .15s, box-shadow .15s; }
  .composer:focus-within { border-color:var(--brand); box-shadow:0 0 0 4px color-mix(in srgb, var(--brand) 14%, transparent), var(--shadow); }
  .composer input { flex:1; min-width:0; border:0; outline:0; background:transparent; font:inherit; font-size:16px; color:var(--ink); padding:8px 0; }
  .composer input::placeholder { color:var(--muted); }
  .send { width:40px; height:40px; border-radius:50%; border:0; background:var(--brand); color:#fff; display:grid; place-items:center; cursor:pointer; flex:none; transition:transform .1s, opacity .15s; }
  .send:disabled { opacity:.4; cursor:default; } .send:not(:disabled):active { transform:scale(.93); }
  [dir=rtl] .send .ic { transform:scaleX(-1); }
  .note { text-align:center; font-size:11.5px; color:var(--muted); margin:8px 0 0; }

  .fab { position:fixed; bottom:24px; right:24px; width:60px; height:60px; border-radius:50%; border:0; color:#fff; cursor:pointer;
    background:linear-gradient(135deg, #13907a, #0a6a59); box-shadow:0 10px 30px rgba(10,106,89,.4);
    display:grid; place-items:center; z-index:2147483000; transition:transform .2s; }
  .fab:hover { transform:scale(1.06); } .fab .ic svg { width:26px; height:26px; }
  .panel { position:fixed; bottom:96px; right:24px; width:min(400px, calc(100vw - 32px)); height:min(680px, calc(100dvh - 120px));
    border-radius:22px; overflow:hidden; box-shadow:0 24px 60px rgba(0,0,0,.25); z-index:2147483000; animation:pop .22s ease both; }
  .panel[hidden] { display:none; }
  .panel .tbtn .txt { display:none; }
  .panel .hero { padding-top:10px; } .panel .hero h1 { font-size:22px; } .panel .hero p { font-size:14px; }
  .panel .quote { width:100%; margin-inline-start:0; } .panel .bubble { max-width:86%; }
  @media (max-width: 480px) {
    .panel { inset:0; width:auto; height:auto; border-radius:0; }
    .fab[aria-expanded=true] { display:none; }
    .tbtn .txt { display:none; }
    .quote { width:100%; margin-inline-start:0; }
  }
  @keyframes in { from { opacity:0; transform:translateY(6px); } }
  @keyframes pop { from { opacity:0; transform:translateY(12px) scale(.97); } }
  @keyframes blink { 0%, 80%, 100% { opacity:.25; transform:none; } 40% { opacity:.9; transform:translateY(-3px); } }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation:none !important; transition:none !important; } }`;

  // ── Helpers ────────────────────────────────────────────────────────────────
  function h(tag, props = {}, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "class") el.className = v;
      else if (k === "icon") el.innerHTML = svg(v);  // static icon markup only, never server text
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (v !== false && v != null) el.setAttribute(k, v === true ? "" : v);
    }
    el.append(...kids.flat().filter((c) => c != null && c !== false));
    return el;
  }
  const icon = (name) => h("span", { class: "ic", "aria-hidden": "true", icon: name });
  // Server text is only ever set as text (never innerHTML); **bold** becomes <b>.
  const rich = (text) => String(text).split(/\*\*(.+?)\*\*/g).map((p, i) => (i % 2 ? h("b", {}, p) : p));
  const money = (s) => String(s ?? "").replace(/OMR\s*(-?[\d,]+(?:\.\d+)?)/g, (_, n) =>
    "OMR " + Number(n.replace(/,/g, "")).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));

  // ── App ────────────────────────────────────────────────────────────────────
  function mount() {
    const inlineHost = document.getElementById("insurance-agent");
    const host = h("div", inlineHost ? { style: "height:100%" } : {});
    (inlineHost || document.body).appendChild(host);
    const root = host.attachShadow({ mode: "open" });  // styles can't leak in or out of the host site
    root.appendChild(h("style", {}, css));

    let lang = (navigator.language || "").toLowerCase().startsWith("ar") ? "ar" : "en";
    let state = null, busy = false, welcomeShown = false, progress = null;
    const t = () => T[lang];

    const titleEl = h("b"), subEl = h("small");
    const langBtn = h("button", { class: "tbtn", type: "button", onclick: () => setLang(lang === "en" ? "ar" : "en") });
    const newTxt = h("span", { class: "txt" });
    const newBtn = h("button", { class: "tbtn", type: "button", hidden: true, onclick: reset }, icon("plus"), newTxt);
    const closeBtn = inlineHost ? null : h("button", { class: "tbtn x", type: "button" }, icon("close"));
    const progLbl = h("span"), progStep = h("span"), progFill = h("i");
    const progressEl = h("div", { class: "progress", hidden: true },
      h("div", { class: "wrap" }, h("div", { class: "lbl" }, progLbl, progStep), h("div", { class: "bar" }, progFill)));
    const feed = h("div", { class: "inner", role: "log", "aria-live": "polite" });
    const scroller = h("div", { class: "scroll" }, feed);
    const chips = h("div", { class: "chips" });
    const input = h("input", { autocomplete: "off", dir: "auto", maxlength: "2000", enterkeyhint: "send" });
    const send = h("button", { class: "send", type: "submit" }, icon("send"));
    const noteEl = h("p", { class: "note" });
    const form = h("form", { class: "composer", onsubmit: (e) => { e.preventDefault(); ask(input.value); } }, input, send);
    const app = h("div", { class: "app" + (inlineHost ? " inline" : "") },
      h("header", { class: "top" }, h("div", { class: "logo" }, icon("shield")), h("div", { class: "brand" }, titleEl, subEl),
        langBtn, newBtn, closeBtn),
      progressEl, scroller,
      h("div", { class: "dock" }, h("div", { class: "wrap" }, chips, form, noteEl)));

    // Jump (not smooth-scroll) so a fast reply never leaves the view behind; a quote scrolls to its top.
    const scrollTo = (el) => requestAnimationFrame(() => {
      scroller.scrollTop = el ? el.offsetTop - 12 : scroller.scrollHeight;
    });

    function welcome() {
      const s = t();
      return h("div", { class: "welcome" },
        h("div", { class: "hero" },
          h("span", { class: "badge" }, icon("shield"), s.badge),
          h("h1", {}, s.heroTitle), h("p", {}, s.heroText)),
        h("div", { class: "grid" }, Object.entries(s.products).map(([key, [name, desc]]) =>
          h("button", { class: "card", type: "button", onclick: () => ask(key, { label: name, tapped: true }) },
            h("span", { class: "ci" }, icon(key)), h("span", {}, h("b", {}, name), h("small", {}, desc))))),
        h("div", { class: "label" }, s.askTitle),
        h("div", { class: "sugg" }, s.suggestions.map((q) =>
          h("button", { type: "button", onclick: () => ask(q) }, icon("ask"), h("span", { dir: "auto" }, q)))),
        h("div", { class: "trust" }, s.trust.map((x) => h("span", {}, icon("check"), x))));
    }

    function showWelcome() {
      feed.replaceChildren(welcome());
      welcomeShown = true;
      newBtn.hidden = true;
    }

    function setLang(l) {
      lang = l;
      const s = t();
      app.dir = l === "ar" ? "rtl" : "ltr";
      app.lang = l;
      titleEl.textContent = s.title;
      subEl.textContent = s.sub;
      langBtn.textContent = s.other;
      langBtn.setAttribute("aria-label", s.otherLabel);
      newTxt.textContent = s.newQuote;
      newBtn.setAttribute("aria-label", s.newQuote);
      closeBtn?.setAttribute("aria-label", s.close);
      input.placeholder = s.placeholder;
      input.setAttribute("aria-label", s.placeholder);
      send.setAttribute("aria-label", s.send);
      noteEl.textContent = s.note;
      fab?.setAttribute("aria-label", s.open);
      setProgress(progress);
      if (welcomeShown) showWelcome();
    }

    function setProgress(p) {
      progress = p;
      progressEl.hidden = !p;
      if (!p) return;
      const name = t().products[p.type]?.[0] || p.type;
      progLbl.textContent = t().quoteOf(name);
      progStep.textContent = t().step(p.step, p.total);
      progFill.style.width = `${Math.max(6, ((p.step - 1) / p.total) * 100)}%`;
    }

    function setChips(list) {
      chips.replaceChildren(...list.map((c) =>
        h("button", { class: "chip" + (c.ghost ? " ghost" : ""), type: "button", dir: "auto", onclick: c.run }, c.label)));
    }

    function addRow(role, ...content) {
      const row = h("div", { class: "row " + role },
        role === "user" ? null : h("div", { class: "av" }, icon("shield")), ...content);
      feed.append(row);
      scrollTo();
      return row;
    }
    const addMsg = (role, text) => addRow(role, h("div", { class: "bubble", dir: "auto" }, rich(text)));
    const addTyping = () => addRow("bot typing", h("div", { class: "bubble", "aria-label": "…" }, h("i"), h("i"), h("i")));

    function addQuote(q) {
      const s = t();
      const nums = (q.total || "").match(/-?[\d,]+(?:\.\d+)?/g) || [];
      const fmt = (n) => money("OMR " + n).slice(4);
      const isRange = nums.length > 1;
      const line = ([label, value], cls = "") =>
        h("div", { class: "line " + cls + (String(value).startsWith("-") ? " neg" : "") },
          h("span", { dir: "auto" }, label), h("span", {}, money(value)));
      const card = h("div", { class: "quote" },
        h("div", { class: "q-head" }, h("span", { class: "ci" }, icon(q.type)),
          h("b", {}, s.products[q.type]?.[2] || q.title), h("span", { class: "tag" }, s.instant)),
        h("div", { class: "q-total" },
          h("div", { class: "lbl" }, isRange ? s.range : s.total),
          h("div", { class: "amt" + (isRange ? " rng" : "") }, h("span", { class: "cur" }, "OMR"),
            h("span", { class: "num" }, nums.map(fmt).join(" – "))),
          h("div", { class: "per" }, q.type === "travel" ? s.perTrip : s.perYear),
          q.monthly ? h("div", { class: "per" }, h("b", {}, s.monthly(money(q.monthly)))) : null),
        h("details", { open: true }, h("summary", {}, s.breakdown),
          h("div", { class: "lines" }, q.rows.map((r) => line(r)), line([s.total, q.total], "sum"))),
        h("details", {}, h("summary", {}, s.details), h("div", { class: "lines" }, q.details.map((r) => line(r)))),
        h("div", { class: "q-foot" }, s.footer));
      feed.append(card);
      scrollTo(card);
    }

    function quoteActions(type) {
      const w = t().whatif[type];
      return [w && { label: w, run: () => ask(w) }, { label: t().newQuote, ghost: true, run: reset }].filter(Boolean);
    }

    function reset() {
      if (busy) return;
      state = null;
      setChips([]);
      setProgress(null);
      showWelcome();
      scroller.scrollTop = 0;
      input.focus();
    }

    async function ask(text, { label, tapped } = {}) {
      text = String(text).trim();
      if (!text || busy) return;
      if (welcomeShown) { feed.replaceChildren(); welcomeShown = false; newBtn.hidden = false; }
      setChips([]);
      addMsg("user", label || text);
      input.value = "";
      busy = send.disabled = true;
      const typing = addTyping();
      // Tapped options and digit-only answers keep the chat's language; typed words set it.
      const hasWords = /[A-Za-z؀-ۿ]/.test(text);
      try {
        const r = await fetch(API + "/api/chat", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, state, lang: tapped || !hasWords ? lang : null }),
        });
        const data = await r.json().catch(() => ({}));
        typing.remove();
        if (r.status === 429) { addMsg("bot", data.detail || t().error); return; }
        if (!r.ok) throw new Error(r.status);
        state = data.state;
        if (data.lang && data.lang !== lang) setLang(data.lang);
        if (data.quote) {
          addQuote(data.quote);
          setChips(quoteActions(data.quote.type));
        } else {
          addMsg("bot", data.reply);
          setChips((data.options || []).map((o) => ({ label: o.label, run: () => ask(o.value, { label: o.label, tapped: true }) })));
        }
        setProgress(data.progress);
      } catch {
        typing.remove();
        addMsg("bot", t().error);
      } finally {
        busy = send.disabled = false;
        if (!matchMedia("(pointer: coarse)").matches) input.focus();
      }
    }

    // ── Mount: full page or floating bubble ──────────────────────────────────
    let fab = null;
    if (inlineHost) {
      root.appendChild(app);
    } else {
      fab = h("button", { class: "fab", type: "button", "aria-expanded": "false" }, icon("chat"));
      const panel = h("div", { class: "panel", role: "dialog", hidden: true }, app);
      root.append(fab, panel);
      const toggle = (open) => {
        panel.hidden = !open;
        fab.setAttribute("aria-expanded", open);
        fab.replaceChildren(icon(open ? "close" : "chat"));
        if (open) input.focus(); else fab.focus();
      };
      fab.onclick = () => toggle(panel.hidden);
      closeBtn.onclick = () => toggle(false);
      panel.addEventListener("keydown", (e) => { if (e.key === "Escape") toggle(false); });
    }
    setLang(lang);
    showWelcome();
    if (inlineHost && !matchMedia("(pointer: coarse)").matches) input.focus();
  }

  document.body ? mount() : document.addEventListener("DOMContentLoaded", mount);
})();
