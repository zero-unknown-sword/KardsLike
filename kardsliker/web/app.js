/* KardsLiker 工作区前端。 */

const $ = (id) => document.getElementById(id);

const state = {
  workspace: null,
  currentPath: "",
  activeTab: "file",
  klMode: false,
  expanded: new Set(),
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
    throw new Error(data.error || `请求失败 (${response.status})`);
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
  $("workspace").hidden = true;
  $("home").hidden = false;
  closeCreator();
  status("就绪");
}

function showWorkspace(workspace) {
  state.workspace = workspace;
  $("home").hidden = true;
  $("workspace").hidden = false;
  $("ws-name").textContent = workspace.name || "工作区";
  $("ws-path").textContent = workspace.root || "";
  $("ws-kind").textContent = workspace.kind || "unknown";
  const missing = workspace.missing || [];
  status(missing.length ? `缺少 ${missing.length} 个标准文件` : "工作区已就绪", missing.length ? "warn" : "ok");
  renderTree(workspace.tree || []);
  renderDiagnostics(workspace.diagnostics || []);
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
    row.className = `tree-row ${node.type}`;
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
      const icon = node.kind === "asset" ? "▣" : node.kind === "card" ? "🂠" : "·";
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

function setKlMode(enabled) {
  state.klMode = enabled;
  $("tab-kl").hidden = !enabled;
  if (!enabled && state.activeTab === "kl") switchTab("file");
}

function switchTab(name) {
  if (name === "kl" && !state.klMode) return;
  state.activeTab = name;
  $("tab-file").classList.toggle("active", name === "file");
  $("tab-kl").classList.toggle("active", name === "kl");
  $("panel-file").classList.toggle("active", name === "file");
  $("panel-kl").classList.toggle("active", name === "kl");
}

async function openFile(path) {
  if (!state.workspace) return;
  activeRow(path);
  try {
    const data = await api(`/api/ws/file?path=${encodeURIComponent(path)}`);
    state.currentPath = data.path;
    $("editor-path").textContent = data.path;
    $("file-editor").value = data.content;
    const isKl = data.path.toLowerCase().endsWith(".kl");
    if (isKl) $("kl-editor").value = data.content;
    setKlMode(isKl);
    switchTab(isKl ? "kl" : "file");
    renderDiagnostics(data.diagnostics || []);
  } catch (error) {
    state.currentPath = path;
    $("editor-path").textContent = path;
    $("file-editor").value = `（无法以文本打开，可能是二进制资源）\n${error.message}`;
    setKlMode(false);
    switchTab("file");
  }
}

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
    if (item.path && item.path.includes(".")) {
      line.addEventListener("click", () => openFile(item.path));
    }
    host.appendChild(line);
  }
}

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
  const content = state.activeTab === "kl" && state.klMode ? $("kl-editor").value : $("file-editor").value;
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
  $("creator").hidden = false;
  $("creator-kl").value = "";
}

function closeCreator() {
  $("creator").hidden = true;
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
    art: $("f-art").value.trim(),
    text: $("f-text").value,
  };
}

async function generateKlPreview() {
  try {
    const data = await api("/api/ws/card", formData());
    $("creator-kl").value = data.kl;
    status(`KL 已生成（目标 ${data.path}）`, "ok");
  } catch (error) {
    status(`生成失败：${error.message}`, "error");
  }
}

async function generatePython() {
  if (!state.workspace) return;
  try {
    const data = await api("/api/ws/card", formData());
    $("creator-kl").value = data.kl;
    const saved = await api("/api/ws/file", { path: data.path, content: data.python });
    renderDiagnostics(saved.diagnostics || []);
    if (saved.workspace) showWorkspace(saved.workspace);
    closeCreator();
    await openFile(data.path);
    status(`已写入 ${data.path}`, "ok");
  } catch (error) {
    status(`写入失败：${error.message}`, "error");
  }
}

/* ---------- KL ---------- */

async function checkKl() {
  try {
    const data = await api("/api/kl", { source: $("kl-editor").value });
    const diagnostics = [{ path: "KL", level: "info", message: "KL 语法正常" }];
    for (const warning of data.warnings || []) {
      diagnostics.push({ path: "KL", level: "warning", message: String(warning) });
    }
    renderDiagnostics(diagnostics);
    status("KL 校验通过", "ok");
  } catch (error) {
    renderDiagnostics([{ path: "KL", level: "error", message: error.message }]);
    status("KL 校验失败", "error");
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
    renderDiagnostics([{ path: "KL", level: "error", message: error.message }]);
    status(`编译失败：${error.message}`, "error");
  }
}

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
  $("btn-creator-close").addEventListener("click", closeCreator);
  $("btn-gen-kl").addEventListener("click", generateKlPreview);
  $("btn-gen-py").addEventListener("click", generatePython);
  $("btn-kl-check").addEventListener("click", checkKl);
  $("btn-kl-compile").addEventListener("click", compileKl);
  $("tab-file").addEventListener("click", () => switchTab("file"));
  $("tab-kl").addEventListener("click", () => switchTab("kl"));
}

async function boot() {
  bind();
  try {
    const data = await api("/api/ws");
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
