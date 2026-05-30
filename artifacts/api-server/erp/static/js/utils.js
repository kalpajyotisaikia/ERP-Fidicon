const API_BASE = '/api';

function getCurrentUser() {
  try { return JSON.parse(localStorage.getItem('erp_user')); } catch { return null; }
}

function getToken() {
  return localStorage.getItem('erp_token');
}

function requireAuth() {
  if (!getToken()) { window.location.href = '/login.html'; return null; }
  return getCurrentUser();
}

function logout() {
  localStorage.removeItem('erp_token');
  localStorage.removeItem('erp_user');
  window.location.href = '/login.html';
}

async function apiFetch(path, options = {}) {
  const token = getToken();
  const resp = await fetch(API_BASE + path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  if (resp.status === 401) { logout(); return null; }
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: 'Request failed' }));
    throw new Error(err.detail || 'Request failed');
  }
  const ct = resp.headers.get('content-type') || '';
  if (ct.includes('application/json')) return resp.json();
  return null;
}

function initSidebar() {
  const user = getCurrentUser();
  if (!user) return;
  const avatar = document.getElementById('sidebarAvatar');
  const name = document.getElementById('sidebarName');
  const role = document.getElementById('sidebarRole');
  if (avatar) avatar.textContent = user.name.charAt(0).toUpperCase();
  if (name) name.textContent = user.name;
  if (role) role.textContent = user.role === 'admin' ? 'Administrator' : 'Sales Rep';

  const usersLink = document.getElementById('navUsers');
  if (usersLink && user.role !== 'admin') usersLink.style.display = 'none';

  const page = window.location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.sidebar-nav li a').forEach(a => {
    const href = a.getAttribute('href').split('/').pop();
    if (href === page || (page === '' && href === 'index.html')) a.classList.add('active');
  });
}

function formatCurrency(amount) {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(amount);
}

function formatDate(d) {
  if (!d) return '-';
  return new Date(d).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
}

function statusBadge(status) {
  const label = status.replace('_', ' ');
  return `<span class="badge-status badge-${status}">${label}</span>`;
}

let _toastContainer = null;
function showToast(message, type = 'success') {
  if (!_toastContainer) {
    _toastContainer = document.createElement('div');
    _toastContainer.className = 'toast-container-custom';
    document.body.appendChild(_toastContainer);
  }
  const el = document.createElement('div');
  el.className = `alert alert-${type === 'error' ? 'danger' : 'success'} alert-dismissible fade show mb-0`;
  el.style.cssText = 'min-width:260px;font-size:13px;box-shadow:0 4px 16px rgba(0,0,0,0.15);';
  el.innerHTML = `${message}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
  _toastContainer.appendChild(el);
  setTimeout(() => { try { el.remove(); } catch {} }, 4000);
}

function showLoading(tbody, cols = 6) {
  tbody.innerHTML = `<tr class="loading-row"><td colspan="${cols}"><div class="spinner-border spinner-border-sm me-2" role="status"></div>Loading...</td></tr>`;
}

function showEmpty(tbody, msg = 'No records found', cols = 6) {
  tbody.innerHTML = `<tr><td colspan="${cols}"><div class="empty-state"><i class="bi bi-inbox"></i><p>${msg}</p></div></td></tr>`;
}

function escHtml(str) {
  if (!str) return '';
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
