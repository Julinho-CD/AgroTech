const chartInstances = new Map();
let generatedChartCount = 0;
let dashboardData = null;
let dashboardLoading = false;

function createAvatar(label, className) {
  const avatar = document.createElement("div");
  avatar.className = className;
  avatar.textContent = label;
  return avatar;
}

function appendContent(container, content, sources = []) {
  const lines = String(content || "").replace(/\r\n/g, "\n").split("\n");
  let index = 0;

  while (index < lines.length) {
    const line = lines[index].trim();
    if (!line) {
      index += 1;
      continue;
    }

    if (isTableStart(lines, index)) {
      const tableLines = [];
      while (index < lines.length && lines[index].trim().startsWith("|")) {
        tableLines.push(lines[index].trim());
        index += 1;
      }
      appendTable(container, tableLines, sources);
      continue;
    }

    if (line.startsWith("### ")) {
      appendHeading(container, line.replace(/^###\s+/, ""));
      index += 1;
      continue;
    }

    if (line.startsWith("## ")) {
      appendHeading(container, line.replace(/^##\s+/, ""));
      index += 1;
      continue;
    }

    if (/^[-*]\s+/.test(line)) {
      const list = document.createElement("ul");
      list.className = "answer-list";
      while (index < lines.length && /^[-*]\s+/.test(lines[index].trim())) {
        const item = document.createElement("li");
        appendInlineText(item, lines[index].trim().replace(/^[-*]\s+/, ""), sources);
        list.appendChild(item);
        index += 1;
      }
      container.appendChild(list);
      continue;
    }

    const paragraph = [];
    while (
      index < lines.length &&
      lines[index].trim() &&
      !lines[index].trim().startsWith("|") &&
      !lines[index].trim().startsWith("## ") &&
      !lines[index].trim().startsWith("### ") &&
      !/^[-*]\s+/.test(lines[index].trim())
    ) {
      paragraph.push(lines[index].trim());
      index += 1;
    }

    const p = document.createElement("p");
    appendInlineText(p, paragraph.join(" "), sources);
    container.appendChild(p);
  }
}

function appendHeading(container, text) {
  const heading = document.createElement("h3");
  heading.className = "answer-heading";
  heading.textContent = text;
  container.appendChild(heading);
}

function sourceUrl(source) {
  const documentId = source?.document_id;
  if (!documentId || !/^\d+$/.test(String(documentId))) return "";
  const page = Number(source.page || 0);
  return `/documents/${documentId}/file${page > 0 ? `#page=${page}` : ""}`;
}

function appendSourceLink(element, token, sources) {
  const match = String(token || "").match(/Fonte\s+(\d+)/i);
  const source = match ? sources[Number(match[1]) - 1] : null;
  const url = sourceUrl(source);
  const label = match ? `Fonte ${match[1]}` : token;
  if (!url) {
    element.appendChild(document.createTextNode(label));
    return;
  }
  const link = document.createElement("a");
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.className = "source-inline-link";
  link.title = `${source.document_title || "Documento"}${source.page ? `, página ${source.page}` : ""}`;
  link.textContent = label;
  element.appendChild(link);
}

function appendInlineText(element, text, sources = []) {
  const parts = String(text || "").split(/(\*\*[^*]+\*\*|\[?Fonte\s+\d+\]?)/gi);
  parts.forEach((part) => {
    if (!part) return;
    if (part.startsWith("**") && part.endsWith("**")) {
      const strong = document.createElement("strong");
      strong.textContent = part.slice(2, -2);
      element.appendChild(strong);
      return;
    }
    if (/^\[?Fonte\s+\d+\]?$/i.test(part)) {
      appendSourceLink(element, part.replace(/^\[|\]$/g, ""), sources);
      return;
    }
    element.appendChild(document.createTextNode(part));
  });
}

function isTableStart(lines, index) {
  return (
    lines[index] &&
    lines[index].trim().startsWith("|") &&
    lines[index + 1] &&
    /^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$/.test(lines[index + 1].trim())
  );
}

function appendTable(container, tableLines, sources = []) {
  const rows = tableLines
    .filter((line, index) => index !== 1)
    .map((line) => line.split("|").slice(1, -1).map((cell) => cell.trim()));

  if (rows.length === 0) return;

  const wrap = document.createElement("div");
  wrap.className = "answer-table-wrap";

  const table = document.createElement("table");
  table.className = "answer-table";

  const thead = document.createElement("thead");
  const headRow = document.createElement("tr");
  rows[0].forEach((cell) => {
    const th = document.createElement("th");
    appendInlineText(th, cell, sources);
    headRow.appendChild(th);
  });
  thead.appendChild(headRow);
  table.appendChild(thead);

  const tbody = document.createElement("tbody");
  rows.slice(1).forEach((row) => {
    const tr = document.createElement("tr");
    row.forEach((cell) => {
      const td = document.createElement("td");
      appendInlineText(td, cell, sources);
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  wrap.appendChild(table);
  container.appendChild(wrap);
}

function appendSources(container, sources) {
  if (!Array.isArray(sources) || sources.length === 0) return;

  const list = document.createElement("div");
  list.className = "source-list";

  sources.forEach((source) => {
    const item = document.createElement("details");
    item.className = "source-item";

    const title = document.createElement("summary");
    const type = source.document_type || "fonte";
    const section = source.section ? ` | ${source.section}` : "";
    const url = sourceUrl(source);
    const label = `${type} | ${source.document_title} | página ${source.page || "n/d"}${section}`;
    if (url) {
      const link = document.createElement("a");
      link.href = url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = label;
      title.appendChild(link);
    } else {
      title.textContent = label;
    }

    const excerpt = document.createElement("p");
    excerpt.textContent = source.chunk_excerpt;

    item.appendChild(title);
    item.appendChild(excerpt);
    list.appendChild(item);
  });

  container.appendChild(list);
}

function appendFeedback(container, answerId) {
  const wrap = document.createElement("div");
  wrap.className = "feedback-actions";

  [
    ["up", "Útil"],
    ["down", "Revisar"]
  ].forEach(([rating, label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "feedback-btn";
    button.textContent = label;
    button.addEventListener("click", () => sendFeedback(answerId, rating, wrap));
    wrap.appendChild(button);
  });

  container.appendChild(wrap);
}

function sendFeedback(answerId, rating, wrap) {
  if (!answerId) {
    wrap.textContent = "Feedback marcado localmente.";
    return;
  }

  fetch("/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answer_id: answerId, rating })
  })
    .then((response) => {
      if (!response.ok) throw new Error("feedback");
      wrap.textContent = "Feedback registrado.";
    })
    .catch(() => {
      wrap.textContent = "Feedback marcado localmente.";
    });
}

function addMessage(message, isUserMessage, sources = [], metrics = null, route = null, answerId = null) {
  const chatBox = document.getElementById("chat-box");
  const messageDiv = document.createElement("div");
  messageDiv.className = isUserMessage ? "user-message" : "bot-message";

  const icon = isUserMessage
    ? createAvatar("U", "user-icon")
    : createAvatar("A", "bot-icon");

  const contentWrap = document.createElement("div");
  contentWrap.className = "msg-content";
  appendContent(contentWrap, message, sources);
  appendSources(contentWrap, sources);
  if (!isUserMessage) appendFeedback(contentWrap, answerId);

  messageDiv.appendChild(icon);
  messageDiv.appendChild(contentWrap);
  chatBox.appendChild(messageDiv);
  chatBox.scrollTop = chatBox.scrollHeight;
}

function addChatLoading() {
  const chatBox = document.getElementById("chat-box");
  const messageDiv = document.createElement("div");
  messageDiv.className = "bot-message";
  messageDiv.dataset.loading = "true";
  messageDiv.appendChild(createAvatar("A", "bot-icon"));

  const content = document.createElement("div");
  content.className = "msg-content";
  content.innerHTML = '<p>Consultando fontes e preparando a resposta...</p>';
  messageDiv.appendChild(content);
  chatBox.appendChild(messageDiv);
  chatBox.scrollTop = chatBox.scrollHeight;
}

function removeChatLoading() {
  const loading = document.querySelector('[data-loading="true"]');
  if (loading) loading.remove();
}

function sendMessage() {
  const messageInput = document.getElementById("message-input");
  const message = messageInput.value.trim();
  const btnSubmit = document.getElementById("send-btn");

  if (message === "") return;

  messageInput.value = "";
  btnSubmit.disabled = true;
  btnSubmit.style.cursor = "not-allowed";
  messageInput.disabled = true;
  messageInput.placeholder = "Consultando fontes...";

  addMessage(message, true);
  addChatLoading();

  fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, ...getFilterPayload() })
  })
    .then((response) => response.json())
    .then((data) => {
      removeChatLoading();
      addMessage(data.content, false, data.sources, data.metrics, data.route, data.answer_id);
      if (document.getElementById("history-view")?.classList.contains("active")) {
        loadHistoryData();
      }
    })
    .catch(() => {
      removeChatLoading();
      addMessage("Não foi possível consultar o assistente agora.", false);
    })
    .finally(() => {
      btnSubmit.disabled = false;
      btnSubmit.style.cursor = "pointer";
      messageInput.disabled = false;
      messageInput.placeholder = "Digite uma pergunta contábil ou financeira...";
      messageInput.focus();
    });
}

function getFilterPayload() {
  return {};
}

function setupWorkspaceTabs() {
  document.querySelectorAll(".workspace-tab").forEach((button) => {
    button.addEventListener("click", () => {
      const viewId = button.dataset.view;
      document.querySelectorAll(".workspace-tab").forEach((tab) => {
        tab.classList.toggle("active", tab === button);
        tab.setAttribute("aria-selected", String(tab === button));
      });
      document.querySelectorAll(".workspace-view").forEach((view) => {
        const active = view.id === viewId;
        view.classList.toggle("active", active);
        view.hidden = !active;
      });
      if (viewId === "dashboard-view") {
        loadDashboardData();
      }
      if (viewId === "history-view") {
        loadHistoryData();
      }
    });
  });
}

function getDashboardFilters() {
  const company = document.getElementById("dashboard-company")?.value || "all";
  const start = Number(document.getElementById("dashboard-year-start")?.value || 2020);
  const end = Number(document.getElementById("dashboard-year-end")?.value || 2022);
  const documentSelect = document.getElementById("dashboard-document");
  return {
    company,
    start: Math.min(start, end),
    end: Math.max(start, end),
    documentId: documentSelect?.value || "all",
    documentLabel: documentSelect?.selectedOptions?.[0]?.textContent || "Todas as DREs"
  };
}

function getSelectedYears() {
  if (dashboardData?.years?.length) return dashboardData.years;
  const { start, end } = getDashboardFilters();
  const years = [];
  for (let year = start; year <= end; year += 1) {
    years.push(year);
  }
  return years;
}

function aggregateByYear(metric) {
  const values = dashboardData?.series?.[metric];
  if (Array.isArray(values)) return values.map((value) => Number(value || 0));
  return getSelectedYears().map(() => 0);
}

function dashboardQueryString() {
  const filters = getDashboardFilters();
  const params = new URLSearchParams({
    company: filters.company,
    year_start: String(filters.start),
    year_end: String(filters.end),
    document_id: filters.documentId
  });
  return params.toString();
}

function setDashboardLoading(isLoading) {
  dashboardLoading = isLoading;
  document.querySelectorAll("#default-chart-grid canvas").forEach((canvas) => {
    canvas.style.opacity = isLoading ? ".35" : "1";
  });
}

function loadDashboardData() {
  setDashboardLoading(true);
  updateDashboardContext();
  fetch(`/api/dashboard-dre?${dashboardQueryString()}`)
    .then((response) => {
      if (!response.ok) throw new Error("dashboard");
      return response.json();
    })
    .then((data) => {
      dashboardData = data;
      updateDashboardContext();
      renderDefaultCharts();
    })
    .catch(() => {
      dashboardData = { status: "error", years: [], series: {}, summary: {} };
      updateDashboardContext("Não foi possível carregar os dados estruturados das DREs.");
      renderDefaultCharts();
    })
    .finally(() => {
      setDashboardLoading(false);
      updateDashboardContext();
    });
}

function renderChart(canvasId, config) {
  if (typeof Chart === "undefined") {
    const canvas = document.getElementById(canvasId);
    if (canvas) {
      const fallback = document.createElement("div");
      fallback.className = "empty-state";
      fallback.innerHTML = "<h3>Gráfico indisponível.</h3><p>Chart.js não foi carregado.</p>";
      canvas.replaceWith(fallback);
    }
    return;
  }

  const canvas = document.getElementById(canvasId);
  if (!canvas) return;

  if (chartInstances.has(canvasId)) {
    chartInstances.get(canvasId).destroy();
  }

  chartInstances.set(canvasId, new Chart(canvas, config));
}

function updateDashboardContext(message = "") {
  const filters = getDashboardFilters();
  const summary = document.getElementById("dashboard-filter-summary");
  const companyText = filters.company === "all" ? "todas as empresas" : filters.company;
  const documentText = filters.documentId === "all" ? "todas as DREs" : filters.documentLabel;

  if (summary) {
    if (message) {
      summary.textContent = message;
    } else if (dashboardLoading) {
      summary.textContent = `Carregando dados para ${companyText}, ${documentText}, entre ${filters.start} e ${filters.end}.`;
    } else if (dashboardData?.status === "empty") {
      summary.textContent = `Não há linhas estruturadas para ${companyText}, ${documentText}, entre ${filters.start} e ${filters.end}.`;
    } else {
      summary.textContent = `Visualizando dados estruturados para ${companyText}, ${documentText}, entre ${filters.start} e ${filters.end}.`;
    }
  }

  const documents = document.getElementById("summary-documents");
  const companies = document.getElementById("summary-companies");
  const period = document.getElementById("summary-period");
  if (documents) documents.textContent = String(dashboardData?.summary?.documents ?? 0);
  if (companies) companies.textContent = String(dashboardData?.summary?.companies ?? 0);
  if (period) period.textContent = `${filters.start}-${filters.end}`;
}

function baseChartOptions() {
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          boxWidth: 10,
          color: "#344054"
        }
      }
    },
    interaction: {
      intersect: false,
      mode: "index"
    },
    scales: {
      x: {
        grid: { display: false },
        ticks: { color: "#667085" }
      },
      y: {
        border: { display: false },
        grid: { color: "#edf2ef" },
        ticks: { color: "#667085" }
      }
    }
  };
}

