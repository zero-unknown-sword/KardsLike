/* KardsLiker 工作区前端。 */

const $ = (id) => document.getElementById(id);

const IMAGE_SUFFIXES = /\.(png|jpe?g|webp|gif|avif|bmp)$/i;

const state = {
  workspace: null,
  currentPath: "",
  klPath: "",
  openTabs: [],
  activeTab: null,
  klLanguage: "card",
  jsonMode: false,
  errorLine: 0,
  warnLine: 0,
  klErrorLines: new Set(),
  klWarnLines: new Set(),
  klStandard: null,
  klFields: {},
  klProcedureNames: [],
  klProcedureViews: {},
  klAdvancedViews: [],
  klAdvancedProcedures: [],
  cardIndex: null,
  cardIndexPromise: null,
  keywords: null,
  keywordPromise: null,
  imagePath: "",
  previewTab: "kl",
  faceSignature: "",
  relatedTimer: 0,
  validateTimer: 0,
  klTimer: 0,
  creatorTimer: 0,
  previewTimer: 0,
  expanded: new Set(),
};

const INFO_LABELS = {
  name: "mod 名称",
  version: "版本",
  author: "作者",
  description: "简介",
  dependencies: "依赖 mod（逗号分隔）",
};

const CARD_TEMPLATE = `导入
    main.common
    kards

卡牌
    名称: "新卡牌"
    编号: "card_new_card"
    类型: infantry
    国家: soviet
    稀有度: standard
    花费: 1
    行动花费: 1
    攻击: 2
    防御: 3
    关键词: []
    相关卡牌: []
    描述: "描述"`;

const PROCEDURE_TEMPLATE = `流程
    定义 a
        触发: 部署
        筛选: 部署的单位
        动作: draw(敌方卡组)`;

const CARD_FIELD_KINDS = {
  name: "text",
  id: "text",
  art: "text",
  cost: "number",
  operation_cost: "number",
  at: "number",
  df: "number",
  type: "select",
  country: "select",
  rarity: "select",
  keywords: "list",
  related: "list",
  procedures: "list",
  text: "textarea",
};

const TRIGGER_FILTER = {
  使用时: "使用的卡牌",
  部署: "部署的单位",
  亡计: "亡计的单位",
};

const FIELD_KEY_ALIASES = {
  name: ["name", "名称"],
  id: ["id", "编号"],
  type: ["type", "类型"],
  country: ["country", "国家"],
  rarity: ["rarity", "稀有度"],
  cost: ["cost", "花费"],
  operation_cost: ["operation_cost", "行动花费"],
  at: ["at", "攻击"],
  df: ["df", "防御"],
  keywords: ["keywords", "关键词"],
  related: ["related", "相关卡牌"],
  art: ["art", "卡图"],
  text: ["text", "描述"],
  procedures: ["procedures", "流程"],
};

const FIELD_OUTPUT_NAMES = {
  name: "名称",
  id: "编号",
  type: "类型",
  country: "国家",
  rarity: "稀有度",
  cost: "花费",
  operation_cost: "行动花费",
  at: "攻击",
  df: "防御",
  keywords: "关键词",
  related: "相关卡牌",
  art: "卡图",
  text: "描述",
  procedures: "流程",
};

function canonicalFieldKey(key) {
  for (const [canonical, names] of Object.entries(FIELD_KEY_ALIASES)) {
    if (names.includes(key)) return canonical;
  }
  return key;
}

const SECTION_ALIASES = {
  STANDARD: "STANDARD",
  标准: "STANDARD",
  IMPORT: "IMPORT",
  导入: "IMPORT",
  CARD: "CARD",
  卡牌: "CARD",
  PROCEDURES: "PROCEDURES",
  流程: "PROCEDURES",
};

const EFFECT_ACTIONS = {
  draw: {
    label: "抽牌",
    params: [
      {
        key: "target",
        kind: "select",
        label: "从",
        options: [
          ["敌方卡组", "敌方卡组"],
          ["己方卡组", "己方卡组"],
        ],
        default: "敌方卡组",
      },
    ],
  },
  "伤害": {
    label: "造成伤害",
    params: [
      { key: "amount", kind: "number", label: "点数", default: 1, min: 1, max: 99 },
      {
        key: "target",
        kind: "select",
        label: "目标",
        options: [
          ["敌方总部", "敌方总部"],
          ["己方总部", "己方总部"],
          ["敌方单位", "敌方单位"],
          ["己方单位", "己方单位"],
        ],
        default: "敌方总部",
      },
    ],
  },
  discard: {
    label: "弃牌",
    params: [
      {
        key: "target",
        kind: "select",
        label: "弃",
        options: [
          ["敌方手牌", "敌方手牌"],
          ["己方手牌", "己方手牌"],
        ],
        default: "敌方手牌",
      },
    ],
  },
  heal: {
    label: "治疗",
    params: [
      { key: "amount", kind: "number", label: "点数", default: 1, min: 1, max: 99 },
      {
        key: "target",
        kind: "select",
        label: "目标",
        options: [
          ["己方总部", "己方总部"],
          ["敌方总部", "敌方总部"],
        ],
        default: "己方总部",
      },
    ],
  },
};

const CARD_SELECT_OPTIONS = {
  type: [
    ["infantry", "步兵"],
    ["tank", "坦克"],
    ["artillery", "火炮"],
    ["fighter", "战斗机"],
    ["bomber", "轰炸机"],
    ["order", "指令"],
    ["countermeasure", "反制"],
  ],
  country: [
    ["germany", "德国"],
    ["britain", "英国"],
    ["soviet", "苏联"],
    ["usa", "美国"],
    ["japan", "日本"],
    ["italy", "意大利"],
    ["france", "法国"],
    ["poland", "波兰"],
    ["finland", "芬兰"],
    ["anzac", "澳新"],
    ["neutral", "中立"],
  ],
  rarity: [
    ["standard", "标准"],
    ["limited", "限定"],
    ["special", "特殊"],
    ["elite", "精英"],
    ["none", "衍生"],
  ],
};

