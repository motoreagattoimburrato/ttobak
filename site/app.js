// ttobak — renders the notes built by `python3 ttobak.py build` (window.TTOBAK, from data.js)
(() => {
  "use strict";

  const DATA = window.TTOBAK || null;
  const CFG = Object.assign({ title: "Things to do", subtitle: "할 일", lang: "en", sections: [] }, DATA && DATA.config);
  const DEFAULTS = Object.assign({ title: CFG.title, subtitle: CFG.subtitle, lang: CFG.lang }, CFG.defaults);

  // ── texts: the page speaks en, it, fr, ko, ja, zh, de, es (notes keep the language they were written in) ──
  // `sec` = names of the four standard sections (keys alert, chat, ticket, email); sections you rename in the config keep your name.
  const I18N = {
    en: {
      native: "English", open: "open", urgent: "urgent", calm: "nothing urgent ✿", all: "All",
      today: "today!", tomorrow: "tomorrow!", inDays: n => `in ${n} days`, overdue: n => `overdue by ${n} d!`,
      noDate: "no date", waiting: "waiting", original: "original", done: "✓ done", seen: "✓ seen",
      toDecide: "who?", reply: "to reply", doneTitle: n => `Done (${n}) ✿`, putBack: "↩ put back",
      inFile: "done in file", empty: "Nothing here. Breathe ☕", close: "close ✕", built: "built", other: "Other",
      bgTitle: n => `In the background (${n}) · low impact, for later`, background: "background",
      edit: "click to edit", language: "Language",
      noData: "No data yet. Run `python3 ttobak.py build` (or `serve`) in the repository folder.",
      sec: { alert: "Alerts", chat: "From chats", ticket: "Tickets", email: "Emails" },
    },
    it: {
      native: "Italiano", open: "aperte", urgent: "urgenti", calm: "niente di urgente ✿", all: "Tutto",
      today: "oggi!", tomorrow: "domani!", inDays: n => `tra ${n} giorni`, overdue: n => `scaduto da ${n} gg!`,
      noDate: "senza data", waiting: "in attesa", original: "originale", done: "✓ fatto", seen: "✓ visto",
      toDecide: "chi?", reply: "da rispondere", doneTitle: n => `Fatti (${n}) ✿`, putBack: "↩ rimetti",
      inFile: "fatto nel file", empty: "Niente qui. Respira ☕", close: "chiudi ✕", built: "generata", other: "Altro",
      bgTitle: n => `In canna (${n}) · basso impatto, per dopo`, background: "in canna",
      edit: "clicca per modificare", language: "Lingua",
      noData: "Ancora nessun dato. Esegui `python3 ttobak.py build` (o `serve`) nella cartella del repository.",
      sec: { alert: "Alert", chat: "Dalle chat", ticket: "Ticket", email: "Email" },
    },
    fr: {
      native: "Français", open: "ouvertes", urgent: "urgentes", calm: "rien d'urgent ✿", all: "Tout",
      today: "aujourd'hui !", tomorrow: "demain !", inDays: n => `dans ${n} jours`, overdue: n => `en retard de ${n} j !`,
      noDate: "sans date", waiting: "en attente", original: "original", done: "✓ fait", seen: "✓ vu",
      toDecide: "qui ?", reply: "à répondre", doneTitle: n => `Faites (${n}) ✿`, putBack: "↩ remettre",
      inFile: "fait dans le fichier", empty: "Rien ici. Respire ☕", close: "fermer ✕", built: "générée", other: "Autre",
      bgTitle: n => `En réserve (${n}) · faible impact, pour plus tard`, background: "en réserve",
      edit: "cliquer pour modifier", language: "Langue",
      noData: "Pas encore de données. Lancez `python3 ttobak.py build` (ou `serve`) dans le dossier du dépôt.",
      sec: { alert: "Alertes", chat: "Des discussions", ticket: "Tickets", email: "E-mails" },
    },
    ko: {
      native: "한국어", open: "진행 중", urgent: "급함", calm: "급한 일 없음 ✿", all: "전체",
      today: "오늘!", tomorrow: "내일!", inDays: n => `${n}일 후`, overdue: n => `${n}일 지남!`,
      noDate: "날짜 없음", waiting: "대기 중", original: "원문", done: "✓ 완료", seen: "✓ 확인",
      toDecide: "누가?", reply: "답할 것", doneTitle: n => `완료 (${n}) ✿`, putBack: "↩ 되돌리기",
      inFile: "파일에서 완료", empty: "여긴 비었어요. 한숨 돌려요 ☕", close: "닫기 ✕", built: "생성", other: "기타",
      bgTitle: n => `보류 (${n}) · 영향 적음, 나중에`, background: "보류",
      edit: "눌러서 수정", language: "언어",
      noData: "아직 데이터가 없어요. 저장소 폴더에서 `python3 ttobak.py build` (또는 `serve`)를 실행하세요.",
      sec: { alert: "알림", chat: "채팅", ticket: "티켓", email: "이메일" },
    },
    ja: {
      native: "日本語", open: "進行中", urgent: "急ぎ", calm: "急ぎはなし ✿", all: "すべて",
      today: "今日！", tomorrow: "明日！", inDays: n => `${n}日後`, overdue: n => `${n}日超過！`,
      noDate: "期限なし", waiting: "待ち", original: "原文", done: "✓ 完了", seen: "✓ 確認",
      toDecide: "担当は？", reply: "返信すること", doneTitle: n => `完了 (${n}) ✿`, putBack: "↩ 戻す",
      inFile: "ファイルで完了", empty: "ここは空っぽ。ひと息つこう ☕", close: "閉じる ✕", built: "作成", other: "その他",
      bgTitle: n => `保留 (${n}) · 影響小、あとで`, background: "保留",
      edit: "クリックで編集", language: "言語",
      noData: "まだデータがありません。リポジトリのフォルダで `python3 ttobak.py build`（または `serve`）を実行してください。",
      sec: { alert: "アラート", chat: "チャット", ticket: "チケット", email: "メール" },
    },
    zh: {
      native: "中文", open: "进行中", urgent: "紧急", calm: "没有紧急事项 ✿", all: "全部",
      today: "今天！", tomorrow: "明天！", inDays: n => `${n} 天后`, overdue: n => `已逾期 ${n} 天！`,
      noDate: "无日期", waiting: "等待中", original: "原文", done: "✓ 完成", seen: "✓ 已看",
      toDecide: "谁来做？", reply: "待回复", doneTitle: n => `已完成 (${n}) ✿`, putBack: "↩ 放回",
      inFile: "文件中已完成", empty: "这里没有事了，歇一口气 ☕", close: "关闭 ✕", built: "生成于", other: "其他",
      bgTitle: n => `搁置 (${n}) · 影响小，以后再说`, background: "搁置",
      edit: "点击编辑", language: "语言",
      noData: "还没有数据。请在仓库文件夹中运行 `python3 ttobak.py build`（或 `serve`）。",
      sec: { alert: "告警", chat: "聊天", ticket: "工单", email: "邮件" },
    },
    de: {
      native: "Deutsch", open: "offen", urgent: "dringend", calm: "nichts Dringendes ✿", all: "Alle",
      today: "heute!", tomorrow: "morgen!", inDays: n => `in ${n} Tagen`, overdue: n => `${n} T. überfällig!`,
      noDate: "ohne Datum", waiting: "wartet", original: "Original", done: "✓ erledigt", seen: "✓ gesehen",
      toDecide: "wer?", reply: "zu antworten", doneTitle: n => `Erledigt (${n}) ✿`, putBack: "↩ zurück",
      inFile: "in der Datei erledigt", empty: "Hier ist nichts. Durchatmen ☕", close: "schließen ✕", built: "erstellt", other: "Sonstiges",
      bgTitle: n => `Im Hintergrund (${n}) · geringe Wirkung, für später`, background: "Hintergrund",
      edit: "zum Bearbeiten klicken", language: "Sprache",
      noData: "Noch keine Daten. Führen Sie `python3 ttobak.py build` (oder `serve`) im Repository-Ordner aus.",
      sec: { alert: "Alarme", chat: "Aus Chats", ticket: "Tickets", email: "E-Mails" },
    },
    es: {
      native: "Español", open: "abiertas", urgent: "urgentes", calm: "nada urgente ✿", all: "Todo",
      today: "¡hoy!", tomorrow: "¡mañana!", inDays: n => `en ${n} días`, overdue: n => `¡vencida hace ${n} d!`,
      noDate: "sin fecha", waiting: "en espera", original: "original", done: "✓ hecho", seen: "✓ visto",
      toDecide: "¿quién?", reply: "por responder", doneTitle: n => `Hechas (${n}) ✿`, putBack: "↩ devolver",
      inFile: "hecho en el archivo", empty: "Aquí no hay nada. Respira ☕", close: "cerrar ✕", built: "generada", other: "Otros",
      bgTitle: n => `En segundo plano (${n}) · bajo impacto, para después`, background: "segundo plano",
      edit: "clic para editar", language: "Idioma",
      noData: "Aún no hay datos. Ejecuta `python3 ttobak.py build` (o `serve`) en la carpeta del repositorio.",
      sec: { alert: "Alertas", chat: "De los chats", ticket: "Tickets", email: "Correos" },
    },
  };
  const LOCALE = { zh: "zh-CN" };                    // BCP 47 tag for the dates
  const PREFS_KEY = "ttobak-prefs";                  // fallback when the page is not served by `ttobak.py serve`
  const localPrefs = JSON.parse(localStorage.getItem(PREFS_KEY) || "{}");
  const pref = k => (k in localPrefs ? (localPrefs[k] || DEFAULTS[k]) : CFG[k]);
  let lang = I18N[pref("lang")] ? pref("lang") : "en";
  let T = I18N[lang];
  const locale = () => LOCALE[lang] || lang;
  document.documentElement.lang = lang;

  // ── doodles: explicit `doodle:` wins, then keywords, then the section icon ──
  // (keywords in the languages of the page, so notes in any of them get a fitting sticker)
  const RULES = [
    [/hotfix|\bbug\b|\bfix\b|patch|cerotto|correctif|버그|修正|バグ|补丁|修复|parche/i, "bandage"],
    [/\bdns\b|slow|\blent|performance|latenc|latenz|throttl|timeout|느림|遅い|慢|langsam|lento/i, "snail"],
    [/disk|disco|space|spazio|storage|pvc|volume|elasticsearch|retention|inode|\blogs?\b|espace|speicher|디스크|ディスク|磁盘|almacenamiento/i, "disk"],
    [/token|secret|auth|ssl|tls|certific|cve|vulnerab|security|sicurezza|sécurité|sicherheit|seguridad|보안|セキュリティ|安全|password|login/i, "lock"],
    [/error|errore|erreur|fehler|fail|crash|outage|panne|오류|エラー|错误|\b5\d\d\b|\b404\b|split-brain/i, "cloud"],
    [/cron|restart|riavvi|redémarr|neustart|reinicio|schedul|\bjob\b|reminder|promemoria|rappel|erinnerung|recordatorio|backup|알림|リマインダー|提醒/i, "alarm"],
    [/\bgit|branch|merge|pipeline|build|release|deploy|commit|\bimage/i, "branch"],
    [/christmas|natale|noël|weihnacht|navidad|holiday|ferie|vacanz|vacances|urlaub|vacaciones|휴가|休暇|假期|new year|capodanno|on-call|reperibil|astreinte|bereitschaft|guardia/i, "tree"],
    [/course|corso|corsi|training|learning|formazione|formation|schulung|curso|documentation|documentaz|dokumentation|문서|ドキュメント|文档/i, "book"],
    [/flow|flusso|flux|interfac|integrat|\bapi\b|webhook|sync/i, "plane"],
  ];
  const doodleOf = (n, sec) => {
    if (n.doodle) return n.doodle;
    const txt = `${n.title} ${n.ask || ""}`;
    for (const [re, d] of RULES) if (re.test(txt)) return d;
    return (sec && sec.icon) || "star";
  };
  const img = (name, cls) => {
    const i = h("img", { class: cls, alt: "", src: `assets/doodles/${name}.svg` });
    i.onerror = () => { i.onerror = null; i.src = "assets/doodles/star.svg"; };
    return i;
  };

  // ── helpers ──────────────────────────────────────────────────────────────
  function h(tag, attrs = {}, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v == null || v === false) continue;
      if (k === "class") e.className = v;
      else if (k.startsWith("on")) e[k] = v;
      else e.setAttribute(k, v);
    }
    for (const k of kids) if (k != null && k !== "" && k !== false) e.append(k);
    return e;
  }
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const days = iso => { if (!iso) return null; const [y, m, d] = iso.split("-").map(Number); return Math.round((new Date(y, m - 1, d) - today) / 864e5); };
  const shortDate = iso => { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d).toLocaleDateString(locale(), { weekday: "short", day: "numeric", month: "short" }); };

  function urgency(n) {
    if (n.urgency) return n.urgency;
    const d = days(n.due);
    if (d !== null && d <= 1) return "hot";
    if (d !== null && d <= 4) return "warm";
    if (n.status === "waiting") return "wait";
    return d === null ? "nodate" : "later";
  }
  function dueLabel(n) {
    if (n.label) return n.label;
    const d = days(n.due);
    if (d === null) return n.due_note || (n.status === "waiting" ? T.waiting : n.status === "background" ? T.background : T.noDate);
    if (d < 0) return T.overdue(-d);
    if (d === 0) return T.today;
    if (d === 1) return `${T.tomorrow} · ${shortDate(n.due)}`;
    return `${T.inDays(d)} · ${shortDate(n.due)}`;
  }
  const WEIGHT = { hot: 0, warm: 1, later: 2, nodate: 3, wait: 4 };
  const byUrgency = (a, b) => (WEIGHT[urgency(a)] - WEIGHT[urgency(b)]) || ((days(a.due) ?? 999) - (days(b.due) ?? 999));

  // ── state ────────────────────────────────────────────────────────────────
  const KEY = "ttobak-done";
  const localDone = new Set(JSON.parse(localStorage.getItem(KEY) || "[]"));
  const save = () => localStorage.setItem(KEY, JSON.stringify([...localDone]));
  let filter = "all";

  const notes = (DATA ? DATA.notes : []);
  const sections = [...CFG.sections];
  for (const n of notes) {
    if (!sections.some(s => s.key === n.source)) {
      sections.push({ key: n.source, name: n.source ? n.source[0].toUpperCase() + n.source.slice(1) : T.other, icon: "star" });
    }
  }
  const sectionOf = n => sections.find(s => s.key === n.source);
  // the four standard sections follow the page language, unless you gave them a name of your own
  const secName = s => (T.sec[s.key] && (!s.name || Object.values(I18N).some(l => l.sec[s.key] === s.name))) ? T.sec[s.key] : s.name;

  // ── what you change from the page: title, subtitle, language ───────────────
  // `ttobak.py serve` keeps them in ttobak.prefs.json; without it (a static copy) they stay in this browser.
  async function setPref(key, value) {
    value = (value || "").split(/\s+/).join(" ").trim().slice(0, 80);
    let saved = false;
    try {
      const r = await fetch("prefs", { method: "POST", headers: { "Content-Type": "application/json", "X-Ttobak": "1" }, body: JSON.stringify({ [key]: value }) });
      saved = r.ok;
    } catch (e) { /* not served by ttobak.py: keep it in the browser */ }
    if (saved) { delete localPrefs[key]; CFG[key] = value || DEFAULTS[key]; }
    else localPrefs[key] = value;
    localStorage.setItem(PREFS_KEY, JSON.stringify(localPrefs));
    if (key === "lang") { lang = I18N[pref("lang")] ? pref("lang") : "en"; T = I18N[lang]; document.documentElement.lang = lang; applyStatic(); }
    render();
  }

  // click the title or the subtitle to rewrite it; Enter saves, Esc cancels, empty goes back to the config
  function editable(el, key) {
    el.classList.add("editable");
    el.onclick = () => {
      if (el.isContentEditable) return;
      let cancelled = false;
      el.contentEditable = "plaintext-only";
      if (el.contentEditable !== "plaintext-only") el.contentEditable = "true";
      el.focus();
      getSelection().selectAllChildren(el);
      el.onkeydown = e => {
        if (e.key === "Enter") { e.preventDefault(); el.blur(); }
        if (e.key === "Escape") { cancelled = true; el.blur(); }
      };
      el.onblur = () => {
        el.contentEditable = "false"; el.onkeydown = el.onblur = null;
        if (cancelled) render(); else setPref(key, el.textContent);
      };
    };
  }

  // ── one sticky note ──────────────────────────────────────────────────────
  function note(n, i, sec) {
    const seed = [...n.id].reduce((a, c) => a + c.charCodeAt(0), 0);
    const rot = ((seed * 37) % 7 - 3) * .55;
    const srot = ((seed * 53) % 5 - 2) * 7;
    const undecided = !n.owner || /^\?|decid/i.test(n.owner);
    const ref = n.ref ? (n.url ? h("a", { class: "ref", href: n.url, target: "_blank", rel: "noopener" }, `${n.ref} ↗`) : h("span", { class: "ref" }, n.ref)) : null;

    const bg = n.status === "background";
    const el = h("article", { class: `note ${bg ? "nodate bg compact" : urgency(n)}${!bg && sec && sec.compact ? " compact" : ""}`, style: `--r:${rot}deg; --sr:${srot}deg; --d:${i * 60}ms` },
      h("span", { class: "tape" }),
      img(doodleOf(n, sec), "sticker"),
      h("div", { class: "tags" }, h("span", { class: "due" }, dueLabel(n)), ref, n.flag ? h("span", { class: "flag", title: "flag" }, "🚩") : null),
      h("h3", { class: "title" }, n.title),
      (n.from || n.meta) ? h("p", { class: "meta" }, [n.from, n.meta].filter(Boolean).join(" · ")) : null,
      n.ask ? h("p", { class: "ask" }, n.ask) : null,
      n.reply ? h("p", { class: "reply" }, h("b", {}, n.reply_label || T.reply), n.reply) : null,
      h("div", { class: "foot" },
        h("span", { class: "who" }, h("span", { class: `av${undecided ? " q" : ""}` }, undecided ? "?" : n.owner[0].toUpperCase()), undecided ? T.toDecide : n.owner),
        h("button", { class: "btn", onclick: () => open(n) }, T.original),
        h("button", {
          class: "btn done", onclick: () => {
            el.classList.add("leaving");
            setTimeout(() => { localDone.add(n.id); save(); render(); }, 380);
          },
        }, sec && sec.seen ? T.seen : T.done),
      ),
    );
    return el;
  }

  // ── page ─────────────────────────────────────────────────────────────────
  function render() {
    const open_ = notes.filter(n => n.status !== "done" && n.status !== "background" && !localDone.has(n.id));
    const parked = notes.filter(n => n.status === "background" && !localDone.has(n.id));
    const done = notes.filter(n => n.status === "done" || localDone.has(n.id));
    const hot = open_.filter(n => urgency(n) === "hot").length;

    document.title = pref("title");
    title.textContent = pref("title");
    subtitle.textContent = pref("subtitle") || "";
    title.title = subtitle.title = T.edit;
    sub.replaceChildren(
      today.toLocaleDateString(locale(), { weekday: "long", day: "numeric", month: "long" }), " · ",
      h("b", {}, `${open_.length} ${T.open}`), " · ",
      hot ? h("span", { class: "red" }, `${hot} ${T.urgent}`) : T.calm,
      DATA && DATA.generated ? ` · ${T.built} ${DATA.generated.slice(11, 16)}` : "",
    );

    const used = sections.filter(s => notes.some(n => n.source === s.key) || CFG.sections.includes(s));
    chips.replaceChildren(...[["all", T.all, open_.length], ...used.map(s => [s.key, secName(s), open_.filter(n => n.source === s.key).length])]
      .map(([k, label, c]) => h("button", { class: `chip${filter === k ? " on" : ""}`, onclick: () => { filter = k; render(); } }, `${label} · ${c}`)));
    let i = 0;
    sectionsEl.replaceChildren(...used.filter(s => filter === "all" || filter === s.key).map(s => {
      const list = open_.filter(n => n.source === s.key).sort(byUrgency);
      return h("section", { class: "sec" },
        h("div", { class: "sec-head" }, img(s.icon || "star", "ic"), h("h2", {}, secName(s)), h("span", { class: "n" }, `· ${list.length}`), h("span", { class: "line" })),
        list.length ? h("div", { class: "board" }, ...list.map(n => note(n, i++, s))) : h("div", { class: "empty" }, T.empty),
      );
    }));

    // low-impact notes: folded at the bottom, never counted as open or urgent
    bgbox.hidden = !parked.length;
    bgsum.textContent = T.bgTitle(parked.length);
    bglist.replaceChildren(...parked.sort((a, b) => String(b.created || "").localeCompare(String(a.created || "")))
      .map(n => note(n, 0, sectionOf(n))));

    donebox.hidden = !done.length;
    donesum.textContent = T.doneTitle(done.length);
    donelist.replaceChildren(...done.map(n => h("div", { class: "donecard" }, h("s", {}, n.title),
      localDone.has(n.id) && n.status !== "done"
        ? h("button", { class: "btn", onclick: () => { localDone.delete(n.id); save(); render(); } }, T.putBack)
        : h("small", {}, T.inFile))));
  }

  function open(n) {
    dlgT.textContent = n.title;
    const customId = n.file && n.id !== n.file.replace(/\.md$/, "") ? n.id : null;
    dlgS.textContent = [n.ref || customId, n.from, n.file].filter(Boolean).join(" · ");
    dlgW.textContent = n.why || "";
    dlgO.textContent = n.original || "—";
    dlg.showModal();
  }

  const $ = id => document.getElementById(id);
  const [title, subtitle, sub, chips, sectionsEl, bgbox, bgsum, bglist, donebox, donesum, donelist, dlg, dlgT, dlgS, dlgW, dlgO, langSel, langLbl] =
    ["title", "subtitle", "sub", "chips", "sections", "bgbox", "bgsum", "bglist", "donebox", "donesum", "donelist", "dlg", "dlg-t", "dlg-s", "dlg-w", "dlg-o", "lang", "lang-l"].map($);

  // texts outside the board: the close button, the language label, the "no data" hint
  function applyStatic() {
    $("dlg-x").textContent = T.close;
    $("nodata").textContent = T.noData;
    langLbl.textContent = "🌐";
    langSel.title = langSel.ariaLabel = T.language;
    langSel.value = lang;
  }
  langSel.replaceChildren(...Object.entries(I18N).map(([code, l]) => h("option", { value: code }, l.native)));
  langSel.onchange = () => setPref("lang", langSel.value);
  $("dlg-x").onclick = () => dlg.close();
  editable(title, "title");
  editable(subtitle, "subtitle");
  applyStatic();

  if (!DATA) { $("nodata").hidden = false; donebox.hidden = true; bgbox.hidden = true; return; }
  render();
  // reload every 10 minutes to pick up new notes (local "done" marks are kept), but never while you are typing
  setInterval(() => { if (!dlg.open && !document.activeElement.isContentEditable) location.reload(); }, 10 * 60e3);
})();