function moneyChartOptions() {
  const options = baseChartOptions();
  options.plugins.tooltip = {
    callbacks: {
      label(context) {
        const label = context.dataset.label || "";
        const value = Number(context.parsed.x ?? context.parsed.y ?? 0);
        return `${label}: ${value.toLocaleString("pt-BR")} R$ mil`;
      }
    }
  };
  options.scales.y.ticks.callback = (value) => `${Number(value).toLocaleString("pt-BR")} R$ mil`;
  return options;
}

function percentChartOptions() {
  const options = baseChartOptions();
  options.plugins.tooltip = {
    callbacks: {
      label(context) {
        const label = context.dataset.label || "";
        const value = Number(context.parsed.y ?? 0);
        return `${label}: ${value.toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%`;
      }
    }
  };
  options.scales.y.ticks.callback = (value) => `${Number(value).toLocaleString("pt-BR")}%`;
  return options;
}

function horizontalMoneyChartOptions() {
  const options = moneyChartOptions();
  options.indexAxis = "y";
  options.scales.x = {
    border: { display: false },
    grid: { color: "#edf2ef" },
    ticks: {
      color: "#667085",
      callback: (value) => `${Number(value).toLocaleString("pt-BR")} R$ mil`
    }
  };
  options.scales.y = {
    grid: { display: false },
    ticks: { color: "#667085" }
  };
  return options;
}

