let allCustomers = [];
let allReps = [];
let editingId = null;
let modal = null;

document.addEventListener('DOMContentLoaded', async () => {
  if (!requireAuth()) return;
  initSidebar();
  modal = new bootstrap.Modal(document.getElementById('customerModal'));
  await Promise.all([loadCustomers(), loadReps()]);

  document.getElementById('searchInput').addEventListener('input', filterTable);
  document.getElementById('statusFilter').addEventListener('change', filterTable);
  document.getElementById('repFilter').addEventListener('change', filterTable);
  document.getElementById('btnAdd').addEventListener('click', () => openModal());
  document.getElementById('customerForm').addEventListener('submit', saveCustomer);
});

async function loadCustomers() {
  const tbody = document.getElementById('customersTbody');
  showLoading(tbody, 7);
  try {
    allCustomers = await apiFetch('/customers');
    renderTable(allCustomers);
  } catch (err) {
    showToast('Failed to load customers: ' + err.message, 'error');
    showEmpty(tbody, 'Failed to load customers', 7);
  }
}

async function loadReps() {
  try {
    allReps = await apiFetch('/users');
    const repSel = document.getElementById('repFilter');
    const formRepSel = document.getElementById('formAssignedTo');
    allReps.forEach(r => {
      repSel.innerHTML += `<option value="${r.id}">${escHtml(r.name)}</option>`;
      formRepSel.innerHTML += `<option value="${r.id}">${escHtml(r.name)}</option>`;
    });
  } catch {}
}

function filterTable() {
  const search = document.getElementById('searchInput').value.toLowerCase();
  const status = document.getElementById('statusFilter').value;
  const rep = document.getElementById('repFilter').value;
  const filtered = allCustomers.filter(c => {
    const matchSearch = !search || c.name.toLowerCase().includes(search) ||
      (c.company || '').toLowerCase().includes(search) ||
      (c.email || '').toLowerCase().includes(search);
    const matchStatus = !status || c.status === status;
    const matchRep = !rep || String(c.assigned_to) === rep;
    return matchSearch && matchStatus && matchRep;
  });
  renderTable(filtered);
}

function renderTable(customers) {
  const tbody = document.getElementById('customersTbody');
  if (!customers.length) { showEmpty(tbody, 'No customers found', 7); return; }
  tbody.innerHTML = customers.map(c => `
    <tr>
      <td class="fw-medium">${escHtml(c.name)}</td>
      <td>${escHtml(c.company || '-')}</td>
      <td>${escHtml(c.email || '-')}</td>
      <td>${escHtml(c.phone || '-')}</td>
      <td>${c.assigned_rep_name ? `<span class="badge bg-light text-dark border">${escHtml(c.assigned_rep_name)}</span>` : '<span class="text-muted">Unassigned</span>'}</td>
      <td>${statusBadge(c.status)}</td>
      <td>
        <button class="btn-icon" onclick="openModal(${c.id})" title="Edit"><i class="bi bi-pencil"></i></button>
        <button class="btn-icon danger" onclick="deleteCustomer(${c.id}, '${escHtml(c.name)}')" title="Delete"><i class="bi bi-trash"></i></button>
      </td>
    </tr>
  `).join('');
}

function openModal(id = null) {
  editingId = id;
  const form = document.getElementById('customerForm');
  form.reset();
  document.getElementById('modalTitle').textContent = id ? 'Edit Customer' : 'Add Customer';
  if (id) {
    const c = allCustomers.find(x => x.id === id);
    if (!c) return;
    document.getElementById('formName').value = c.name || '';
    document.getElementById('formEmail').value = c.email || '';
    document.getElementById('formPhone').value = c.phone || '';
    document.getElementById('formCompany').value = c.company || '';
    document.getElementById('formAddress').value = c.address || '';
    document.getElementById('formStatus').value = c.status || 'active';
    document.getElementById('formAssignedTo').value = c.assigned_to || '';
    document.getElementById('formNotes').value = c.notes || '';
  }
  modal.show();
}

async function saveCustomer(e) {
  e.preventDefault();
  const btn = document.getElementById('saveBtn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Saving...';
  try {
    const body = {
      name: document.getElementById('formName').value.trim(),
      email: document.getElementById('formEmail').value.trim() || null,
      phone: document.getElementById('formPhone').value.trim() || null,
      company: document.getElementById('formCompany').value.trim() || null,
      address: document.getElementById('formAddress').value.trim() || null,
      status: document.getElementById('formStatus').value,
      assigned_to: document.getElementById('formAssignedTo').value ? parseInt(document.getElementById('formAssignedTo').value) : null,
      notes: document.getElementById('formNotes').value.trim() || null,
    };
    if (editingId) {
      await apiFetch(`/customers/${editingId}`, { method: 'PUT', body: JSON.stringify(body) });
      showToast('Customer updated');
    } else {
      await apiFetch('/customers', { method: 'POST', body: JSON.stringify(body) });
      showToast('Customer added');
    }
    modal.hide();
    await loadCustomers();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = 'Save';
  }
}

async function deleteCustomer(id, name) {
  if (!confirm(`Delete customer "${name}"? This cannot be undone.`)) return;
  try {
    await apiFetch(`/customers/${id}`, { method: 'DELETE' });
    showToast('Customer deleted');
    await loadCustomers();
  } catch (err) {
    showToast(err.message, 'error');
  }
}