async function api(path, payload, method) {
  const options = { method: method || (payload ? "POST" : "GET"), headers: {} };
  if (payload !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(path, options);
  let data = {};
  try {
    data = await response.json();
  } catch (error) {
    data = { ok: false, error: "服务返回无法解析" };
  }
  if (!response.ok || data.ok === false) {
    const failure = new Error(data.error || `请求失败 (${response.status})`);
    failure.diagnostics = data.diagnostics || [];
    throw failure;
  }
  return data;
}

function status(text, kind) {
  const target = state.workspace ? $("ws-status") : $("home-status");
  target.textContent = text;
  target.className = state.workspace ? `status ${kind || ""}` : `home-status ${kind || ""}`;
}

function showHome() {
  state.workspace = null;
  state.currentPath = "";
  state.klPath = "";
  state.openTabs = [];
  state.activeTab = null;
  $("workspace").hidden = true;
  $("home").hidden = false;
  closeCreator();
  status("就绪");
}

function showWorkspace(workspace) {
  const sameRoot = Boolean(state.workspace && state.workspace.root === workspace.root);
  state.workspace = workspace;
  state.cardIndex = null;
  state.cardIndexPromise = null;
  if (!sameRoot) {
    state.openTabs = [];
    state.activeTab = null;
    $("creator").hidden = true;
    $("ws-main").hidden = false;
    setKlPaneVisible(false);
    hideImagePreview();
  }
  renderTabs();
  $("home").hidden = true;
  $("workspace").hidden = false;
  $("ws-name").textContent = workspace.name || "工作区";
  $("ws-path").textContent = workspace.root || "";
  $("ws-kind").textContent = workspace.kind || "unknown";
  const missing = workspace.missing || [];
  status(missing.length ? `缺少 ${missing.length} 个标准文件` : "工作区已就绪", missing.length ? "warn" : "ok");
  renderTree(workspace.tree || []);
  renderDiagnostics(workspace.diagnostics || []);
  loadKlGuide();
}

function renderTree(nodes, host) {
  const container = host || $("tree");
  container.innerHTML = "";
  container.appendChild(buildTree(nodes || []));
}

function buildTree(nodes) {
  const fragment = document.createDocumentFragment();
  for (const node of nodes) {
    const row = document.createElement("div");
    row.className = `tree-row ${node.type}${node.kind ? ` kind-${node.kind}` : ""}`;
    row.dataset.path = node.path;
    if (node.type === "dir") {
      const expanded = state.expanded.has(node.path);
      const twisty = document.createElement("span");
      twisty.className = "twisty";
      twisty.textContent = expanded ? "▾" : "▸";
      const label = document.createElement("span");
      label.textContent = node.name;
      row.appendChild(twisty);
      row.appendChild(label);
      const children = document.createElement("div");
      children.className = "tree-children";
      children.hidden = !expanded;
      children.appendChild(buildTree(node.children || []));
      row.addEventListener("click", () => {
        const open = !state.expanded.has(node.path);
        if (open) state.expanded.add(node.path);
        else state.expanded.delete(node.path);
        twisty.textContent = open ? "▾" : "▸";
        children.hidden = !open;
      });
      fragment.appendChild(row);
      fragment.appendChild(children);
    } else {
      const icon =
        node.kind === "asset" ? "▣" : node.kind === "card" ? "🂠" : node.kind === "kl" || node.kind === "standard" ? "s" : "·";
      row.textContent = `${icon} ${node.name}`;
      row.title = `${node.path} (${node.kind || "file"})`;
      row.addEventListener("click", () => openFile(node.path));
      fragment.appendChild(row);
    }
  }
  return fragment;
}

function activeRow(path) {
  document.querySelectorAll(".tree-row.file.active").forEach((row) => row.classList.remove("active"));
  const row = document.querySelector(`.tree-row.file[data-path="${path}"]`);
  if (row) row.classList.add("active");
}

function tabTitle(path) {
  return path.split("/").pop() || path;
}

function ensureTab(path) {
  if (!state.openTabs.some((tab) => tab.path === path)) {
    state.openTabs.push({ path, title: tabTitle(path) });
  }
}

function renderTabs() {
  const host = $("ws-tabs");
  host.innerHTML = "";
  for (const tab of state.openTabs) {
    const button = document.createElement("div");
    button.className = `ws-tab${state.activeTab === tab.path ? " active" : ""}`;
    button.title = tab.path;
    const label = document.createElement("span");
    label.className = "ws-tab-label";
    label.textContent = tab.title;
    const close = document.createElement("button");
    close.type = "button";
    close.className = "ws-tab-close";
    close.textContent = "×";
    close.title = "关闭标签页";
    close.addEventListener("click", (event) => {
      event.stopPropagation();
      closeTab(tab.path);
    });
    button.append(label, close);
    button.addEventListener("click", () => activateTab(tab.path));
    host.appendChild(button);
  }
  const add = document.createElement("button");
  add.type = "button";
  add.className = `ws-tab ws-tab-add${state.activeTab === "creator" ? " active" : ""}`;
  add.textContent = "+ 新建卡牌";
  add.addEventListener("click", openCreator);
  if (!state.openTabs.some((tab) => tab.path === "creator")) host.appendChild(add);
}

function activateTab(id) {
  if (id === "creator") {
    openCreator();
    return;
  }
  state.activeTab = id;
  $("ws-main").hidden = false;
  $("creator").hidden = true;
  renderTabs();
  openFile(id);
}

function closeTab(path) {
  if (path === "creator") {
    closeCreator();
    return;
  }
  const index = state.openTabs.findIndex((tab) => tab.path === path);
  if (index < 0) return;
  state.openTabs.splice(index, 1);
  if (state.activeTab !== path) {
    renderTabs();
    return;
  }
  const next = state.openTabs[Math.max(0, index - 1)];
  if (next) {
    activateTab(next.path);
    return;
  }
  state.activeTab = null;
  state.currentPath = "";
  $("creator").hidden = true;
  $("ws-main").hidden = false;
  setKlPaneVisible(false);
  hideImagePreview();
  $("editor-path").textContent = "未打开文件";
  $("file-editor").value = "";
  setJsonMode(false);
  $("btn-json-form").hidden = true;
  $("btn-save-file").disabled = false;
  renderTabs();
}

function setKlPaneVisible(visible) {
  $("kl-pane").hidden = !visible;
  $("ws-main").classList.toggle("with-kl", visible);
}

function showImagePreview(path) {
  state.imagePath = path;
  $("panel-file").hidden = true;
  $("image-panel").hidden = false;
  $("btn-json-form").hidden = true;
  const image = $("image-preview");
  const info = $("image-info");
  image.classList.remove("full-size");
  info.textContent = `${path} · 加载中…`;
  image.onload = () => {
    info.textContent = `${path} · ${image.naturalWidth} × ${image.naturalHeight}`;
  };
  image.onerror = () => {
    info.textContent = `${path} · 图片加载失败`;
  };
  image.src = `/api/ws/asset?path=${encodeURIComponent(path)}`;
}

function hideImagePreview() {
  state.imagePath = "";
  $("image-panel").hidden = true;
  $("panel-file").hidden = false;
  $("image-preview").removeAttribute("src");
}

async function openFile(path) {
  if (!state.workspace) return;
  state.activeTab = path;
  ensureTab(path);
  $("ws-main").hidden = false;
  $("creator").hidden = true;
  renderTabs();
  activeRow(path);
  const lowerPath = path.toLowerCase();
  if (IMAGE_SUFFIXES.test(lowerPath)) {
    state.currentPath = "";
    $("editor-path").textContent = path;
    $("btn-save-file").disabled = true;
    setKlPaneVisible(false);
    showImagePreview(path);
    renderDiagnostics([]);
    return;
  }
  hideImagePreview();
  $("btn-save-file").disabled = false;
  try {
    const data = await api(`/api/ws/file?path=${encodeURIComponent(path)}`);
    state.currentPath = data.path;
    $("editor-path").textContent = data.path;
    const lower = data.path.toLowerCase();
    const isKl = lower.endsWith(".kl") || lower.endsWith(".kls") || lower.endsWith(".s");
    const isJson = lower.endsWith(".json");
    setKlPaneVisible(isKl);
    if (isKl) {
      state.klPath = data.path;
      state.klLanguage = lower.endsWith(".s") || lower.endsWith(".kls") ? "standard" : "card";
      state.currentPath = "";
      $("kl-path").textContent = data.path;
      $("kl-editor").value = data.content;
      $("file-editor").value = "";
      $("file-editor").placeholder = "KL / KLS 文件在右侧编辑";
      setJsonMode(false);
      $("btn-json-form").hidden = true;
      $("editor-path").textContent = `${data.path}（右侧）`;
      renderKlHighlight();
      scheduleKlCheck(0);
    } else {
      $("file-editor").placeholder = "从左侧文件树选择文件";
      $("file-editor").value = data.content;
      setJsonMode(isJson && data.content.length <= 150000);
      $("btn-json-form").hidden = !isJson;
      $("json-form").hidden = true;
      if (isJson) scheduleJsonCheck();
    }
    renderDiagnostics(data.diagnostics || []);
  } catch (error) {
    state.currentPath = path;
    $("editor-path").textContent = path;
    setKlPaneVisible(false);
    $("file-editor").value = `（无法以文本打开，可能是二进制资源）\n${error.message}`;
    setJsonMode(false);
    $("btn-json-form").hidden = true;
  }
}

/* ---------- JSON 编辑器 ---------- */

function setJsonMode(enabled) {
  state.jsonMode = enabled;
  $("file-wrap").classList.toggle("json-mode", enabled);
  if (!enabled) {
    $("file-highlight").textContent = "";
    state.errorLine = 0;
    state.warnLine = 0;
  } else {
    renderHighlight();
  }
}

function escapeHtml(text) {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function highlightLine(line) {
  const pattern = /("(?:\\.|[^"\\])*")(\s*:)?|(-?\d+(?:\.\d+)?)|\b(true|false|null)\b/g;
  let html = "";
  let last = 0;
  let match;
  while ((match = pattern.exec(line)) !== null) {
    html += escapeHtml(line.slice(last, match.index));
    const token = match[0];
    if (match[1] !== undefined && match[2] !== undefined) {
      html += `<span class="tok-key">${escapeHtml(match[1])}</span>${escapeHtml(match[2])}`;
    } else if (match[1] !== undefined) {
      html += `<span class="tok-str">${escapeHtml(token)}</span>`;
    } else if (match[3] !== undefined) {
      html += `<span class="tok-num">${escapeHtml(token)}</span>`;
    } else {
      html += `<span class="tok-bool">${escapeHtml(token)}</span>`;
    }
    last = match.index + token.length;
  }
  html += escapeHtml(line.slice(last));
  return html;
}

function renderHighlight() {
  if (!state.jsonMode) return;
  const text = $("file-editor").value;
  const lines = text.split("\n");
  const parts = [];
  for (let index = 0; index < lines.length; index += 1) {
    const lineNo = index + 1;
    let cls = "line";
    if (state.errorLine === lineNo) cls += " wavy-red";
    else if (state.warnLine === lineNo) cls += " wavy-yellow";
    parts.push(`<span class="${cls}">${highlightLine(lines[index])}</span>`);
  }
  $("file-highlight").innerHTML = parts.join("\n");
  $("file-highlight").scrollTop = $("file-editor").scrollTop;
  $("file-highlight").scrollLeft = $("file-editor").scrollLeft;
}

function jsonErrorLine(text) {
  try {
    JSON.parse(text);
    return 0;
  } catch (error) {
    const message = String(error.message || "");
    const position = /position (\d+)/.exec(message);
    if (position) {
      return text.slice(0, Number(position[1])).split("\n").length;
    }
    const line = /line (\d+)/.exec(message);
    return line ? Number(line[1]) : 0;
  }
}

function scheduleJsonCheck() {
  if (!state.jsonMode) return;
  state.errorLine = jsonErrorLine($("file-editor").value);
  state.warnLine = 0;
  renderHighlight();
  clearTimeout(state.validateTimer);
  state.validateTimer = setTimeout(checkJsonNow, 320);
}

async function checkJsonNow() {
  if (!state.jsonMode || !state.workspace || !state.currentPath) return;
  try {
    const data = await api("/api/ws/validate", {
      path: state.currentPath,
      content: $("file-editor").value,
    });
    const diagnostics = data.diagnostics || [];
    renderDiagnostics(diagnostics);
    const error = diagnostics.find((item) => item.level === "error" && Number(item.line) > 0);
    const warning = diagnostics.find((item) => item.level === "warning" && Number(item.line) > 0);
    state.errorLine = error ? Number(error.line) : state.errorLine;
    state.warnLine = warning ? Number(warning.line) : 0;
    renderHighlight();
  } catch (error) {
    state.warnLine = 0;
    renderHighlight();
  }
}

function insertTab(textarea, event) {
  if (event.key !== "Tab") return;
  event.preventDefault();
  const start = textarea.selectionStart;
  const end = textarea.selectionEnd;
  textarea.value = `${textarea.value.slice(0, start)}    ${textarea.value.slice(end)}`;
  textarea.selectionStart = start + 4;
  textarea.selectionEnd = start + 4;
}

function toggleJsonForm() {
  const form = $("json-form");
  if (!form.hidden) {
    form.hidden = true;
    return;
  }
  let data;
  try {
    data = JSON.parse($("file-editor").value || "{}");
  } catch (error) {
    status("JSON 有语法错误，先修复再切换傻瓜模式", "error");
    return;
  }
  if (typeof data !== "object" || data === null || Array.isArray(data)) {
    status("这个 JSON 不是对象，无法用表单编辑", "error");
    return;
  }
  const keys = [
    ...Object.keys(INFO_LABELS),
    ...Object.keys(data).filter((key) => !(key in INFO_LABELS)),
  ];
  form.innerHTML = "";
  const table = document.createElement("table");
  table.innerHTML = "<thead><tr><th>键</th><th>说明</th><th>值</th></tr></thead>";
  const body = document.createElement("tbody");
  for (const key of keys) {
    const label = INFO_LABELS[key] || key;
    const row = document.createElement("tr");
    const keyCell = document.createElement("td");
    keyCell.className = "key";
    keyCell.textContent = key;
    const labelCell = document.createElement("td");
    labelCell.textContent = label;
    const valueCell = document.createElement("td");
    const input = document.createElement("input");
    input.dataset.key = key;
    const value = data[key];
    input.value = Array.isArray(value) ? value.join(", ") : value === undefined ? "" : String(value);
    valueCell.appendChild(input);
    row.append(keyCell, labelCell, valueCell);
    body.appendChild(row);
  }
  table.appendChild(body);
  form.appendChild(table);
  const actions = document.createElement("div");
  actions.className = "json-form-actions";
  const apply = document.createElement("button");
  apply.type = "button";
  apply.textContent = "应用到文件";
  apply.className = "small-button accent";
  apply.addEventListener("click", () => applyJsonForm(data));
  actions.appendChild(apply);
  form.appendChild(actions);
  form.hidden = false;
}

function applyJsonForm(base) {
  const data = { ...base };
  for (const input of document.querySelectorAll("#json-form input")) {
    const key = input.dataset.key;
    if (!key) continue;
    const original = base[key];
    if (key === "dependencies" || Array.isArray(original)) {
      data[key] = input.value.split(",").map((item) => item.trim()).filter(Boolean);
    } else if (typeof original === "number") {
      data[key] = Number(input.value || 0);
    } else if (typeof original === "boolean") {
      data[key] = input.value === "true";
    } else {
      data[key] = input.value;
    }
  }
  $("file-editor").value = JSON.stringify(data, null, 2);
  $("json-form").hidden = true;
  scheduleJsonCheck();
  saveCurrent();
}

/* ---------- KL 编辑器 ---------- */

function highlightKlValue(text) {
  const pattern = /("(?:\\.|[^"\\])*")|(-?\d+)|([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)|(==|!=|>=|<=|\+|-|\*|\/)|(\s+)|(.)/g;
  let html = "";
  let match;
  while ((match = pattern.exec(text)) !== null) {
    if (match[1] !== undefined) {
      html += `<span class="tok-str">${escapeHtml(match[1])}</span>`;
    } else if (match[2] !== undefined) {
      html += `<span class="tok-num">${escapeHtml(match[2])}</span>`;
    } else if (match[3] !== undefined) {
      const word = match[3];
      let cls = "tok-ident";
      if (word === "true" || word === "false") cls = "tok-bool";
      else if (word === "SELF") cls = "tok-const";
      else if (word === "def" || word === "定义") cls = "tok-def";
      else if (word === "lambda" || word === "for") cls = "tok-def";
      else if (["使用时", "部署", "亡计"].includes(word)) cls = "tok-trigger";
      else if (["draw", "伤害"].includes(word)) cls = "tok-proc";
      html += `<span class="${cls}">${escapeHtml(word)}</span>`;
    } else if (match[4] !== undefined) {
      html += `<span class="tok-op">${escapeHtml(match[4])}</span>`;
    } else if (match[5] !== undefined) {
      html += match[5];
    } else {
      const char = match[6];
      html += /[\[\]{}(),:]/.test(char)
        ? `<span class="tok-punct">${escapeHtml(char)}</span>`
        : escapeHtml(char);
    }
  }
  return html;
}