function renderDefaultCharts() {
  updateDashboardContext();
  const years = getSelectedYears().map(String);

  renderChart("chart-revenue-profit", {
    type: "bar",
    data: {
      labels: years,
      datasets: [
        {
          label: "Receita líquida",
          data: aggregateByYear("revenue"),
          backgroundColor: "#17412f",
          borderRadius: 6
        },
        {
          label: "Lucro líquido",
          data: aggregateByYear("profit"),
          backgroundColor: "#d2a84f",
          borderRadius: 6
        }
      ]
    },
    options: moneyChartOptions()
  });

  renderChart("chart-margin", {
    type: "line",
    data: {
      labels: years,
      datasets: [
        {
          label: "Margem líquida (%)",
          data: aggregateByYear("margin"),
          borderColor: "#12334c",
          backgroundColor: "rgba(18, 51, 76, .12)",
          pointBackgroundColor: "#12334c",
          tension: .35,
          fill: true
        }
      ]
    },
    options: percentChartOptions()
  });

  renderChart("chart-expenses", {
    type: "bar",
    data: {
      labels: years,
      datasets: [
        {
          label: "Custos",
          data: aggregateByYear("costs"),
          backgroundColor: "#6b8f71",
          borderRadius: 6
        },
        {
          label: "Despesas",
          data: aggregateByYear("expenses"),
          backgroundColor: "#b7791f",
          borderRadius: 6
        }
      ]
    },
    options: horizontalMoneyChartOptions()
  });
}

