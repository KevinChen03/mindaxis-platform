const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    ...options,
    headers: {
      Accept: "application/json",
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(options.headers || {})
    }
  });

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = typeof data === "object" ? data.detail || data.error : data;
    throw new Error(message || `HTTP ${response.status}`);
  }
  if (data && typeof data === "object" && data.ok === false && data.error) {
    throw new Error(data.error);
  }
  return data;
}

export function getSession() {
  return request("/api/session");
}

export function getDashboard() {
  return request("/api/dashboard");
}

export function getDoctors() {
  return request("/api/doctors");
}

export function getPatientFile(patientId) {
  return request(`/api/patient_file/${patientId}`);
}

export function getReport(reportId) {
  return request(`/api/report/${reportId}`);
}

export function getAssessment() {
  return request("/api/assessment");
}

export function recommendAssessment(formData) {
  return submitForm("/api/assessment/recommend", formData);
}

export function submitAssessment(formData) {
  return submitForm("/api/assessment/submit", formData);
}

export function getCopilotContext() {
  return request("/api/copilot/context");
}

export function queryCopilot(formData) {
  return submitForm("/api/copilot/query", formData);
}

export function getCases() {
  return request("/api/cases");
}

export function createCase(formData) {
  return submitForm("/api/cases/create", formData);
}

export function getCase(caseId) {
  return request(`/api/case/${caseId}`);
}

export function updateCase(caseId, formData) {
  return submitForm(`/api/case/${caseId}/update`, formData);
}

export function addCaseGoal(caseId, formData) {
  return submitForm(`/api/case/${caseId}/goal`, formData);
}

export function updateCaseGoal(caseId, goalId, formData) {
  return submitForm(`/api/case/${caseId}/goal/${goalId}/update`, formData);
}

export function addCaseSession(caseId, formData) {
  return submitForm(`/api/case/${caseId}/session`, formData);
}

export function fileCaseAssessment(caseId, formData) {
  return submitForm(`/api/case/${caseId}/assessment/file`, formData);
}

export function unfileCaseAssessment(caseId, formData) {
  return submitForm(`/api/case/${caseId}/assessment/unfile`, formData);
}

export function createCaseRequest(caseId, formData) {
  return submitForm(`/api/case/${caseId}/request`, formData);
}

export function cancelCaseRequest(caseId, reqId, formData) {
  return submitForm(`/api/case/${caseId}/request/${reqId}/cancel`, formData);
}

export function pinCaseKnowledge(caseId, formData) {
  return submitForm(`/api/case/${caseId}/knowledge/pin`, formData);
}

export function unpinCaseKnowledge(caseId, formData) {
  return submitForm(`/api/case/${caseId}/knowledge/unpin`, formData);
}

export function getKnowledgeBase({ articleId = "", search = "", category = "", source = "" } = {}) {
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (category) params.set("category", category);
  if (source) params.set("source", source);
  const route = articleId ? `/api/knowledge_base/view/${articleId}` : "/api/knowledge_base";
  const query = params.toString();
  return request(query ? `${route}?${query}` : route);
}

export function getAcademy({ articleId = "", search = "", category = "", author = "", followed = false } = {}) {
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (category) params.set("category", category);
  if (author) params.set("author", author);
  if (followed) params.set("followed", "true");
  const route = articleId ? `/api/academy/view/${articleId}` : "/api/academy";
  const query = params.toString();
  return request(query ? `${route}?${query}` : route);
}

export function getAdminAcademy({ articleId = "", search = "", category = "", author = "" } = {}) {
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (category) params.set("category", category);
  if (author) params.set("author", author);
  const route = articleId ? `/api/admin/academy/view/${articleId}` : "/api/admin/academy";
  const query = params.toString();
  return request(query ? `${route}?${query}` : route);
}

export function submitForm(path, formData) {
  return request(path, {
    method: "POST",
    body: formData
  });
}

export function login(formData) {
  return submitForm("/api/login", formData);
}

export function register(formData) {
  return submitForm("/api/register", formData);
}

export function logout() {
  return request("/api/logout", { method: "POST" });
}