function highlightKlLine(line, section) {
  if (!line.length) return "";
  const commentIndex = findKlComment(line);
  const body = commentIndex >= 0 ? line.slice(0, commentIndex) : line;
  const comment = commentIndex >= 0 ? line.slice(commentIndex) : "";
  let html = "";

  if (section === "IMPORT") {
    const match = /^(\s*)([A-Za-z_][\w.]*)/.exec(body);
    if (match) {
      html = escapeHtml(match[1]) + `<span class="tok-lib">${escapeHtml(match[2])}</span>` + escapeHtml(body.slice(match[0].length));
    } else {
      html = escapeHtml(body);
    }
  } else if (section === "STANDARD") {
    const match = /^(\s*)([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)(\s*:)?/.exec(body);
    if (match) {
      html =
        escapeHtml(match[1]) +
        `<span class="tok-lib">${escapeHtml(match[2])}</span>` +
        (match[3] ? `<span class="tok-punct">${escapeHtml(match[3])}</span>` : "") +
        highlightKlValue(body.slice(match[0].length));
    } else {
      html = highlightKlValue(body);
    }
  } else {
    const header = /^(\s*)(STANDARD|IMPORT|CARD|PROCEDURES|标准|导入|卡牌|流程)(\s*:?)\s*$/.exec(body);
    const key = /^(\s*)([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)(\s*:)(.*)$/.exec(body);
    if (header) {
      const cls = header[2] === "STANDARD" || header[2] === "标准" ? "tok-standard" : "tok-section";
      html = escapeHtml(header[1]) + `<span class="${cls}">${escapeHtml(header[2])}</span>` + escapeHtml(header[3]);
    } else if (key) {
      html =
        escapeHtml(key[1]) +
        `<span class="tok-key">${escapeHtml(key[2])}</span>` +
        `<span class="tok-punct">${escapeHtml(key[3])}</span>` +
        highlightKlValue(key[4]);
    } else {
      html = highlightKlValue(body);
    }
  }

  if (comment) {
    html += `<span class="tok-comment">${escapeHtml(comment)}</span>`;
  }
  return html;
}

function findKlComment(line) {
  let quote = false;
  let escaped = false;
  for (let index = 0; index < line.length; index += 1) {
    const char = line[index];
    if (quote) {
      if (escaped) escaped = false;
      else if (char === "\\") escaped = true;
      else if (char === '"') quote = false;
      continue;
    }
    if (char === '"') quote = true;
    else if (char === "#") return index;
  }
  return -1;
}

function renderKlHighlight() {
  const text = $("kl-editor").value;
  const lines = text.split("\n");
  const parts = [];
  let section = "";
  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    const stripped = line.replace(/#.*$/, "").trim();
    const headerName = stripped.replace(":", "").trim();
    if (SECTION_ALIASES[headerName]) section = SECTION_ALIASES[headerName];
    let cls = "line";
    const lineNo = index + 1;
    if (state.klErrorLines.has(lineNo)) cls += " wavy-red";
    else if (state.klWarnLines.has(lineNo)) cls += " wavy-yellow";
    parts.push(`<span class="${cls}">${highlightKlLine(line, section)}</span>`);
  }
  $("kl-highlight").innerHTML = parts.join("\n");
  $("kl-highlight").scrollTop = $("kl-editor").scrollTop;
  $("kl-highlight").scrollLeft = $("kl-editor").scrollLeft;
}

function scheduleKlCheck(immediate) {
  clearTimeout(state.klTimer);
  state.klTimer = setTimeout(checkKlNow, immediate ? 0 : 420);
}

async function loadKlGuide() {
  try {
    const data = await api("/api/kl", { source: "", mode: "card" });
    state.klStandard = data.standard;
    state.klProcedureViews = {};
    state.klProcedureNames = [];
    renderKlPalette(data.standard);
    renderKlFields(data.standard, {});
    renderKlEffects(data.standard);
  } catch (error) {
    /* 忽略：语法库加载失败时仍可编辑 */
  }
}

async function checkKlNow(silent) {
  const source = $("kl-editor").value;
  try {
    const data = await api("/api/kl", { source, mode: state.klLanguage });
    state.klStandard = data.standard;
    state.klFields = data.fields || {};
    state.klProcedureViews = data.procedures || {};
    state.klProcedureNames = Object.keys(data.procedures || {});
    state.klErrorLines.clear();
    state.klWarnLines.clear();
    for (const item of data.diagnostics || []) {
      const line = Number(item.line) || 0;
      if (!line) continue;
      if (item.level === "error") state.klErrorLines.add(line);
      else if (item.level === "warning") state.klWarnLines.add(line);
    }
    renderKlHighlight();
    renderKlPalette(data.standard);
    renderKlFields(data.standard, state.klFields);
    renderKlEffects(data.standard);
    const diagnostics = (data.diagnostics || []).map((item) => ({
      path: state.klPath || "KL",
      level: item.level,
      message: item.message,
      line: item.line,
    }));
    renderDiagnostics(diagnostics);
    if (!silent) {
      const errors = diagnostics.filter((item) => item.level === "error").length;
      status(errors ? `KL 有 ${errors} 个错误` : "KL 语法正常", errors ? "error" : "ok");
    }
  } catch (error) {
    renderDiagnostics([{ path: state.klPath || "KL", level: "error", message: error.message }]);
    state.klErrorLines.clear();
    renderKlHighlight();
  }
}

function renderKlPalette(standard) {
  const host = $("kl-palette");
  host.innerHTML = "";
  const templates = [
    { label: "卡牌模板", code: CARD_TEMPLATE, cls: "template" },
    { label: "流程模板", code: PROCEDURE_TEMPLATE, cls: "template" },
  ];
  for (const item of templates) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = `kl-chip ${item.cls}`;
    chip.textContent = item.label;
    chip.title = "插入到光标位置";
    chip.addEventListener("click", () => insertKlText(item.code));
    host.appendChild(chip);
  }
  const terms = (standard && standard.terms) || [];
  for (const term of terms) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = `kl-chip group-${term.group || "其他"}`;
    chip.textContent = term.name;
    chip.title = term.label || "";
    chip.addEventListener("click", () => insertKlTerm(term));
    host.appendChild(chip);
  }
}