function setupDashboardFilters() {
  ["dashboard-company", "dashboard-year-start", "dashboard-year-end", "dashboard-document"].forEach((id) => {
    const element = document.getElementById(id);
    if (element) {
      element.addEventListener("change", () => {
        loadDashboardData();
      });
    }
  });
}

function setupGeneratedCharts() {
  const button = document.getElementById("generate-chart-btn");
  const input = document.getElementById("chart-prompt-input");
  if (!button || !input) return;

  button.addEventListener("click", () => generateChartFromPrompt(input.value));
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      generateChartFromPrompt(input.value);
    }
  });
}

function generateChartFromPrompt(prompt) {
  const input = document.getElementById("chart-prompt-input");
  const text = String(prompt || "").trim();
  if (!text) {
    input.focus();
    return;
  }

  const loading = document.getElementById("chart-loading-state");
  const button = document.getElementById("generate-chart-btn");
  loading.hidden = false;
  button.disabled = true;

  window.setTimeout(() => {
    createGeneratedChartCard(text);
    loading.hidden = true;
    button.disabled = false;
    input.value = "";
  }, 650);
}

function createGeneratedChartCard(prompt) {
  generatedChartCount += 1;
  const grid = document.getElementById("generated-chart-grid");
  const empty = document.getElementById("generated-empty-state");
  if (empty) empty.hidden = true;

  const card = document.createElement("article");
  card.className = "chart-card";

  const header = document.createElement("div");
  header.className = "chart-card-header";

  const textWrap = document.createElement("div");
  const title = document.createElement("h2");
  title.textContent = inferGeneratedTitle(prompt);
  const caption = document.createElement("p");
  caption.textContent = `Gerado a partir de: "${prompt}"`;
  textWrap.appendChild(title);
  textWrap.appendChild(caption);
  header.appendChild(textWrap);

  const chip = document.createElement("span");
  chip.className = "chart-chip";
  chip.textContent = "Gerado";
  header.appendChild(chip);
  card.appendChild(header);

  const frame = document.createElement("div");
  frame.className = "chart-canvas-frame";
  const canvas = document.createElement("canvas");
  const canvasId = `generated-chart-${generatedChartCount}`;
  canvas.id = canvasId;
  frame.appendChild(canvas);
  card.appendChild(frame);
  grid.prepend(card);

  renderGeneratedChart(canvasId, prompt);
}

