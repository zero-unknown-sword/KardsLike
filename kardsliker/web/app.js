/* KardsLiker 工作区前端。 */

const $ = (id) => document.getElementById(id);

const state = {
  workspace: null,
  currentPath: "",
  currentContent: "",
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

function renderTree(nodes, container) {
  const host = container || $("tree");
  if (!container) {
    host.innerHTML = "";
  }
  for (const node of nodes) {
    const row = document.createElement("div");
    row.className = `tree-row ${node.type}`;
    row.dataset.path = node.path;
    if (node.type === "dir") {
      const children = document.createElement("div");
      children.className = "tree-children";
      row.textContent = `▸ ${node.name}`;
      row.addEventListener("click", () => {
        const open = children.hidden;
        children.hidden = !open;
        row.textContent = `${open ? "▾" : "▸"} ${node.name}`;
      });
      renderTree(node.children || [], children);
      host.appendChild(row);
      host.appendChild(children);
    } else {
      const icon = node.kind === "asset" ? "▣" : node.kind === "card" ? "🂠" : "·";
      row.textContent = `${icon} ${node.name}`;
      row.title = `${node.path} (${node.kind || "file"})`;
      row.addEventListener("click", () => openFile(node.path));
      host.appendChild(row);
    }
  }
}

function activeRow(path) {
  document.querySelectorAll(".tree-row.file.active").forEach((row) => row.classList.remove("active"));
  const row = document.querySelector(`.tree-row.file[data-path="${path}"]`);
  if (row) row.classList.add("active");
}

async function openFile(path) {
  if (!state.workspace) return;
  activeRow(path);
  try {
    const data = await api(`/api/ws/file?path=${encodeURIComponent(path)}`);
    state.currentPath = data.path;
    state.currentContent = data.content;
    $("editor-path").textContent = data.path;
    $("file-editor").value = data.content;
    switchTab("file");
    renderDiagnostics(data.diagnostics || []);
    $("file-editor").focus();
  } catch (error) {
    state.currentPath = path;
    $("editor-path").textContent = path;
    $("file-editor").value = `（无法以文本打开，可能是二进制资源）\n${error.message}`;
    switchTab("file");
  }
}

function switchTab(name) {
  $("tab-file").classList.toggle("active", name === "file");
  $("tab-kl").classList.toggle("active", name === "kl");
  $("panel-file").classList.toggle("active", name === "file");
  $("panel-kl").classList.toggle("active", name === "kl");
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
    if (item.path) {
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
  try {
    const data = await api("/api/ws/file", {
      path: state.currentPath,
      content: $("file-editor").value,
    });
    state.currentContent = $("file-editor").value;
    renderDiagnostics(data.diagnostics || []);
    status(`已保存 ${data.path}`, "ok");
    if (data.workspace) {
      state.workspace = data.workspace;
      $("ws-kind").textContent = data.workspace.kind || "unknown";
      renderTree(data.workspace.tree || []);
      activeRow(state.currentPath);
    }
  } catch (error) {
    status(`保存失败：${error.message}`, "error");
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

async function generateKl() {
  if (!state.workspace) return;
  try {
    const data = await api("/api/ws/card", formData());
    $("kl-editor").value = data.kl;
    switchTab("kl");
    status(`KL 已生成（目标 ${data.path}）`, "ok");
  } catch (error) {
    status(`生成失败：${error.message}`, "error");
  }
}

async function generatePython() {
  if (!state.workspace) return;
  try {
    const data = await api("/api/ws/card", formData());
    $("kl-editor").value = data.kl;
    const saved = await api("/api/ws/file", { path: data.path, content: data.python });
    renderDiagnostics(saved.diagnostics || []);
    if (saved.workspace) showWorkspace(saved.workspace);
    await openFile(data.path);
    status(`已写入 ${data.path}`, "ok");
  } catch (error) {
    status(`写入失败：${error.message}`, "error");
  }
}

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

function bind() {
  $("btn-open").addEventListener("click", () => openWorkspace());
  $("btn-new").addEventListener("click", newWorkspace);
  $("btn-last").addEventListener("click", openLast);
  $("btn-open-path").addEventListener("click", () => {
    const path = prompt("工作区文件夹的绝对路径");
    if (path) openWorkspace({ path });
  });
  $("btn-home").addEventListener("click", showHome);
  $("btn-validate").addEventListener("click", validateWorkspace);
  $("btn-scaffold").addEventListener("click", scaffold);
  $("btn-save-file").addEventListener("click", saveCurrent);
  $("btn-gen-kl").addEventListener("click", generateKl);
  $("btn-gen-py").addEventListener("click", generatePython);
  $("btn-kl-check").addEventListener("click", checkKl);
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