function insertKlTerm(term) {
  const group = term.group || "";
  let snippet = term.name;
  if (group === "触发器") snippet = `trigger: ${term.name}`;
  else if (group === "筛选器") snippet = `filter: ${term.name}`;
  else if (group === "执行器") {
    snippet = term.name === "draw" ? "action: draw(敌方卡组)" : `action: ${term.name}(3, 敌方总部)`;
  }
  insertKlText(snippet);
}

function renderKlFields(standard, fields) {
  const host = $("kl-fields");
  host.innerHTML = "";
  if (!standard || !standard.fields || !standard.fields.length) {
    host.textContent = "没有字段说明，先在 main.s 里登记 CARD 字段";
    return;
  }
  const table = document.createElement("table");
  table.innerHTML = "<thead><tr><th>字段</th><th>说明</th><th>值</th></tr></thead>";
  const body = document.createElement("tbody");
  for (const field of standard.fields) {
    if (field.key === "procedures") continue;
    const row = document.createElement("tr");
    const keyCell = document.createElement("td");
    keyCell.className = "key";
    keyCell.textContent = field.key;
    const labelCell = document.createElement("td");
    labelCell.className = "label";
    labelCell.textContent = field.label || "";
    const valueCell = document.createElement("td");
    const kind = CARD_FIELD_KINDS[field.key] || "text";
    const value = fields ? fields[field.key] : undefined;
    let input;
    if (kind === "select") {
      input = document.createElement("select");
      for (const [optionValue, optionLabel] of CARD_SELECT_OPTIONS[field.key] || []) {
        const option = document.createElement("option");
        option.value = optionValue;
        option.textContent = optionLabel;
        input.appendChild(option);
      }
      const fallback = { type: "infantry", country: "soviet", rarity: "standard" }[field.key];
      input.value = value === undefined ? fallback : String(value);
    } else if (kind === "textarea") {
      input = document.createElement("textarea");
      input.rows = 2;
      input.value = value === undefined ? "" : String(value);
    } else {
      input = document.createElement("input");
      input.type = kind === "number" ? "number" : "text";
      if (kind === "number") {
        input.min = "0";
        input.max = field.key === "operation_cost" ? "9" : "99";
      }
      input.value =
        value === undefined ? (kind === "number" ? "0" : "") : Array.isArray(value) ? value.join(", ") : String(value);
    }
    input.dataset.key = field.key;
    input.dataset.kind = kind;
    valueCell.appendChild(input);
    row.append(keyCell, labelCell, valueCell);
    body.appendChild(row);
  }
  table.appendChild(body);
  host.appendChild(table);
  const actions = document.createElement("div");
  actions.className = "json-form-actions";
  const apply = document.createElement("button");
  apply.type = "button";
  apply.className = "small-button accent";
  apply.textContent = "写入 CARD 段";
  apply.addEventListener("click", applyKlCardForm);
  actions.appendChild(apply);
  host.appendChild(actions);
}

