document.addEventListener('DOMContentLoaded', async () => {
  if (!requireAuth()) return;
  initSidebar();

  try {
    const [stats, recent] = await Promise.all([
      apiFetch('/dashboard/stats'),
      apiFetch('/dashboard/recent-sales'),
    ]);

    document.getElementById('statRevenue').textContent = formatCurrency(stats.total_revenue);
    document.getElementById('statCustomers').textContent = stats.total_customers;
    document.getElementById('statDeals').textContent = stats.total_sales;
    document.getElementById('statWon').textContent = stats.won_count;
    document.getElementById('statPending').textContent = stats.pending_count;

    renderPipelineChart(stats);
    renderRepTable(stats.sales_by_rep);
    renderRecentSales(recent);
  } catch (err) {
    showToast('Failed to load dashboard: ' + err.message, 'error');
  }
});

function renderPipelineChart(stats) {
  const ctx = document.getElementById('pipelineChart');
  if (!ctx) return;
  new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Won', 'In Progress', 'Pending', 'Lost'],
      datasets: [{
        data: [stats.won_count, stats.in_progress_count, stats.pending_count, stats.lost_count],
        backgroundColor: ['#16a34a', '#9333ea', '#d97706', '#dc2626'],
        borderWidth: 2,
        borderColor: '#fff',
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'bottom', labels: { font: { size: 12 }, padding: 16 } },
      },
      cutout: '65%',
    },
  });
}

function renderRepTable(reps) {
  const el = document.getElementById('repList');
  if (!el) return;
  if (!reps || reps.length === 0) {
    el.innerHTML = '<p class="text-muted small">No data</p>';
    return;
  }
  const sorted = [...reps].sort((a, b) => b.total - a.total);
  el.innerHTML = sorted.map(r => `
    <div class="rep-row">
      <div>
        <div class="rep-name">${escHtml(r.name)}</div>
        <div class="rep-meta">${r.deals} deal${r.deals !== 1 ? 's' : ''}</div>
      </div>
      <div class="rep-amount">${formatCurrency(r.total)}</div>
    </div>
  `).join('');
}

function renderRecentSales(sales) {
  const tbody = document.getElementById('recentSalesTbody');
  if (!tbody) return;
  if (!sales || sales.length === 0) {
    showEmpty(tbody, 'No sales yet', 5);
    return;
  }
  tbody.innerHTML = sales.map(s => `
    <tr>
      <td><a href="/sales.html" class="text-decoration-none fw-medium">${escHtml(s.description || '-')}</a></td>
      <td>${escHtml(s.customer_name || '-')}</td>
      <td>${escHtml(s.sales_rep_name || '-')}</td>
      <td>${formatCurrency(s.amount)}</td>
      <td>${statusBadge(s.status)}</td>
    </tr>
  `).join('');
}
