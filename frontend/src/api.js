// All talking to the FastAPI backend happens here (Moazzam's area).
export const API_URL = (import.meta.env?.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const TOKEN_KEY = 'lf-token';

export const getToken = () => { try { return localStorage.getItem(TOKEN_KEY); } catch { return null; } };
export const setToken = (t) => { try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY); } catch { /* ignore */ } };

export class ApiError extends Error {
  constructor(status, message, detail) { super(message); this.status = status; this.detail = detail; }
}

// FastAPI errors: {detail: "text"} or {detail: [{loc, msg}]} for validation.
function messageFrom(detail, fallback) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((d) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ');
  return fallback;
}

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn; };

export async function request(path, { method = 'GET', body, form, params, auth = true } = {}) {
  const url = new URL(API_URL + path);
  if (params) Object.entries(params).forEach(([k, v]) => { if (v !== '' && v != null) url.searchParams.set(k, v); });
  const headers = {};
  const token = getToken();
  if (auth && token) headers.Authorization = `Bearer ${token}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers['Content-Type'] = 'application/json'; payload = JSON.stringify(body); }
  let res;
  try { res = await fetch(url, { method, headers, body: payload }); }
  catch { throw new ApiError(0, 'Cannot reach the server. Is the backend running?'); }
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch { /* no body */ }
  if (!res.ok) {
    if (res.status === 401 && auth && token) onUnauthorized();
    throw new ApiError(res.status, messageFrom(data?.detail, `Request failed (${res.status})`), data?.detail);
  }
  return data;
}

export const api = {
  register: (b) => request('/auth/register', { method: 'POST', body: b, auth: false }),
  login: (username, password) => request('/auth/login', { method: 'POST', form: new URLSearchParams({ username, password }), auth: false }),
  me: () => request('/auth/me'),
  uploadRules: () => request('/upload-rules'),

  reports: (params) => request('/reports', { params }),
  report: (id) => request(`/reports/${id}`),
  createReport: (b) => request('/reports', { method: 'POST', body: b }),
  updateReport: (id, b) => request(`/reports/${id}`, { method: 'PATCH', body: b }),
  setStatus: (id, status, note) => request(`/reports/${id}/status`, { method: 'PATCH', body: { status, note } }),
  history: (id) => request(`/reports/${id}/history`),
  deleteReport: (id) => request(`/reports/${id}`, { method: 'DELETE' }),
  deleteImage: (id, imageId) => request(`/reports/${id}/images/${imageId}`, { method: 'DELETE' }),

  createClaim: (id, b) => request(`/reports/${id}/claims`, { method: 'POST', body: b }),
  myClaims: (params) => request('/claims/mine', { params }),
  claim: (id) => request(`/claims/${id}`),

  notifications: (params) => request('/notifications', { params }),
  markRead: (id) => request(`/notifications/${id}/read`, { method: 'PATCH' }),
  markAllRead: () => request('/notifications/read-all', { method: 'POST' }),

  feedbackRules: () => request('/feedback/rules'),
  feedbackEligible: () => request('/feedback/eligible'),
  feedbackMine: () => request('/feedback/mine'),
  giveFeedback: (claimId, b) => request(`/claims/${claimId}/feedback`, { method: 'POST', body: b }),
  editFeedback: (id, b) => request(`/feedback/${id}`, { method: 'PUT', body: b }),

  dashboard: () => request('/dashboard'),
  adminDashboard: () => request('/admin/dashboard'),
  adminClaims: (params) => request('/admin/claims', { params }),
  adminClaim: (id) => request(`/admin/claims/${id}`),
  decide: (id, decision, note) => request(`/admin/claims/${id}/decision`, { method: 'PATCH', body: { decision, note } }),
  adminUsers: (params) => request('/admin/users', { params }),
  setUserActive: (id, is_active, reason) => request(`/admin/users/${id}/status`, { method: 'PATCH', body: { is_active, reason } }),
  adminReports: (params) => request('/admin/reports', { params }),
  adminFeedback: (params) => request('/admin/feedback', { params }),
  reopenFeedback: (id) => request(`/admin/feedback/${id}/reopen`, { method: 'POST' }),
  adminActivity: (params) => request('/admin/activity', { params }),
};

// Upload with progress (fetch cannot report upload progress, XHR can).
export function uploadImage(reportId, file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${API_URL}/reports/${reportId}/images`);
    const t = getToken();
    if (t) xhr.setRequestHeader('Authorization', `Bearer ${t}`);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100)); };
    xhr.onload = () => {
      let data = null; try { data = JSON.parse(xhr.responseText); } catch { /* */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else reject(new ApiError(xhr.status, messageFrom(data?.detail, `Upload failed (${xhr.status})`)));
    };
    xhr.onerror = () => reject(new ApiError(0, 'Cannot reach the server.'));
    const fd = new FormData(); fd.append('file', file);
    xhr.send(fd);
  });
}

// Photos need the token, so <img src> cannot be used directly: fetch -> blob.
export async function fetchImageBlob(url) {
  const t = getToken();
  const res = await fetch(API_URL + url, { headers: t ? { Authorization: `Bearer ${t}` } : {} });
  if (!res.ok) throw new ApiError(res.status, 'Image unavailable');
  return res.blob();
}