function inferGeneratedTitle(prompt) {
  const lower = prompt.toLowerCase();
  if (lower.includes("receita") && lower.includes("lucro")) {
    return "Receita líquida x lucro líquido";
  }
  if (lower.includes("margem")) {
    return "Evolução de margem";
  }
  if (lower.includes("custo") || lower.includes("despesa")) {
    return "Custos e despesas";
  }
  return "Visualização financeira personalizada";
}

function renderGeneratedChart(canvasId, prompt) {
  const lower = prompt.toLowerCase();
  const years = getSelectedYears().map(String);
  const type = lower.includes("tend") || lower.includes("evolu") || lower.includes("margem") ? "line" : "bar";

  const datasets = [];
  if (lower.includes("lucro")) {
    datasets.push({
      label: "Lucro líquido",
      data: aggregateByYear("profit"),
      borderColor: "#d2a84f",
      backgroundColor: type === "line" ? "rgba(210, 168, 79, .16)" : "#d2a84f",
      borderRadius: 6,
      tension: .35,
      fill: type === "line"
    });
  }
  if (lower.includes("margem")) {
    datasets.push({
      label: "Margem líquida (%)",
      data: aggregateByYear("margin"),
      borderColor: "#12334c",
      backgroundColor: type === "line" ? "rgba(18, 51, 76, .12)" : "#12334c",
      borderRadius: 6,
      tension: .35,
      fill: type === "line"
    });
  }
  if (lower.includes("custo")) {
    datasets.push({
      label: "Custos",
      data: aggregateByYear("costs"),
      backgroundColor: "#6b8f71",
      borderColor: "#6b8f71",
      borderRadius: 6,
      tension: .35
    });
  }
  if (lower.includes("despesa")) {
    datasets.push({
      label: "Despesas",
      data: aggregateByYear("expenses"),
      backgroundColor: "#b7791f",
      borderColor: "#b7791f",
      borderRadius: 6,
      tension: .35
    });
  }
  if (lower.includes("receita") || datasets.length === 0) {
    datasets.unshift({
      label: "Receita líquida",
      data: aggregateByYear("revenue"),
      backgroundColor: "#17412f",
      borderColor: "#17412f",
      borderRadius: 6,
      tension: .35
    });
  }

  renderChart(canvasId, {
    type,
    data: { labels: years, datasets },
    options: lower.includes("margem") ? percentChartOptions() : moneyChartOptions()
  });
}

