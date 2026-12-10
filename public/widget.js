/* Insurance Agent chat.
   Floating bubble on any site:  <script src="https://YOUR-SITE/widget.js" defer></script>
   Full-page chat:               <div id="insurance-agent"></div> + the same script tag */
(() => {
  const API = new URL(document.currentScript.src).origin;

  // ── Text ───────────────────────────────────────────────────────────────────
  const T = {
    en: {
      title: "Insurance Agent", sub: "Oman · English & العربية", other: "عربي", otherLabel: "التبديل إلى العربية",
      newQuote: "New quote", close: "Close chat", open: "Get an insurance quote",
      badge: "Instant quotes for Oman", heroTitle: "Cover in a minute.", heroAccent: "Every rial explained.",
      heroText: "Answer a few quick questions and get a real price, line by line. No forms, no phone calls, no guesswork.",
      askTitle: "Not ready for a quote? Ask anything",
      suggestions: ["Is theft covered under comprehensive cover?", "Does home insurance cover flood damage?",
        "Does travel insurance work for a Schengen visa?"],
      trust: ["Prices from published rules, not AI guesses", "5% VAT always included", "Fully bilingual"],
      placeholder: "Type an answer, or ask anything…", send: "Send",
      note: "Quotes are indicative. The insurer's policy wording applies.",
      step: (s, n) => `${s} of ${n}`, quoteOf: (p) => `${p} quote`,
      total: "Your price", range: "Your price range", perYear: "a year, VAT included",
      perTrip: "for the whole trip, VAT included", monthly: (m) => `That's about ${m} a month`,
      breakdown: "How it adds up", details: "What you told us", instant: "Indicative",
      footer: "Curious? Try “what if…”, or tell me what to change.",
      error: "That didn't go through. Check your connection and try again.",
      products: {
        motor: ["Motor", "Comprehensive or third party", "Motor insurance"],
        life: ["Life", "For the people who count on you", "Life insurance"],
        home: ["Home", "Your walls and what's inside", "Home insurance"],
        health: ["Health", "Care for you and your family", "Health insurance"],
        travel: ["Travel", "Schengen-ready trip cover", "Travel insurance"],
      },
      whatif: { motor: "What if I had 1 accident?", life: "What if I didn't smoke?",
        home: "What if I had a security alarm?", health: "What if I chose the premium plan?",
        travel: "What if we went worldwide?" },
    },
    ar: {
      title: "وكيل التأمين", sub: "عُمان · العربية و English", other: "English", otherLabel: "Switch to English",
      newQuote: "عرض جديد", close: "إغلاق المحادثة", open: "احصل على عرض سعر",
      badge: "عروض أسعار فورية في عُمان", heroTitle: "تغطيتك في دقيقة.", heroAccent: "وكل ريال مشروح.",
      heroText: "أجب عن بضعة أسئلة سريعة واحصل على سعر حقيقي، مشروح بنداً بنداً. بلا استمارات ولا مكالمات ولا تخمين.",
      askTitle: "لست مستعداً لعرض سعر؟ اسأل ما تشاء",
      suggestions: ["هل السرقة مغطاة في التأمين الشامل؟", "هل يغطي تأمين المنزل أضرار الفيضانات؟",
        "هل يصلح تأمين السفر لتأشيرة شنغن؟"],
      trust: ["أسعار من قواعد معلنة، لا تخمين", "شاملة ضريبة 5% دائماً", "بالعربية والإنجليزية"],
      placeholder: "اكتب إجابتك، أو اسأل ما تشاء…", send: "إرسال",
      note: "عروض الأسعار استرشادية، وتسري شروط وثيقة شركة التأمين.",
      step: (s, n) => `${s} من ${n}`, quoteOf: (p) => `عرض ${p}`,
      total: "سعرك", range: "نطاق سعرك", perYear: "سنوياً، شامل الضريبة",
      perTrip: "للرحلة كاملة، شامل الضريبة", monthly: (m) => `أي حوالي ${m} شهرياً`,
      breakdown: "كيف يُحسب السعر", details: "ما أخبرتنا به", instant: "استرشادي",
      footer: "فضولي؟ جرّب «ماذا لو…»، أو أخبرني بما تريد تغييره.",
      error: "لم يتم الإرسال. تحقق من اتصالك وحاول مرة أخرى.",
      products: {
        motor: ["سيارة", "شامل أو ضد الغير", "تأمين السيارات"],
        life: ["حياة", "لمن يعتمدون عليك", "تأمين الحياة"],
        home: ["منزل", "جدرانك وما بداخلها", "تأمين المنزل"],
        health: ["صحي", "رعاية لك ولعائلتك", "التأمين الصحي"],
        travel: ["سفر", "تغطية تناسب تأشيرة شنغن", "تأمين السفر"],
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

  // Eight-point star tile (Omani geometric motif), used faintly behind the hero and the quote ticket
  const STAR = (color, alpha) => `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='56' viewBox='0 0 56 56'%3E%3Cg fill='none' stroke='${color}' stroke-opacity='${alpha}' stroke-width='1'%3E%3Crect x='17' y='17' width='22' height='22'/%3E%3Crect x='17' y='17' width='22' height='22' transform='rotate(45 28 28)'/%3E%3Ccircle cx='28' cy='28' r='4'/%3E%3C/g%3E%3C/svg%3E")`;

  // ── Styles ─────────────────────────────────────────────────────────────────
  const css = `
  :host { all: initial; }
  .app { --bg:#f6f1e8; --surface:#fffcf7; --surface-2:#faf5ec; --ink:#1b1814; --muted:#6c655b; --line:#e7dece;
    --brand:#16233f; --brand-2:#24365e; --brand-ink:#fbf7ef; --accent:#b8862b; --accent-2:#d4a24c; --accent-ink:#1d1406;
    --tint:#f1e7d4; --good:#2f7d4f; --ring:rgba(184,134,43,.45);
    --shadow:0 1px 2px rgba(40,30,10,.05), 0 10px 30px -12px rgba(40,30,10,.18);
    --pattern:${STAR("%23b8862b", ".22")};
    --sans:"Manrope","IBM Plex Sans Arabic",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
    --serif:"Fraunces","IBM Plex Sans Arabic",Georgia,"Times New Roman",serif;
    font:15px/1.55 var(--sans); color:var(--ink); background:var(--bg); display:flex; flex-direction:column;
    height:100%; min-height:0; -webkit-font-smoothing:antialiased; }
  @media (prefers-color-scheme: dark) { .app { --bg:#0e1116; --surface:#161a21; --surface-2:#12151b; --ink:#efe8dc;
    --muted:#9c978e; --line:#272c35; --brand:#23345a; --brand-2:#2c4170; --brand-ink:#f3ede2; --accent:#e0b25a;
    --accent-2:#ecc477; --accent-ink:#1a1206; --tint:#262017; --good:#6cc28c; --ring:rgba(224,178,90,.5);
    --shadow:0 1px 2px rgba(0,0,0,.5), 0 12px 32px -12px rgba(0,0,0,.6); --pattern:${STAR("%23e0b25a", ".12")}; } }
  *, *::before, *::after { box-sizing:border-box; }
  [dir=rtl] * { letter-spacing:0 !important; }
  button { font:inherit; color:inherit; }
  :focus-visible { outline:3px solid var(--ring); outline-offset:2px; }
  .ic { display:inline-grid; flex:none; } .ic svg { width:20px; height:20px; display:block; }

  .top { display:flex; align-items:center; gap:12px; padding:12px 18px; border-bottom:1px solid var(--line);
    background:color-mix(in srgb, var(--bg) 82%, transparent); backdrop-filter:blur(14px); position:relative; z-index:1; }
  .logo, .av { display:grid; place-items:center; color:var(--accent-2); flex:none; background:var(--brand);
    box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--accent) 35%, transparent); }
  .logo { width:38px; height:38px; border-radius:12px; }
  .brand { flex:1; min-width:0; }
  .brand b { display:block; font:600 18px/1.15 var(--serif); letter-spacing:-.01em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .brand small { display:block; color:var(--muted); font-size:12px; font-weight:500; }
  .tbtn { border:1px solid var(--line); background:var(--surface); border-radius:999px; padding:7px 13px; font-size:13px;
    font-weight:700; cursor:pointer; display:inline-flex; gap:6px; align-items:center; white-space:nowrap; transition:border-color .15s, color .15s; }
  .tbtn .ic svg { width:16px; height:16px; }
  .tbtn:hover { border-color:var(--accent); color:var(--accent); }
  .tbtn.x { padding:7px; } .tbtn[hidden] { display:none; }

  .progress { padding:12px 18px 0; } .progress[hidden] { display:none; }
  .progress .wrap, .inner, .dock .wrap { max-width:760px; margin:0 auto; }
  .progress .lbl { display:flex; justify-content:space-between; font-size:12px; color:var(--muted); font-weight:700;
    text-transform:uppercase; letter-spacing:.08em; margin-bottom:7px; }
  .bar { height:4px; border-radius:99px; background:var(--line); overflow:hidden; }
  .bar i { display:block; height:100%; border-radius:inherit; background:linear-gradient(90deg, var(--accent), var(--accent-2)); transition:width .5s cubic-bezier(.2,.8,.2,1); }

  .scroll { flex:1; overflow-y:auto; overflow-x:hidden; position:relative; overscroll-behavior:contain; }
  .inner { padding:20px 18px 8px; display:flex; flex-direction:column; gap:16px; }

  .hero { text-align:center; padding:40px 4px 8px; position:relative; }
  .hero::before { content:""; position:absolute; z-index:-1; left:50%; top:-60px; width:100vw; height:420px; transform:translateX(-50%);
    background:var(--pattern); -webkit-mask-image:radial-gradient(ellipse 50% 60% at 50% 35%, #000, transparent 75%);
    mask-image:radial-gradient(ellipse 50% 60% at 50% 35%, #000, transparent 75%); pointer-events:none; }
  .welcome { position:relative; z-index:0; }
  .badge { display:inline-flex; gap:7px; align-items:center; font-size:12px; font-weight:700; color:var(--accent);
    text-transform:uppercase; letter-spacing:.1em; }
  .badge::before, .badge::after { content:""; width:22px; height:1px; background:currentColor; opacity:.6; }
  .hero h1 { font:600 clamp(32px, 6vw, 54px)/1.04 var(--serif); letter-spacing:-.03em; margin:16px auto 14px; max-width:640px; text-wrap:balance; }
  .hero h1 em { display:block; font-style:italic; font-weight:500; color:var(--accent); }
  [dir=rtl] .hero h1 em { font-style:normal; }
  .hero p { color:var(--muted); max-width:480px; margin:0 auto; font-size:16px; text-wrap:pretty; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(136px, 1fr)); gap:10px; margin-top:30px; }
  .card { text-align:start; background:var(--surface); border:1px solid var(--line); border-radius:18px; padding:16px 14px 15px;
    cursor:pointer; display:flex; flex-direction:column; gap:14px; box-shadow:var(--shadow);
    transition:transform .2s cubic-bezier(.2,.8,.2,1), border-color .2s, box-shadow .2s; }
  .card:hover { transform:translateY(-3px); border-color:var(--accent); }
  .card:hover .ci { background:var(--brand); color:var(--accent-2); }
  .ci { width:40px; height:40px; border-radius:12px; display:grid; place-items:center; background:var(--tint); color:var(--brand); flex:none; transition:background .2s, color .2s; }
  @media (prefers-color-scheme: dark) { .ci { color:var(--accent); } }
  .card b { font:600 17px/1.2 var(--serif); display:block; } .card small { font-size:12.5px; color:var(--muted); line-height:1.4; display:block; margin-top:4px; }
  .label { font-size:11.5px; text-transform:uppercase; letter-spacing:.1em; color:var(--muted); font-weight:700; margin:32px 2px 10px; }
  .sugg { display:grid; gap:8px; }
  .sugg button { text-align:start; display:flex; align-items:center; gap:12px; padding:13px 16px; border-radius:14px;
    border:1px solid var(--line); background:var(--surface); cursor:pointer; font-size:14.5px; font-weight:500; transition:border-color .15s; }
  .sugg button .ic { color:var(--accent); }
  .sugg button::after { content:"→"; margin-inline-start:auto; color:var(--muted); transition:transform .15s; }
  [dir=rtl] .sugg button::after { content:"←"; }
  .sugg button:hover { border-color:var(--accent); } .sugg button:hover::after { transform:translateX(3px); color:var(--accent); }
  [dir=rtl] .sugg button:hover::after { transform:translateX(-3px); }
  .trust { display:flex; flex-wrap:wrap; justify-content:center; gap:8px 22px; margin:28px 0 6px; color:var(--muted); font-size:12.5px; font-weight:500; }
  .trust span { display:inline-flex; align-items:center; gap:6px; } .trust .ic { color:var(--accent); } .trust .ic svg { width:15px; height:15px; }

  .row { display:flex; gap:10px; align-items:flex-end; animation:in .3s cubic-bezier(.2,.8,.2,1) both; }
  .row.user { justify-content:flex-end; }
  .av { width:30px; height:30px; border-radius:10px; } .av .ic svg { width:16px; height:16px; }
  .bubble { max-width:min(82%, 600px); padding:11px 15px; border-radius:20px; white-space:pre-wrap; overflow-wrap:anywhere; }
  .bot .bubble { background:var(--surface); border:1px solid var(--line); border-end-start-radius:6px; box-shadow:var(--shadow); }
  .user .bubble { background:var(--brand); color:var(--brand-ink); border-end-end-radius:6px; font-weight:500; }
  .bubble b { font-weight:700; }
  .typing .bubble { display:flex; gap:5px; padding:16px 17px; }
  .typing i { width:7px; height:7px; border-radius:50%; background:var(--accent); animation:blink 1.2s infinite; }
  .typing i:nth-child(2) { animation-delay:.15s; } .typing i:nth-child(3) { animation-delay:.3s; }

  .quote { width:min(100% - 40px, 520px); margin-inline-start:40px; background:var(--surface); border:1px solid var(--line);
    border-radius:22px; overflow:hidden; box-shadow:var(--shadow); animation:in .4s cubic-bezier(.2,.8,.2,1) both; }
  .q-ticket { background:var(--pattern) right -20px top -20px / 56px, linear-gradient(160deg, var(--brand-2), var(--brand)); color:var(--brand-ink); }
  .q-head { display:flex; align-items:center; gap:10px; padding:16px 18px 6px; }
  .q-head .ci { background:rgba(255,255,255,.08); color:var(--accent-2); }
  .q-head b { flex:1; font:600 17px/1.2 var(--serif); }
  .tag { font-size:10.5px; font-weight:800; color:var(--accent-2); border:1px solid color-mix(in srgb, var(--accent-2) 50%, transparent);
    padding:3px 9px; border-radius:999px; white-space:nowrap; text-transform:uppercase; letter-spacing:.08em; }
  .q-total { padding:8px 18px 20px; }
  .q-total .lbl { font-size:11.5px; font-weight:700; text-transform:uppercase; letter-spacing:.1em; opacity:.7; }
  .amt { display:flex; align-items:baseline; gap:8px; direction:ltr; margin-top:4px; }
  [dir=rtl] .amt { justify-content:flex-end; }
  .amt .cur { font-size:15px; font-weight:800; color:var(--accent-2); letter-spacing:.06em; }
  .amt .num { font:600 48px/1 var(--serif); letter-spacing:-.03em; font-variant-numeric:lining-nums tabular-nums; }
  .amt.rng .num { font-size:34px; }
  .per { font-size:13px; opacity:.75; margin-top:6px; }
  .per b { font-weight:700; opacity:1; color:var(--accent-2); }
  details { border-top:1px solid var(--line); }
  summary { list-style:none; cursor:pointer; padding:14px 18px; font-weight:700; font-size:14px; display:flex; justify-content:space-between; align-items:center; }
  summary::-webkit-details-marker { display:none; }
  summary::after { content:""; width:7px; height:7px; border-right:2px solid var(--accent); border-bottom:2px solid var(--accent);
    transform:rotate(45deg) translateY(-2px); transition:transform .2s; }
  details[open] summary::after { transform:rotate(225deg) translateY(-2px); }
  .lines { padding:0 18px 16px; display:grid; gap:8px; font-size:14px; }
  .line { display:flex; justify-content:space-between; gap:16px; }
  .line span:first-child { color:var(--muted); }
  .line span:last-child { font-variant-numeric:tabular-nums; font-weight:700; direction:ltr; unicode-bidi:isolate; text-align:end; white-space:nowrap; }
  .line.neg span:last-child { color:var(--good); }
  .line.sum { border-top:1px dashed var(--line); padding-top:10px; margin-top:3px; }
  .line.sum span { color:var(--ink); font-weight:800; }
  .q-foot { padding:13px 18px; font-size:13px; color:var(--muted); background:var(--surface-2); border-top:1px solid var(--line); }

  .dock { padding:8px 18px calc(12px + env(safe-area-inset-bottom)); }
  .chips { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:10px; } .chips:empty { display:none; }
  .chip { border:1px solid var(--line); background:var(--surface); color:var(--ink); border-radius:999px; padding:8px 16px;
    font-size:14px; font-weight:700; cursor:pointer; box-shadow:var(--shadow); animation:in .25s ease both; transition:border-color .15s, background .15s, color .15s; }
  .chip:hover { border-color:var(--accent); color:var(--accent); }
  .chip.ghost { background:transparent; box-shadow:none; color:var(--muted); }
  .composer { display:flex; align-items:center; gap:8px; background:var(--surface); border:1px solid var(--line);
    border-radius:18px; padding:6px; padding-inline-start:18px; box-shadow:var(--shadow); transition:border-color .15s, box-shadow .15s; }
  .composer:focus-within { border-color:var(--accent); box-shadow:0 0 0 4px color-mix(in srgb, var(--accent) 16%, transparent), var(--shadow); }
  .composer input { flex:1; min-width:0; border:0; outline:0; background:transparent; font:inherit; font-size:16px; color:var(--ink); padding:9px 0; }
  .composer input::placeholder { color:var(--muted); }
  .send { width:42px; height:42px; border-radius:13px; border:0; background:var(--brand); color:var(--accent-2); display:grid; place-items:center;
    cursor:pointer; flex:none; transition:transform .1s, opacity .15s, background .15s; }
  .send:hover:not(:disabled) { background:var(--brand-2); }
  .send:disabled { opacity:.35; cursor:default; } .send:not(:disabled):active { transform:scale(.93); }
  [dir=rtl] .send .ic { transform:scaleX(-1); }
  .note { text-align:center; font-size:11.5px; color:var(--muted); margin:9px 0 0; }

  .fab { position:fixed; bottom:24px; right:24px; width:62px; height:62px; border-radius:20px; border:0; color:#ecc477; cursor:pointer;
    background:linear-gradient(160deg, #24365e, #16233f); box-shadow:0 14px 34px -8px rgba(22,35,63,.55), inset 0 0 0 1px rgba(212,162,76,.35);
    display:grid; place-items:center; z-index:2147483000; transition:transform .2s cubic-bezier(.2,.8,.2,1); }
  .fab:hover { transform:translateY(-2px) rotate(-3deg); } .fab .ic svg { width:26px; height:26px; }
  .panel { position:fixed; bottom:100px; right:24px; width:min(410px, calc(100vw - 32px)); height:min(690px, calc(100dvh - 124px));
    border-radius:24px; overflow:hidden; box-shadow:0 30px 70px -20px rgba(0,0,0,.4); z-index:2147483000; animation:pop .25s cubic-bezier(.2,.8,.2,1) both; }
  .panel[hidden] { display:none; }
  .panel .tbtn .txt { display:none; }
  .panel .hero { padding-top:14px; } .panel .hero h1 { font-size:30px; } .panel .hero p { font-size:14px; }
  .panel .quote { width:100%; margin-inline-start:0; } .panel .bubble { max-width:86%; }
  @media (max-width: 480px) {
    .panel { inset:0; width:auto; height:auto; border-radius:0; }
    .fab[aria-expanded=true] { display:none; }
    .tbtn .txt { display:none; }
    .quote { width:100%; margin-inline-start:0; }
    .hero { padding-top:24px; }
  }
  @keyframes in { from { opacity:0; transform:translateY(8px); } }
  @keyframes pop { from { opacity:0; transform:translateY(14px) scale(.97); } }
  @keyframes blink { 0%, 80%, 100% { opacity:.25; transform:none; } 40% { opacity:1; transform:translateY(-3px); } }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation:none !important; transition:none !important; } }`;

  // Fonts are loaded on the page itself (shadow DOM can't declare them); skipped if the page already has them
  const FONTS = "https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,500;0,9..144,600;1,9..144,500" +
    "&family=Manrope:wght@400;500;700;800&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap";
  if (!document.querySelector(`link[href="${FONTS}"]`)) {
    document.head.appendChild(Object.assign(document.createElement("link"), { rel: "stylesheet", href: FONTS }));
  }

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
          h("span", { class: "badge" }, s.badge),
          h("h1", {}, s.heroTitle, " ", h("em", {}, s.heroAccent)), h("p", {}, s.heroText)),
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
        h("div", { class: "q-ticket" },
        h("div", { class: "q-head" }, h("span", { class: "ci" }, icon(q.type)),
          h("b", {}, s.products[q.type]?.[2] || q.title), h("span", { class: "tag" }, s.instant)),
        h("div", { class: "q-total" },
          h("div", { class: "lbl" }, isRange ? s.range : s.total),
          h("div", { class: "amt" + (isRange ? " rng" : "") }, h("span", { class: "cur" }, "OMR"),
            h("span", { class: "num" }, nums.map(fmt).join(" – "))),
          h("div", { class: "per" }, q.type === "travel" ? s.perTrip : s.perYear),
          q.monthly ? h("div", { class: "per" }, h("b", {}, s.monthly(money(q.monthly)))) : null)),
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
