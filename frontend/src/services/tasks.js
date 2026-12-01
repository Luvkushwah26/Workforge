import api from "./api";

export async function bulkCreateTasks(tasks) {
  return (await api.post("/tasks/bulk", { tasks })).data;
}

export async function pagedTasks(filters = {}) {
  const params = Object.fromEntries(Object.entries(filters).filter(([, value]) => value !== "" && value != null));
  const response = await api.get("/tasks/", { params });
  return { items: response.data, total: Number(response.headers["x-total-count"] || response.data.length) };
}

// `filters` is a plain object like { project_id, status_filter, priority, search }.
// Only defined values are sent, so callers don't need to worry about
// stripping out empty strings themselves.
export async function listTasks(filters = {}) {
  const params = Object.fromEntries(
    Object.entries(filters).filter(([, value]) => value !== "" && value != null)
  );
  const { data } = await api.get("/tasks/", { params });
  return data;
}

export async function getTask(id) {
  const { data } = await api.get(`/tasks/${id}`);
  return data;
}

export async function createTask(payload) {
  const { data } = await api.post("/tasks/", payload);
  return data;
}

export async function updateTask(id, payload) {
  const { data } = await api.put(`/tasks/${id}`, payload);
  return data;
}

export async function deleteTask(id) {
  await api.delete(`/tasks/${id}`);
}

export async function listComments(taskId, params = {}) {
  const { data } = await api.get(`/tasks/${taskId}/comments`, { params });
  return data;
}

export async function addComment(taskId, content) {
  const { data } = await api.post(`/tasks/${taskId}/comments`, { content });
  return data;
}

export async function listAttachments(taskId, params = {}) {
  const { data } = await api.get(`/tasks/${taskId}/attachments`, { params });
  return data;
}

export async function uploadAttachment(taskId, file) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await api.post(`/tasks/${taskId}/attachments`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function downloadAttachment(attachmentId, filename) {
  const response = await api.get(`/attachments/${attachmentId}/download`, {
    responseType: "blob",
  });
  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

export async function deleteAttachment(id) {
  await api.delete(`/attachments/${id}`);
}