function formatDateTime(value) {
  if (!value) return "sem data";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

function compactQuestion(text) {
  const value = String(text || "").replace(/\s+/g, " ").trim();
  return value.length > 110 ? `${value.slice(0, 107)}...` : value;
}

function interactionId(item, index) {
  return item.answer_id || item.question_id || item.id || item.ts || `local-${index}`;
}

function loadHistoryData() {
  const list = document.getElementById("history-list");
  if (!list) return;
  list.innerHTML = '<div class="empty-state compact"><i class="bi bi-clock-history"></i><h3>Carregando histórico.</h3></div>';

  fetch("/api/history")
    .then((response) => {
      if (!response.ok) throw new Error("history");
      return response.json();
    })
    .then((data) => {
      renderHistoryList(Array.isArray(data.interactions) ? data.interactions : []);
    })
    .catch(() => {
      list.innerHTML = '<div class="empty-state compact"><i class="bi bi-exclamation-triangle"></i><h3>Não foi possível carregar o histórico.</h3><p>Tente atualizar a página.</p></div>';
    });
}

function renderHistoryList(items) {
  const list = document.getElementById("history-list");
  const detail = document.getElementById("history-detail");
  if (!list || !detail) return;

  if (!items.length) {
    list.innerHTML = '<div class="empty-state compact"><i class="bi bi-clock-history"></i><h3>Sem histórico ainda.</h3><p>Envie uma pergunta no chat para criar a primeira interação.</p></div>';
    detail.innerHTML = '<div class="empty-state compact"><i class="bi bi-chat-square-text"></i><h3>Nenhuma resposta selecionada.</h3></div>';
    return;
  }

  list.innerHTML = "";
  items.forEach((item, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "history-item";
    button.dataset.historyId = interactionId(item, index);

    const question = document.createElement("div");
    question.className = "history-question";
    question.textContent = compactQuestion(item.question);

    const filters = item.filters || {};
    const meta = document.createElement("div");
    meta.className = "history-meta";
    [
      formatDateTime(item.created_at || item.ts),
      filters.question_category || item.category || "sem categoria",
      filters.company && filters.company !== "null" ? filters.company : "",
      filters.year_start || filters.year || ""
    ].filter(Boolean).forEach((value) => {
      const span = document.createElement("span");
      span.textContent = value;
      meta.appendChild(span);
    });

    button.appendChild(question);
    button.appendChild(meta);
    button.addEventListener("click", () => {
      document.querySelectorAll(".history-item").forEach((node) => node.classList.remove("active"));
      button.classList.add("active");
      renderHistoryDetail(item);
    });
    list.appendChild(button);
  });

  const first = list.querySelector(".history-item");
  if (first) first.click();
}

function renderHistoryDetail(item) {
  const detail = document.getElementById("history-detail");
  if (!detail) return;
  detail.innerHTML = "";

  const title = document.createElement("h3");
  title.textContent = compactQuestion(item.question);
  detail.appendChild(title);

  appendHistorySection(detail, "Pergunta completa", item.question || "");

  const answerSection = document.createElement("div");
  answerSection.className = "history-detail-section";
  const answerLabel = document.createElement("div");
  answerLabel.className = "history-detail-label";
  answerLabel.textContent = "Resposta";
  const answerContent = document.createElement("div");
  answerContent.className = "msg-content";
  appendContent(answerContent, item.answer || "", item.sources || []);
  appendSources(answerContent, item.sources || []);
  answerSection.appendChild(answerLabel);
  answerSection.appendChild(answerContent);
  detail.appendChild(answerSection);

  renderHistoryMetrics(detail, item.metrics || {});
}

function appendHistorySection(parent, label, text) {
  const section = document.createElement("div");
  section.className = "history-detail-section";
  const title = document.createElement("div");
  title.className = "history-detail-label";
  title.textContent = label;
  const content = document.createElement("p");
  content.textContent = text;
  section.appendChild(title);
  section.appendChild(content);
  parent.appendChild(section);
}

function renderHistoryMetrics(parent, metrics) {
  const keys = [
    "retrieved_contexts",
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "latency_ms",
    "retrieval_backend"
  ].filter((key) => metrics[key] !== undefined && metrics[key] !== null);
  if (!keys.length) return;

  const section = document.createElement("div");
  section.className = "history-detail-section";
  const label = document.createElement("div");
  label.className = "history-detail-label";
  label.textContent = "Métricas";
  const grid = document.createElement("div");
  grid.className = "metric-grid";
  keys.forEach((key) => {
    const pill = document.createElement("div");
    pill.className = "metric-pill";
    const name = document.createElement("span");
    name.textContent = key;
    const value = document.createElement("strong");
    value.textContent = String(metrics[key]);
    pill.appendChild(name);
    pill.appendChild(value);
    grid.appendChild(pill);
  });
  section.appendChild(label);
  section.appendChild(grid);
  parent.appendChild(section);
}

document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("message-input");
  if (input) {
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
      }
    });
  }

  document.querySelectorAll(".quick-question").forEach((button) => {
    button.addEventListener("click", () => {
      input.value = button.textContent;
      input.focus();
    });
  });

  setupWorkspaceTabs();
  setupDashboardFilters();
  setupGeneratedCharts();
  document.getElementById("refresh-history-btn")?.addEventListener("click", loadHistoryData);
  loadDashboardData();

  addMessage(
    "Olá. Faça uma pergunta contábil ou financeira sobre as DREs, e eu respondo com fontes clicáveis sempre que houver documentos vinculados.",
    false
  );
});
