(() => {
  "use strict";

  // chrome lives in /shared/shell.js: theme, language, admin cookie, toast,
  // modal, router, page-head / stats. This file only ships ASR pages.
  const {
    $, $$, esc, state, t, tf, toast, request, adminRequest, login, logout,
    openModal, setView, pageHead, stat, needAdminView,
    logsPage, adminKeysPanel, applyLang, route, setLang, setTheme,
  } = window.VG;

  const STRINGS = {
    zh: {
      "nav.work": "工作", "nav.models": "模型", "nav.insights": "洞察", "nav.extend": "扩展",
      "nav.overview": "概览", "nav.transcribe": "转写", "nav.providers": "供应商",
      "nav.routing": "路由", "nav.modelsPage": "模型", "nav.gateway": "网关",
      "nav.usage": "用量", "nav.plugins": "插件", "nav.corpus": "语料", "nav.settings": "设置",
      "overview.title": "概览", "overview.sub": "在线供应商、本地引擎、路由与调用情况。",
      "stat.online": "在线供应商", "stat.offline": "本地模型", "stat.keys": "API 密钥",
      "stat.plugins": "插件", "stat.calls": "调用次数", "stat.engine": "当前引擎",
      "stat.enabled": "已启用", "stat.ready": "已下载", "stat.pluginOn": "已开启",
      "stat.keyOn": "启用中", "stat.keyCalls": "次调用", "stat.vad": "VAD",
      "panel.engineHealth": "引擎健康", "panel.routing": "路由",
      "panel.lastRun": "最近一次识别", "action.manageRouting": "管理路由",
      "th.engine": "引擎", "th.locality2": "位置", "th.state": "状态", "th.model2": "模型",
      "badge.primary": "主", "badge.fallback": "备", "badge.ready": "已下载",
      "badge.notReady": "未下载", "badge.loaded": "已加载", "badge.notLoaded": "未加载",
      "empty.providers": "还没有供应商", "empty.engines": "还没有本地模型",
      "empty.lastRun": "还没有识别记录", "empty.keys": "还没有 API 密钥",
      "empty.plugins": "没有插件", "empty.items": "没有语料",
      "transcribe.title": "转写", "transcribe.sub": "上传或录一段音频，走当前的模型与路由。",
      "field.file": "音频文件", "field.text": "文本", "field.model": "模型", "field.language": "语言",
      "field.format": "返回格式", "field.hotwords": "热词 / 上下文",
      "field.granularity": "时间戳", "field.apiKey": "API 密钥",
      "action.run": "开始转写", "action.record": "麦克风录音", "action.stop": "停止录音",
      "action.pickFile": "选择音频", "action.download": "下载",
      "status.running": "识别中…", "status.recording": "录音中…", "status.done": "完成",
      "hint.file": "拖到虚线框里，或点击选择文件",
      "hint.apiKey": "配置了 API 密钥后必填；没有密钥时可直接匿名调用。",
      "hint.hotwords": "用空格或逗号分隔专有名词。",
      "seg.granSegment": "分段", "seg.granWord": "词级",
      "panel.segments": "分段", "panel.words": "词级时间戳", "panel.meta": "识别信息",
      "meta.engine": "引擎", "meta.duration": "时长", "meta.fallback": "回退",
      "meta.timings": "耗时", "meta.chars": "字符", "meta.yes": "是", "meta.no": "否",
      "download.txt": "TXT", "download.srt": "SRT", "download.vtt": "VTT",
      "download.json": "JSON",
      "providers.title": "供应商", "providers.sub": "在线通道与本地引擎的端点、凭据与启停。",
      "panel.online": "在线供应商", "panel.offline": "本地模型",
      "action.addProvider": "添加供应商", "dialog.addProvider": "添加供应商",
      "dialog.editProvider": "编辑供应商",
      "field.name": "名称", "field.id": "ID", "field.type": "类型", "field.enabled": "启用",
      "field.endpoint": "端点", "field.wsUrl": "WebSocket 地址", "field.apiBase": "API Base",
      "field.appKey": "App Key", "field.framePace": "帧间隔 (ms)", "field.timeout": "超时 (ms)",
      "hint.keyKeep": "已配置，留空保持", "hint.appKey": "豆包免费通道的公开 app key",
      "action.download2": "下载", "action.preload": "预加载", "action.unload": "释放",
      "action.resetDevice": "重置豆包设备",
      "toast.providerSaved": "供应商已保存", "toast.providerDeleted": "供应商已删除",
      "toast.downloadStarted": "已开始下载", "toast.preloaded": "已预加载",
      "toast.unloaded": "已释放内存", "toast.deviceReset": "豆包设备缓存已重置",
      "confirm.deleteProvider": "删除供应商 {id}？",
      "type.doubao_ime": "豆包输入法", "type.openai_compat": "OpenAI 兼容",
      "type.deepgram": "Deepgram", "type.sensevoice": "SenseVoice",
      "type.paraformer": "Paraformer", "type.whisper": "Whisper",
      "routing.title": "路由", "routing.sub": "一次请求先打主模型，超时或失败再走备用模型。",
      "dialog.editRouting": "编辑路由", "routing.primary": "主要模型",
      "routing.fallback": "备用模型", "routing.timeout": "回退超时 (ms)",
      "routing.parallel": "并行预跑离线兜底",
      "routing.parallelHint": "备用是本地模型时，请求进来就先跑，主模型失败可零等待返回。",
      "routing.none": "未设置", "routing.emptyAvailable": "先在供应商页启用至少一个模型",
      "toast.routingSaved": "路由已保存",
      "models.title": "模型", "models.sub": "对外暴露的 model id；group-stt/* 用当前路由。",
      "th.id": "ID", "th.owner": "来源", "th.caps": "能力",
      "hint.models": "调用 /v1/audio/transcriptions 时把 model 填成这里的 id。",
      "cap.segment": "分段", "cap.word": "词级", "cap.srt": "SRT", "cap.vtt": "VTT",
      "cap.hotwords": "热词",
      "gateway.title": "网关", "gateway.sub": "API 密钥、限额与接入示例。",
      "action.createKey": "创建 API 密钥", "dialog.createKey": "创建 API 密钥",
      "panel.keys": "密钥", "panel.examples": "调用示例",
      "field.keyName": "名称", "field.customKey": "自定义密钥（留空自动生成）",
      "toast.keyCreated": "已创建", "confirm.deleteKey": "删除密钥 {name}？",
      "usage.title": "用量", "usage.sub": "API Key 使用计数与最近一次识别。",
      "stat.keyCount": "密钥", "stat.keyEnabled": "启用中", "stat.keyCalls2": "总调用",
      "panel.byKey": "按密钥", "th.lastUsed": "最近使用", "th.created": "创建时间",
      "usage.note": "asr-docker 不保存历史请求记录，这里只显示 Key 的累计计数与最近一次识别。",
      "plugins.title": "插件", "plugins.sub": "插件声明的能力与启停；语料插件在侧栏「语料」里使用。",
      "plugin.nav": "侧栏入口", "plugin.version": "版本", "plugin.default": "默认开启",
      "corpus.title": "语料", "corpus.sub": "每次识别自动留存的原始音频与字幕，校对后导出。",
      "corpus.total": "总条数", "corpus.pending": "待校对", "corpus.verified": "已通过",
      "corpus.minutes": "时长", "corpus.disk": "占用",
      "field.day": "日期", "field.status": "状态", "field.query": "搜索",
      "field.minDur": "最短 (s)", "field.maxDur": "最长 (s)",
      "action.refresh": "刷新", "action.save": "保存", "action.approve": "通过",
      "action.discard": "弃用", "action.play": "播放", "action.batchReplace": "批量替换",
      "field.find": "查找", "field.replace": "替换为",
      "panel.export": "导出", "panel.filters": "筛选", "panel.records": "记录", "export.subtitles": "字幕", "export.ttsZip": "TTS 语料包",
      "status.all": "全部", "corpus.all": "全部", "corpus.pendingShort": "待校对", "corpus.verifiedShort": "已通过",
      "corpus.discardedShort": "已弃用", "corpus.day": "日期",
      "toast.corpusSaved": "已保存", "toast.corpusReplaced": "已替换 {n} 条",
      "toast.corpusDeleted": "已删除", "empty.corpusFilter": "当前筛选没有记录",
      "corpus.id": "ID", "corpus.dur": "时长", "corpus.engine": "引擎",
      "settings.title": "设置", "settings.sub": "访问令牌、管理员 Key、语言与主题。",
      "panel.service": "服务", "field.version": "版本", "field.base": "地址",
      "panel.endpoints": "接口", "action.reloadConfig": "重新加载配置",
    },
    en: {
      "nav.work": "Work", "nav.models": "Models", "nav.insights": "Insights", "nav.extend": "Extend",
      "nav.overview": "Overview", "nav.transcribe": "Transcribe", "nav.providers": "Providers",
      "nav.routing": "Routing", "nav.modelsPage": "Models", "nav.gateway": "Gateway",
      "nav.usage": "Usage", "nav.plugins": "Plugins", "nav.corpus": "Corpus", "nav.settings": "Settings",
      "overview.title": "Overview", "overview.sub": "Online providers, local engines, routing and traffic.",
      "stat.online": "Online providers", "stat.offline": "Local models", "stat.keys": "API Keys",
      "stat.plugins": "Plugins", "stat.calls": "Calls", "stat.engine": "Active engine",
      "stat.enabled": "enabled", "stat.ready": "downloaded", "stat.pluginOn": "enabled",
      "stat.keyOn": "active", "stat.keyCalls": "calls", "stat.vad": "VAD",
      "panel.engineHealth": "Engine health", "panel.routing": "Routing",
      "panel.lastRun": "Last transcription", "action.manageRouting": "Manage Routing",
      "th.engine": "Engine", "th.locality2": "Locality", "th.state": "State", "th.model2": "Model",
      "badge.primary": "primary", "badge.fallback": "fallback", "badge.ready": "downloaded",
      "badge.notReady": "not downloaded", "badge.loaded": "loaded", "badge.notLoaded": "not loaded",
      "empty.providers": "No providers yet", "empty.engines": "No local models",
      "empty.lastRun": "No transcriptions yet", "empty.keys": "No API keys yet",
      "empty.plugins": "No plugins", "empty.items": "No corpus items",
      "transcribe.title": "Transcribe", "transcribe.sub": "Upload or record audio and run the current routing.",
      "field.file": "Audio file", "field.text": "Text", "field.model": "Model", "field.language": "Language",
      "field.format": "Format", "field.hotwords": "Hotwords / context",
      "field.granularity": "Timestamps", "field.apiKey": "API Key",
      "action.run": "Transcribe", "action.record": "Record", "action.stop": "Stop",
      "action.pickFile": "Choose audio", "action.download": "Download",
      "status.running": "Transcribing…", "status.recording": "Recording…", "status.done": "Done",
      "hint.file": "Drop a file here or click to choose",
      "hint.apiKey": "Required once API keys exist; anonymous when none are configured.",
      "hint.hotwords": "Separate proper nouns with spaces or commas.",
      "seg.granSegment": "segments", "seg.granWord": "words",
      "panel.segments": "Segments", "panel.words": "Word timestamps", "panel.meta": "Details",
      "meta.engine": "engine", "meta.duration": "duration", "meta.fallback": "fallback",
      "meta.timings": "timings", "meta.chars": "chars", "meta.yes": "yes", "meta.no": "no",
      "download.txt": "TXT", "download.srt": "SRT", "download.vtt": "VTT",
      "download.json": "JSON",
      "providers.title": "Providers", "providers.sub": "Endpoints, credentials and on/off for every engine.",
      "panel.online": "Online providers", "panel.offline": "Local models",
      "action.addProvider": "Add Provider", "dialog.addProvider": "Add Provider",
      "dialog.editProvider": "Edit Provider",
      "field.name": "Name", "field.id": "ID", "field.type": "Type", "field.enabled": "Enabled",
      "field.endpoint": "Endpoint", "field.wsUrl": "WebSocket URL", "field.apiBase": "API base",
      "field.appKey": "App Key", "field.framePace": "Frame pace (ms)", "field.timeout": "Timeout (ms)",
      "hint.keyKeep": "Configured; leave blank to keep", "hint.appKey": "Public app key of the free Doubao channel",
      "action.download2": "Download", "action.preload": "Preload", "action.unload": "Unload",
      "action.resetDevice": "Reset Doubao device",
      "toast.providerSaved": "Provider saved", "toast.providerDeleted": "Provider deleted",
      "toast.downloadStarted": "Download started", "toast.preloaded": "Preloaded",
      "toast.unloaded": "Memory released", "toast.deviceReset": "Doubao device cache reset",
      "confirm.deleteProvider": "Delete provider {id}?",
      "type.doubao_ime": "Doubao IME", "type.openai_compat": "OpenAI compatible",
      "type.deepgram": "Deepgram", "type.sensevoice": "SenseVoice",
      "type.paraformer": "Paraformer", "type.whisper": "Whisper",
      "routing.title": "Routing", "routing.sub": "Primary first, fallback when it times out or fails.",
      "dialog.editRouting": "Edit routing", "routing.primary": "Primary model",
      "routing.fallback": "Fallback model", "routing.timeout": "Fallback timeout (ms)",
      "routing.parallel": "Pre-run offline fallback in parallel",
      "routing.parallelHint": "When the fallback is local, start it on arrival for zero-wait fallback.",
      "routing.none": "not set", "routing.emptyAvailable": "Enable at least one model on the Providers page",
      "toast.routingSaved": "Routing saved",
      "models.title": "Models", "models.sub": "Exposed model ids; group-stt/* follow the current routing.",
      "th.id": "ID", "th.owner": "Owner", "th.caps": "Capabilities",
      "hint.models": "Use one of these ids as model in /v1/audio/transcriptions.",
      "cap.segment": "segment", "cap.word": "word", "cap.srt": "SRT", "cap.vtt": "VTT",
      "cap.hotwords": "hotwords",
      "gateway.title": "Gateway", "gateway.sub": "API keys, limits and examples.",
      "action.createKey": "Create API Key", "dialog.createKey": "Create API Key",
      "panel.keys": "Keys", "panel.examples": "Examples",
      "field.keyName": "Name", "field.customKey": "Custom key (blank to generate)",
      "toast.keyCreated": "Created", "confirm.deleteKey": "Delete key {name}?",
      "usage.title": "Usage", "usage.sub": "Per-key counters and the last transcription.",
      "stat.keyCount": "Keys", "stat.keyEnabled": "active", "stat.keyCalls2": "total calls",
      "panel.byKey": "By key", "th.lastUsed": "Last used", "th.created": "Created",
      "usage.note": "asr-docker keeps no request history; only cumulative key counters and the last run.",
      "plugins.title": "Plugins", "plugins.sub": "Declared capabilities and on/off; the corpus UI lives in the sidebar.",
      "plugin.nav": "Sidebar", "plugin.version": "Version", "plugin.default": "Default on",
      "corpus.title": "Corpus", "corpus.sub": "Every transcription keeps its original audio and subtitles.",
      "corpus.total": "Items", "corpus.pending": "Pending", "corpus.verified": "Verified",
      "corpus.minutes": "Minutes", "corpus.disk": "On disk",
      "field.day": "Day", "field.status": "Status", "field.query": "Search",
      "field.minDur": "Min (s)", "field.maxDur": "Max (s)",
      "action.refresh": "Refresh", "action.save": "Save", "action.approve": "Approve",
      "action.discard": "Discard", "action.play": "Play", "action.batchReplace": "Replace all",
      "field.find": "Find", "field.replace": "Replace with",
      "panel.export": "Export", "panel.filters": "Filters", "panel.records": "Records", "export.subtitles": "Subtitles", "export.ttsZip": "TTS corpus",
      "status.all": "all", "corpus.all": "all", "corpus.pendingShort": "pending", "corpus.verifiedShort": "verified",
      "corpus.discardedShort": "discarded", "corpus.day": "Day",
      "toast.corpusSaved": "Saved", "toast.corpusReplaced": "Replaced {n} items",
      "toast.corpusDeleted": "Deleted", "empty.corpusFilter": "No records for this filter",
      "corpus.id": "ID", "corpus.dur": "Duration", "corpus.engine": "Engine",
      "settings.title": "Settings", "settings.sub": "Access token, admin keys, language and theme.",
      "panel.service": "Service", "field.version": "Version", "field.base": "Base URL",
      "panel.endpoints": "Endpoints", "action.reloadConfig": "Reload config",
    },
  };

  const TITLES = {
    overview: "nav.overview", transcribe: "nav.transcribe", providers: "nav.providers",
    routing: "nav.routing", models: "nav.modelsPage", gateway: "nav.gateway",
    usage: "nav.usage", logs: "nav.logs", plugins: "nav.plugins", corpus: "nav.corpus",
    settings: "nav.settings",
  };

  state.apiKey = localStorage.getItem("vg_asr_api_key") || "";
  state.models = [];
  state.providers = [];
  state.file = null;
  state.result = null;
  state.pollTimer = null;
  state.corpus = { stats: null, items: [], day: "", status: "all", q: "", minDur: "", maxDur: "" };

  function stopPolling() {
    if (state.pollTimer) {
      clearInterval(state.pollTimer);
      state.pollTimer = null;
    }
  }

  function fmtDate(ts) {
    if (!ts) return "—";
    return new Date(Number(ts) * 1000).toLocaleString();
  }

  function fmtDur(sec) {
    const value = Number(sec || 0);
    if (value >= 60) return `${Math.floor(value / 60)}m ${Math.round(value % 60)}s`;
    return `${value.toFixed(1)}s`;
  }

  function fmtClock(sec) {
    const value = Math.max(0, Number(sec) || 0);
    const minutes = String(Math.floor(value / 60)).padStart(2, "0");
    const whole = String(Math.floor(value % 60)).padStart(2, "0");
    const millis = String(Math.round((value - Math.floor(value)) * 1000)).padStart(3, "0");
    return `${minutes}:${whole}.${millis}`;
  }

  function subtitleStamp(sec, comma) {
    const value = Math.max(0, Number(sec) || 0);
    const hours = String(Math.floor(value / 3600)).padStart(2, "0");
    const minutes = String(Math.floor((value % 3600) / 60)).padStart(2, "0");
    const whole = String(Math.floor(value % 60)).padStart(2, "0");
    const millis = String(Math.round((value - Math.floor(value)) * 1000)).padStart(3, "0");
    return `${hours}:${minutes}:${whole}${comma ? "," : "."}${millis}`;
  }

  function toSrt(segments) {
    return (segments || []).map((seg, index) => [
      index + 1,
      `${subtitleStamp(seg.start, true)} --> ${subtitleStamp(seg.end, true)}`,
      seg.text || "",
      "",
    ].join("\n")).join("\n");
  }

  function toVtt(segments) {
    const head = ["WEBVTT", ""];
    const body = (segments || []).map((seg) => [
      `${subtitleStamp(seg.start, false)} --> ${subtitleStamp(seg.end, false)}`,
      seg.text || "",
      "",
    ].join("\n"));
    return head.concat(body).join("\n");
  }

  function download(name, content, type = "text/plain") {
    const blob = content instanceof Blob ? content : new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
    URL.revokeObjectURL(url);
  }

  function typeLabel(type) {
    const known = t(`type.${type}`);
    return known === `type.${type}` ? type : known;
  }

  function providerName(id) {
    const hit = state.providers.find((p) => p.id === id);
    return hit ? hit.name : id;
  }

  // ---------------------------------------------------------------- overview

  async function pageOverview() {
    stopPolling();
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const [overview, providers] = await Promise.all([
        adminRequest("/admin/overview"),
        adminRequest("/admin/providers"),
      ]);
      state.providers = providers.data || [];
      const routing = overview.routing || {};
      const online = overview.online || {};
      const offline = overview.offline || {};
      const keys = overview.keys || {};
      const plugins = overview.plugins || {};
      const last = overview.last_debug;

      const rows = state.providers.map((item) => `
        <tr>
          <td><span class="dot ${item.enabled ? "on" : "off"}"></span> <span class="mono">${esc(item.id)}</span></td>
          <td>${esc(typeLabel(item.type))}</td>
          <td>${esc(item.locality)}</td>
          <td>${item.kind === "offline"
            ? (item.ready ? `<span class="badge green">${t("badge.ready")}</span>` : `<span class="badge amber">${t("badge.notReady")}</span>`)
            : (item.has_key ? `<span class="badge green">${t("badge.key")}</span>` : `<span class="badge">${t("badge.noKey")}</span>`)}</td>
          <td class="mono">${esc(item.model || "—")}</td>
        </tr>`).join("");

      const timings = last && last.timings_ms
        ? Object.entries(last.timings_ms).map(([name, value]) => `<span class="chip">${esc(name)} ${esc(value)}ms</span>`).join("")
        : "";

      setView(`
        ${pageHead(t("overview.title"), t("overview.sub"))}
        <div class="grid stats">
          ${stat(t("stat.online"), online.total || 0, `${online.enabled || 0} ${t("stat.enabled")}`)}
          ${stat(t("stat.offline"), offline.total || 0, `${offline.ready || 0} ${t("stat.ready")}`)}
          ${stat(t("stat.keys"), keys.total || 0, `${keys.calls || 0} ${t("stat.keyCalls")}`)}
          ${stat(t("stat.plugins"), plugins.total || 0, `${plugins.enabled || 0} ${t("stat.pluginOn")}`)}
          ${stat(t("stat.engine"), offline.loaded || "—", `${t("stat.vad")} ${offline.vad_ready ? "✓" : "—"}`)}
          ${stat(t("stat.calls"), keys.calls || 0, t("th.uses"))}
        </div>
        <section class="panel">
          <h3>${t("panel.engineHealth")}</h3>
          ${rows ? `
            <table class="table">
              <thead><tr>
                <th>${t("th.engine")}</th><th>${t("th.type")}</th><th>${t("th.locality2")}</th>
                <th>${t("th.state")}</th><th>${t("th.model2")}</th>
              </tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">${t("empty.providers")}</div>`}
        </section>
        <section class="panel">
          <h3>${t("panel.routing")}</h3>
          <div class="stack">
            <div class="between">
              <div class="row">
                <span class="badge accent">${t("badge.primary")}</span>
                <span class="mono">${esc(routing.primary_model || t("routing.none"))}</span>
                <span class="muted">${esc(providerName(routing.primary_model))}</span>
              </div>
              <a class="btn ghost sm" href="#/routing">${t("action.manageRouting")}</a>
            </div>
            <div class="row">
              <span class="badge">${t("badge.fallback")}</span>
              <span class="mono">${esc(routing.fallback_model || t("routing.none"))}</span>
              <span class="muted">${esc(providerName(routing.fallback_model))}</span>
              <span class="badge">${esc(routing.fallback_timeout_ms || 0)} ms</span>
              ${routing.parallel_offline_fallback ? `<span class="badge amber">${t("routing.parallel")}</span>` : ""}
            </div>
          </div>
        </section>
        <section class="panel">
          <h3>${t("panel.lastRun")}</h3>
          ${last ? `
            <div class="chips">
              <span class="chip">${t("meta.engine")} ${esc(last.engine || "—")}</span>
              <span class="chip">${t("meta.duration")} ${esc(fmtDur(last.duration_sec))}</span>
              <span class="chip">${t("meta.fallback")} ${last.used_fallback ? t("meta.yes") : t("meta.no")}</span>
              ${timings}
            </div>
            <div class="transcript" style="margin-top:10px">${esc(last.text || "")}</div>` : `<div class="empty">${t("empty.lastRun")}</div>`}
        </section>`);
    } catch (error) {
      needAdminView(error);
    }
  }

  // -------------------------------------------------------------- transcribe

  function renderResult() {
    const result = state.result;
    const textBox = $("#tgText");
    if (!textBox) return;
    textBox.textContent = result ? result.text || "" : "";
    const meta = $("#tgMeta");
    if (result) {
      const timings = result.timings || {};
      const chips = [
        `${t("meta.engine")} ${result.engine || "—"}`,
        `${t("meta.duration")} ${fmtDur(result.duration)}`,
        `${t("meta.chars")} ${(result.text || "").length}`,
        `${t("meta.fallback")} ${result.usedFallback ? t("meta.yes") : t("meta.no")}`,
      ];
      Object.entries(timings).forEach(([name, value]) => chips.push(`${name} ${value}ms`));
      meta.innerHTML = chips.map((chip) => `<span class="chip">${esc(chip)}</span>`).join("");
    } else {
      meta.innerHTML = "";
    }
    const segments = (result && result.segments) || [];
    const segmentRows = segments.map((seg) => `
      <tr>
        <td class="mono">${fmtClock(seg.start)} → ${fmtClock(seg.end)}</td>
        <td>${esc(seg.text)}</td>
      </tr>`).join("");
    const segPanel = $("#tgSegments");
    if (segPanel) {
      segPanel.innerHTML = segments.length
        ? `<table class="table"><thead><tr><th>${t("seg.granSegment")}</th><th>${t("field.text") || "text"}</th></tr></thead><tbody>${segmentRows}</tbody></table>`
        : `<div class="empty">${t("empty.lastRun")}</div>`;
    }
    const words = (result && result.words) || [];
    const wordsPanel = $("#tgWords");
    if (wordsPanel) {
      wordsPanel.innerHTML = words.length
        ? `<div class="chips">${words.slice(0, 200).map((word) => `<span class="chip">${esc(word.word)} ${fmtClock(word.start)}</span>`).join("")}</div>`
        : `<div class="empty">—</div>`;
    }
  }

  function setTranscribeFile(file) {
    state.file = file || null;
    const nameBox = $("#tgFileName");
    if (nameBox) nameBox.textContent = state.file ? `${state.file.name} · ${Math.round(state.file.size / 1024)} KB` : "";
    const audio = $("#tgAudio");
    if (audio && state.file) {
      audio.hidden = false;
      audio.src = URL.createObjectURL(state.file);
    }
  }

  async function runTranscription() {
    if (!state.file) return toast(t("hint.file"), true);
    const model = $("#tgModel").value;
    const key = ($("#tgKey").value || "").trim();
    const format = $("#tgFormat").value;
    const form = new FormData();
    form.append("file", state.file);
    form.append("model", model);
    form.append("response_format", format);
    const language = $("#tgLang").value;
    if (language && language !== "auto") form.append("language", language);
    const hotwords = ($("#tgHotwords").value || "").trim();
    if (hotwords) form.append("x_hotwords", hotwords);
    if ($("#tgSeg").checked) form.append("timestamp_granularities[]", "segment");
    if ($("#tgWord").checked) form.append("timestamp_granularities[]", "word");

    if (key) {
      state.apiKey = key;
      localStorage.setItem("vg_asr_api_key", key);
    }

    $("#tgStatus").textContent = t("status.running");
    $("#tgGo").disabled = true;
    try {
      const res = await fetch("/v1/audio/transcriptions", {
        method: "POST",
        headers: key ? { Authorization: `Bearer ${key}` } : {},
        body: form,
      });
      const contentType = res.headers.get("content-type") || "";
      if (!res.ok) {
        const data = contentType.includes("json") ? await res.json() : { detail: await res.text() };
        const message = (data.error && data.error.message) || data.detail || res.statusText;
        throw new Error(typeof message === "string" ? message : JSON.stringify(message));
      }
      if (contentType.includes("json")) {
        const data = await res.json();
        state.result = {
          text: data.text || "",
          segments: data.segments || [],
          words: data.words || [],
          duration: data.duration || 0,
          engine: (data.x && data.x.engine) || data.engine || "",
          usedFallback: (data.x && data.x.used_fallback) || data.used_fallback || false,
          timings: (data.x && data.x.timings_ms) || data.timings_ms || {},
          raw: data,
        };
      } else {
        const text = await res.text();
        state.result = { text, segments: [], words: [], duration: 0, engine: "", usedFallback: false, timings: {}, raw: text };
      }
      renderResult();
      $("#tgStatus").textContent = t("status.done");
    } catch (error) {
      $("#tgStatus").textContent = "";
      toast(error.message, true);
    }
    $("#tgGo").disabled = false;
  }

  function pageTranscribe() {
    stopPolling();
    setView(`
      ${pageHead(t("transcribe.title"), t("transcribe.sub"))}
      <div class="card pad">
        <div class="dropzone" id="tgDrop">
          <strong>${t("action.pickFile")}</strong>
          <div>${t("hint.file")}</div>
          <div class="filename" id="tgFileName"></div>
          <input type="file" id="tgFile" accept="audio/*,video/*" hidden>
        </div>
        <div class="row" style="margin-top:10px">
          <button class="btn" id="tgRec">${t("action.record")}</button>
          <span class="muted" id="tgRecState"></span>
          <audio id="tgAudio" controls hidden style="height:30px"></audio>
        </div>
        <div class="row-3" style="margin-top:14px">
          <div class="field">
            <label>${t("field.model")}</label>
            <select class="select" id="tgModel"></select>
          </div>
          <div class="field">
            <label>${t("field.language")}</label>
            <select class="select" id="tgLang">
              <option value="auto">auto</option>
              <option value="zh">zh</option>
              <option value="en">en</option>
              <option value="ja">ja</option>
              <option value="ko">ko</option>
              <option value="yue">yue</option>
            </select>
          </div>
          <div class="field">
            <label>${t("field.format")}</label>
            <select class="select" id="tgFormat">
              <option value="verbose_json">verbose_json</option>
              <option value="json">json</option>
              <option value="text">text</option>
              <option value="srt">srt</option>
              <option value="vtt">vtt</option>
            </select>
          </div>
        </div>
        <div class="row-2">
          <div class="field">
            <label>${t("field.hotwords")}</label>
            <input class="input" id="tgHotwords" placeholder="SenseVoice, 豆包, voice-gateway">
            <span class="hint">${t("hint.hotwords")}</span>
          </div>
          <div class="field">
            <label>${t("field.apiKey")}</label>
            <input class="input" id="tgKey" value="${esc(state.apiKey)}" placeholder="sk-asr-...">
            <span class="hint">${t("hint.apiKey")}</span>
          </div>
        </div>
        <div class="between">
          <div class="row">
            <span class="muted">${t("field.granularity")}</span>
            <label class="row" style="gap:4px"><input type="checkbox" id="tgSeg" checked> ${t("seg.granSegment")}</label>
            <label class="row" style="gap:4px"><input type="checkbox" id="tgWord"> ${t("seg.granWord")}</label>
          </div>
          <div class="row">
            <span class="muted" id="tgStatus"></span>
            <button class="btn primary" id="tgGo">${t("action.run")}</button>
          </div>
        </div>
      </div>
      <section class="panel">
        <div class="between">
          <h3>${t("panel.meta")}</h3>
          <div class="dl" id="tgDl">
            <button class="btn ghost sm" data-dl="txt">${t("download.txt")}</button>
            <button class="btn ghost sm" data-dl="srt">${t("download.srt")}</button>
            <button class="btn ghost sm" data-dl="vtt">${t("download.vtt")}</button>
            <button class="btn ghost sm" data-dl="json">${t("download.json")}</button>
          </div>
        </div>
        <div class="chips" id="tgMeta" style="margin-bottom:10px"></div>
        <div class="transcript" id="tgText" data-empty="${t("empty.lastRun")}"></div>
      </section>
      <section class="panel">
        <h3>${t("panel.segments")}</h3>
        <div id="tgSegments"><div class="empty">—</div></div>
      </section>
      <section class="panel">
        <h3>${t("panel.words")}</h3>
        <div id="tgWords"><div class="empty">—</div></div>
      </section>`);

    $("#tgDrop").onclick = () => $("#tgFile").click();
    $("#tgFile").onchange = () => setTranscribeFile($("#tgFile").files[0]);
    $("#tgDrop").ondragover = (event) => { event.preventDefault(); $("#tgDrop").classList.add("hot"); };
    $("#tgDrop").ondragleave = () => $("#tgDrop").classList.remove("hot");
    $("#tgDrop").ondrop = (event) => {
      event.preventDefault();
      $("#tgDrop").classList.remove("hot");
      if (event.dataTransfer.files.length) setTranscribeFile(event.dataTransfer.files[0]);
    };
    $("#tgGo").onclick = runTranscription;

    let recorder = null;
    let chunks = [];
    $("#tgRec").onclick = async () => {
      if (recorder && recorder.state === "recording") {
        recorder.stop();
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        recorder = new MediaRecorder(stream);
        chunks = [];
        recorder.ondataavailable = (event) => chunks.push(event.data);
        recorder.onstop = () => {
          stream.getTracks().forEach((track) => track.stop());
          const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
          setTranscribeFile(new File([blob], `recording-${Date.now()}.webm`, { type: blob.type }));
          $("#tgRec").classList.remove("primary");
          $("#tgRec").textContent = t("action.record");
          $("#tgRecState").textContent = "";
        };
        recorder.start();
        $("#tgRec").classList.add("primary");
        $("#tgRec").textContent = t("action.stop");
        $("#tgRecState").textContent = t("status.recording");
      } catch (error) {
        toast(error.message, true);
      }
    };

    $$("#tgDl [data-dl]").forEach((button) => {
      button.onclick = () => {
        if (!state.result) return;
        const kind = button.dataset.dl;
        const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
        if (kind === "txt") download(`transcript-${stamp}.txt`, state.result.text);
        else if (kind === "srt") download(`transcript-${stamp}.srt`, toSrt(state.result.segments));
        else if (kind === "vtt") download(`transcript-${stamp}.vtt`, toVtt(state.result.segments));
        else download(`transcript-${stamp}.json`, JSON.stringify(state.result.raw, null, 2), "application/json");
      };
    });

    renderResult();

    request("/v1/models")
      .then((data) => {
        state.models = data.data || [];
        const select = $("#tgModel");
        if (!select) return;
        select.innerHTML = "";
        state.models.forEach((model) => {
          const option = document.createElement("option");
          option.value = model.id;
          option.textContent = model.id;
          if (model.id === "group-stt/auto-polish") option.selected = true;
          select.appendChild(option);
        });
      })
      .catch((error) => toast(error.message, true));
  }

  // --------------------------------------------------------------- providers

  function onlineCard(item) {
    return `
      <div class="card" data-pid="${esc(item.id)}">
        <div class="card-head">
          <div class="row">
            <span class="dot ${item.enabled ? "on" : "off"}"></span>
            <strong>${esc(item.name)}</strong>
            <span class="badge">${esc(typeLabel(item.type))}</span>
            <span class="badge accent">${esc(item.locality)}</span>
            ${item.is_primary ? `<span class="badge green">${t("badge.primary")}</span>` : ""}
            ${item.is_fallback ? `<span class="badge amber">${t("badge.fallback")}</span>` : ""}
          </div>
          <div class="row">
            <button class="btn ghost sm" data-oact="test">${t("common.test")}</button>
            <button class="btn ghost sm" data-oact="edit">${t("common.edit")}</button>
            <button class="btn ghost sm" data-oact="delete">${t("common.delete")}</button>
            <div class="toggle ${item.enabled ? "on" : ""}" data-oact="toggle"></div>
          </div>
        </div>
        <div class="muted" style="margin-top:10px">
          <div class="mono">${esc(item.id)}</div>
          <div class="mono" style="margin-top:4px">${esc(item.endpoint || "—")}</div>
          <div style="margin-top:6px">
            ${t("field.model")} <span class="mono">${esc(item.model || "—")}</span>
            · ${t("field.language")} <span class="mono">${esc(item.language || "auto")}</span>
            · ${t("field.timeout")} ${esc(item.timeout_ms || 0)}
          </div>
          <div style="margin-top:4px">
            ${t("common.key")} ${item.has_key ? t("badge.key") : t("badge.noKey")}
          </div>
        </div>
        <div class="result muted" style="margin-top:8px"></div>
      </div>`;
  }

  function offlineCard(item) {
    const download = item.download || {};
    const downloading = download.status === "downloading" || download.status === "running";
    const progress = Math.round((download.progress || 0) * 100);
    return `
      <div class="card" data-pid="${esc(item.id)}">
        <div class="card-head">
          <div class="row">
            <span class="dot ${item.enabled ? "on" : "off"}"></span>
            <strong>${esc(item.name)}</strong>
            <span class="badge">${esc(typeLabel(item.type))}</span>
            <span class="badge accent">${esc(item.locality)}</span>
            ${item.is_primary ? `<span class="badge green">${t("badge.primary")}</span>` : ""}
            ${item.is_fallback ? `<span class="badge amber">${t("badge.fallback")}</span>` : ""}
            ${item.ready ? `<span class="badge green">${t("badge.ready")}</span>` : `<span class="badge amber">${t("badge.notReady")}</span>`}
            ${item.loaded ? `<span class="badge green">${t("badge.loaded")}</span>` : ""}
          </div>
          <div class="row">
            <button class="btn ghost sm" data-oact="test">${t("common.test")}</button>
            <button class="btn ghost sm" data-oact="download">${t("action.download2")}</button>
            <button class="btn ghost sm" data-oact="preload">${t("action.preload")}</button>
            <button class="btn ghost sm" data-oact="unload">${t("action.unload")}</button>
            <div class="toggle ${item.enabled ? "on" : ""}" data-oact="toggle"></div>
          </div>
        </div>
        <div class="muted" style="margin-top:10px">
          <div class="mono">${esc(item.id)}</div>
          <div style="margin-top:6px">
            ${esc(item.size_hint || "")} · ${esc(item.disk_mb || 0)} MB · ${esc(item.description || "")}
          </div>
          ${downloading ? `<div class="progress" style="margin-top:8px"><i style="width:${progress}%"></i></div><div class="faint" style="margin-top:4px">${progress}% ${esc(download.message || "")}</div>` : ""}
          ${download.status === "error" ? `<div style="margin-top:6px"><span class="badge red">${esc(download.message || "error")}</span></div>` : ""}
        </div>
        <div class="result muted" style="margin-top:8px"></div>
      </div>`;
  }

  async function pageProviders() {
    stopPolling();
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/providers");
      state.providers = data.data || [];
      const online = state.providers.filter((item) => item.kind === "online");
      const offline = state.providers.filter((item) => item.kind === "offline");
      const hasDoubao = online.some((item) => item.type === "doubao_ime");
      setView(`
        ${pageHead(t("providers.title"), t("providers.sub"), `
          ${hasDoubao ? `<button class="btn ghost" id="resetDevice">${t("action.resetDevice")}</button>` : ""}
          <button class="btn primary" id="addProvider">${t("action.addProvider")}</button>`)}
        <section class="panel">
          <h3>${t("panel.online")}</h3>
          <div class="grid cards">${online.map(onlineCard).join("") || `<div class="empty">${t("empty.providers")}</div>`}</div>
        </section>
        <section class="panel">
          <h3>${t("panel.offline")}</h3>
          <div class="grid cards">${offline.map(offlineCard).join("") || `<div class="empty">${t("empty.engines")}</div>`}</div>
        </section>`);

      $("#addProvider").onclick = () => providerDialog();
      if ($("#resetDevice")) {
        $("#resetDevice").onclick = async () => {
          try {
            const res = await adminRequest("/admin/online/reset-device", { method: "POST" });
            toast(res.message || t("toast.deviceReset"));
          } catch (error) {
            toast(error.message, true);
          }
        };
      }
      bindProviderActions();

      const downloading = offline.some((item) => {
        const status = (item.download || {}).status;
        return status === "downloading" || status === "running";
      });
      if (downloading) {
        state.pollTimer = setInterval(() => {
          if (state.page !== "providers") return stopPolling();
          pageProviders();
        }, 2000);
      }
    } catch (error) {
      needAdminView(error);
    }
  }

  function bindProviderActions() {
    $$("#view .card[data-pid]").forEach((card) => {
      const id = card.dataset.pid;
      const item = state.providers.find((entry) => entry.id === id);
      if (!item) return;
      $$("[data-oact]", card).forEach((button) => {
        button.onclick = async () => {
          const act = button.dataset.oact;
          const out = $(".result", card);
          if (act === "toggle") {
            try {
              if (item.kind === "online") {
                await adminRequest(`/admin/online/toggle/${encodeURIComponent(item.id.replace(/^online:/, ""))}`, {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ enabled: !item.enabled }),
                });
              } else {
                await adminRequest(`/admin/offline/toggle/${encodeURIComponent(item.id.replace(/^offline:/, ""))}`, {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ enabled: !item.enabled }),
                });
              }
              pageProviders();
            } catch (error) { toast(error.message, true); }
          } else if (act === "test") {
            button.disabled = true;
            out.textContent = t("toast.testing");
            try {
              const result = await adminRequest(`/admin/providers/${encodeURIComponent(item.id)}/test`, { method: "POST" });
              out.textContent = result.ok
                ? `${t("toast.testOk")} · ${result.latency_ms} ms · ${result.chars} ${t("meta.chars")} · ${result.engine || ""}`
                : `${t("toast.testFailed")}: ${result.error}`;
            } catch (error) {
              out.textContent = error.message;
            }
            button.disabled = false;
          } else if (act === "edit") {
            providerDialog(item);
          } else if (act === "delete") {
            if (!confirm(tf("confirm.deleteProvider", { id }))) return;
            try {
              await adminRequest(`/admin/online/providers/${encodeURIComponent(item.id.replace(/^online:/, ""))}`, { method: "DELETE" });
              toast(t("toast.providerDeleted"));
              pageProviders();
            } catch (error) { toast(error.message, true); }
          } else if (act === "download") {
            try {
              await adminRequest(`/admin/offline/download/${encodeURIComponent(item.id.replace(/^offline:/, ""))}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: "{}",
              });
              toast(t("toast.downloadStarted"));
              pageProviders();
            } catch (error) { toast(error.message, true); }
          } else if (act === "preload") {
            try {
              await adminRequest(`/admin/offline/preload/${encodeURIComponent(item.id.replace(/^offline:/, ""))}`, { method: "POST" });
              toast(t("toast.preloaded"));
              pageProviders();
            } catch (error) { toast(error.message, true); }
          } else if (act === "unload") {
            try {
              await adminRequest("/admin/offline/unload", { method: "POST" });
              toast(t("toast.unloaded"));
              pageProviders();
            } catch (error) { toast(error.message, true); }
          }
        };
      });
    });
  }

  function providerDialog(existing = null) {
    const isEdit = Boolean(existing && existing.kind === "online");
    const type = existing && existing.kind === "online" ? existing.type : "doubao_ime";
    const body = `
      <div class="row-2">
        <div class="field">
          <label>${t("field.id")}</label>
          <input class="input" id="pId" value="${esc(existing ? existing.id.replace(/^online:/, "") : "")}" ${isEdit ? "disabled" : ""} placeholder="doubao-ime-free">
        </div>
        <div class="field">
          <label>${t("field.type")}</label>
          <select class="select" id="pType" ${isEdit ? "disabled" : ""}>
            ${["doubao_ime", "openai_compat", "deepgram"].map((value) =>
              `<option value="${value}" ${type === value ? "selected" : ""}>${esc(typeLabel(value))}</option>`).join("")}
          </select>
        </div>
      </div>
      <div class="field">
        <label>${t("field.name")}</label>
        <input class="input" id="pName" value="${esc(existing && existing.kind === "online" ? existing.name : "")}" placeholder="豆包输入法（免费 WS 通道）">
      </div>
      <div class="field" id="pWsField">
        <label>${t("field.wsUrl")}</label>
        <input class="input" id="pWs" value="${esc(existing && existing.type === "doubao_ime" ? existing.endpoint : "")}" placeholder="wss://frontier-audio-ime-ws.doubao.com/ocean/api/v1/ws">
      </div>
      <div class="field" id="pAppKeyField">
        <label>${t("field.appKey")}</label>
        <input class="input" id="pAppKey" value="${esc(existing && existing.app_key ? existing.app_key : "")}" placeholder="app-key">
        <span class="hint">${t("hint.appKey")}</span>
      </div>
      <div class="field" id="pApiBaseField">
        <label>${t("field.apiBase")}</label>
        <input class="input" id="pApiBase" value="${esc(existing && existing.type !== "doubao_ime" ? existing.endpoint : "")}" placeholder="https://api.siliconflow.cn/v1">
      </div>
      <div class="row-2">
        <div class="field">
          <label>${t("field.model")}</label>
          <input class="input" id="pModel" value="${esc(existing ? existing.model : "")}" placeholder="FunAudioLLM/SenseVoiceSmall">
        </div>
        <div class="field">
          <label>${t("field.language")}</label>
          <input class="input" id="pLang" value="${esc(existing ? existing.language : "")}" placeholder="zh">
        </div>
      </div>
      <div class="field">
        <label>${t("field.apiKey")}</label>
        <input class="input" id="pKey" placeholder="${existing && existing.has_key ? t("hint.keyKeep") : "sk-..."}">
      </div>
      <div class="row-2">
        <div class="field">
          <label>${t("field.timeout")}</label>
          <input class="input" id="pTimeout" type="number" min="1000" max="60000" step="500" value="${esc(existing ? existing.timeout_ms : 10000)}">
        </div>
        <div class="field">
          <label>${t("field.enabled")}</label>
          <select class="select" id="pEnabled">
            <option value="true" ${!existing || existing.enabled ? "selected" : ""}>true</option>
            <option value="false" ${existing && !existing.enabled ? "selected" : ""}>false</option>
          </select>
        </div>
      </div>`;

    openModal(isEdit ? `${t("dialog.editProvider")} ${existing.id}` : t("dialog.addProvider"), body, async () => {
      const id = isEdit ? existing.id.replace(/^online:/, "") : ($("#pId").value || "").trim();
      if (!id) throw new Error(t("error.idRequired"));
      const providerType = isEdit ? existing.type : $("#pType").value;
      const payload = {
        id,
        name: ($("#pName").value || "").trim() || id,
        type: providerType,
        enabled: $("#pEnabled").value === "true",
        ws_url: providerType === "doubao_ime" ? ($("#pWs").value || "").trim() : "",
        app_key: providerType === "doubao_ime" ? ($("#pAppKey").value || "").trim() : "",
        api_base: providerType === "doubao_ime" ? "" : ($("#pApiBase").value || "").trim(),
        api_key: ($("#pKey").value || "").trim(),
        model: ($("#pModel").value || "").trim(),
        language: ($("#pLang").value || "").trim(),
        timeout_ms: Number($("#pTimeout").value || 10000),
        frame_pace_ms: existing && existing.frame_pace_ms ? existing.frame_pace_ms : 5,
      };
      await adminRequest("/admin/online/providers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      toast(t("toast.providerSaved"));
      pageProviders();
    });
  }

  // ---------------------------------------------------------------- routing

  async function pageRouting() {
    stopPolling();
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const [data, providers] = await Promise.all([
        adminRequest("/admin/routing"),
        adminRequest("/admin/providers"),
      ]);
      state.providers = providers.data || [];
      state.routing = data.data || {};
      state.available = data.available || [];
      const routing = state.routing;
      setView(`
        ${pageHead(t("routing.title"), t("routing.sub"))}
        <div class="grid cards">
          <div class="card" id="routingCard">
            <div class="card-head">
              <strong class="mono">group-stt/auto</strong>
              <div class="row">
                <button class="btn ghost sm" id="testRouting">${t("common.test")}</button>
                <button class="btn ghost sm" id="editRouting">${t("common.edit")}</button>
              </div>
            </div>
            <div class="stack" style="margin-top:12px">
              <div class="row">
                <span class="badge accent">${t("badge.primary")}</span>
                <span class="mono">${esc(routing.primary_model || t("routing.none"))}</span>
                <span class="muted">${esc(providerName(routing.primary_model))}</span>
              </div>
              <div class="row">
                <span class="badge">${t("badge.fallback")}</span>
                <span class="mono">${esc(routing.fallback_model || t("routing.none"))}</span>
                <span class="muted">${esc(providerName(routing.fallback_model))}</span>
              </div>
              <div class="row">
                <span class="chip">${t("routing.timeout")} ${esc(routing.fallback_timeout_ms || 0)} ms</span>
                <span class="chip">${t("routing.parallel")} ${routing.parallel_offline_fallback ? "on" : "off"}</span>
              </div>
            </div>
            <div class="result muted" style="margin-top:8px"></div>
          </div>
        </div>
        ${state.available.length ? "" : `<div class="empty" style="margin-top:14px">${t("routing.emptyAvailable")}</div>`}`);

      $("#editRouting").onclick = routingDialog;
      $("#testRouting").onclick = async () => {
        const out = $("#routingCard .result");
        const button = $("#testRouting");
        button.disabled = true;
        out.textContent = t("toast.testing");
        try {
          const result = await adminRequest("/admin/routing/test", { method: "POST" });
          out.textContent = result.ok
            ? `${t("toast.testOk")} · ${result.latency_ms} ms · ${result.chars} ${t("meta.chars")} · ${result.engine || ""}`
            : `${t("toast.testFailed")}: ${result.error}`;
        } catch (error) {
          out.textContent = error.message;
        }
        button.disabled = false;
      };
    } catch (error) {
      needAdminView(error);
    }
  }

  function routingDialog() {
    const routing = state.routing || {};
    const options = state.available || [];
    const optionHtml = (selected) => options.map((entry) =>
      `<option value="${esc(entry.value)}" ${entry.value === selected ? "selected" : ""}>${esc(entry.label)} · ${esc(entry.value)}</option>`
    ).join("");
    openModal(t("dialog.editRouting"), `
      <div class="field">
        <label>${t("routing.primary")}</label>
        <select class="select" id="rtPrimary">
          <option value="">${t("routing.none")}</option>
          ${optionHtml(routing.primary_model)}
        </select>
      </div>
      <div class="field">
        <label>${t("routing.fallback")}</label>
        <select class="select" id="rtFallback">
          <option value="">${t("routing.none")}</option>
          ${optionHtml(routing.fallback_model)}
        </select>
      </div>
      <div class="row-2">
        <div class="field">
          <label>${t("routing.timeout")}</label>
          <input class="input" id="rtTimeout" type="number" min="500" max="60000" step="100" value="${esc(routing.fallback_timeout_ms || 3000)}">
        </div>
        <div class="field">
          <label>${t("routing.parallel")}</label>
          <select class="select" id="rtParallel">
            <option value="false" ${!routing.parallel_offline_fallback ? "selected" : ""}>false</option>
            <option value="true" ${routing.parallel_offline_fallback ? "selected" : ""}>true</option>
          </select>
          <span class="hint">${t("routing.parallelHint")}</span>
        </div>
      </div>`, async () => {
      await adminRequest("/admin/routing", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          primary_model: $("#rtPrimary").value,
          fallback_model: $("#rtFallback").value,
          fallback_timeout_ms: Number($("#rtTimeout").value || 3000),
          parallel_offline_fallback: $("#rtParallel").value === "true",
        }),
      });
      toast(t("toast.routingSaved"));
      pageRouting();
    });
  }

  // ----------------------------------------------------------------- models

  async function pageModels() {
    stopPolling();
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/models");
      const models = data.data || [];
      const rows = models.map((model) => {
        const caps = model.x_capabilities || {};
        const chips = [];
        if (caps.timestamps) chips.push(...caps.timestamps.map((item) => t(`cap.${item}`) === `cap.${item}` ? item : t(`cap.${item}`)));
        if (caps.srt) chips.push(t("cap.srt"));
        if (caps.vtt) chips.push(t("cap.vtt"));
        if (caps.hotwords) chips.push(t("cap.hotwords"));
        return `
          <tr>
            <td class="mono">${esc(model.id)}</td>
            <td>${esc(model.owned_by || "—")}</td>
            <td>${chips.map((chip) => `<span class="chip">${esc(chip)}</span>`).join(" ")}</td>
            <td><button class="btn ghost sm" data-copy="${esc(model.id)}">${t("common.copy")}</button></td>
          </tr>`;
      }).join("");
      setView(`
        ${pageHead(t("models.title"), t("models.sub"))}
        <section class="panel">
          <table class="table">
            <thead><tr><th>${t("th.id")}</th><th>${t("th.owner")}</th><th>${t("th.caps")}</th><th></th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
          <p class="muted" style="margin-top:10px">${t("hint.models")}</p>
        </section>`);
      $$("#view [data-copy]").forEach((button) => {
        button.onclick = async () => {
          await navigator.clipboard.writeText(button.dataset.copy);
          toast(t("toast.copied"));
        };
      });
    } catch (error) {
      needAdminView(error);
    }
  }

  // ---------------------------------------------------------------- gateway

  async function pageGateway() {
    stopPolling();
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
      const base = location.origin;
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
          <pre class="code">curl -s ${base}/v1/audio/transcriptions \\
  -H "Authorization: Bearer $ASR_KEY" \\
  -F file=@speech.wav \\
  -F model=group-stt/auto-polish \\
  -F response_format=verbose_json</pre>
          <pre class="code" style="margin-top:10px">from openai import OpenAI

client = OpenAI(base_url="${base}/v1", api_key="$ASR_KEY")
with open("speech.wav", "rb") as fh:
    result = client.audio.transcriptions.create(
        model="group-stt/auto-polish",
        file=fh,
        response_format="verbose_json",
    )
print(result.text)</pre>
        </section>`);
      $("#addKey").onclick = keyDialog;
      $$("#view [data-kid]").forEach((row) => {
        const id = row.dataset.kid;
        const key = keys.find((entry) => entry.id === id);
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
        <label>${t("field.keyName")}</label>
        <input class="input" id="kName" placeholder="my-app">
      </div>
      <div class="field">
        <label>${t("field.customKey")}</label>
        <input class="input" id="kValue" placeholder="sk-asr-...">
      </div>`, async () => {
      const result = await adminRequest("/admin/api-keys", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: ($("#kName").value || "").trim(),
          key: ($("#kValue").value || "").trim(),
        }),
      });
      toast(`${t("toast.keyCreated")}: ${result.created.key}`);
      pageGateway();
    });
  }

  // ------------------------------------------------------------------ usage

  async function pageUsage() {
    stopPolling();
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/usage");
      const total = data.total || {};
      const keys = data.keys || [];
      const last = data.last_debug;
      const rows = keys.map((key) => `
        <tr>
          <td>${esc(key.name || "—")}</td>
          <td class="mono">${esc(key.id)}</td>
          <td>${key.enabled ? `<span class="badge green">${t("status.enabled")}</span>` : `<span class="badge red">${t("status.disabled")}</span>`}</td>
          <td>${key.usage_count || 0}</td>
          <td class="muted">${esc(fmtDate(key.last_used_at))}</td>
          <td class="muted">${esc(fmtDate(key.created_at))}</td>
        </tr>`).join("");
      const timings = last && last.timings_ms
        ? Object.entries(last.timings_ms).map(([name, value]) => `<span class="chip">${esc(name)} ${esc(value)}ms</span>`).join("")
        : "";
      setView(`
        ${pageHead(t("usage.title"), t("usage.sub"))}
        <div class="grid stats">
          ${stat(t("stat.keyCount"), total.keys || 0)}
          ${stat(t("stat.keyEnabled"), total.enabled_keys || 0)}
          ${stat(t("stat.keyCalls2"), total.calls || 0)}
          ${stat(t("stat.engine"), last ? last.engine || "—" : "—", last ? fmtDur(last.duration_sec) : "")}
        </div>
        <section class="panel">
          <h3>${t("panel.byKey")}</h3>
          ${keys.length ? `
            <table class="table">
              <thead><tr><th>${t("th.name")}</th><th>${t("field.id")}</th><th>${t("th.status")}</th><th>${t("th.uses")}</th><th>${t("th.lastUsed")}</th><th>${t("th.created")}</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>` : `<div class="empty">${t("empty.keys")}</div>`}
        </section>
        <section class="panel">
          <h3>${t("panel.lastRun")}</h3>
          ${last ? `
            <div class="chips">
              <span class="chip">${t("meta.engine")} ${esc(last.engine || "—")}</span>
              <span class="chip">${t("meta.fallback")} ${last.used_fallback ? t("meta.yes") : t("meta.no")}</span>
              ${timings}
            </div>
            <div class="transcript" style="margin-top:10px">${esc(last.text || "")}</div>` : `<div class="empty">${t("empty.lastRun")}</div>`}
          <p class="muted" style="margin-top:10px">${t("usage.note")}</p>
        </section>`);
    } catch (error) {
      needAdminView(error);
    }
  }

  // ---------------------------------------------------------------- plugins

  async function pagePlugins() {
    stopPolling();
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const data = await adminRequest("/admin/plugins");
      const plugins = data.data || [];
      const cards = plugins.map((plugin) => `
        <div class="card" data-plugin="${esc(plugin.id)}">
          <div class="between">
            <div class="row">
              <strong>${esc(plugin.name)}</strong>
              <span class="badge">${esc(plugin.id)}</span>
              ${plugin.enabled ? `<span class="badge green">${t("status.enabled")}</span>` : `<span class="badge red">${t("status.disabled")}</span>`}
            </div>
            <div class="toggle ${plugin.enabled ? "on" : ""}" data-pact="toggle"></div>
          </div>
          <div class="muted" style="margin-top:8px">
            <div>${esc(plugin.description || "")}</div>
            <div style="margin-top:6px">
              ${t("plugin.version")} ${esc(plugin.version || "—")}
              · ${t("plugin.nav")} <span class="mono">${esc(plugin.nav_label || "—")}</span>
              · ${t("plugin.default")} ${plugin.default_enabled ? "on" : "off"}
            </div>
          </div>
        </div>`).join("");
      setView(`
        ${pageHead(t("plugins.title"), t("plugins.sub"))}
        <div class="grid cards">${cards || `<div class="empty">${t("empty.plugins")}</div>`}</div>`);
      $$("#view [data-plugin]").forEach((card) => {
        const id = card.dataset.plugin;
        const plugin = plugins.find((entry) => entry.id === id);
        const toggle = $("[data-pact=toggle]", card);
        if (!toggle || !plugin) return;
        toggle.onclick = async () => {
          try {
            await adminRequest(`/admin/plugins/${encodeURIComponent(id)}/toggle`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ enabled: !plugin.enabled }),
            });
            pagePlugins();
          } catch (error) { toast(error.message, true); }
        };
      });
    } catch (error) {
      needAdminView(error);
    }
  }

  // ----------------------------------------------------------------- corpus

  function corpusQuery() {
    const params = new URLSearchParams();
    const { day, status, q, minDur, maxDur } = state.corpus;
    if (day) params.set("day", day);
    if (status && status !== "all") params.set("status", status);
    if (q) params.set("q", q);
    if (minDur) params.set("min_dur", minDur);
    if (maxDur) params.set("max_dur", maxDur);
    params.set("limit", "200");
    return params.toString();
  }

  function corpusItemHtml(item) {
    return `
      <div class="card" data-item="${esc(item.id)}" style="padding:14px">
        <div class="card-head">
          <div class="row">
            <span class="mono">${esc(item.id)}</span>
            <span class="badge">${esc(item.day_group)}</span>
            <span class="badge">${esc((item.engine || "").split(":")[0] || "—")}</span>
            <span class="chip">${fmtDur(item.duration_sec)}</span>
            ${item.status === "verified"
              ? `<span class="badge green">${t("corpus.verifiedShort")}</span>`
              : item.status === "discarded"
                ? `<span class="badge red">${t("corpus.discardedShort")}</span>`
                : `<span class="badge amber">${t("corpus.pendingShort")}</span>`}
          </div>
          <div class="row">
            <button class="btn ghost sm" data-cact="play">${t("action.play")}</button>
            <button class="btn ghost sm" data-cact="save">${t("action.save")}</button>
            <button class="btn ghost sm" data-cact="approve">${t("action.approve")}</button>
            <button class="btn ghost sm" data-cact="discard">${t("action.discard")}</button>
            <button class="btn ghost sm" data-cact="delete">${t("common.delete")}</button>
          </div>
        </div>
        <div class="muted" style="margin-top:6px">${esc(item.raw_text || "")}</div>
        <textarea class="textarea" data-ctext style="min-height:60px;margin-top:8px">${esc(item.corrected_text || item.polished_text || "")}</textarea>
        <audio data-caudio controls hidden style="width:100%;margin-top:8px"></audio>
      </div>`;
  }

  function bindCorpusItems() {
    $$("#view [data-item]").forEach((card) => {
      const id = card.dataset.item;
      const textarea = $("[data-ctext]", card);
      const button = (act) => $(`[data-cact=${act}]`, card);
      button("play").onclick = async () => {
        const audio = $("[data-caudio]", card);
        if (!audio.src) {
          const res = await fetch(`/plugins/corpus_studio/audio/${encodeURIComponent(id)}`);
          if (!res.ok) return toast(res.statusText, true);
          audio.src = URL.createObjectURL(await res.blob());
          audio.hidden = false;
        }
        audio.play();
      };
      const save = async (status) => {
        try {
          await adminRequest(`/plugins/corpus_studio/items/${encodeURIComponent(id)}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ corrected_text: textarea.value, status: status || undefined }),
          });
          toast(t("toast.corpusSaved"));
          pageCorpus();
        } catch (error) { toast(error.message, true); }
      };
      button("save").onclick = () => save();
      button("approve").onclick = () => save("verified");
      button("discard").onclick = () => save("discarded");
      button("delete").onclick = async () => {
        if (!confirm(tf("confirm.delete", { name: id }))) return;
        try {
          await adminRequest(`/plugins/corpus_studio/items/${encodeURIComponent(id)}`, { method: "DELETE" });
          toast(t("toast.corpusDeleted"));
          pageCorpus();
        } catch (error) { toast(error.message, true); }
      };
    });
  }

  async function pageCorpus() {
    stopPolling();
    setView(`<div class="empty">${t("common.loading")}</div>`);
    try {
      const stats = await adminRequest("/plugins/corpus_studio/stats");
      const query = corpusQuery();
      const listed = await adminRequest(`/plugins/corpus_studio/items?${query}`);
      state.corpus.stats = stats;
      state.corpus.items = listed.items || [];
      const dayOptions = (stats.days || []).map((day) =>
        `<option value="${esc(day.day)}" ${day.day === state.corpus.day ? "selected" : ""}>${esc(day.day)} (${day.count})</option>`
      ).join("");
      const itemsHtml = state.corpus.items.map(corpusItemHtml).join("");
      setView(`
        ${pageHead(t("corpus.title"), t("corpus.sub"))}
        <div class="grid stats">
          ${stat(t("corpus.total"), stats.total_count || 0, `${stats.disk_mb || 0} MB`)}
          ${stat(t("corpus.pending"), stats.pending_count || 0)}
          ${stat(t("corpus.verified"), stats.verified_count || 0)}
          ${stat(t("corpus.minutes"), `${stats.verified_minutes || 0} / ${stats.total_minutes || 0}`)}
        </div>
        <section class="panel">
          <h3>${t("panel.filters")}</h3>
          <div class="filters">
            <div class="field">
              <label>${t("field.day")}</label>
              <select class="select" id="cDay"><option value="">${t("status.all")}</option>${dayOptions}</select>
            </div>
            <div class="field">
              <label>${t("field.status")}</label>
              <select class="select" id="cStatus">
                ${["all", "pending", "verified", "discarded"].map((value) =>
                  `<option value="${value}" ${state.corpus.status === value ? "selected" : ""}>${t(`corpus.${value === "all" ? "all" : value === "pending" ? "pendingShort" : value === "verified" ? "verifiedShort" : "discardedShort"}`)}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label>${t("field.query")}</label>
              <input class="input" id="cQuery" value="${esc(state.corpus.q)}" placeholder="...">
            </div>
            <div class="field">
              <label>${t("field.minDur")}</label>
              <input class="input" id="cMin" value="${esc(state.corpus.minDur)}" placeholder="0">
            </div>
            <div class="field">
              <label>${t("field.maxDur")}</label>
              <input class="input" id="cMax" value="${esc(state.corpus.maxDur)}" placeholder="60">
            </div>
            <div class="field">
              <label>&nbsp;</label>
              <button class="btn" id="cRefresh">${t("action.refresh")}</button>
            </div>
          </div>
          <div class="filters" style="margin-top:12px;border-top:1px solid var(--line);padding-top:12px">
            <div class="field">
              <label>${t("field.find")}</label>
              <input class="input" id="cFind" placeholder="...">
            </div>
            <div class="field">
              <label>${t("field.replace")}</label>
              <input class="input" id="cReplace" placeholder="...">
            </div>
            <div class="field">
              <label>&nbsp;</label>
              <button class="btn ghost" id="cBatch">${t("action.batchReplace")}</button>
            </div>
          </div>
        </section>
        <section class="panel">
          <div class="between">
            <h3>${t("panel.records")} ${state.corpus.items.length}</h3>
            <div class="dl">
              <button class="btn ghost sm" data-exp="srt">${t("export.subtitles")} SRT</button>
              <button class="btn ghost sm" data-exp="vtt">VTT</button>
              <button class="btn ghost sm" data-exp="txt">TXT</button>
              <button class="btn ghost sm" data-exp="zip">${t("export.ttsZip")}</button>
            </div>
          </div>
          <div class="stack" style="margin-top:12px">
            ${itemsHtml || `<div class="empty">${t("empty.corpusFilter")}</div>`}
          </div>
        </section>`);

      const sync = () => {
        state.corpus.day = $("#cDay").value;
        state.corpus.status = $("#cStatus").value;
        state.corpus.q = $("#cQuery").value.trim();
        state.corpus.minDur = $("#cMin").value.trim();
        state.corpus.maxDur = $("#cMax").value.trim();
      };
      $("#cRefresh").onclick = () => { sync(); pageCorpus(); };
      $("#cDay").onchange = () => { sync(); pageCorpus(); };
      $("#cStatus").onchange = () => { sync(); pageCorpus(); };
      $("#cQuery").onchange = () => { sync(); pageCorpus(); };
      $("#cBatch").onclick = async () => {
        const find = ($("#cFind").value || "").trim();
        if (!find) return toast(t("field.find"), true);
        try {
          const result = await adminRequest("/plugins/corpus_studio/batch-replace", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              find,
              replace: $("#cReplace").value || "",
              day: state.corpus.day,
              status: state.corpus.status,
            }),
          });
          toast(tf("toast.corpusReplaced", { n: result.changed || 0 }));
          pageCorpus();
        } catch (error) { toast(error.message, true); }
      };
      $$("#view [data-exp]").forEach((button) => {
        button.onclick = async () => {
          const kind = button.dataset.exp;
          const params = new URLSearchParams({
            day: state.corpus.day,
            status: state.corpus.status,
          });
          let path;
          if (kind === "zip") path = `/plugins/corpus_studio/export/tts-zip?${params.toString()}`;
          else {
            params.set("fmt", kind);
            path = `/plugins/corpus_studio/export/subtitles?${params.toString()}`;
          }
          try {
            const response = await fetch(path);
            if (!response.ok) {
              const data = await response.json().catch(() => ({}));
              throw new Error(data.detail || response.statusText);
            }
            const blob = await response.blob();
            download(`corpus-${state.corpus.day || "all"}.${kind}`, blob);
          } catch (error) { toast(error.message, true); }
        };
      });
      bindCorpusItems();
    } catch (error) {
      needAdminView(error);
    }
  }

  // --------------------------------------------------------------- settings

  async function pageSettings() {
    stopPolling();
    const theme = window.VG.getThemeSetting();
    const lang = window.VG.getLangSetting();
    let adminPanel;
    try {
      adminPanel = await adminKeysPanel({ onChanged: () => pageSettings() });
    } catch (error) {
      return needAdminView(error);
    }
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
          <span class="hint">${t("admin.hint")}</span>
        </div>
        <div class="row"><button class="btn primary" id="saveAdmin">${t("action.login")}</button></div>
      </section>
      ${adminPanel.html}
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
        <h3>${t("panel.service")}</h3>
        <div class="stack">
          <div class="row"><span class="chip">${t("field.base")} ${esc(location.origin)}</span>
            <span class="chip">${t("field.version")} <span id="svcVersion">—</span></span></div>
          <div class="row">
            <button class="btn ghost" id="doReload">${t("action.reloadConfig")}</button>
          </div>
        </div>
      </section>
      <section class="panel">
        <h3>${t("panel.endpoints")}</h3>
        <pre class="code">POST /v1/audio/transcriptions
GET  /v1/models
GET  /admin/overview
GET  /admin/providers
GET  /admin/routing
POST /admin/providers/{id}/test</pre>
      </section>`);

    adminRequest("/admin/overview")
      .then((data) => {
        const box = $("#svcVersion");
        if (box) box.textContent = data.version || "—";
      })
      .catch(() => {});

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
      setLang($("#setLang").value);
      route();
    };
    $("#setTheme").onchange = () => setTheme($("#setTheme").value);
    $("#doReload").onclick = async () => {
      try {
        await adminRequest("/admin/reload", { method: "POST" });
        toast(t("toast.reloaded"));
        route();
      } catch (error) {
        toast(error.message, true);
      }
    };
    adminPanel.bind($("#view"));
  }

  // ------------------------------------------------------------------ router

  const routes = {
    overview: pageOverview,
    transcribe: pageTranscribe,
    providers: pageProviders,
    routing: pageRouting,
    models: pageModels,
    gateway: pageGateway,
    usage: pageUsage,
    logs: logsPage(),
    plugins: pagePlugins,
    corpus: pageCorpus,
    settings: pageSettings,
  };

  window.VG.init({
    service: "asr",
    brand: "asr-docker",
    strings: STRINGS,
    titles: TITLES,
    routes,
    onReload: () => adminRequest("/admin/reload", { method: "POST" }),
  });
})();