function readKlCardForm() {
  const values = {};
  for (const input of document.querySelectorAll("#kl-fields [data-key]")) {
    const key = input.dataset.key;
    const kind = input.dataset.kind;
    if (!key) continue;
    if (kind === "number") values[key] = Number(input.value || 0);
    else if (kind === "list") {
      values[key] = input.value
        .split(/[,，]/)
        .map((item) => item.trim())
        .filter(Boolean);
    } else values[key] = input.value;
  }
  return values;
}

function escapeRegExp(text) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function serializeKlValue(key, value) {
  const canonical = canonicalFieldKey(key);
  if (Array.isArray(value)) {
    const bare = canonical === "keywords" || canonical === "procedures";
    const items = value.map((item) => {
      const text = String(item);
      if (bare && /^[A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*$/.test(text)) return text;
      return JSON.stringify(text);
    });
    return `[${items.join(", ")}]`;
  }
  if (typeof value === "number") return Number.isFinite(value) ? String(value) : "0";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (canonical === "type" || canonical === "country" || canonical === "rarity") return String(value);
  return JSON.stringify(String(value));
}

function rewriteCardSection(values) {
  const editor = $("kl-editor");
  const lines = editor.value.split("\n");
  const headerPattern = /^\s*(STANDARD|IMPORT|CARD|PROCEDURES|标准|导入|卡牌|流程)\s*:?\s*$/;
  const entries = Object.entries(values).filter(([, value]) => value !== undefined);
  const start = lines.findIndex((line) => /^\s*(?:CARD|卡牌)\s*:?\s*$/.test(line));
  if (start < 0) {
    const procedureLine = lines.findIndex((line) => /^\s*(?:PROCEDURES|流程)\s*:?\s*$/.test(line));
    const block = [
      "卡牌",
      ...entries.map(([key, value]) => `    ${key}: ${serializeKlValue(key, value)}`),
    ];
    const at = procedureLine >= 0 ? procedureLine : lines.length;
    const onlyBlankBefore = at === 0 || lines.slice(0, at).every((line) => line.trim() === "");
    if (!onlyBlankBefore && lines[at - 1].trim() !== "") block.unshift("");
    if (procedureLine >= 0) block.push("");
    lines.splice(onlyBlankBefore ? 0 : at, 0, ...block);
  } else {
    let end = start + 1;
    while (end < lines.length && !headerPattern.test(lines[end])) end += 1;
    while (end > start + 1 && lines[end - 1].trim() === "") end -= 1;
    for (const [key, value] of entries) {
      const canonical = canonicalFieldKey(key);
      const aliases = FIELD_KEY_ALIASES[canonical] || [key];
      const pattern = new RegExp(`^\\s*(?:${aliases.map(escapeRegExp).join("|")})\\s*:`);
      const rendered = `    ${key}: ${serializeKlValue(canonical, value)}`;
      let found = -1;
      for (let index = start + 1; index < end; index += 1) {
        if (pattern.test(lines[index])) {
          found = index;
          break;
        }
      }
      if (found >= 0) {
        lines[found] = rendered;
      } else {
        lines.splice(end, 0, rendered);
        end += 1;
      }
    }
  }
  editor.value = lines.join("\n");
  renderKlHighlight();
}

function applyKlCardForm() {
  const values = readKlCardForm();
  if (values.name !== undefined && !String(values.name).trim()) {
    status("卡牌名称不能为空", "error");
    return;
  }
  const output = {};
  for (const [key, value] of Object.entries(values)) {
    output[FIELD_OUTPUT_NAMES[key] || key] = value;
  }
  rewriteCardSection(output);
  checkKlNow(true);
  status("已写入 CARD 段", "ok");
}

function nextEffectName(extra) {
  const used = new Set([...state.klProcedureNames, ...(extra || [])]);
  let index = 1;
  while (used.has(`e${index}`)) index += 1;
  return `e${index}`;
}

function effectTriggers(standard) {
  const terms = (standard && standard.terms) || [];
  const names = terms.filter((term) => term.group === "触发器").map((term) => term.name);
  return names.length ? names : ["使用时", "部署", "亡计"];
}

function renderEffectParams(host, action, args) {
  host.innerHTML = "";
  const spec = EFFECT_ACTIONS[action];
  if (!spec) return;
  spec.params.forEach((param, index) => {
    const label = document.createElement("span");
    label.className = "effect-param-label";
    label.textContent = param.label || "";
    host.appendChild(label);
    let input;
    if (param.kind === "select") {
      input = document.createElement("select");
      for (const [value, text] of param.options) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = text;
        input.appendChild(option);
      }
      input.value = args && args[index] !== undefined ? String(args[index]) : param.default;
    } else {
      input = document.createElement("input");
      input.type = "number";
      input.min = String(param.min);
      input.max = String(param.max);
      input.value = args && args[index] !== undefined ? String(args[index]) : String(param.default);
    }
    input.dataset.param = param.key;
    host.appendChild(input);
  });
}

function buildEffectRow(view, triggers) {
  const row = document.createElement("div");
  row.className = "effect-row";
  row.dataset.name = view.name || nextEffectName();

  const triggerSelect = document.createElement("select");
  triggerSelect.className = "effect-trigger";
  for (const trigger of triggers) {
    const option = document.createElement("option");
    option.value = trigger;
    option.textContent = trigger;
    triggerSelect.appendChild(option);
  }
  if (!triggers.includes(view.trigger)) {
    const option = document.createElement("option");
    option.value = view.trigger;
    option.textContent = view.trigger;
    triggerSelect.appendChild(option);
  }
  triggerSelect.value = view.trigger;

  const actionSelect = document.createElement("select");
  actionSelect.className = "effect-action";
  for (const [id, spec] of Object.entries(EFFECT_ACTIONS)) {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = spec.label;
    actionSelect.appendChild(option);
  }
  actionSelect.value = view.action;

  const params = document.createElement("span");
  params.className = "effect-params";
  renderEffectParams(params, view.action, view.args);
  actionSelect.addEventListener("change", () => renderEffectParams(params, actionSelect.value, []));

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "effect-remove";
  remove.textContent = "×";
  remove.title = "删除这条效果";
  remove.addEventListener("click", () => row.remove());

  row.append(
    document.createTextNode("当 "),
    triggerSelect,
    document.createTextNode(" 时 → "),
    actionSelect,
    params,
    remove
  );
  return row;
}

function renderKlEffects(standard) {
  const host = $("kl-effects");
  host.innerHTML = "";
  const triggers = effectTriggers(standard);
  const views = Object.values(state.klProcedureViews || {});
  const simple = views.filter((view) => view.simple && EFFECT_ACTIONS[view.action]);
  state.klAdvancedViews = views.filter((view) => !(view.simple && EFFECT_ACTIONS[view.action]));
  state.klAdvancedProcedures = state.klAdvancedViews.map((view) => view.raw).filter(Boolean);
  for (const view of simple) host.appendChild(buildEffectRow(view, triggers));
  if (!simple.length && !state.klAdvancedViews.length) {
    const empty = document.createElement("div");
    empty.className = "kl-empty";
    empty.textContent = "还没有效果，点下面的“+ 添加效果”。";
    host.appendChild(empty);
  }
  const note = $("kl-advanced-note");
  if (state.klAdvancedViews.length) {
    note.hidden = false;
    note.textContent = `另有 ${state.klAdvancedViews.length} 个高级流程保留原样，不会被傻瓜效果覆盖。`;
  } else {
    note.hidden = true;
    note.textContent = "";
  }
}

function readKlEffects() {
  return [...document.querySelectorAll("#kl-effects .effect-row")].map((row) => {
    const action = row.querySelector(".effect-action").value;
    const spec = EFFECT_ACTIONS[action];
    const args = [...row.querySelectorAll(".effect-params [data-param]")].map((input) => {
      const param = spec.params.find((item) => item.key === input.dataset.param);
      if (param && param.kind === "number") return Number(input.value || 0);
      return input.value;
    });
    return {
      name: row.dataset.name,
      trigger: row.querySelector(".effect-trigger").value,
      action,
      args,
    };
  });
}

