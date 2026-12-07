(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const view = $("#view");

  const STRINGS = {
    zh: {
      "brand": "tts-docker",
      "nav.work": "工作", "nav.models": "模型", "nav.insights": "洞察", "nav.extend": "扩展",
      "nav.overview": "概览", "nav.playground": "试听", "nav.providers": "供应商",
      "nav.routing": "路由", "nav.voices": "音色", "nav.gateway": "网关",
      "nav.usage": "用量", "nav.plugins": "插件", "nav.settings": "设置",
      "top.admin": "管理", "top.adminOn": "管理 ✓", "top.reload": "重载",
      "common.loading": "加载中…", "common.cancel": "取消", "common.save": "保存",
      "common.delete": "删除", "common.edit": "编辑", "common.test": "测试",
      "common.copy": "复制", "common.add": "添加", "common.enabled": "启用",
      "common.disabled": "停用", "common.name": "名称", "common.type": "类型",
      "common.lang": "语言", "common.provider": "供应商", "common.model": "模型",
      "common.voice": "音色", "common.format": "格式", "common.key": "密钥",
      "common.status": "状态", "common.uses": "使用次数",
      "common.error": "出错了", "common.requestFailed": "请求没有完成。",
      "common.needAdmin": "需要管理员密钥", "common.needAdminSub": "用 ADMIN_SECRET 登录后管理供应商、组合和密钥。",
      "common.openAdmin": "输入管理员密钥", "common.adminDefault": "默认是 change-me，建议在 .env 里改掉。",
      "overview.title": "概览", "overview.sub": "供应商、组合、音色与最近 7 天用量。",
      "stat.providers": "供应商", "stat.profiles": "组合", "stat.voices": "音色",
      "stat.keys": "API 密钥", "stat.requests": "请求 (7d)", "stat.audio": "音频 (7d)",
      "stat.enabled": "已启用", "stat.registered": "已注册", "stat.gateway": "网关",
      "stat.chars": "字符", "stat.ok": "成功", "stat.characters": "字符",
      "panel.providerHealth": "供应商健康", "panel.defaultProfile": "默认组合",
      "action.manageRouting": "管理路由",
      "th.provider": "供应商", "th.type": "类型", "th.locality": "位置",
      "th.key": "密钥", "th.model": "模型", "th.name": "名称", "th.status": "状态",
      "th.uses": "使用", "th.day": "日期", "th.requests": "请求", "th.ok": "成功",
      "th.chars": "字符", "th.audio": "音频 (s)",
      "badge.key": "已配置", "badge.noKey": "未配置",
      "empty.providers": "还没有供应商", "empty.profiles": "还没有组合",
      "empty.voices": "还没有注册音色", "empty.keys": "还没有 API 密钥",
      "empty.usage": "暂无数据", "empty.plugins": "没有插件",
      "playground.title": "试听", "playground.sub": "试听一个模型或组合。",
      "field.modelProfile": "模型 / 组合", "field.voice": "音色", "field.text": "文本",
      "field.apiKey": "API 密钥", "action.synth": "合成", "status.synth": "合成中…",
      "status.done": "完成", "placeholder.voice": "选择预设，或输入 voice_id / 名称",
      "placeholder.apiKey": "sk-tts-...", "default.text": "你好，欢迎使用 tts-docker。这是一段测试语音。",
      "toast.textEmpty": "文本为空", "toast.modelsFailed": "加载模型失败",
      "toast.synthFailed": "合成失败",
      "voice.langEn": "en 英语", "voice.langZh": "cmn 中文", "voice.langYue": "yue 粤语",
      "voice.langJa": "ja 日语", "voice.langKo": "ko 韩语", "voice.langFr": "fr 法语",
      "voice.langDe": "de 德语", "voice.langEs": "es 西班牙语", "voice.langRu": "ru 俄语",
      "providers.title": "供应商", "providers.sub": "每个上游引擎的 endpoint、凭据与启停。",
      "action.addProvider": "添加供应商", "dialog.addProvider": "添加供应商",
      "dialog.editProvider": "编辑供应商",
      "field.id": "ID", "field.locality": "位置", "field.enabled": "启用",
      "field.baseUrl": "Base URL", "field.command": "命令（空格分隔，仅 command 类型）",
      "field.options": "选项（JSON）", "field.members": "成员",
      "field.voices": "音色（JSON，可选）", "field.refAudio": "参考音频（克隆）",
      "field.refText": "参考文本", "field.description": "描述",
      "hint.command": "仅 command 类型使用", "hint.adminKey": "环境变量注入的 key 不会写入 config.yaml。",
      "hint.keyKeep": "已配置，留空保持",
      "label.model": "模型", "label.voice": "音色", "label.key": "密钥", "label.presets": "预设",
      "key.configured": "已配置", "key.missing": "未配置",
      "toast.saved": "已保存", "toast.testing": "测试中…", "toast.testOk": "成功",
      "toast.testFailed": "失败", "toast.providerSaved": "供应商已保存",
      "toast.providerDeleted": "供应商已删除", "toast.profileSaved": "组合已保存",
      "toast.voiceRegistered": "音色已注册", "toast.copied": "已复制",
      "toast.keyCreated": "已创建",
      "confirm.deleteProvider": "删除供应商 {id}？", "confirm.deleteProfile": "删除组合 {id}？",
      "confirm.deleteVoice": "删除音色 {id}？", "confirm.deleteKey": "删除密钥 {name}？",
      "error.optionsJson": "选项不是合法 JSON", "error.idRequired": "ID 不能为空",
      "error.membersRequired": "至少需要一个成员", "error.voicesJson": "音色不是合法 JSON",
      "error.profileId": "组合 ID 不能为空", "error.nameRequired": "名称不能为空",
      "routing.title": "路由", "routing.sub": "组合是供应商的链路：主备、顺序与条件。",
      "action.addProfile": "添加组合", "dialog.addProfile": "添加组合",
      "dialog.editProfile": "编辑组合", "action.addMember": "添加成员",
      "role.primary": "主", "role.fallback": "备",
      "voices.title": "音色", "voices.sub": "注册音色、预设音色与插件能力。",
      "action.addVoice": "注册音色", "dialog.registerVoice": "注册音色",
      "panel.providerPresets": "供应商预设", "voice.type.preset": "预设",
      "voice.type.clone": "克隆", "voice.type.design": "设计",
      "gateway.title": "网关", "gateway.sub": "API 密钥、限额与接入示例。",
      "action.createKey": "创建 API 密钥", "dialog.createKey": "创建 API 密钥",
      "panel.keys": "密钥", "panel.examples": "调用示例",
      "status.enabled": "启用", "status.disabled": "停用",
      "action.disable": "停用", "action.enable": "启用",
      "field.name": "名称",
      "usage.title": "用量", "usage.sub": "最近 7 天的请求、字符与音频时长。",
      "panel.byDayProvider": "按天 / 供应商", "stat.requests7": "请求",
      "stat.audio7": "音频",
      "plugins.title": "插件", "plugins.sub": "适配器插件与它们声明的预设。插件市场后续接入。",
      "settings.title": "设置", "settings.sub": "管理员密钥、语言、主题与网关信息。",
      "panel.admin": "管理员", "field.adminSecret": "ADMIN_SECRET",
      "hint.admin": "登录后写入 cookie，不保存在页面。",
      "action.login": "登录", "action.logout": "退出",
      "status.loggedIn": "已登录", "status.loggedOut": "未登录",
      "panel.appearance": "外观", "field.theme": "主题", "field.language": "语言",
      "theme.system": "跟随系统", "theme.light": "浅色", "theme.dark": "深色",
      "lang.system": "跟随时区", "lang.zh": "简体中文", "lang.en": "English",
      "panel.gateway": "网关", "action.reloadConfig": "重新加载配置",
      "toast.reloaded": "已重新加载", "toast.loggedIn": "已登录",
      "toast.loggedOut": "已退出", "error.adminInvalid": "管理员密钥无效",
      "error.adminRequired": "请输入管理员密钥", "admin.title": "管理员",
      "admin.hint": "默认 change-me；登录后写入 cookie，页面不保存。",
      "api.models": "模型", "api.voices": "音色", "api.usage": "用量",
      "api.overview": "概览",
    },
    en: {
      "brand": "tts-docker",
      "nav.work": "Work", "nav.models": "Models", "nav.insights": "Insights", "nav.extend": "Extend",
      "nav.overview": "Overview", "nav.playground": "Playground", "nav.providers": "Providers",
      "nav.routing": "Routing", "nav.voices": "Voices", "nav.gateway": "Gateway",
      "nav.usage": "Usage", "nav.plugins": "Plugins", "nav.settings": "Settings",
      "top.admin": "Admin", "top.adminOn": "Admin ✓", "top.reload": "Reload",
      "common.loading": "Loading…", "common.cancel": "Cancel", "common.save": "Save",
      "common.delete": "Delete", "common.edit": "Edit", "common.test": "Test",
      "common.copy": "Copy", "common.add": "Add", "common.enabled": "Enabled",
      "common.disabled": "Disabled", "common.name": "Name", "common.type": "Type",
      "common.lang": "Language", "common.provider": "Provider", "common.model": "Model",
      "common.voice": "Voice", "common.format": "Format", "common.key": "Key",
      "common.status": "Status", "common.uses": "Uses",
      "common.error": "Error", "common.requestFailed": "The request did not complete.",
      "common.needAdmin": "Admin required", "common.needAdminSub": "Log in with ADMIN_SECRET to manage providers, profiles and keys.",
      "common.openAdmin": "Enter admin secret", "common.adminDefault": "Default is change-me; change it in .env.",
      "overview.title": "Overview", "overview.sub": "Providers, profiles, voices and 7-day usage.",
      "stat.providers": "Providers", "stat.profiles": "Profiles", "stat.voices": "Voices",
      "stat.keys": "API Keys", "stat.requests": "Requests (7d)", "stat.audio": "Audio (7d)",
      "stat.enabled": "enabled", "stat.registered": "registered", "stat.gateway": "gateway",
      "stat.chars": "chars", "stat.ok": "OK", "stat.characters": "Characters",
      "panel.providerHealth": "Provider health", "panel.defaultProfile": "Default profile",
      "action.manageRouting": "Manage Routing",
      "th.provider": "Provider", "th.type": "Type", "th.locality": "Locality",
      "th.key": "Key", "th.model": "Model", "th.name": "Name", "th.status": "Status",
      "th.uses": "Uses", "th.day": "Day", "th.requests": "Requests", "th.ok": "OK",
      "th.chars": "Chars", "th.audio": "Audio (s)",
      "badge.key": "key", "badge.noKey": "no key",
      "empty.providers": "No providers yet", "empty.profiles": "No profiles yet",
      "empty.voices": "No registered voices", "empty.keys": "No API keys yet",
      "empty.usage": "No data yet", "empty.plugins": "No plugins",
      "playground.title": "Playground", "playground.sub": "Try a model or profile.",
      "field.modelProfile": "Model / Profile", "field.voice": "Voice", "field.text": "Text",
      "field.apiKey": "API Key", "action.synth": "Synthesize", "status.synth": "Synthesizing…",
      "status.done": "Done", "placeholder.voice": "Pick a preset or type a voice_id / name",
      "placeholder.apiKey": "sk-tts-...", "default.text": "Hello, welcome to tts-docker. This is a test.",
      "toast.textEmpty": "Text is empty", "toast.modelsFailed": "Failed to load models",
      "toast.synthFailed": "Synthesis failed",
      "voice.langEn": "en English", "voice.langZh": "cmn Chinese", "voice.langYue": "yue Cantonese",
      "voice.langJa": "ja Japanese", "voice.langKo": "ko Korean", "voice.langFr": "fr French",
      "voice.langDe": "de German", "voice.langEs": "es Spanish", "voice.langRu": "ru Russian",
      "providers.title": "Providers", "providers.sub": "Each engine's endpoint, credentials and on/off.",
      "action.addProvider": "Add Provider", "dialog.addProvider": "Add Provider",
      "dialog.editProvider": "Edit Provider",
      "field.id": "ID", "field.locality": "Locality", "field.enabled": "Enabled",
      "field.baseUrl": "Base URL", "field.command": "Command (space separated, command type only)",
      "field.options": "Options (JSON)", "field.members": "Members",
      "field.voices": "Voices (JSON, optional)", "field.refAudio": "Reference audio (clone)",
      "field.refText": "Reference text", "field.description": "Description",
      "hint.command": "Used by command adapters only", "hint.adminKey": "Env-provided keys are not written to config.yaml.",
      "hint.keyKeep": "Configured; leave blank to keep",
      "label.model": "model", "label.voice": "voice", "label.key": "key", "label.presets": "presets",
      "key.configured": "configured", "key.missing": "not configured",
      "toast.saved": "Saved", "toast.testing": "Testing…", "toast.testOk": "ok",
      "toast.testFailed": "failed", "toast.providerSaved": "Provider saved",
      "toast.providerDeleted": "Provider deleted", "toast.profileSaved": "Profile saved",
      "toast.voiceRegistered": "Voice registered", "toast.copied": "Copied",
      "toast.keyCreated": "Created",
      "confirm.deleteProvider": "Delete provider {id}?", "confirm.deleteProfile": "Delete profile {id}?",
      "confirm.deleteVoice": "Delete voice {id}?", "confirm.deleteKey": "Delete key {name}?",
      "error.optionsJson": "Options is not valid JSON", "error.idRequired": "ID is required",
      "error.membersRequired": "At least one member is required", "error.voicesJson": "Voices is not valid JSON",
      "error.profileId": "Profile ID is required", "error.nameRequired": "Name is required",
      "routing.title": "Routing", "routing.sub": "A profile is a chain of providers: primary, fallback and rules.",
      "action.addProfile": "Add Profile", "dialog.addProfile": "Add Profile",
      "dialog.editProfile": "Edit Profile", "action.addMember": "Add member",
      "role.primary": "primary", "role.fallback": "fallback",
      "voices.title": "Voices", "voices.sub": "Registered voices, presets and plugin capabilities.",
      "action.addVoice": "Register voice", "dialog.registerVoice": "Register voice",
      "panel.providerPresets": "Provider presets", "voice.type.preset": "preset",
      "voice.type.clone": "clone", "voice.type.design": "design",
      "gateway.title": "Gateway", "gateway.sub": "API keys, limits and examples.",
      "action.createKey": "Create API Key", "dialog.createKey": "Create API Key",
      "panel.keys": "Keys", "panel.examples": "Examples",
      "status.enabled": "enabled", "status.disabled": "disabled",
      "action.disable": "Disable", "action.enable": "Enable",
      "field.name": "Name",
      "usage.title": "Usage", "usage.sub": "Requests, characters and audio for the last 7 days.",
      "panel.byDayProvider": "By day / provider", "stat.requests7": "Requests",
      "stat.audio7": "Audio",
      "plugins.title": "Plugins", "plugins.sub": "Adapter plugins and their presets. Marketplace later.",
      "settings.title": "Settings", "settings.sub": "Admin secret, language, theme and gateway info.",
      "panel.admin": "Admin", "field.adminSecret": "ADMIN_SECRET",
      "hint.admin": "Stored in a cookie after login; not kept in the page.",
      "action.login": "Log in", "action.logout": "Log out",
      "status.loggedIn": "Logged in", "status.loggedOut": "Not logged in",
      "panel.appearance": "Appearance", "field.theme": "Theme", "field.language": "Language",
      "theme.system": "System", "theme.light": "Light", "theme.dark": "Dark",
      "lang.system": "Auto (timezone)", "lang.zh": "简体中文", "lang.en": "English",
      "panel.gateway": "Gateway", "action.reloadConfig": "Reload config",
      "toast.reloaded": "Reloaded", "toast.loggedIn": "Logged in",
      "toast.loggedOut": "Logged out", "error.adminInvalid": "Invalid admin secret",
      "error.adminRequired": "Enter the admin secret", "admin.title": "Admin",
      "admin.hint": "Default change-me; stored in a cookie, not in the page.",
      "api.models": "Models", "api.voices": "Voices", "api.usage": "Usage",
      "api.overview": "Overview",
    },
  };

  const TITLES = {
    overview: "nav.overview", playground: "nav.playground", providers: "nav.providers",
    routing: "nav.routing", voices: "nav.voices", gateway: "nav.gateway",
    usage: "nav.usage", plugins: "nav.plugins", settings: "nav.settings",
  };

  const state = {
    page: "overview",
    admin: sessionStorage.getItem("tts_admin") === "1",
    apiKey: localStorage.getItem("tts_api_key") || "",
    providers: [],
    profiles: [],
    models: [],
    modelVoices: {},
    registered: [],
  };

  const esc = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));

  function detectLang() {
    const tz = (Intl.DateTimeFormat().resolvedOptions().timeZone || "").toLowerCase();
    const zhZones = [
      "asia/shanghai", "asia/chongqing", "asia/harbin", "asia/urumqi",
      "asia/kashgar", "asia/beijing", "asia/taipei", "asia/hong_kong", "asia/macau",
    ];
    if (zhZones.includes(tz)) return "zh";
    const nav = (navigator.language || "").toLowerCase();
    return nav.startsWith("zh") ? "zh" : "en";
  }

  function currentLang() {
    const setting = localStorage.getItem("tts_lang") || "system";
    return setting === "system" ? detectLang() : setting;
  }

  function t(key) {
    const lang = currentLang();
    return (STRINGS[lang] && STRINGS[lang][key]) || STRINGS.zh[key] || key;
  }

  function tf(key, vars) {
    let text = t(key);
    Object.entries(vars || {}).forEach(([k, v]) => {
      text = text.split(`{${k}}`).join(String(v));
    });
    return text;
  }

  function applyLang() {
    const lang = currentLang();
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
    document.title = t("brand");
    $$("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $("#modalCancel").textContent = t("common.cancel");
    $("#modalSave").textContent = t("common.save");
    $("#reloadBtn").textContent = t("top.reload");
    updateAdminBtn();
    updateLangBtn();
  }

  function updateLangBtn() {
    const lang = currentLang();
    $("#langBtn").textContent = lang === "zh" ? "中" : "EN";
    $("#langBtn").title = lang === "zh" ? "Switch to English" : "切换到中文";
  }

  let toastTimer = null;
  function toast(message, isError = false) {
    const el = $("#toast");
    el.textContent = message;
    el.className = "show" + (isError ? " err" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.className = ""; }, 3000);
  }

  async function request(path, opts = {}) {
    const res = await fetch(path, opts);
    const text = await res.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch { data = text; }
    if (!res.ok) {
      const message = (data && data.error && data.error.message) || (data && data.detail) || res.statusText;
      const err = new Error(message);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  async function adminRequest(path, opts = {}) {
    try {
      const data = await request(path, opts);
      if (!state.admin) {
        state.admin = true;
        sessionStorage.setItem("tts_admin", "1");
        updateAdminBtn();
      }
      return data;
    } catch (error) {
      if (error.status === 401 || error.status === 503) {
        state.admin = false;
        sessionStorage.removeItem("tts_admin");
        updateAdminBtn();
        error.needAdmin = true;
      }
      throw error;
    }
  }

  async function login(secret) {
    if (!secret) throw new Error(t("error.adminRequired"));
    const res = await fetch("/admin/auth/verify", {
      method: "POST",
      headers: { Authorization: `Bearer ${secret}` },
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error((data.error && data.error.message) || t("error.adminInvalid"));
    }
    state.admin = true;
    sessionStorage.setItem("tts_admin", "1");
    updateAdminBtn();
  }

  async function logout() {
    try { await fetch("/admin/auth/logout", { method: "POST" }); } catch { /* ignore */ }
    state.admin = false;
    sessionStorage.removeItem("tts_admin");
    updateAdminBtn();
  }

  function setView(html) {
    let inner = view.querySelector(".view-inner");
    if (!inner) {
      view.innerHTML = '<div class="view-inner"></div>';
      inner = view.querySelector(".view-inner");
    }
    inner.innerHTML = html;
  }

  const pageHead = (title, sub, actions = "") => `
    <div class="page-head">
      <div><h2>${esc(title)}</h2><p>${esc(sub)}</p></div>
      <div class="row">${actions}</div>
    </div>`;

  const stat = (label, value, sub = "") => `
    <div class="card stat">
      <div class="k">${esc(label)}</div>
      <div class="v">${esc(value)}</div>
      <div class="s">${esc(sub)}</div>
    </div>`;

  function needAdminView(error) {
    if (error.needAdmin || error.status === 401) {
      setView(`
        ${pageHead(t("common.needAdmin"), t("common.needAdminSub"))}
        <div class="card pad">
          <p class="muted">${t("common.adminDefault")}</p>
          <div class="row" style="margin-top:12px">
            <button class="btn primary" id="openAdmin2">${t("common.openAdmin")}</button>
          </div>
        </div>`);
      $("#openAdmin2").onclick = openAdminDialog;
      return;
    }
    setView(`
      ${pageHead(t("common.error"), t("common.requestFailed"))}
      <div class="empty">${esc(error.message)}</div>`);
  }

  function applyTheme() {
    const theme = localStorage.getItem("tts_theme") || "system";
    if (theme === "system") document.documentElement.removeAttribute("data-theme");
    else document.documentElement.dataset.theme = theme;
  }

  function updateAdminBtn() {
    $("#adminBtn").textContent = state.admin ? t("top.adminOn") : t("top.admin");
  }

  let modalSaveHandler = null;
  function openModal(title, body, onSave) {
    $("#modalTitle").textContent = title;
    $("#modalBody").innerHTML = body;
    modalSaveHandler = onSave;
    $("#modal").showModal();
  }

  function openAdminDialog() {
    openModal(
      t("admin.title"),
      `<div class="field">
         <label>${t("field.adminSecret")}</label>
         <input class="input" id="adminInput" type="text" placeholder="change-me">
         <span class="hint">${t("admin.hint")}</span>
       </div>`,
      async () => {
        await login(($("#adminInput").value || "").trim());
        toast(t("toast.loggedIn"));
        route();
      }
    );
  }

  function readFileDataURL(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(reader.error || new Error("read failed"));
      reader.readAsDataURL(file);
    });
  }

  // ---------------------------------------------------------------- overview

  async function pageOverview() {
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/overview");
      const total = (data.stats && data.stats.total) || {};
      const providers = data.providers || [];
      const enabled = providers.filter((p) => p.enabled).length;
      const rows = providers.map((p) => `
        <tr>
          <td><span class="dot ${p.enabled ? "on" : "off"}"></span> <span class="mono">${esc(p.id)}</span></td>
          <td>${esc(p.type)}</td>
          <td>${esc(p.locality)}</td>
          <td>${p.has_key ? `<span class="badge green">${t("badge.key")}</span>` : `<span class="badge">${t("badge.noKey")}</span>`}</td>
          <td class="mono">${esc(p.model || "—")}</td>
        </tr>`).join("");

      setView(`
        ${pageHead(t("overview.title"), t("overview.sub"))}
        <div class="grid stats">
          ${stat(t("stat.providers"), providers.length, `${enabled} ${t("stat.enabled")}`)}
          ${stat(t("stat.profiles"), (data.profiles || []).length, data.default_profile || "")}
          ${stat(t("stat.voices"), data.voices || 0, t("stat.registered"))}
          ${stat(t("stat.keys"), data.keys || 0, t("stat.gateway"))}
          ${stat(t("stat.requests"), total.requests || 0)}
          ${stat(t("stat.audio"), `${Math.round(total.audio_seconds || 0)}s`, `${total.characters || 0} ${t("stat.chars")}`)}
        </div>
        <section class="panel">
          <h3>${t("panel.providerHealth")}</h3>
          ${providers.length ? `
            <table class="table">
              <thead><tr>
                <th>${t("th.provider")}</th><th>${t("th.type")}</th><th>${t("th.locality")}</th>
                <th>${t("th.key")}</th><th>${t("th.model")}</th>
              </tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">${t("empty.providers")}</div>`}
        </section>
        <section class="panel">
          <h3>${t("panel.defaultProfile")}</h3>
          <div class="between">
            <span class="mono">${esc(data.default_profile || "—")}</span>
            <a class="btn ghost sm" href="#/routing">${t("action.manageRouting")}</a>
          </div>
        </section>`);
    } catch (error) {
      needAdminView(error);
    }
  }

  // -------------------------------------------------------------- playground

  function refreshPlaygroundVoices() {
    const presets = state.modelVoices[$("#pgModel").value] || [];
    const dl = $("#pgVoices");
    if (!dl) return;
    dl.innerHTML = "";
    const seen = new Set();
    const add = (value, label) => {
      if (!value || seen.has(value)) return;
      seen.add(value);
      const opt = document.createElement("option");
      opt.value = value;
      if (label) opt.label = label;
      dl.appendChild(opt);
    };
    const labels = {
      en: t("voice.langEn"), cmn: t("voice.langZh"), yue: t("voice.langYue"),
      ja: t("voice.langJa"), ko: t("voice.langKo"), fr: t("voice.langFr"),
      de: t("voice.langDe"), es: t("voice.langEs"), ru: t("voice.langRu"),
    };
    presets.forEach((v) => add(v, labels[v] || ""));
    state.registered.forEach((v) => add(v.value, v.label));
  }

  async function loadRegistered() {
    try {
      const key = ($("#pgKey") && $("#pgKey").value.trim()) || state.apiKey;
      const res = await fetch("/v1/audio/voices", {
        headers: key ? { Authorization: `Bearer ${key}` } : {},
      });
      if (!res.ok) {
        state.registered = [];
        return;
      }
      const data = await res.json();
      state.registered = (data.data || []).map((v) => ({
        value: v.id,
        label: `${v.name} (${v.type})`,
      }));
    } catch {
      state.registered = [];
    }
  }

  async function pagePlayground() {
    setView(`
      ${pageHead(t("playground.title"), t("playground.sub"))}
      <div class="card pad">
        <div class="row-2">
          <div class="field">
            <label>${t("field.modelProfile")}</label>
            <select class="select" id="pgModel"></select>
          </div>
          <div class="field">
            <label>${t("field.voice")}</label>
            <input class="input" id="pgVoice" list="pgVoices" placeholder="${t("placeholder.voice")}">
            <datalist id="pgVoices"></datalist>
          </div>
        </div>
        <div class="field">
          <label>${t("field.text")}</label>
          <textarea class="textarea" id="pgText" style="font-family:var(--font);font-size:13px;min-height:110px">${t("default.text")}</textarea>
        </div>
        <div class="row-3">
          <div class="field">
            <label>${t("common.format")}</label>
            <select class="select" id="pgFormat">
              <option value="mp3">mp3</option>
              <option value="wav">wav</option>
              <option value="opus">opus</option>
              <option value="pcm">pcm</option>
            </select>
          </div>
          <div class="field">
            <label>${t("field.apiKey")}</label>
            <input class="input" id="pgKey" placeholder="${t("placeholder.apiKey")}" value="${esc(state.apiKey)}">
          </div>
          <div class="field" style="justify-content:flex-end">
            <label>&nbsp;</label>
            <button class="btn primary" id="pgGo">${t("action.synth")}</button>
          </div>
        </div>
        <div class="row"><span class="muted" id="pgStatus"></span></div>
        <audio id="pgAudio" controls hidden style="width:100%;margin-top:14px"></audio>
      </div>`);

    $("#pgKey").addEventListener("input", () => {
      state.apiKey = $("#pgKey").value.trim();
      localStorage.setItem("tts_api_key", state.apiKey);
    });
    $("#pgModel").addEventListener("change", refreshPlaygroundVoices);
    $("#pgGo").addEventListener("click", async () => {
      const text = ($("#pgText").value || "").trim();
      if (!text) return toast(t("toast.textEmpty"), true);
      const body = {
        model: $("#pgModel").value,
        input: text,
        response_format: $("#pgFormat").value,
      };
      const voice = ($("#pgVoice").value || "").trim();
      if (voice) body.voice = voice;
      const key = ($("#pgKey").value || "").trim();
      $("#pgStatus").textContent = t("status.synth");
      try {
        const res = await fetch("/v1/audio/speech", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(key ? { Authorization: `Bearer ${key}` } : {}),
          },
          body: JSON.stringify(body),
        });
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error((data.error && data.error.message) || JSON.stringify(data));
        }
        const blob = await res.blob();
        const audio = $("#pgAudio");
        audio.hidden = false;
        audio.src = URL.createObjectURL(blob);
        audio.play();
        $("#pgStatus").textContent = `${t("status.done")} · ${blob.size} bytes`;
      } catch (error) {
        $("#pgStatus").textContent = "";
        toast(error.message, true);
      }
    });

    try {
      const data = await request("/v1/models");
      state.models = data.data || [];
      state.modelVoices = {};
      const select = $("#pgModel");
      select.innerHTML = "";
      state.models.forEach((model) => {
        state.modelVoices[model.id] = (model.x_capabilities && model.x_capabilities.voices) || [];
        const option = document.createElement("option");
        option.value = model.id;
        option.textContent = model.id;
        select.appendChild(option);
      });
      await loadRegistered();
      refreshPlaygroundVoices();
    } catch (error) {
      toast(`${t("toast.modelsFailed")}: ${error.message}`, true);
    }
  }

  // --------------------------------------------------------------- providers

  let pluginTypesCache = null;
  async function pluginTypes() {
    if (!pluginTypesCache) {
      const data = await adminRequest("/admin/plugins");
      pluginTypesCache = data.data || [];
    }
    return pluginTypesCache;
  }

  function providerCard(provider) {
    return `
      <div class="card" data-id="${esc(provider.id)}">
        <div class="between">
          <div class="row">
            <span class="dot ${provider.enabled ? "on" : "off"}"></span>
            <strong class="mono">${esc(provider.id)}</strong>
            <span class="badge">${esc(provider.type)}</span>
            <span class="badge ${provider.locality === "online" ? "accent" : ""}">${esc(provider.locality)}</span>
          </div>
          <div class="row">
            <button class="btn ghost sm" data-act="test">${t("common.test")}</button>
            <button class="btn ghost sm" data-act="edit">${t("common.edit")}</button>
            <button class="btn ghost sm" data-act="delete">${t("common.delete")}</button>
            <div class="toggle ${provider.enabled ? "on" : ""}" data-act="toggle"></div>
          </div>
        </div>
        <div class="muted" style="margin-top:10px">
          <div class="mono">${esc(provider.base_url || "—")}</div>
          <div style="margin-top:6px">
            ${t("label.model")} <span class="mono">${esc(provider.model || "—")}</span>
            · ${t("label.voice")} <span class="mono">${esc(provider.voice || "—")}</span>
          </div>
          <div style="margin-top:6px">
            ${t("label.key")} ${provider.has_key ? `${t("key.configured")} ${esc(provider.key_hint)}` : t("key.missing")}
            · ${t("label.presets")} ${(provider.voices || []).slice(0, 4).map(esc).join(", ") || "—"}
          </div>
        </div>
        <div class="result muted" style="margin-top:8px"></div>
      </div>`;
  }

  async function pageProviders() {
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/providers");
      state.providers = data.data || [];
      pluginTypesCache = null;
      setView(`
        ${pageHead(t("providers.title"), t("providers.sub"), `<button class="btn primary" id="addProvider">${t("action.addProvider")}</button>`)}
        <div class="grid cards">
          ${state.providers.map(providerCard).join("") || `<div class="empty">${t("empty.providers")}</div>`}
        </div>`);
      $("#addProvider").onclick = () => providerDialog();
      bindProviderActions();
    } catch (error) {
      needAdminView(error);
    }
  }

  function bindProviderActions() {
    $$("#view .card[data-id]").forEach((card) => {
      const id = card.dataset.id;
      $$("[data-act]", card).forEach((button) => {
        button.onclick = async () => {
          const act = button.dataset.act;
          const provider = state.providers.find((p) => p.id === id);
          if (!provider) return;
          if (act === "toggle") {
            try {
              await adminRequest(`/admin/providers/${encodeURIComponent(id)}/toggle`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ enabled: !provider.enabled }),
              });
              pageProviders();
            } catch (error) { toast(error.message, true); }
          } else if (act === "test") {
            const out = $(".result", card);
            button.disabled = true;
            out.textContent = t("toast.testing");
            try {
              const result = await adminRequest(`/admin/providers/${encodeURIComponent(id)}/test`, { method: "POST" });
              out.textContent = result.ok
                ? `${t("toast.testOk")} · ${result.latency_ms} ms · ${result.bytes} bytes · ${result.format}`
                : `${t("toast.testFailed")}: ${result.error}`;
            } catch (error) {
              out.textContent = error.message;
            }
            button.disabled = false;
          } else if (act === "edit") {
            providerDialog(provider);
          } else if (act === "delete") {
            if (!confirm(tf("confirm.deleteProvider", { id }))) return;
            try {
              await adminRequest(`/admin/providers/${encodeURIComponent(id)}`, { method: "DELETE" });
              pluginTypesCache = null;
              toast(t("toast.providerDeleted"));
              pageProviders();
            } catch (error) { toast(error.message, true); }
          }
        };
      });
    });
  }

  async function providerDialog(existing = null) {
    let types = [];
    try { types = await pluginTypes(); } catch (error) { return toast(error.message, true); }
    const isEdit = Boolean(existing);
    const body = `
      <div class="row-2">
        <div class="field">
          <label>${t("field.id")}</label>
          <input class="input" id="pId" value="${esc(existing ? existing.id : "")}" ${isEdit ? "disabled" : ""} placeholder="xiaomimimo">
        </div>
        <div class="field">
          <label>${t("common.type")}</label>
          <select class="select" id="pType">
            ${types.map((tp) => `<option value="${esc(tp.id)}" ${existing && existing.type === tp.id ? "selected" : ""}>${esc(tp.id)}</option>`).join("")}
          </select>
        </div>
      </div>
      <div class="row-2">
        <div class="field">
          <label>${t("field.locality")}</label>
          <select class="select" id="pLocality">
            <option value="local" ${existing && existing.locality === "local" ? "selected" : ""}>local</option>
            <option value="online" ${existing && existing.locality === "online" ? "selected" : ""}>online</option>
          </select>
        </div>
        <div class="field">
          <label>${t("field.enabled")}</label>
          <select class="select" id="pEnabled">
            <option value="true" ${!existing || existing.enabled ? "selected" : ""}>true</option>
            <option value="false" ${existing && !existing.enabled ? "selected" : ""}>false</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label>${t("field.baseUrl")}</label>
        <input class="input" id="pBase" value="${esc(existing ? existing.base_url : "")}" placeholder="https://api.example.com/v1">
      </div>
      <div class="row-2">
        <div class="field">
          <label>${t("common.model")}</label>
          <input class="input" id="pModel" value="${esc(existing ? existing.model : "")}" placeholder="mimo-v2.5-tts">
        </div>
        <div class="field">
          <label>${t("common.voice")}</label>
          <input class="input" id="pVoice" value="${esc(existing ? existing.voice : "")}" placeholder="冰糖 / auto">
        </div>
      </div>
      <div class="field">
        <label>${t("field.apiKey")}</label>
        <input class="input" id="pKey" placeholder="${existing && existing.has_key ? t("hint.keyKeep") : "sk-..."}">
        <span class="hint">${t("hint.adminKey")}</span>
      </div>
      <div class="field">
        <label>${t("field.command")}</label>
        <input class="input" id="pCommand" value="${esc(existing && existing.command ? existing.command.join(" ") : "")}" placeholder="piper -m /models/zh.onnx -f -">
      </div>
      <div class="field">
        <label>${t("field.options")}</label>
        <textarea class="textarea" id="pOptions">${esc(JSON.stringify((existing && existing.options) || {}, null, 2))}</textarea>
      </div>`;

    openModal(isEdit ? `${t("dialog.editProvider")} ${existing.id}` : t("dialog.addProvider"), body, async () => {
      const id = isEdit ? existing.id : ($("#pId").value || "").trim();
      if (!id) throw new Error(t("error.idRequired"));
      let options = {};
      const optionsText = ($("#pOptions").value || "").trim();
      if (optionsText) {
        try { options = JSON.parse(optionsText); } catch { throw new Error(t("error.optionsJson")); }
      }
      const commandText = ($("#pCommand").value || "").trim();
      await adminRequest("/admin/providers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id,
          type: $("#pType").value,
          locality: $("#pLocality").value,
          enabled: $("#pEnabled").value === "true",
          base_url: ($("#pBase").value || "").trim(),
          model: ($("#pModel").value || "").trim(),
          voice: ($("#pVoice").value || "").trim(),
          api_key: ($("#pKey").value || "").trim(),
          command: commandText ? commandText.split(/\s+/) : null,
          options,
        }),
      });
      pluginTypesCache = null;
      toast(t("toast.providerSaved"));
      pageProviders();
    });
  }

  // ---------------------------------------------------------------- routing

  function profileCard(profile) {
    const members = (profile.members || []).map((member) => `
      <div class="row" style="margin-top:6px">
        <span class="badge ${member.role === "primary" ? "accent" : ""}">${member.role === "primary" ? t("role.primary") : t("role.fallback")}</span>
        <span class="mono">${esc(member.provider)}</span>
      </div>`).join("");
    return `
      <div class="card" data-pid="${esc(profile.id)}">
        <div class="between">
          <strong class="mono">${esc(profile.id)}</strong>
          <div class="row">
            <button class="btn ghost sm" data-pact="test">${t("common.test")}</button>
            <button class="btn ghost sm" data-pact="edit">${t("common.edit")}</button>
            <button class="btn ghost sm" data-pact="delete">${t("common.delete")}</button>
          </div>
        </div>
        <div style="margin-top:10px">${members}</div>
        <div class="result muted" style="margin-top:8px"></div>
      </div>`;
  }

  async function pageRouting() {
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const [providers, profiles] = await Promise.all([
        adminRequest("/admin/providers"),
        adminRequest("/admin/profiles"),
      ]);
      state.providers = providers.data || [];
      state.profiles = profiles.data || [];
      setView(`
        ${pageHead(t("routing.title"), t("routing.sub"), `<button class="btn primary" id="addProfile">${t("action.addProfile")}</button>`)}
        <div class="grid cards">
          ${state.profiles.map(profileCard).join("") || `<div class="empty">${t("empty.profiles")}</div>`}
        </div>`);
      $("#addProfile").onclick = () => profileDialog();
      bindProfileActions();
    } catch (error) {
      needAdminView(error);
    }
  }

  function bindProfileActions() {
    $$("#view .card[data-pid]").forEach((card) => {
      const id = card.dataset.pid;
      $$("[data-pact]", card).forEach((button) => {
        button.onclick = async () => {
          const act = button.dataset.pact;
          const profile = state.profiles.find((p) => p.id === id);
          if (!profile) return;
          if (act === "test") {
            const out = $(".result", card);
            button.disabled = true;
            out.textContent = t("toast.testing");
            try {
              const result = await adminRequest(`/admin/profiles/test?id=${encodeURIComponent(id)}`, { method: "POST" });
              out.textContent = result.ok
                ? `${t("toast.testOk")} · ${result.latency_ms} ms · ${result.bytes} bytes · ${result.provider}`
                : `${t("toast.testFailed")}: ${result.error}`;
            } catch (error) {
              out.textContent = error.message;
            }
            button.disabled = false;
          } else if (act === "edit") {
            profileDialog(profile);
          } else if (act === "delete") {
            if (!confirm(tf("confirm.deleteProfile", { id }))) return;
            try {
              await adminRequest(`/admin/profiles?id=${encodeURIComponent(id)}`, { method: "DELETE" });
              pageRouting();
            } catch (error) { toast(error.message, true); }
          }
        };
      });
    });
  }

  function memberRow(member) {
    const options = state.providers.map((p) =>
      `<option value="${esc(p.id)}" ${member && member.provider === p.id ? "selected" : ""}>${esc(p.id)}</option>`
    ).join("");
    return `
      <div class="row member-row" style="margin-bottom:8px">
        <select class="select p-provider">${options}</select>
        <select class="select p-role">
          <option value="primary" ${!member || member.role === "primary" ? "selected" : ""}>${t("role.primary")}</option>
          <option value="fallback" ${member && member.role === "fallback" ? "selected" : ""}>${t("role.fallback")}</option>
        </select>
        <button class="btn ghost sm p-remove" type="button">✕</button>
      </div>`;
  }

  function profileDialog(existing = null) {
    const isEdit = Boolean(existing);
    const members = (existing && existing.members) || [{ provider: state.providers[0] && state.providers[0].id, role: "primary" }];
    const body = `
      <div class="field">
        <label>${t("field.id")}</label>
        <input class="input" id="prId" value="${esc(existing ? existing.id : "")}" ${isEdit ? "disabled" : ""} placeholder="group-tts/auto">
      </div>
      <div class="field">
        <label>${t("field.members")}</label>
        <div id="memberList">${members.map(memberRow).join("")}</div>
        <button class="btn ghost sm" id="addMember" type="button">${t("action.addMember")}</button>
      </div>
      <div class="field">
        <label>${t("field.voices")}</label>
        <textarea class="textarea" id="prVoices">${esc(JSON.stringify((existing && existing.voices) || {}, null, 2))}</textarea>
      </div>`;
    openModal(isEdit ? `${t("dialog.editProfile")} ${existing.id}` : t("dialog.addProfile"), body, async () => {
      const id = isEdit ? existing.id : ($("#prId").value || "").trim();
      if (!id) throw new Error(t("error.profileId"));
      const membersData = $$("#memberList .member-row").map((row) => ({
        provider: $(".p-provider", row).value,
        role: $(".p-role", row).value,
      }));
      if (!membersData.length) throw new Error(t("error.membersRequired"));
      let voices = {};
      const voicesText = ($("#prVoices").value || "").trim();
      if (voicesText) {
        try { voices = JSON.parse(voicesText); } catch { throw new Error(t("error.voicesJson")); }
      }
      await adminRequest("/admin/profiles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, members: membersData, voices }),
      });
      toast(t("toast.profileSaved"));
      pageRouting();
    });

    $("#addMember").onclick = () => {
      $("#memberList").insertAdjacentHTML("beforeend", memberRow(null));
      bindMemberRemove();
    };
    bindMemberRemove();
  }

  function bindMemberRemove() {
    $$("#memberList .p-remove").forEach((button) => {
      button.onclick = () => { button.closest(".member-row").remove(); };
    });
  }

  // ----------------------------------------------------------------- voices

  async function pageVoices() {
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const [voices, plugins] = await Promise.all([
        adminRequest("/admin/voices"),
        adminRequest("/admin/plugins"),
      ]);
      const items = voices.data || [];
      const cards = items.map((voice) => `
        <div class="card" data-vid="${esc(voice.id)}">
          <div class="between">
            <strong>${esc(voice.name)}</strong>
            <span class="badge">${esc(voice.type)}</span>
          </div>
          <div class="muted" style="margin-top:8px">
            <div class="mono">${esc(voice.id)}</div>
            <div>${t("common.lang")} ${esc(voice.lang || "—")} · ${t("common.provider")} ${esc(voice.provider || "—")}</div>
            <div>${esc(voice.description || "")}</div>
          </div>
          <div class="row" style="margin-top:10px">
            <button class="btn ghost sm" data-vact="delete">${t("common.delete")}</button>
          </div>
        </div>`).join("");
      const presets = (plugins.data || []).map((plugin) => `
        <div class="row" style="margin-top:8px">
          <span class="badge">${esc(plugin.id)}</span>
          <span class="muted">${(plugin.voices || []).map(esc).join(", ") || "—"}</span>
        </div>`).join("");
      setView(`
        ${pageHead(t("voices.title"), t("voices.sub"), `<button class="btn primary" id="addVoice">${t("action.addVoice")}</button>`)}
        <div class="grid cards">${cards || `<div class="empty">${t("empty.voices")}</div>`}</div>
        <section class="panel"><h3>${t("panel.providerPresets")}</h3>${presets || `<div class="empty">${t("empty.plugins")}</div>`}</section>`);
      $("#addVoice").onclick = voiceDialog;
      $$("#view [data-vact=delete]").forEach((button) => {
        button.onclick = async () => {
          const id = button.closest("[data-vid]").dataset.vid;
          if (!confirm(tf("confirm.deleteVoice", { id }))) return;
          try {
            await adminRequest(`/admin/voices/${encodeURIComponent(id)}`, { method: "DELETE" });
            pageVoices();
          } catch (error) { toast(error.message, true); }
        };
      });
    } catch (error) {
      needAdminView(error);
    }
  }

  function voiceDialog() {
    openModal(t("dialog.registerVoice"), `
      <div class="row-2">
        <div class="field">
          <label>${t("common.name")}</label>
          <input class="input" id="vName" placeholder="旁白">
        </div>
        <div class="field">
          <label>${t("common.type")}</label>
          <select class="select" id="vType">
            <option value="preset">${t("voice.type.preset")}</option>
            <option value="clone">${t("voice.type.clone")}</option>
            <option value="design">${t("voice.type.design")}</option>
          </select>
        </div>
      </div>
      <div class="row-2">
        <div class="field">
          <label>${t("common.lang")}</label>
          <input class="input" id="vLang" placeholder="zh">
        </div>
        <div class="field">
          <label>${t("common.provider")}</label>
          <input class="input" id="vProvider" placeholder="local:gpt-sovits">
        </div>
      </div>
      <div class="field">
        <label>${t("field.description")}</label>
        <input class="input" id="vDesc" placeholder="年轻女声，温柔">
      </div>
      <div class="field">
        <label>${t("field.refAudio")}</label>
        <input class="input" id="vFile" type="file" accept="audio/*">
      </div>
      <div class="field">
        <label>${t("field.refText")}</label>
        <input class="input" id="vRefText" placeholder="可选">
      </div>`, async () => {
      const name = ($("#vName").value || "").trim();
      if (!name) throw new Error(t("error.nameRequired"));
      let refAudio = null;
      const file = $("#vFile").files[0];
      if (file) refAudio = await readFileDataURL(file);
      await adminRequest("/admin/voices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          type: $("#vType").value,
          lang: ($("#vLang").value || "").trim(),
          description: ($("#vDesc").value || "").trim(),
          provider: ($("#vProvider").value || "").trim(),
          ref_audio: refAudio,
          ref_text: ($("#vRefText").value || "").trim(),
        }),
      });
      toast(t("toast.voiceRegistered"));
      pageVoices();
    });
  }

  // ---------------------------------------------------------------- gateway

  async function pageGateway() {
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/api-keys");
      const keys = data.data || [];
      const rows = keys.map((key) => `
        <tr data-kid="${esc(key.id)}">
          <td class="mono">${esc(key.key)}</td>
          <td>${esc(key.name || "—")}</td>
          <td>${key.enabled ? `<span class="badge green">${t("status.enabled")}</span>` : `<span class="badge red">${t("status.disabled")}</span>`}</td>
          <td>${key.usage_count || 0}</td>
          <td>
            <div class="row">
              <button class="btn ghost sm" data-kact="copy">${t("common.copy")}</button>
              <button class="btn ghost sm" data-kact="toggle">${key.enabled ? t("action.disable") : t("action.enable")}</button>
              <button class="btn ghost sm" data-kact="delete">${t("common.delete")}</button>
            </div>
          </td>
        </tr>`).join("");
      setView(`
        ${pageHead(t("gateway.title"), t("gateway.sub"), `<button class="btn primary" id="addKey">${t("action.createKey")}</button>`)}
        <section class="panel">
          <h3>${t("panel.keys")}</h3>
          ${keys.length ? `
            <table class="table">
              <thead><tr><th>${t("common.key")}</th><th>${t("th.name")}</th><th>${t("th.status")}</th><th>${t("th.uses")}</th><th></th></tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">${t("empty.keys")}</div>`}
        </section>
        <section class="panel">
          <h3>${t("panel.examples")}</h3>
          <pre class="code">POST /v1/audio/speech
Authorization: Bearer <API Key>
Content-Type: application/json

{"model":"group-tts/auto","input":"你好","voice":"auto","response_format":"mp3"}</pre>
        </section>`);
      $("#addKey").onclick = keyDialog;
      $$("#view [data-kid]").forEach((row) => {
        const id = row.dataset.kid;
        const key = keys.find((k) => k.id === id);
        $$("[data-kact]", row).forEach((button) => {
          button.onclick = async () => {
            const act = button.dataset.kact;
            if (act === "copy") {
              await navigator.clipboard.writeText(key.key);
              toast(t("toast.copied"));
            } else if (act === "toggle") {
              try {
                await adminRequest(`/admin/api-keys/${encodeURIComponent(id)}/toggle`, {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ enabled: !key.enabled }),
                });
                pageGateway();
              } catch (error) { toast(error.message, true); }
            } else if (act === "delete") {
              if (!confirm(tf("confirm.deleteKey", { name: key.name || id }))) return;
              try {
                await adminRequest(`/admin/api-keys/${encodeURIComponent(id)}`, { method: "DELETE" });
                pageGateway();
              } catch (error) { toast(error.message, true); }
            }
          };
        });
      });
    } catch (error) {
      needAdminView(error);
    }
  }

  function keyDialog() {
    openModal(t("dialog.createKey"), `
      <div class="field">
        <label>${t("field.name")}</label>
        <input class="input" id="kName" placeholder="my-app">
      </div>`, async () => {
      const result = await adminRequest("/admin/api-keys", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: ($("#kName").value || "").trim() }),
      });
      toast(`${t("toast.keyCreated")}: ${result.created.key}`);
      pageGateway();
    });
  }

  // ------------------------------------------------------------------ usage

  async function pageUsage() {
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/usage?days=7");
      const total = data.total || {};
      const rows = (data.by_day_provider || []).map((row) => `
        <tr>
          <td>${esc(row.day)}</td>
          <td>${esc(row.provider)}</td>
          <td>${row.requests || 0}</td>
          <td>${row.ok_requests || 0}</td>
          <td>${row.characters || 0}</td>
          <td>${Math.round(row.audio_seconds || 0)}</td>
        </tr>`).join("");
      setView(`
        ${pageHead(t("usage.title"), t("usage.sub"))}
        <div class="grid stats">
          ${stat(t("stat.requests7"), total.requests || 0)}
          ${stat(t("stat.ok"), total.ok_requests || 0)}
          ${stat(t("stat.characters"), total.characters || 0)}
          ${stat(t("stat.audio7"), `${Math.round(total.audio_seconds || 0)}s`)}
        </div>
        <section class="panel">
          <h3>${t("panel.byDayProvider")}</h3>
          ${rows ? `
            <table class="table">
              <thead><tr><th>${t("th.day")}</th><th>${t("th.provider")}</th><th>${t("th.requests")}</th><th>${t("th.ok")}</th><th>${t("th.chars")}</th><th>${t("th.audio")}</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">${t("empty.usage")}</div>`}
        </section>`);
    } catch (error) {
      needAdminView(error);
    }
  }

  // ---------------------------------------------------------------- plugins

  async function pagePlugins() {
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/plugins");
      const cards = (data.data || []).map((plugin) => `
        <div class="card">
          <div class="between">
            <strong class="mono">${esc(plugin.id)}</strong>
            <span class="badge">${esc(plugin.class)}</span>
          </div>
          <div class="muted" style="margin-top:8px">
            ${t("label.presets")}: ${(plugin.voices || []).map(esc).join(", ") || "—"}
          </div>
        </div>`).join("");
      setView(`
        ${pageHead(t("plugins.title"), t("plugins.sub"))}
        <div class="grid cards">${cards || `<div class="empty">${t("empty.plugins")}</div>`}</div>`);
    } catch (error) {
      needAdminView(error);
    }
  }

  // --------------------------------------------------------------- settings

  function pageSettings() {
    const theme = localStorage.getItem("tts_theme") || "system";
    const lang = localStorage.getItem("tts_lang") || "system";
    setView(`
      ${pageHead(t("settings.title"), t("settings.sub"))}
      <section class="panel">
        <h3>${t("panel.admin")}</h3>
        <div class="between">
          <span class="muted">${state.admin ? t("status.loggedIn") : t("status.loggedOut")}</span>
          ${state.admin ? `<button class="btn ghost" id="logoutBtn">${t("action.logout")}</button>` : ""}
        </div>
        <div class="field" style="margin-top:12px">
          <label>${t("field.adminSecret")}</label>
          <input class="input" id="setAdmin" type="text" placeholder="change-me">
          <span class="hint">${t("hint.admin")}</span>
        </div>
        <div class="row"><button class="btn primary" id="saveAdmin">${t("action.login")}</button></div>
      </section>
      <section class="panel">
        <h3>${t("panel.appearance")}</h3>
        <div class="field">
          <label>${t("field.language")}</label>
          <select class="select" id="setLang">
            <option value="system" ${lang === "system" ? "selected" : ""}>${t("lang.system")}</option>
            <option value="zh" ${lang === "zh" ? "selected" : ""}>${t("lang.zh")}</option>
            <option value="en" ${lang === "en" ? "selected" : ""}>${t("lang.en")}</option>
          </select>
        </div>
        <div class="field">
          <label>${t("field.theme")}</label>
          <select class="select" id="setTheme">
            <option value="system" ${theme === "system" ? "selected" : ""}>${t("theme.system")}</option>
            <option value="light" ${theme === "light" ? "selected" : ""}>${t("theme.light")}</option>
            <option value="dark" ${theme === "dark" ? "selected" : ""}>${t("theme.dark")}</option>
          </select>
        </div>
      </section>
      <section class="panel">
        <h3>${t("panel.gateway")}</h3>
        <pre class="code">POST /v1/audio/speech
GET  /v1/models
GET  /v1/audio/voices
GET  /v1/usage
GET  /admin/overview</pre>
        <div class="row" style="margin-top:10px">
          <button class="btn ghost" id="doReload">${t("action.reloadConfig")}</button>
        </div>
      </section>`);
    $("#saveAdmin").onclick = async () => {
      try {
        await login(($("#setAdmin").value || "").trim());
        toast(t("toast.loggedIn"));
        route();
      } catch (error) {
        toast(error.message, true);
      }
    };
    if ($("#logoutBtn")) {
      $("#logoutBtn").onclick = async () => {
        await logout();
        toast(t("toast.loggedOut"));
        route();
      };
    }
    $("#setLang").onchange = () => {
      localStorage.setItem("tts_lang", $("#setLang").value);
      applyLang();
      route();
    };
    $("#setTheme").onchange = () => {
      localStorage.setItem("tts_theme", $("#setTheme").value);
      applyTheme();
    };
    $("#doReload").onclick = async () => {
      try {
        await adminRequest("/admin/reload", { method: "POST" });
        toast(t("toast.reloaded"));
        route();
      } catch (error) {
        toast(error.message, true);
      }
    };
  }

  // ------------------------------------------------------------------ router

  const routes = {
    overview: pageOverview,
    playground: pagePlayground,
    providers: pageProviders,
    routing: pageRouting,
    voices: pageVoices,
    gateway: pageGateway,
    usage: pageUsage,
    plugins: pagePlugins,
    settings: pageSettings,
  };

  function route() {
    const raw = location.hash.replace(/^#\/?/, "");
    const name = raw.split("?")[0] || "overview";
    const page = routes[name] ? name : "overview";
    state.page = page;
    $$(".nav a, .side-foot a").forEach((link) => {
      link.classList.toggle("on", link.dataset.page === page);
    });
    $("#pageTitle").textContent = t(TITLES[page]);
    $("#sidebar").classList.remove("open");
    routes[page]();
  }

  // -------------------------------------------------------------------- init

  $("#adminBtn").onclick = openAdminDialog;
  $("#langBtn").onclick = () => {
    const next = currentLang() === "zh" ? "en" : "zh";
    localStorage.setItem("tts_lang", next);
    applyLang();
    route();
    toast(next === "zh" ? t("lang.zh") : t("lang.en"));
  };
  $("#menuBtn").onclick = () => $("#sidebar").classList.toggle("open");
  $("#themeBtn").onclick = () => {
    const order = ["system", "dark", "light"];
    const current = localStorage.getItem("tts_theme") || "system";
    const next = order[(order.indexOf(current) + 1) % order.length];
    localStorage.setItem("tts_theme", next);
    applyTheme();
    toast(`theme: ${next}`);
  };
  $("#reloadBtn").onclick = async () => {
    try {
      await adminRequest("/admin/reload", { method: "POST" });
      toast(t("toast.reloaded"));
      route();
    } catch (error) {
      toast(error.message, true);
    }
  };
  $("#modalClose").onclick = () => $("#modal").close();
  $("#modalCancel").onclick = () => $("#modal").close();
  $("#modalSave").onclick = async () => {
    if (!modalSaveHandler) return;
    try {
      await modalSaveHandler();
      $("#modal").close();
    } catch (error) {
      toast(error.message || String(error), true);
    }
  };
  window.addEventListener("hashchange", route);

  applyTheme();
  applyLang();
  updateAdminBtn();
  route();

  fetch("/admin/auth/check")
    .then((res) => {
      const ok = res.ok;
      if (ok === state.admin) return;
      state.admin = ok;
      if (ok) sessionStorage.setItem("tts_admin", "1");
      else sessionStorage.removeItem("tts_admin");
      updateAdminBtn();
      route();
    })
    .catch(() => {});
})();
