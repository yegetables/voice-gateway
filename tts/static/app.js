(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const view = $("#view");

  const TITLES = {
    overview: "Overview",
    playground: "Playground",
    providers: "Providers",
    routing: "Routing",
    voices: "Voices",
    gateway: "Gateway",
    usage: "Usage",
    plugins: "Plugins",
    settings: "Settings",
  };

  const state = {
    page: "overview",
    admin: sessionStorage.getItem("tts_admin") || "",
    apiKey: localStorage.getItem("tts_api_key") || "",
    providers: [],
    profiles: [],
    models: [],
    modelVoices: {},
    registered: [],
  };

  const esc = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[ch]));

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
      const message =
        (data && data.error && data.error.message) ||
        (data && data.detail) ||
        res.statusText;
      const err = new Error(message);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  function adminHeaders() {
    return state.admin ? { Authorization: `Bearer ${state.admin}` } : {};
  }

  async function adminRequest(path, opts = {}) {
    if (!state.admin) {
      const err = new Error("请先填写管理员密钥（右上角 Admin）");
      err.needAdmin = true;
      throw err;
    }
    return request(path, {
      ...opts,
      headers: { ...(opts.headers || {}), ...adminHeaders() },
    });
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
        ${pageHead("需要管理员密钥", "用 ADMIN_SECRET 登录后可管理 providers、profiles、keys。")}
        <div class="card pad">
          <p class="muted">默认是 <span class="mono">change-me</span>，建议在 .env 里改掉。</p>
          <div class="row" style="margin-top:12px">
            <button class="btn primary" id="openAdmin2">输入管理员密钥</button>
          </div>
        </div>`);
      $("#openAdmin2").onclick = openAdminDialog;
      return;
    }
    setView(`
      ${pageHead("出错了", "请求没有完成。")}
      <div class="empty">${esc(error.message)}</div>`);
  }

  function applyTheme() {
    const theme = localStorage.getItem("tts_theme") || "system";
    if (theme === "system") document.documentElement.removeAttribute("data-theme");
    else document.documentElement.dataset.theme = theme;
  }

  function updateAdminBtn() {
    $("#adminBtn").textContent = state.admin ? "Admin ✓" : "Admin";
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
      "Admin",
      `<div class="field">
         <label>ADMIN_SECRET</label>
         <input class="input" id="adminInput" type="text" value="${esc(state.admin)}" placeholder="change-me">
         <span class="hint">默认 change-me；仅保存在本标签页的 sessionStorage。</span>
       </div>`,
      async () => {
        state.admin = ($("#adminInput").value || "").trim();
        sessionStorage.setItem("tts_admin", state.admin);
        updateAdminBtn();
        toast(state.admin ? "已登录" : "已清除");
        route();
      }
    );
  }

  function readFileDataURL(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(reader.error || new Error("读取文件失败"));
      reader.readAsDataURL(file);
    });
  }

  // ---------------------------------------------------------------- overview

  async function pageOverview() {
    setView(`<div class="empty">加载中…</div>`);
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
          <td>${p.has_key ? '<span class="badge green">key</span>' : '<span class="badge">no key</span>'}</td>
          <td class="mono">${esc(p.model || "—")}</td>
        </tr>`).join("");

      setView(`
        ${pageHead("Overview", "Providers, profiles, voices 与最近 7 天用量。")}
        <div class="grid stats">
          ${stat("Providers", providers.length, `${enabled} enabled`)}
          ${stat("Profiles", (data.profiles || []).length, data.default_profile || "")}
          ${stat("Voices", data.voices || 0, "registered")}
          ${stat("API Keys", data.keys || 0, "gateway")}
          ${stat("Requests (7d)", total.requests || 0, "")}
          ${stat("Audio (7d)", `${Math.round(total.audio_seconds || 0)}s`, `${total.characters || 0} chars`)}
        </div>
        <section class="panel">
          <h3>Provider health</h3>
          ${providers.length ? `
            <table class="table">
              <thead><tr><th>Provider</th><th>Type</th><th>Locality</th><th>Key</th><th>Model</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">还没有 provider</div>`}
        </section>
        <section class="panel">
          <h3>Default profile</h3>
          <div class="between">
            <span class="mono">${esc(data.default_profile || "—")}</span>
            <a class="btn ghost sm" href="#/routing">管理 Routing</a>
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
      en: "en 英语", cmn: "cmn 中文", yue: "yue 粤语",
      ja: "ja 日语", ko: "ko 韩语", fr: "fr 法语",
      de: "de 德语", es: "es 西班牙语", ru: "ru 俄语",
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
      ${pageHead("Playground", "试听一个模型或 profile。")}
      <div class="card pad">
        <div class="row-2">
          <div class="field">
            <label>Model / Profile</label>
            <select class="select" id="pgModel"></select>
          </div>
          <div class="field">
            <label>Voice</label>
            <input class="input" id="pgVoice" list="pgVoices" placeholder="选择预设，或输入 voice_id / 名称">
            <datalist id="pgVoices"></datalist>
          </div>
        </div>
        <div class="field">
          <label>Text</label>
          <textarea class="textarea" id="pgText" style="font-family:var(--font);font-size:13px;min-height:110px">你好，欢迎使用 tts-docker。这是一段测试语音。</textarea>
        </div>
        <div class="row-3">
          <div class="field">
            <label>Format</label>
            <select class="select" id="pgFormat">
              <option value="mp3">mp3</option>
              <option value="wav">wav</option>
              <option value="opus">opus</option>
              <option value="pcm">pcm</option>
            </select>
          </div>
          <div class="field">
            <label>API Key</label>
            <input class="input" id="pgKey" placeholder="sk-tts-..." value="${esc(state.apiKey)}">
          </div>
          <div class="field" style="justify-content:flex-end">
            <label>&nbsp;</label>
            <button class="btn primary" id="pgGo">合成</button>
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
      if (!text) return toast("文本为空", true);
      const body = {
        model: $("#pgModel").value,
        input: text,
        response_format: $("#pgFormat").value,
      };
      const voice = ($("#pgVoice").value || "").trim();
      if (voice) body.voice = voice;
      const key = ($("#pgKey").value || "").trim();
      $("#pgStatus").textContent = "合成中…";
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
        $("#pgStatus").textContent = `完成 · ${blob.size} bytes`;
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
      toast("加载模型失败: " + error.message, true);
    }
  }

  // --------------------------------------------------------------- providers

  async function getPluginTypes() {
    const data = await adminRequest("/admin/plugins");
    return data.data || [];
  }

  let pluginTypesCache = null;
  async function pluginTypes() {
    if (!pluginTypesCache) pluginTypesCache = await getPluginTypes();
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
            <button class="btn ghost sm" data-act="test">Test</button>
            <button class="btn ghost sm" data-act="edit">Edit</button>
            <button class="btn ghost sm" data-act="delete">删除</button>
            <div class="toggle ${provider.enabled ? "on" : ""}" data-act="toggle" title="启用 / 停用"></div>
          </div>
        </div>
        <div class="muted" style="margin-top:10px">
          <div class="mono">${esc(provider.base_url || "—")}</div>
          <div style="margin-top:6px">
            model <span class="mono">${esc(provider.model || "—")}</span>
            · voice <span class="mono">${esc(provider.voice || "—")}</span>
          </div>
          <div style="margin-top:6px">
            key ${provider.has_key ? `已配置 ${esc(provider.key_hint)}` : "未配置"}
            · presets ${(provider.voices || []).slice(0, 4).map(esc).join(", ") || "—"}
          </div>
        </div>
        <div class="result muted" style="margin-top:8px"></div>
      </div>`;
  }

  async function pageProviders() {
    setView(`<div class="empty">加载中…</div>`);
    try {
      const data = await adminRequest("/admin/providers");
      state.providers = data.data || [];
      pluginTypesCache = null;
      setView(`
        ${pageHead("Providers", "每个上游引擎的 endpoint、凭据与启停。", `<button class="btn primary" id="addProvider">添加 Provider</button>`)}
        <div class="grid cards">
          ${state.providers.map(providerCard).join("") || `<div class="empty">还没有 provider</div>`}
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
            out.textContent = "测试中…";
            try {
              const result = await adminRequest(`/admin/providers/${encodeURIComponent(id)}/test`, { method: "POST" });
              out.textContent = result.ok
                ? `ok · ${result.latency_ms} ms · ${result.bytes} bytes · ${result.format}`
                : `失败: ${result.error}`;
            } catch (error) {
              out.textContent = error.message;
            }
            button.disabled = false;
          } else if (act === "edit") {
            providerDialog(provider);
          } else if (act === "delete") {
            if (!confirm(`删除 provider ${id}?`)) return;
            try {
              await adminRequest(`/admin/providers/${encodeURIComponent(id)}`, { method: "DELETE" });
              pluginTypesCache = null;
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
          <label>ID</label>
          <input class="input" id="pId" value="${esc(existing ? existing.id : "")}" ${isEdit ? "disabled" : ""} placeholder="xiaomimimo">
        </div>
        <div class="field">
          <label>Type</label>
          <select class="select" id="pType">
            ${types.map((t) => `<option value="${esc(t.id)}" ${existing && existing.type === t.id ? "selected" : ""}>${esc(t.id)}</option>`).join("")}
          </select>
        </div>
      </div>
      <div class="row-2">
        <div class="field">
          <label>Locality</label>
          <select class="select" id="pLocality">
            <option value="local" ${existing && existing.locality === "local" ? "selected" : ""}>local</option>
            <option value="online" ${existing && existing.locality === "online" ? "selected" : ""}>online</option>
          </select>
        </div>
        <div class="field">
          <label>Enabled</label>
          <select class="select" id="pEnabled">
            <option value="true" ${!existing || existing.enabled ? "selected" : ""}>true</option>
            <option value="false" ${existing && !existing.enabled ? "selected" : ""}>false</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label>Base URL</label>
        <input class="input" id="pBase" value="${esc(existing ? existing.base_url : "")}" placeholder="https://api.example.com/v1">
      </div>
      <div class="row-2">
        <div class="field">
          <label>Model</label>
          <input class="input" id="pModel" value="${esc(existing ? existing.model : "")}" placeholder="mimo-v2.5-tts">
        </div>
        <div class="field">
          <label>Voice</label>
          <input class="input" id="pVoice" value="${esc(existing ? existing.voice : "")}" placeholder="冰糖 / auto">
        </div>
      </div>
      <div class="field">
        <label>API Key</label>
        <input class="input" id="pKey" placeholder="${existing && existing.has_key ? "已配置，留空保持" : "sk-..."}">
        <span class="hint">环境变量注入的 key 不会写入 config.yaml。</span>
      </div>
      <div class="field">
        <label>Command（空格分隔，仅 command 类型）</label>
        <input class="input" id="pCommand" value="${esc(existing && existing.command ? existing.command.join(" ") : "")}" placeholder="piper -m /models/zh.onnx -f -">
      </div>
      <div class="field">
        <label>Options（JSON）</label>
        <textarea class="textarea" id="pOptions">${esc(JSON.stringify((existing && existing.options) || {}, null, 2))}</textarea>
      </div>`;

    openModal(isEdit ? `编辑 ${existing.id}` : "添加 Provider", body, async () => {
      const id = isEdit ? existing.id : ($("#pId").value || "").trim();
      if (!id) throw new Error("ID 不能为空");
      let options = {};
      const optionsText = ($("#pOptions").value || "").trim();
      if (optionsText) {
        try { options = JSON.parse(optionsText); } catch { throw new Error("Options 不是合法 JSON"); }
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
      toast("已保存");
      pageProviders();
    });
  }

  // ---------------------------------------------------------------- routing

  function profileCard(profile) {
    const members = (profile.members || []).map((member) => `
      <div class="row" style="margin-top:6px">
        <span class="badge ${member.role === "primary" ? "accent" : ""}">${esc(member.role)}</span>
        <span class="mono">${esc(member.provider)}</span>
      </div>`).join("");
    return `
      <div class="card" data-pid="${esc(profile.id)}">
        <div class="between">
          <strong class="mono">${esc(profile.id)}</strong>
          <div class="row">
            <button class="btn ghost sm" data-pact="test">Test</button>
            <button class="btn ghost sm" data-pact="edit">Edit</button>
            <button class="btn ghost sm" data-pact="delete">删除</button>
          </div>
        </div>
        <div style="margin-top:10px">${members}</div>
        <div class="result muted" style="margin-top:8px"></div>
      </div>`;
  }

  async function pageRouting() {
    setView(`<div class="empty">加载中…</div>`);
    try {
      const [providers, profiles] = await Promise.all([
        adminRequest("/admin/providers"),
        adminRequest("/admin/profiles"),
      ]);
      state.providers = providers.data || [];
      state.profiles = profiles.data || [];
      setView(`
        ${pageHead("Routing", "Profile 是 provider 的组合：主备、顺序与条件。", `<button class="btn primary" id="addProfile">添加 Profile</button>`)}
        <div class="grid cards">
          ${state.profiles.map(profileCard).join("") || `<div class="empty">还没有 profile</div>`}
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
            out.textContent = "测试中…";
            try {
              const result = await adminRequest(`/admin/profiles/test?id=${encodeURIComponent(id)}`, { method: "POST" });
              out.textContent = result.ok
                ? `ok · ${result.latency_ms} ms · ${result.bytes} bytes · ${result.provider}`
                : `失败: ${result.error}`;
            } catch (error) {
              out.textContent = error.message;
            }
            button.disabled = false;
          } else if (act === "edit") {
            profileDialog(profile);
          } else if (act === "delete") {
            if (!confirm(`删除 profile ${id}?`)) return;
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
          <option value="primary" ${!member || member.role === "primary" ? "selected" : ""}>primary</option>
          <option value="fallback" ${member && member.role === "fallback" ? "selected" : ""}>fallback</option>
        </select>
        <button class="btn ghost sm p-remove">✕</button>
      </div>`;
  }

  function profileDialog(existing = null) {
    const isEdit = Boolean(existing);
    const members = (existing && existing.members) || [{ provider: state.providers[0] && state.providers[0].id, role: "primary" }];
    const body = `
      <div class="field">
        <label>ID</label>
        <input class="input" id="prId" value="${esc(existing ? existing.id : "")}" ${isEdit ? "disabled" : ""} placeholder="group-tts/auto">
      </div>
      <div class="field">
        <label>Members</label>
        <div id="memberList">${members.map(memberRow).join("")}</div>
        <button class="btn ghost sm" id="addMember" type="button">添加成员</button>
      </div>
      <div class="field">
        <label>Voices（JSON，可选）</label>
        <textarea class="textarea" id="prVoices">${esc(JSON.stringify((existing && existing.voices) || {}, null, 2))}</textarea>
      </div>`;
    openModal(isEdit ? `编辑 ${existing.id}` : "添加 Profile", body, async () => {
      const id = isEdit ? existing.id : ($("#prId").value || "").trim();
      if (!id) throw new Error("ID 不能为空");
      const membersData = $$("#memberList .member-row").map((row) => ({
        provider: $(".p-provider", row).value,
        role: $(".p-role", row).value,
      }));
      if (!membersData.length) throw new Error("至少需要一个成员");
      let voices = {};
      const voicesText = ($("#prVoices").value || "").trim();
      if (voicesText) {
        try { voices = JSON.parse(voicesText); } catch { throw new Error("Voices 不是合法 JSON"); }
      }
      await adminRequest("/admin/profiles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, members: membersData, voices }),
      });
      toast("已保存");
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
      button.onclick = () => {
        button.closest(".member-row").remove();
      };
    });
  }

  // ----------------------------------------------------------------- voices

  async function pageVoices() {
    setView(`<div class="empty">加载中…</div>`);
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
            <div>lang ${esc(voice.lang || "—")} · provider ${esc(voice.provider || "—")}</div>
            <div>${esc(voice.description || "")}</div>
          </div>
          <div class="row" style="margin-top:10px">
            <button class="btn ghost sm" data-vact="delete">删除</button>
          </div>
        </div>`).join("");
      const presets = (plugins.data || []).map((plugin) => `
        <div class="row" style="margin-top:8px">
          <span class="badge">${esc(plugin.id)}</span>
          <span class="muted">${(plugin.voices || []).map(esc).join(", ") || "无预设"}</span>
        </div>`).join("");
      setView(`
        ${pageHead("Voices", "注册音色、预设音色与插件能力。", `<button class="btn primary" id="addVoice">注册音色</button>`)}
        <div class="grid cards">${cards || `<div class="empty">还没有注册音色</div>`}</div>
        <section class="panel"><h3>Provider presets</h3>${presets || `<div class="empty">没有插件</div>`}</section>`);
      $("#addVoice").onclick = voiceDialog;
      $$("#view [data-vact=delete]").forEach((button) => {
        button.onclick = async () => {
          const id = button.closest("[data-vid]").dataset.vid;
          if (!confirm(`删除音色 ${id}?`)) return;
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
    openModal("注册音色", `
      <div class="row-2">
        <div class="field">
          <label>Name</label>
          <input class="input" id="vName" placeholder="旁白">
        </div>
        <div class="field">
          <label>Type</label>
          <select class="select" id="vType">
            <option value="preset">preset</option>
            <option value="clone">clone</option>
            <option value="design">design</option>
          </select>
        </div>
      </div>
      <div class="row-2">
        <div class="field">
          <label>Lang</label>
          <input class="input" id="vLang" placeholder="zh">
        </div>
        <div class="field">
          <label>Provider</label>
          <input class="input" id="vProvider" placeholder="local:gpt-sovits">
        </div>
      </div>
      <div class="field">
        <label>Description (design)</label>
        <input class="input" id="vDesc" placeholder="年轻女声，温柔">
      </div>
      <div class="field">
        <label>Reference audio (clone)</label>
        <input class="input" id="vFile" type="file" accept="audio/*">
      </div>
      <div class="field">
        <label>Reference text</label>
        <input class="input" id="vRefText" placeholder="参考音频的文本（可选）">
      </div>`, async () => {
      const name = ($("#vName").value || "").trim();
      if (!name) throw new Error("Name 不能为空");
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
      toast("已注册");
      pageVoices();
    });
  }

  // ---------------------------------------------------------------- gateway

  async function pageGateway() {
    setView(`<div class="empty">加载中…</div>`);
    try {
      const data = await adminRequest("/admin/api-keys");
      const keys = data.data || [];
      const rows = keys.map((key) => `
        <tr data-kid="${esc(key.id)}">
          <td class="mono">${esc(key.key)}</td>
          <td>${esc(key.name || "—")}</td>
          <td>${key.enabled ? '<span class="badge green">enabled</span>' : '<span class="badge red">disabled</span>'}</td>
          <td>${key.usage_count || 0}</td>
          <td>
            <div class="row">
              <button class="btn ghost sm" data-kact="copy">复制</button>
              <button class="btn ghost sm" data-kact="toggle">${key.enabled ? "停用" : "启用"}</button>
              <button class="btn ghost sm" data-kact="delete">删除</button>
            </div>
          </td>
        </tr>`).join("");
      setView(`
        ${pageHead("Gateway", "API keys、限额与接入示例。", `<button class="btn primary" id="addKey">创建 API Key</button>`)}
        <section class="panel">
          <h3>Keys</h3>
          ${keys.length ? `
            <table class="table">
              <thead><tr><th>Key</th><th>Name</th><th>Status</th><th>Uses</th><th></th></tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">还没有 API Key</div>`}
        </section>
        <section class="panel">
          <h3>调用示例</h3>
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
              toast("已复制");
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
              if (!confirm(`删除 key ${key.name || id}?`)) return;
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
    openModal("创建 API Key", `
      <div class="field">
        <label>Name</label>
        <input class="input" id="kName" placeholder="my-app">
      </div>`, async () => {
      const result = await adminRequest("/admin/api-keys", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: ($("#kName").value || "").trim() }),
      });
      toast(`已创建: ${result.created.key}`);
      pageGateway();
    });
  }

  // ------------------------------------------------------------------ usage

  async function pageUsage() {
    setView(`<div class="empty">加载中…</div>`);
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
        ${pageHead("Usage", "最近 7 天的请求、字符与音频时长。")}
        <div class="grid stats">
          ${stat("Requests", total.requests || 0)}
          ${stat("OK", total.ok_requests || 0)}
          ${stat("Characters", total.characters || 0)}
          ${stat("Audio", `${Math.round(total.audio_seconds || 0)}s`)}
        </div>
        <section class="panel">
          <h3>By day / provider</h3>
          ${rows ? `
            <table class="table">
              <thead><tr><th>Day</th><th>Provider</th><th>Requests</th><th>OK</th><th>Chars</th><th>Audio (s)</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">暂无数据</div>`}
        </section>`);
    } catch (error) {
      needAdminView(error);
    }
  }

  // ---------------------------------------------------------------- plugins

  async function pagePlugins() {
    setView(`<div class="empty">加载中…</div>`);
    try {
      const data = await adminRequest("/admin/plugins");
      const cards = (data.data || []).map((plugin) => `
        <div class="card">
          <div class="between">
            <strong class="mono">${esc(plugin.id)}</strong>
            <span class="badge">${esc(plugin.class)}</span>
          </div>
          <div class="muted" style="margin-top:8px">
            presets: ${(plugin.voices || []).map(esc).join(", ") || "—"}
          </div>
        </div>`).join("");
      setView(`
        ${pageHead("Plugins", "适配器插件与它们声明的预设。插件市场后续接入。")}
        <div class="grid cards">${cards || `<div class="empty">没有插件</div>`}</div>`);
    } catch (error) {
      needAdminView(error);
    }
  }

  // --------------------------------------------------------------- settings

  function pageSettings() {
    const theme = localStorage.getItem("tts_theme") || "system";
    setView(`
      ${pageHead("Settings", "管理员密钥、主题与网关信息。")}
      <section class="panel">
        <h3>Admin</h3>
        <div class="field">
          <label>ADMIN_SECRET</label>
          <input class="input" id="setAdmin" type="text" value="${esc(state.admin)}" placeholder="change-me">
          <span class="hint">仅保存在本标签页的 sessionStorage。</span>
        </div>
        <div class="row"><button class="btn primary" id="saveAdmin">保存</button></div>
      </section>
      <section class="panel">
        <h3>Appearance</h3>
        <div class="field">
          <label>Theme</label>
          <select class="select" id="setTheme">
            <option value="system" ${theme === "system" ? "selected" : ""}>system</option>
            <option value="light" ${theme === "light" ? "selected" : ""}>light</option>
            <option value="dark" ${theme === "dark" ? "selected" : ""}>dark</option>
          </select>
        </div>
      </section>
      <section class="panel">
        <h3>Gateway</h3>
        <pre class="code">POST /v1/audio/speech
GET  /v1/models
GET  /v1/audio/voices
GET  /v1/usage
GET  /admin/overview</pre>
        <div class="row" style="margin-top:10px">
          <button class="btn ghost" id="doReload">重新加载配置</button>
        </div>
      </section>`);
    $("#saveAdmin").onclick = () => {
      state.admin = ($("#setAdmin").value || "").trim();
      sessionStorage.setItem("tts_admin", state.admin);
      updateAdminBtn();
      toast("已保存");
      route();
    };
    $("#setTheme").onchange = () => {
      localStorage.setItem("tts_theme", $("#setTheme").value);
      applyTheme();
    };
    $("#doReload").onclick = async () => {
      try {
        await adminRequest("/admin/reload", { method: "POST" });
        toast("已重新加载");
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
    $("#pageTitle").textContent = TITLES[page] || page;
    $("#sidebar").classList.remove("open");
    routes[page]();
  }

  // -------------------------------------------------------------------- init

  $("#adminBtn").onclick = openAdminDialog;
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
      toast("配置已重新加载");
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
  updateAdminBtn();
  route();
})();
