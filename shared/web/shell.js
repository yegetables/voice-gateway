/* Shared web shell for asr-docker and tts-docker.
 *
 * Holds the chrome every service gets: theme, language (timezone default),
 * admin session in an HttpOnly cookie, toasts, modal, hash router, and the
 * page-head / stat / setView helpers. Each service only ships its pages and
 * its own string table.
 */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const esc = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));

  const COMMON = {
    zh: {
      "top.admin": "管理", "top.adminOn": "管理 ✓", "top.reload": "重载",
      "common.loading": "加载中…", "common.cancel": "取消", "common.save": "保存",
      "common.delete": "删除", "common.edit": "编辑", "common.test": "测试",
      "common.copy": "复制", "common.add": "添加", "common.enabled": "启用",
      "common.disabled": "停用", "common.name": "名称", "common.type": "类型",
      "common.lang": "语言", "common.provider": "供应商", "common.model": "模型",
      "common.voice": "音色", "common.format": "格式", "common.key": "密钥",
      "common.status": "状态", "common.uses": "使用次数", "common.error": "出错了",
      "common.requestFailed": "请求没有完成。", "common.needAdmin": "需要管理员密钥",
      "common.needAdminSub": "用 access token 登录后管理供应商、组合和密钥。",
      "common.openAdmin": "输入管理员密钥", "common.adminDefault": "令牌来自 ACCESS_TOKEN 环境变量，或容器首次启动时 docker logs 里打印的 access token。",
      "th.provider": "供应商", "th.type": "类型", "th.locality": "位置", "th.key": "密钥",
      "th.model": "模型", "th.name": "名称", "th.status": "状态", "th.uses": "使用",
      "th.day": "日期", "th.requests": "请求", "th.ok": "成功", "th.chars": "字符",
      "th.audio": "音频 (s)",
      "badge.key": "已配置", "badge.noKey": "未配置",
      "status.enabled": "启用", "status.disabled": "停用",
      "status.loggedIn": "已登录", "status.loggedOut": "未登录",
      "action.login": "登录", "action.logout": "退出",
      "action.disable": "停用", "action.enable": "启用", "action.reloadConfig": "重新加载配置",
      "toast.saved": "已保存", "toast.testing": "测试中…", "toast.testOk": "成功",
      "toast.testFailed": "失败", "toast.copied": "已复制", "toast.loggedIn": "已登录",
      "toast.loggedOut": "已退出", "toast.reloaded": "已重新加载",
      "error.adminInvalid": "管理员密钥无效", "error.adminRequired": "请输入管理员密钥",
      "error.idRequired": "ID 不能为空", "error.nameRequired": "名称不能为空",
      "confirm.delete": "删除 {name}？",
      "admin.title": "管理员", "admin.hint": "登录后写入 cookie，不保存在页面。",
      "panel.admin": "管理员", "panel.appearance": "外观",
      "field.adminSecret": "ACCESS_TOKEN", "field.theme": "主题", "field.language": "语言",
      "theme.system": "跟随系统", "theme.light": "浅色", "theme.dark": "深色",
      "lang.system": "跟随时区", "lang.zh": "简体中文", "lang.en": "English",
      "nav.logs": "日志",
      "logs.title": "日志", "logs.sub": "运行日志写入数据目录；docker logs 只保留启动信息与首次生成的 access token。",
      "logs.level": "级别", "logs.search": "搜索", "logs.refresh": "刷新", "logs.follow": "自动刷新",
      "logs.empty": "没有日志", "logs.all": "全部",
      "adminKeys.title": "管理员 API Key", "adminKeys.sub": "与 access token 等价的长期令牌，用于远程调用管理 API。",
      "adminKeys.create": "创建管理员 Key", "adminKeys.empty": "还没有管理员 Key",
      "adminKeys.name": "名称", "adminKeys.custom": "自定义 Key（留空自动生成）",
      "adminKeys.hint": "用 Authorization: Bearer <key> 调用 /admin/*；请妥善保存。",
      "adminKeys.tokenSource": "access token 来源", "adminKeys.tokenFile": "令牌文件",
      "adminKeys.sourceEnv": "环境变量 ACCESS_TOKEN", "adminKeys.sourceFile": "数据目录中的令牌文件",
      "adminKeys.sourceGenerated": "首次启动自动生成（见 docker logs）",
      "toast.adminKeyCreated": "管理员 Key 已创建",
      "confirm.deleteAdminKey": "删除管理员 Key {name}？",
    },
    en: {
      "top.admin": "Admin", "top.adminOn": "Admin ✓", "top.reload": "Reload",
      "common.loading": "Loading…", "common.cancel": "Cancel", "common.save": "Save",
      "common.delete": "Delete", "common.edit": "Edit", "common.test": "Test",
      "common.copy": "Copy", "common.add": "Add", "common.enabled": "Enabled",
      "common.disabled": "Disabled", "common.name": "Name", "common.type": "Type",
      "common.lang": "Language", "common.provider": "Provider", "common.model": "Model",
      "common.voice": "Voice", "common.format": "Format", "common.key": "Key",
      "common.status": "Status", "common.uses": "Uses", "common.error": "Error",
      "common.requestFailed": "The request did not complete.", "common.needAdmin": "Admin required",
      "common.needAdminSub": "Log in with the access token to manage providers, profiles and keys.",
      "common.openAdmin": "Enter admin secret", "common.adminDefault": "The token comes from ACCESS_TOKEN, or from docker logs on the first container start.",
      "th.provider": "Provider", "th.type": "Type", "th.locality": "Locality", "th.key": "Key",
      "th.model": "Model", "th.name": "Name", "th.status": "Status", "th.uses": "Uses",
      "th.day": "Day", "th.requests": "Requests", "th.ok": "OK", "th.chars": "Chars",
      "th.audio": "Audio (s)",
      "badge.key": "key", "badge.noKey": "no key",
      "status.enabled": "enabled", "status.disabled": "disabled",
      "status.loggedIn": "Logged in", "status.loggedOut": "Not logged in",
      "action.login": "Log in", "action.logout": "Log out",
      "action.disable": "Disable", "action.enable": "Enable", "action.reloadConfig": "Reload config",
      "toast.saved": "Saved", "toast.testing": "Testing…", "toast.testOk": "ok",
      "toast.testFailed": "failed", "toast.copied": "Copied", "toast.loggedIn": "Logged in",
      "toast.loggedOut": "Logged out", "toast.reloaded": "Reloaded",
      "error.adminInvalid": "Invalid admin secret", "error.adminRequired": "Enter the admin secret",
      "error.idRequired": "ID is required", "error.nameRequired": "Name is required",
      "confirm.delete": "Delete {name}?",
      "admin.title": "Admin", "admin.hint": "Stored in a cookie after login; not kept in the page.",
      "panel.admin": "Admin", "panel.appearance": "Appearance",
      "field.adminSecret": "ACCESS_TOKEN", "field.theme": "Theme", "field.language": "Language",
      "theme.system": "System", "theme.light": "Light", "theme.dark": "Dark",
      "lang.system": "Auto (timezone)", "lang.zh": "简体中文", "lang.en": "English",
      "nav.logs": "Logs",
      "logs.title": "Logs", "logs.sub": "Logs go to the data directory; docker logs keeps only startup info and the first-run access token.",
      "logs.level": "Level", "logs.search": "Search", "logs.refresh": "Refresh", "logs.follow": "Follow",
      "logs.empty": "No log lines", "logs.all": "all",
      "adminKeys.title": "Admin API Keys", "adminKeys.sub": "Long-lived tokens equivalent to the access token, for remote management calls.",
      "adminKeys.create": "Create admin key", "adminKeys.empty": "No admin keys yet",
      "adminKeys.name": "Name", "adminKeys.custom": "Custom key (blank to generate)",
      "adminKeys.hint": "Call /admin/* with Authorization: Bearer <key>; keep it safe.",
      "adminKeys.tokenSource": "Access token source", "adminKeys.tokenFile": "Token file",
      "adminKeys.sourceEnv": "ACCESS_TOKEN environment", "adminKeys.sourceFile": "Token file in the data directory",
      "adminKeys.sourceGenerated": "Generated on first start (see docker logs)",
      "toast.adminKeyCreated": "Admin key created",
      "confirm.deleteAdminKey": "Delete admin key {name}?",
    },
  };

  const state = {
    page: "overview",
    admin: sessionStorage.getItem("vg_admin") === "1",
  };

  const cfg = {
    service: "voice",
    brand: "voice-gateway",
    strings: { zh: {}, en: {} },
    titles: {},
    routes: {},
    onReload: null,
  };

  function readKey(name, fallback) {
    const value = localStorage.getItem(`vg_${name}`);
    if (value !== null) return value;
    const legacy = localStorage.getItem(`${cfg.service === "asr" ? "asr" : "tts"}_${name}`);
    return legacy !== null ? legacy : fallback;
  }

  function detectLang() {
    const tz = (Intl.DateTimeFormat().resolvedOptions().timeZone || "").toLowerCase();
    const zhZones = [
      "asia/shanghai", "asia/chongqing", "asia/harbin", "asia/urumqi",
      "asia/kashgar", "asia/beijing", "asia/taipei", "asia/hong_kong", "asia/macau",
    ];
    if (zhZones.includes(tz)) return "zh";
    return (navigator.language || "").toLowerCase().startsWith("zh") ? "zh" : "en";
  }

  function currentLang() {
    const setting = readKey("lang", "system");
    return setting === "system" ? detectLang() : setting;
  }

  function t(key) {
    if (key === "brand") return cfg.brand;
    const lang = currentLang();
    const own = cfg.strings[lang] || {};
    const ownZh = cfg.strings.zh || {};
    return own[key] || COMMON[lang][key] || ownZh[key] || COMMON.zh[key] || key;
  }

  function tf(key, vars) {
    let text = t(key);
    Object.entries(vars || {}).forEach(([name, value]) => {
      text = text.split(`{${name}}`).join(String(value));
    });
    return text;
  }

  function applyLang() {
    const lang = currentLang();
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
    document.title = cfg.brand;
    $$("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    if ($("#modalCancel")) $("#modalCancel").textContent = t("common.cancel");
    if ($("#modalSave")) $("#modalSave").textContent = t("common.save");
    if ($("#reloadBtn")) $("#reloadBtn").textContent = t("top.reload");
    updateAdminBtn();
    updateLangBtn();
  }

  function updateAdminBtn() {
    if ($("#adminBtn")) $("#adminBtn").textContent = state.admin ? t("top.adminOn") : t("top.admin");
  }

  function updateLangBtn() {
    const lang = currentLang();
    if (!$("#langBtn")) return;
    $("#langBtn").textContent = lang === "zh" ? "中" : "EN";
    $("#langBtn").title = lang === "zh" ? "Switch to English" : "切换到中文";
  }

  function setLang(value) {
    localStorage.setItem("vg_lang", value);
    applyLang();
  }

  function applyTheme() {
    const theme = readKey("theme", "system");
    if (theme === "system") document.documentElement.removeAttribute("data-theme");
    else document.documentElement.dataset.theme = theme;
  }

  function setTheme(value) {
    localStorage.setItem("vg_theme", value);
    applyTheme();
  }

  let followTimer = null;
  let toastTimer = null;
  function toast(message, isError = false) {
    const el = $("#toast");
    if (!el) return;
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
      const message =
        (data && data.error && data.error.message) ||
        (data && data.detail) ||
        res.statusText;
      const error = new Error(typeof message === "string" ? message : JSON.stringify(message));
      error.status = res.status;
      throw error;
    }
    return data;
  }

  async function adminRequest(path, opts = {}) {
    try {
      const data = await request(path, opts);
      if (!state.admin) {
        state.admin = true;
        sessionStorage.setItem("vg_admin", "1");
        updateAdminBtn();
      }
      return data;
    } catch (error) {
      if (error.status === 401 || error.status === 403 || error.status === 503) {
        state.admin = false;
        sessionStorage.removeItem("vg_admin");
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
      const message = (data.error && data.error.message) || data.detail || t("error.adminInvalid");
      throw new Error(message);
    }
    state.admin = true;
    sessionStorage.setItem("vg_admin", "1");
    updateAdminBtn();
  }

  async function logout() {
    try { await fetch("/admin/auth/logout", { method: "POST" }); } catch { /* ignore */ }
    state.admin = false;
    sessionStorage.removeItem("vg_admin");
    updateAdminBtn();
  }

  let modalSaveHandler = null;

  function openModal(title, body, onSave) {
    $("#modalTitle").textContent = title;
    $("#modalBody").innerHTML = body;
    modalSaveHandler = onSave || null;
    $("#modalSave").style.display = onSave ? "" : "none";
    $("#modal").showModal();
  }

  function closeModal() {
    const dialog = $("#modal");
    if (dialog && dialog.open) dialog.close();
  }

  function openAdminDialog() {
    openModal(
      t("admin.title"),
      `<div class="field">
         <label>${t("field.adminSecret")}</label>
         <input class="input" id="adminInput" type="text" autocomplete="off" placeholder="change-me">
         <span class="hint">${t("admin.hint")}</span>
       </div>`,
      async () => {
        await login(($("#adminInput").value || "").trim());
        toast(t("toast.loggedIn"));
        route();
      }
    );
  }

  function setView(html) {
    const view = $("#view");
    let inner = view.querySelector(".view-inner");
    if (!inner) {
      view.innerHTML = '<div class="view-inner"></div>';
      inner = view.querySelector(".view-inner");
    }
    inner.innerHTML = html;
  }

  function pageHead(title, sub, actions = "") {
    return `
      <div class="page-head">
        <div><h2>${esc(title)}</h2><p>${esc(sub)}</p></div>
        <div class="row">${actions}</div>
      </div>`;
  }

  function stat(label, value, sub = "") {
    return `
      <div class="card stat">
        <div class="k">${esc(label)}</div>
        <div class="v">${esc(value)}</div>
        <div class="s">${esc(sub)}</div>
      </div>`;
  }

  function needAdminView(error) {
    if (error && (error.needAdmin || error.status === 401 || error.status === 403 || error.status === 503)) {
      setView(`
        ${pageHead(t("common.needAdmin"), t("common.needAdminSub"))}
        <div class="card pad">
          <p class="muted">${t("common.adminDefault")}</p>
          <div class="row" style="margin-top:12px">
            <button class="btn primary" id="openAdmin2">${t("common.openAdmin")}</button>
          </div>
        </div>`);
      const button = $("#openAdmin2");
      if (button) button.onclick = openAdminDialog;
      return;
    }
    setView(`
      ${pageHead(t("common.error"), t("common.requestFailed"))}
      <div class="empty">${esc(error ? error.message : "")}</div>`);
  }

  function readFileDataURL(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(reader.error || new Error("read failed"));
      reader.readAsDataURL(file);
    });
  }

  function route() {
    if (followTimer) {
      clearInterval(followTimer);
      followTimer = null;
    }
    const raw = location.hash.replace(/^#\/?/, "");
    const name = raw.split("?")[0] || "overview";
    const page = cfg.routes[name] ? name : "overview";
    state.page = page;
    $$(".nav a, .side-foot a").forEach((link) => {
      link.classList.toggle("on", link.dataset.page === page);
    });
    if ($("#pageTitle")) $("#pageTitle").textContent = t(cfg.titles[page] || page);
    if ($("#sidebar")) $("#sidebar").classList.remove("open");
    cfg.routes[page]();
  }

  function logsPage() {
    return async function pageLogs() {
      const filters = { level: "", q: "" };
      setView(`
        ${pageHead(t("logs.title"), t("logs.sub"))}
        <div class="card pad">
          <div class="filters">
            <div class="field">
              <label>${t("logs.level")}</label>
              <select class="select" id="logLevel">
                <option value="">${t("logs.all")}</option>
                ${["DEBUG", "INFO", "WARNING", "ERROR"].map((level) => `<option value="${level}">${level}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label>${t("logs.search")}</label>
              <input class="input" id="logQuery" placeholder="...">
            </div>
            <div class="field">
              <label>&nbsp;</label>
              <button class="btn" id="logRefresh">${t("logs.refresh")}</button>
            </div>
            <div class="field">
              <label>&nbsp;</label>
              <label class="row" style="gap:6px"><input type="checkbox" id="logFollow"> ${t("logs.follow")}</label>
            </div>
          </div>
          <div class="row" style="margin-top:10px"><span class="muted mono" id="logMeta"></span></div>
          <pre class="code logbox" id="logBox" style="margin-top:10px;min-height:240px;max-height:calc(100vh - 320px)">${t("common.loading")}</pre>
        </div>`);

      const refresh = async () => {
        try {
          const params = new URLSearchParams({ lines: "400" });
          if (filters.level) params.set("level", filters.level);
          if (filters.q) params.set("q", filters.q);
          const data = await adminRequest(`/admin/logs?${params.toString()}`);
          const box = $("#logBox");
          if (!box) return;
          box.textContent = (data.lines || []).join("\n") || t("logs.empty");
          const meta = $("#logMeta");
          if (meta) {
            meta.textContent = `${data.path || ""} · ${Math.round((data.size || 0) / 1024)} KB`;
          }
          box.scrollTop = box.scrollHeight;
        } catch (error) {
          needAdminView(error);
        }
      };

      $("#logRefresh").onclick = refresh;
      $("#logLevel").onchange = () => {
        filters.level = $("#logLevel").value;
        refresh();
      };
      $("#logQuery").onchange = () => {
        filters.q = $("#logQuery").value.trim();
        refresh();
      };
      $("#logFollow").onchange = () => {
        if (followTimer) {
          clearInterval(followTimer);
          followTimer = null;
        }
        if ($("#logFollow").checked) {
          followTimer = setInterval(() => {
            if (state.page === "logs") refresh();
          }, 2500);
        }
      };
      await refresh();
    };
  }

  async function adminKeysPanel(options = {}) {
    const onChanged = options.onChanged || null;
    let keys = [];
    let token = null;
    try {
      keys = (await adminRequest("/admin/admin-keys")).data || [];
    } catch (error) {
      if (error.needAdmin) throw error;
    }
    try {
      token = await adminRequest("/admin/access-token");
    } catch (error) {
      token = null;
    }
    const sourceLabel = !token
      ? "—"
      : token.source === "env"
        ? t("adminKeys.sourceEnv")
        : token.source === "file"
          ? t("adminKeys.sourceFile")
          : t("adminKeys.sourceGenerated");
    const rows = keys.map((key) => `
      <tr data-akid="${esc(key.id)}">
        <td class="mono">${esc(key.key)}</td>
        <td>${esc(key.name || "—")}</td>
        <td>${key.enabled ? `<span class="badge green">${t("status.enabled")}</span>` : `<span class="badge red">${t("status.disabled")}</span>`}</td>
        <td>${key.usage_count || 0}</td>
        <td>
          <div class="row">
            <button class="btn ghost sm" data-akact="copy">${t("common.copy")}</button>
            <button class="btn ghost sm" data-akact="toggle">${key.enabled ? t("action.disable") : t("action.enable")}</button>
            <button class="btn ghost sm" data-akact="delete">${t("common.delete")}</button>
          </div>
        </td>
      </tr>`).join("");

    const html = `
      <section class="panel">
        <div class="between">
          <div>
            <h3>${t("adminKeys.title")}</h3>
            <p class="muted">${t("adminKeys.sub")}</p>
          </div>
          <button class="btn primary sm" id="addAdminKey">${t("adminKeys.create")}</button>
        </div>
        <div class="row" style="margin-top:10px">
          <span class="chip">${t("adminKeys.tokenSource")}: ${esc(sourceLabel)}</span>
          ${token && token.hint ? `<span class="chip mono">${esc(token.hint)}</span>` : ""}
          ${token && token.file && token.source !== "env" ? `<span class="chip mono">${esc(token.file)}</span>` : ""}
        </div>
        <div style="margin-top:12px">
          ${keys.length ? `
            <table class="table">
              <thead><tr><th>${t("common.key")}</th><th>${t("th.name")}</th><th>${t("th.status")}</th><th>${t("th.uses")}</th><th></th></tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">${t("adminKeys.empty")}</div>`}
        </div>
        <p class="muted" style="margin-top:10px">${t("adminKeys.hint")}</p>
      </section>`;

    const bind = (root) => {
      const button = $("#addAdminKey", root || document);
      if (button) {
        button.onclick = () => {
          openModal(t("adminKeys.create"), `
            <div class="field">
              <label>${t("adminKeys.name")}</label>
              <input class="input" id="akName" placeholder="ci-bot">
            </div>
            <div class="field">
              <label>${t("adminKeys.custom")}</label>
              <input class="input" id="akValue" placeholder="sk-admin-...">
            </div>`, async () => {
            const created = await adminRequest("/admin/admin-keys", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                name: ($("#akName").value || "").trim(),
                key: ($("#akValue").value || "").trim(),
              }),
            });
            toast(`${t("toast.adminKeyCreated")}: ${created.created.key}`);
            if (onChanged) onChanged();
          });
        };
      }
      $$("[data-akid]", root || document).forEach((row) => {
        const id = row.dataset.akid;
        const key = keys.find((entry) => entry.id === id);
        $$("[data-akact]", row).forEach((control) => {
          control.onclick = async () => {
            const act = control.dataset.akact;
            if (act === "copy") {
              await navigator.clipboard.writeText(key.key);
              toast(t("toast.copied"));
            } else if (act === "toggle") {
              try {
                await adminRequest(`/admin/admin-keys/${encodeURIComponent(id)}/toggle`, {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ enabled: !key.enabled }),
                });
                if (onChanged) onChanged();
              } catch (error) {
                toast(error.message, true);
              }
            } else if (act === "delete") {
              if (!confirm(tf("confirm.deleteAdminKey", { name: key.name || id }))) return;
              try {
                await adminRequest(`/admin/admin-keys/${encodeURIComponent(id)}`, { method: "DELETE" });
                if (onChanged) onChanged();
              } catch (error) {
                toast(error.message, true);
              }
            }
          };
        });
      });
    };

    return { html, bind };
  }

  function init(options) {
    Object.assign(cfg, options || {});
    if (!cfg.strings.zh) cfg.strings.zh = {};
    if (!cfg.strings.en) cfg.strings.en = {};

    if ($("#adminBtn")) $("#adminBtn").onclick = openAdminDialog;
    if ($("#menuBtn")) $("#menuBtn").onclick = () => $("#sidebar").classList.toggle("open");
    if ($("#langBtn")) {
      $("#langBtn").onclick = () => {
        const next = currentLang() === "zh" ? "en" : "zh";
        setLang(next);
        route();
        toast(next === "zh" ? t("lang.zh") : t("lang.en"));
      };
    }
    if ($("#themeBtn")) {
      $("#themeBtn").onclick = () => {
        const order = ["system", "dark", "light"];
        const current = readKey("theme", "system");
        const next = order[(order.indexOf(current) + 1) % order.length];
        setTheme(next);
        toast(`theme: ${next}`);
      };
    }
    if ($("#reloadBtn")) {
      $("#reloadBtn").onclick = async () => {
        try {
          if (cfg.onReload) await cfg.onReload();
          toast(t("toast.reloaded"));
          route();
        } catch (error) {
          toast(error.message, true);
        }
      };
    }
    if ($("#modalClose")) $("#modalClose").onclick = closeModal;
    if ($("#modalCancel")) $("#modalCancel").onclick = closeModal;
    if ($("#modalSave")) {
      $("#modalSave").onclick = async () => {
        if (!modalSaveHandler) return;
        try {
          await modalSaveHandler();
          closeModal();
        } catch (error) {
          toast(error.message || String(error), true);
        }
      };
    }
    window.addEventListener("hashchange", route);

    applyTheme();
    applyLang();
    route();

    fetch("/admin/auth/check")
      .then((res) => {
        const ok = res.ok;
        if (ok === state.admin) return;
        state.admin = ok;
        if (ok) sessionStorage.setItem("vg_admin", "1");
        else sessionStorage.removeItem("vg_admin");
        updateAdminBtn();
        route();
      })
      .catch(() => {});
  }

  window.VG = {
    $, $$, esc, state, init, t, tf, route,
    request, adminRequest, login, logout, openModal, closeModal, openAdminDialog,
    setView, pageHead, stat, needAdminView, readFileDataURL, logsPage, adminKeysPanel,
    toast, applyLang, applyTheme, setLang, setTheme, currentLang,
    getLangSetting: () => readKey("lang", "system"),
    getThemeSetting: () => readKey("theme", "system"),
  };
})();