function addKlEffect() {
  const host = $("kl-effects");
  const triggers = [...document.querySelectorAll("#kl-effects .effect-trigger")]
    .flatMap((select) => [...select.options].map((option) => option.value));
  const uniqueTriggers = [...new Set(triggers.length ? triggers : ["使用时", "部署", "亡计"])];
  const used = [...document.querySelectorAll("#kl-effects .effect-row")].map((row) => row.dataset.name);
  host.appendChild(
    buildEffectRow(
      {
        name: nextEffectName(used),
        trigger: uniqueTriggers[0],
        action: "draw",
        args: ["敌方卡组"],
      },
      uniqueTriggers
    )
  );
}

function serializeKlArgument(value) {
  if (typeof value === "number") return String(value);
  const text = String(value);
  return /^[A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*$/.test(text) ? text : JSON.stringify(text);
}

function applyKlEffects() {
  const rows = readKlEffects();
  if (!rows.length && !state.klAdvancedViews.length) {
    status("还没有效果，先点“+ 添加效果”", "warn");
    return;
  }
  const used = new Set(state.klAdvancedViews.map((view) => view.name));
  const names = [];
  const blocks = [];
  let counter = 1;
  for (const row of rows) {
    let name = row.name;
    if (!name || used.has(name)) {
      do {
        name = `e${counter}`;
        counter += 1;
      } while (used.has(name));
    }
    used.add(name);
    names.push(name);
    const filter = TRIGGER_FILTER[row.trigger] || "";
    const params = row.args.map(serializeKlArgument).join(", ");
    blocks.push(`    定义 ${name}`);
    blocks.push(`        触发: ${row.trigger}`);
    if (filter) blocks.push(`        筛选: ${filter}`);
    blocks.push(`        动作: ${row.action}(${params})`);
  }
  for (const view of state.klAdvancedViews) {
    names.push(view.name);
    if (view.raw) blocks.push(view.raw);
  }

  const editor = $("kl-editor");
  const lines = editor.value.split("\n");
  const headerPattern = /^\s*(STANDARD|IMPORT|CARD|PROCEDURES)\s*:?\s*$/;
  const section = ["流程", ...blocks];
  const procedureLine = lines.findIndex((line) => /^\s*(?:PROCEDURES|流程)\s*:?\s*$/.test(line));
  if (procedureLine < 0) {
    if (lines.length > 0 && lines[lines.length - 1].trim() !== "") lines.push("");
    lines.push(...section);
  } else {
    let end = procedureLine + 1;
    while (end < lines.length && !headerPattern.test(lines[end])) end += 1;
    while (end > procedureLine + 1 && lines[end - 1].trim() === "") end -= 1;
    lines.splice(procedureLine, end - procedureLine, ...section);
  }
  editor.value = lines.join("\n");
  rewriteCardSection({ 流程: names });
  checkKlNow(true);
  status(`已写入 ${rows.length} 条效果`, "ok");
}

function insertKlText(text) {
  const textarea = $("kl-editor");
  const start = textarea.selectionStart;
  const value = textarea.value;
  const lineStart = value.lastIndexOf("\n", start - 1) + 1;
  const line = value.slice(lineStart, start);
  let insert = text;
  if (line.trim() !== "") {
    const indent = /^[ \t]*/.exec(value.slice(lineStart))[0];
    insert = `\n${indent}${text}`;
  }
  textarea.value = value.slice(0, start) + insert + value.slice(textarea.selectionEnd);
  const cursor = start + insert.length;
  textarea.selectionStart = cursor;
  textarea.selectionEnd = cursor;
  textarea.focus();
  renderKlHighlight();
  scheduleKlCheck();
}

function focusKlLine(line) {
  const textarea = $("kl-editor");
  const lines = textarea.value.split("\n");
  const target = Math.min(Math.max(1, line), lines.length);
  let position = 0;
  for (let index = 0; index < target - 1; index += 1) position += lines[index].length + 1;
  textarea.focus();
  textarea.selectionStart = position;
  textarea.selectionEnd = position + (lines[target - 1] || "").length;
  const lineHeight = 20;
  textarea.scrollTop = Math.max(0, (target - 3) * lineHeight);
  $("kl-highlight").scrollTop = textarea.scrollTop;
}

async function saveKl() {
  if (!state.workspace || !state.klPath) {
    status("先在文件树里选一个 .kl / .kls 文件", "warn");
    return;
  }
  try {
    const data = await api("/api/ws/file", { path: state.klPath, content: $("kl-editor").value });
    renderDiagnostics(data.diagnostics || []);
    status(`已保存 ${data.path}`, "ok");
    if (data.workspace) {
      state.workspace = data.workspace;
      renderTree(data.workspace.tree || []);
      activeRow(state.klPath);
    }
  } catch (error) {
    status(`保存失败：${error.message}`, "error");
  }
}

async function compileKl() {
  try {
    const data = await api("/api/kl/compile", { source: $("kl-editor").value });
    const items = data.items || [];
    if (!items.length) throw new Error("KL 中没有可编译的卡牌声明");
    const first = items[0];
    const saved = await api("/api/ws/file", { path: first.path, content: first.python });
    renderDiagnostics(saved.diagnostics || []);
    if (saved.workspace) showWorkspace(saved.workspace);
    await openFile(first.path);
    status(`KL 已编译为 ${first.path}`, "ok");
  } catch (error) {
    if (error.diagnostics && error.diagnostics.length) {
      renderDiagnostics(
        error.diagnostics.map((item) => ({
          path: state.klPath || "KL",
          level: item.level,
          message: item.message,
          line: item.line,
        }))
      );
    } else {
      renderDiagnostics([{ path: "KL", level: "error", message: error.message }]);
    }
    status(`编译失败：${error.message}`, "error");
  }
}

/* ---------- 诊断 ---------- */

function renderDiagnostics(items) {
  const host = $("diagnostics");
  host.innerHTML = "";
  if (!items.length) {
    const line = document.createElement("div");
    line.className = "diag-line info";
    line.textContent = "校验结果：没有问题";
    host.appendChild(line);
    return;
  }
  for (const item of items) {
    const line = document.createElement("div");
    line.className = `diag-line ${item.level || "info"}`;
    const where = item.path ? `${item.path}${item.line ? `:${item.line}` : ""} ` : "";
    line.textContent = `${where}${item.message}`;
    if (item.path && (item.path === state.klPath || item.path === "KL")) {
      line.addEventListener("click", () => focusKlLine(Number(item.line) || 1));
    } else if (item.path && item.path.includes(".")) {
      line.addEventListener("click", () => openFile(item.path));
    }
    host.appendChild(line);
  }
}

/* ---------- 工作区 ---------- */

async function refreshWorkspace() {
  const data = await api("/api/ws");
  if (data.workspace) showWorkspace(data.workspace);
  return data.workspace;
}

async function openWorkspace(payload) {
  status("等待选择文件夹…");
  try {
    const data = await api("/api/ws/open", payload || {});
    showWorkspace(data.workspace);
  } catch (error) {
    status(`打开失败：${error.message}`, "error");
  }
}

async function newWorkspace() {
  const name = prompt("工作区名称（会在所选文件夹下新建该子文件夹）", "my_mod");
  if (!name) return;
  status("等待选择存放位置…");
  try {
    const data = await api("/api/ws/new", { name });
    showWorkspace(data.workspace);
    status(`已创建：${(data.created || []).join("、") || "空文件"}`, "ok");
  } catch (error) {
    status(`新建失败：${error.message}`, "error");
  }
}

async function openLast() {
  status("读取上次工作区…");
  try {
    const data = await api("/api/ws/last", {});
    showWorkspace(data.workspace);
  } catch (error) {
    status(`没有可用的上次工作区：${error.message}`, "error");
  }
}

async function saveCurrent() {
  if (!state.workspace || !state.currentPath) return;
  const content = $("file-editor").value;
  try {
    const data = await api("/api/ws/file", { path: state.currentPath, content });
    renderDiagnostics(data.diagnostics || []);
    status(`已保存 ${data.path}`, "ok");
    if (data.workspace) {
      state.workspace = data.workspace;
      renderTree(data.workspace.tree || []);
      activeRow(state.currentPath);
    }
  } catch (error) {
    status(`保存失败：${error.message}`, "error");
  }
}

async function newFile() {
  if (!state.workspace) return;
  const path = prompt("新文件路径（相对工作区）", "code/cards/Germany/card_new_card.py");
  if (!path) return;
  try {
    const data = await api("/api/ws/file", { path, content: "" });
    if (data.workspace) showWorkspace(data.workspace);
    await openFile(path);
    status(`已创建 ${path}`, "ok");
  } catch (error) {
    status(`新建失败：${error.message}`, "error");
  }
}

async function validateWorkspace() {
  if (!state.workspace) return;
  try {
    const data = await api("/api/ws/validate", {});
    renderDiagnostics(data.diagnostics || []);
    const errors = (data.diagnostics || []).filter((item) => item.level === "error").length;
    status(errors ? `发现 ${errors} 个错误` : "校验完成", errors ? "error" : "ok");
  } catch (error) {
    status(`校验失败：${error.message}`, "error");
  }
}

async function scaffold() {
  if (!state.workspace) return;
  try {
    const data = await api("/api/ws/scaffold", {});
    showWorkspace(data.workspace);
    status(`已生成：${(data.created || []).join("、") || "无需生成"}`, "ok");
  } catch (error) {
    status(`生成失败：${error.message}`, "error");
  }
}

/* ---------- 新建卡牌 ---------- */

function openCreator() {
  if (!state.workspace) return;
  if (!state.openTabs.some((tab) => tab.path === "creator")) {
    state.openTabs.push({ path: "creator", title: "新建卡牌" });
  }
  state.activeTab = "creator";
  $("ws-main").hidden = true;
  $("creator").hidden = false;
  renderTabs();
  $("creator-kl").value = "";
  $("creator-py").value = "";
  $("preview-path").textContent = "";
  state.faceSignature = "";
  switchPreview("kl");
  updateArtPreview();
  scheduleRelatedPreview();
  setTimeout(syncCardFace, 80);
  setTimeout(() => generateKlPreview(true), 140);
}

function closeCreator() {
  $("creator").hidden = true;
  const index = state.openTabs.findIndex((tab) => tab.path === "creator");
  if (index >= 0) state.openTabs.splice(index, 1);
  if (state.activeTab === "creator") {
    state.activeTab = null;
    const next = state.openTabs[Math.max(0, index - 1)];
    if (next && state.workspace) {
      activateTab(next.path);
      return;
    }
    $("ws-main").hidden = false;
  }
  renderTabs();
}

function formData() {
  return {
    id: $("f-id").value.trim() || "card_new_card",
    name: $("f-name").value.trim() || "未命名卡牌",
    type: $("f-type").value,
    country: $("f-country").value,
    rarity: $("f-rarity").value,
    cost: Number($("f-cost").value || 0),
    operation_cost: Number($("f-oc").value || 0),
    at: Number($("f-at").value || 0),
    df: Number($("f-df").value || 0),
    keywords: $("f-keywords").value,
    related: $("f-related").value,
    art: $("f-art").value.trim(),
    text: $("f-text").value,
  };
}

function forgeWindow() {
  const frame = $("forge-frame");
  try {
    return frame && frame.contentWindow ? frame.contentWindow : null;
  } catch (error) {
    return null;
  }
}

function artUrl(data) {
  const art = (data.art || "").trim();
  if (!art) return "";
  if (/^(https?:|data:|blob:)/.test(art)) return art;
  const path = art.startsWith("assets/") ? art : `assets/cards/${data.country}/${art}`;
  return `/api/ws/asset?path=${encodeURIComponent(path)}`;
}

function updateArtPreview() {
  const art = $("f-art").value.trim();
  const statusEl = $("art-status");
  const preview = $("art-preview");
  const image = $("art-preview-img");
  if (!art) {
    statusEl.textContent = "未选择图片";
    preview.hidden = true;
    image.removeAttribute("src");
    return;
  }
  statusEl.textContent = `使用卡图：${art}`;
  const url = artUrl({ art, country: $("f-country").value });
  if (url) {
    image.src = url;
    preview.hidden = false;
  } else {
    preview.hidden = true;
  }
}

function syncCardFace() {
  if ($("creator").hidden) return;
  const win = forgeWindow();
  if (!win || typeof win.kardsForgeApply !== "function") return;
  const data = formData();
  const signature = JSON.stringify(data);
  if (signature === state.faceSignature) return;
  state.faceSignature = signature;
  try {
    if (typeof win.kardsForgeFit === "function") win.kardsForgeFit();
    win.kardsForgeApply({
      name: data.name,
      text: data.text,
      cost: data.cost,
      operation_cost: data.operation_cost,
      at: data.at,
      df: data.df,
      type: data.type,
      faction: data.country,
      rarity: data.rarity,
      image: artUrl(data),
    });
  } catch (error) {
    /* 忽略：卡面还没加载完 */
  }
}

function scheduleCardFace() {
  clearTimeout(state.creatorTimer);
  state.creatorTimer = setTimeout(syncCardFace, 180);
  clearTimeout(state.previewTimer);
  state.previewTimer = setTimeout(() => generateKlPreview(true), 620);
}

async function uploadArt(file) {
  if (!file || !state.workspace) return;
  try {
    const dataUrl = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(reader.error || new Error("读取图片失败"));
      reader.readAsDataURL(file);
    });
    const data = await api("/api/ws/asset", {
      name: file.name,
      country: $("f-country").value,
      data: dataUrl,
    });
    const name = data.path.split("/").pop();
    $("f-art").value = name;
    updateArtPreview();
    $("art-status").textContent = `已选择：${name}`;
    state.faceSignature = "";
    syncCardFace();
    status(`卡图已保存到 ${data.path}`, "ok");
  } catch (error) {
    status(`上传失败：${error.message}`, "error");
  }
}

