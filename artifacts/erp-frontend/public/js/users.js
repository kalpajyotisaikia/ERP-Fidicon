let allUsers = [];
let editingId = null;
let modal = null;

document.addEventListener('DOMContentLoaded', async () => {
  const user = requireAuth();
  if (!user) return;
  if (user.role !== 'admin') { window.location.href = '/index.html'; return; }
  initSidebar();
  modal = new bootstrap.Modal(document.getElementById('userModal'));
  await loadUsers();
  document.getElementById('btnAdd').addEventListener('click', () => openModal());
  document.getElementById('userForm').addEventListener('submit', saveUser);
});

async function loadUsers() {
  const tbody = document.getElementById('usersTbody');
  showLoading(tbody, 5);
  try {
    allUsers = await apiFetch('/users');
    renderTable(allUsers);
  } catch (err) {
    showToast('Failed to load team: ' + err.message, 'error');
    showEmpty(tbody, 'Failed to load team', 5);
  }
}

function renderTable(users) {
  const tbody = document.getElementById('usersTbody');
  if (!users.length) { showEmpty(tbody, 'No team members found', 5); return; }
  const me = getCurrentUser();
  tbody.innerHTML = users.map(u => `
    <tr>
      <td>
        <div class="d-flex align-items-center gap-2">
          <div class="user-avatar" style="width:32px;height:32px;font-size:13px;">${escHtml(u.name.charAt(0))}</div>
          <div>
            <div class="fw-medium">${escHtml(u.name)}</div>
          </div>
        </div>
      </td>
      <td>${escHtml(u.email)}</td>
      <td>${statusBadge(u.role)}</td>
      <td>${formatDate(u.created_at)}</td>
      <td>
        <button class="btn-icon" onclick="openModal(${u.id})" title="Edit"><i class="bi bi-pencil"></i></button>
        ${me && u.id !== me.id ? `<button class="btn-icon danger" onclick="deleteUser(${u.id}, '${escHtml(u.name)}')" title="Remove"><i class="bi bi-trash"></i></button>` : ''}
      </td>
    </tr>
  `).join('');
}

function openModal(id = null) {
  editingId = id;
  const form = document.getElementById('userForm');
  form.reset();
  document.getElementById('modalTitle').textContent = id ? 'Edit Team Member' : 'Add Team Member';
  const pwRow = document.getElementById('passwordRow');
  const pwInput = document.getElementById('formPassword');
  if (id) {
    pwRow.style.display = 'none';
    pwInput.required = false;
    const u = allUsers.find(x => x.id === id);
    if (!u) return;
    document.getElementById('formName').value = u.name || '';
    document.getElementById('formEmail').value = u.email || '';
    document.getElementById('formRole').value = u.role || 'sales_rep';
  } else {
    pwRow.style.display = '';
    pwInput.required = true;
  }
  modal.show();
}

async function saveUser(e) {
  e.preventDefault();
  const btn = document.getElementById('saveBtn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Saving...';
  try {
    const body = {
      name: document.getElementById('formName').value.trim(),
      email: document.getElementById('formEmail').value.trim(),
      role: document.getElementById('formRole').value,
    };
    if (!editingId) {
      body.password = document.getElementById('formPassword').value;
      await apiFetch('/users', { method: 'POST', body: JSON.stringify(body) });
      showToast('Team member added');
    } else {
      await apiFetch(`/users/${editingId}`, { method: 'PUT', body: JSON.stringify(body) });
      showToast('Team member updated');
    }
    modal.hide();
    await loadUsers();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = 'Save';
  }
}

async function deleteUser(id, name) {
  if (!confirm(`Remove "${name}" from the team?`)) return;
  try {
    await apiFetch(`/users/${id}`, { method: 'DELETE' });
    showToast('Team member removed');
    await loadUsers();
  } catch (err) {
    showToast(err.message, 'error');
  }
}
