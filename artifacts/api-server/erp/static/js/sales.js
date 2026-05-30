let allSales = [];
let allCustomers = [];
let allReps = [];
let editingId = null;
let modal = null;

document.addEventListener('DOMContentLoaded', async () => {
  if (!requireAuth()) return;
  initSidebar();
  modal = new bootstrap.Modal(document.getElementById('saleModal'));
  await Promise.all([loadCustomerOptions(), loadRepOptions()]);
  await loadSales();

  document.getElementById('statusFilter').addEventListener('change', filterTable);
  document.getElementById('repFilter').addEventListener('change', filterTable);
  document.getElementById('btnAdd').addEventListener('click', () => openModal());
  document.getElementById('saleForm').addEventListener('submit', saveSale);
});

async function loadSales() {
  const tbody = document.getElementById('salesTbody');
  showLoading(tbody, 7);
  try {
    allSales = await apiFetch('/sales');
    renderTable(allSales);
  } catch (err) {
    showToast('Failed to load sales: ' + err.message, 'error');
    showEmpty(tbody, 'Failed to load sales', 7);
  }
}

async function loadCustomerOptions() {
  try {
    allCustomers = await apiFetch('/customers');
    const sel = document.getElementById('formCustomer');
    allCustomers.forEach(c => {
      sel.innerHTML += `<option value="${c.id}">${escHtml(c.name)}${c.company ? ' — ' + escHtml(c.company) : ''}</option>`;
    });
  } catch {}
}

async function loadRepOptions() {
  try {
    allReps = await apiFetch('/users');
    const sel = document.getElementById('formRep');
    const filterSel = document.getElementById('repFilter');
    allReps.forEach(r => {
      sel.innerHTML += `<option value="${r.id}">${escHtml(r.name)}</option>`;
      filterSel.innerHTML += `<option value="${r.id}">${escHtml(r.name)}</option>`;
    });
    const user = getCurrentUser();
    if (user && sel.querySelector(`option[value="${user.id}"]`)) {
      sel.value = user.id;
    }
  } catch {}
}

function filterTable() {
  const status = document.getElementById('statusFilter').value;
  const rep = document.getElementById('repFilter').value;
  const filtered = allSales.filter(s => {
    const matchStatus = !status || s.status === status;
    const matchRep = !rep || String(s.sales_rep_id) === rep;
    return matchStatus && matchRep;
  });
  renderTable(filtered);
}

function renderTable(sales) {
  const tbody = document.getElementById('salesTbody');
  if (!sales.length) { showEmpty(tbody, 'No sales records found', 7); return; }
  const totalWon = sales.filter(s => s.status === 'won').reduce((sum, s) => sum + s.amount, 0);
  const totalAll = sales.reduce((sum, s) => sum + s.amount, 0);
  document.getElementById('summaryWon').textContent = formatCurrency(totalWon);
  document.getElementById('summaryTotal').textContent = formatCurrency(totalAll);
  document.getElementById('summaryCount').textContent = sales.length;

  tbody.innerHTML = sales.map(s => `
    <tr>
      <td class="fw-medium">${escHtml(s.description || 'Deal #' + s.id)}</td>
      <td>${escHtml(s.customer_name || '-')}<br><small class="text-muted">${escHtml(s.customer_company || '')}</small></td>
      <td>${escHtml(s.sales_rep_name || '-')}</td>
      <td class="fw-semibold">${formatCurrency(s.amount)}</td>
      <td>${statusBadge(s.status)}</td>
      <td>${formatDate(s.sale_date)}</td>
      <td>
        <button class="btn-icon" onclick="openModal(${s.id})" title="Edit"><i class="bi bi-pencil"></i></button>
        <button class="btn-icon danger" onclick="deleteSale(${s.id})" title="Delete"><i class="bi bi-trash"></i></button>
      </td>
    </tr>
  `).join('');
}

function openModal(id = null) {
  editingId = id;
  const form = document.getElementById('saleForm');
  form.reset();
  document.getElementById('modalTitle').textContent = id ? 'Edit Sale' : 'Add Sale';

  const user = getCurrentUser();
  if (!id && user) {
    const repSel = document.getElementById('formRep');
    if (repSel.querySelector(`option[value="${user.id}"]`)) repSel.value = user.id;
  }

  if (id) {
    const s = allSales.find(x => x.id === id);
    if (!s) return;
    document.getElementById('formDescription').value = s.description || '';
    document.getElementById('formCustomer').value = s.customer_id;
    document.getElementById('formRep').value = s.sales_rep_id;
    document.getElementById('formAmount').value = s.amount;
    document.getElementById('formStatus').value = s.status;
    if (s.sale_date) {
      document.getElementById('formDate').value = s.sale_date.split('T')[0];
    }
  }
  modal.show();
}

async function saveSale(e) {
  e.preventDefault();
  const btn = document.getElementById('saveBtn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Saving...';
  try {
    const dateVal = document.getElementById('formDate').value;
    const body = {
      description: document.getElementById('formDescription').value.trim() || null,
      customer_id: parseInt(document.getElementById('formCustomer').value),
      sales_rep_id: parseInt(document.getElementById('formRep').value),
      amount: parseFloat(document.getElementById('formAmount').value),
      status: document.getElementById('formStatus').value,
      sale_date: dateVal ? new Date(dateVal).toISOString() : null,
    };
    if (editingId) {
      await apiFetch(`/sales/${editingId}`, { method: 'PUT', body: JSON.stringify(body) });
      showToast('Sale updated');
    } else {
      await apiFetch('/sales', { method: 'POST', body: JSON.stringify(body) });
      showToast('Sale added');
    }
    modal.hide();
    await loadSales();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = 'Save';
  }
}

async function deleteSale(id) {
  if (!confirm('Delete this sale record? This cannot be undone.')) return;
  try {
    await apiFetch(`/sales/${id}`, { method: 'DELETE' });
    showToast('Sale deleted');
    await loadSales();
  } catch (err) {
    showToast(err.message, 'error');
  }
}