function switchPreview(tab) {
  state.previewTab = tab === "py" ? "py" : "kl";
  $("creator-kl").hidden = state.previewTab !== "kl";
  $("creator-py").hidden = state.previewTab !== "py";
  $("btn-preview-kl").classList.toggle("active", state.previewTab === "kl");
  $("btn-preview-py").classList.toggle("active", state.previewTab === "py");
}

function wrapBold() {
  const textarea = $("f-text");
  const start = textarea.selectionStart;
  const end = textarea.selectionEnd;
  if (start === end) {
    status("先选中要加粗的文字", "warn");
    return;
  }
  const selected = textarea.value.slice(start, end);
  const wrapped = `**${selected}**`;
  textarea.value = textarea.value.slice(0, start) + wrapped + textarea.value.slice(end);
  textarea.selectionStart = start + 2;
  textarea.selectionEnd = start + 2 + selected.length;
  textarea.focus();
  scheduleCardFace();
}

async function loadCardIndex() {
  if (state.cardIndex) return;
  if (!state.cardIndexPromise) {
    state.cardIndexPromise = api("/api/ws/cards").then((data) => {
      state.cardIndex = data.cards || [];
      return state.cardIndex;
    }).catch((error) => {
      state.cardIndexPromise = null;
      throw error;
    });
  }
  await state.cardIndexPromise;
}

function scheduleRelatedPreview() {
  clearTimeout(state.relatedTimer);
  state.relatedTimer = setTimeout(renderRelatedPreview, 220);
}

async function renderRelatedPreview() {
  const host = $("related-preview");
  const names = $("f-related")
    .value.split(/[,，]/)
    .map((item) => item.trim())
    .filter(Boolean);
  host.innerHTML = "";
  if (!names.length) return;
  try {
    await loadCardIndex();
  } catch (error) {
    host.textContent = `卡牌索引读取失败：${error.message}`;
    return;
  }
  for (const name of names.slice(0, 12)) {
    const card = (state.cardIndex || []).find(
      (item) => item.name === name || item.art_stem === name
    );
    const figure = document.createElement("figure");
    figure.className = "related-card";
    if (card && card.art_url) {
      const image = document.createElement("img");
      image.src = card.art_url;
      image.alt = name;
      image.loading = "lazy";
      const caption = document.createElement("figcaption");
      caption.textContent = name;
      figure.append(image, caption);
    } else {
      figure.classList.add("missing");
      figure.textContent = name;
      figure.title = "没有找到这张卡的卡图";
    }
    host.appendChild(figure);
  }
}

async function loadKeywords() {
  if (state.keywords) return;
  if (!state.keywordPromise) {
    state.keywordPromise = api("/api/keywords").then((data) => {
      state.keywords = data.keywords || [];
      return state.keywords;
    }).catch((error) => {
      state.keywordPromise = null;
      throw error;
    });
  }
  await state.keywordPromise;
}

async function renderKeywordSuggest() {
  const host = $("keyword-suggest");
  const input = $("f-keywords");
  const before = input.value.slice(0, input.selectionStart);
  const separator = Math.max(before.lastIndexOf(","), before.lastIndexOf("，"));
  const token = before.slice(separator + 1).trim();
  if (!token) {
    host.hidden = true;
    host.innerHTML = "";
    return;
  }
  try {
    await loadKeywords();
  } catch (error) {
    host.hidden = true;
    return;
  }
  const lowered = token.toLowerCase();
  const matches = (state.keywords || [])
    .filter((keyword) => keyword.id.includes(lowered) || keyword.name.includes(token))
    .slice(0, 12);
  host.innerHTML = "";
  if (!matches.length) {
    host.hidden = true;
    return;
  }
  for (const keyword of matches) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = `${keyword.id} · ${keyword.name}`;
    button.title = keyword.path || keyword.id;
    button.addEventListener("mousedown", (event) => {
      event.preventDefault();
      insertKeyword(keyword.id);
    });
    host.appendChild(button);
  }
  host.hidden = false;
}

function insertKeyword(keywordId) {
  const input = $("f-keywords");
  const cursor = input.selectionStart;
  const before = input.value.slice(0, cursor);
  const after = input.value.slice(input.selectionEnd);
  const separator = Math.max(before.lastIndexOf(","), before.lastIndexOf("，"));
  const prefix = before.slice(0, separator + 1);
  const next = `${prefix}${prefix.trim() ? " " : ""}${keywordId}, ${after.replace(/^\s+/, "")}`;
  input.value = next;
  const position = prefix.length + (prefix.trim() ? 1 : 0) + keywordId.length + 2;
  input.selectionStart = position;
  input.selectionEnd = position;
  input.focus();
  $("keyword-suggest").hidden = true;
  scheduleCardFace();
}


async function generateKlPreview(silent) {
  if ($("creator").hidden) return;
  try {
    const data = await api("/api/ws/card", formData());
    $("creator-kl").value = data.kl;
    $("creator-py").value = data.python;
    $("preview-path").textContent = data.path;
    if (!silent) status(`KL 已生成（目标 ${data.path}）`, "ok");
  } catch (error) {
    if (!silent) status(`生成失败：${error.message}`, "error");
  }
}

async function generatePython() {
  if (!state.workspace) return;
  try {
    const data = await api("/api/ws/card", formData());
    $("creator-kl").value = data.kl;
    $("creator-py").value = data.python;
    $("preview-path").textContent = data.path;
    const saved = await api("/api/ws/file", { path: data.path, content: data.python });
    state.cardIndex = null;
    state.cardIndexPromise = null;
    renderDiagnostics(saved.diagnostics || []);
    if (saved.workspace) showWorkspace(saved.workspace);
    closeCreator();
    await openFile(data.path);
    status(`已写入 ${data.path}`, "ok");
  } catch (error) {
    status(`写入失败：${error.message}`, "error");
  }
}

/* ---------- 绑定 ---------- */

function bind() {
  $("btn-open").addEventListener("click", () => openWorkspace());
  $("btn-new").addEventListener("click", newWorkspace);
  $("btn-last").addEventListener("click", openLast);
  $("btn-open-path").addEventListener("click", () => {
    const path = prompt("工作区文件夹的绝对路径");
    if (path) openWorkspace({ path });
  });
  $("btn-home").addEventListener("click", showHome);
  $("btn-new-card").addEventListener("click", openCreator);
  $("btn-new-file").addEventListener("click", newFile);
  $("btn-validate").addEventListener("click", validateWorkspace);
  $("btn-scaffold").addEventListener("click", scaffold);
  $("btn-save-file").addEventListener("click", saveCurrent);
  $("btn-json-form").addEventListener("click", toggleJsonForm);
  $("btn-kl-check").addEventListener("click", () => checkKlNow(false));
  $("btn-kl-save").addEventListener("click", saveKl);
  $("btn-kl-compile").addEventListener("click", compileKl);
  $("btn-kl-add-effect").addEventListener("click", addKlEffect);
  $("btn-kl-apply-effects").addEventListener("click", applyKlEffects);
  $("btn-creator-close").addEventListener("click", closeCreator);
  $("btn-gen-kl").addEventListener("click", () => generateKlPreview(false));
  $("btn-gen-py").addEventListener("click", generatePython);
  $("btn-pick-art").addEventListener("click", () => {
    const input = $("f-art-file");
    input.value = "";
    input.click();
  });
  $("f-art-file").addEventListener("change", (event) => {
    const file = event.target.files && event.target.files[0];
    if (file) uploadArt(file);
  });
  $("f-art").addEventListener("input", updateArtPreview);
  $("f-country").addEventListener("change", updateArtPreview);
  $("f-related").addEventListener("input", scheduleRelatedPreview);
  $("f-keywords").addEventListener("input", renderKeywordSuggest);
  $("f-keywords").addEventListener("focus", renderKeywordSuggest);
  $("f-keywords").addEventListener("click", renderKeywordSuggest);
  $("f-keywords").addEventListener("blur", () => {
    setTimeout(() => {
      $("keyword-suggest").hidden = true;
    }, 120);
  });
  $("btn-bold-text").addEventListener("click", wrapBold);
  $("btn-preview-kl").addEventListener("click", () => switchPreview("kl"));
  $("btn-preview-py").addEventListener("click", () => switchPreview("py"));
  $("btn-image-fit").addEventListener("click", () => {
    $("image-preview").classList.remove("full-size");
  });
  $("btn-image-full").addEventListener("click", () => {
    $("image-preview").classList.add("full-size");
  });
  $("forge-frame").addEventListener("load", syncCardFace);
  document.querySelectorAll("#card-form input, #card-form select, #card-form textarea").forEach((element) => {
    element.addEventListener("input", scheduleCardFace);
    element.addEventListener("change", scheduleCardFace);
  });
  $("kl-guide-toggle").addEventListener("change", (event) => {
    document.querySelector(".kl-guide").hidden = !event.target.checked;
  });
  $("file-editor").addEventListener("input", () => {
    if (state.jsonMode) scheduleJsonCheck();
  });
  $("file-editor").addEventListener("scroll", () => {
    $("file-highlight").scrollTop = $("file-editor").scrollTop;
    $("file-highlight").scrollLeft = $("file-editor").scrollLeft;
  });
  $("kl-editor").addEventListener("input", () => {
    renderKlHighlight();
    scheduleKlCheck(false);
  });
  $("kl-editor").addEventListener("scroll", () => {
    $("kl-highlight").scrollTop = $("kl-editor").scrollTop;
    $("kl-highlight").scrollLeft = $("kl-editor").scrollLeft;
  });
  $("file-editor").addEventListener("keydown", (event) => insertTab($("file-editor"), event));
  $("kl-editor").addEventListener("keydown", (event) => insertTab($("kl-editor"), event));
}

async function boot() {
  bind();
  try {
    const data = await api("/api/ws");
    const last = data.last;
    $("btn-last").classList.toggle("available", Boolean(last));
    $("btn-last").title = last ? `上次：${last}` : "还没有可用的上次工作区";
    if (data.workspace) {
      showWorkspace(data.workspace);
      return;
    }
  } catch (error) {
    /* 忽略：回到首页 */
  }
  showHome();
}

boot();
