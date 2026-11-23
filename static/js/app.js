/**
 * Break-Even Analysis System - Frontend Application Logic
 * Handles interactive calculations, dynamic cost models, What-If scenarios,
 * responsive Chart.js visualization with Indian Rupee formatting, and PDF downloads.
 */

// Global State
let currentAnalysis = null;
let chartInstance = null;

// Helper: Format number as Indian Rupee string (Lakhs/Crores)
function formatINR(number, includeSymbol = true, decimals = 2) {
  if (number === null || number === undefined || isNaN(number)) {
    return includeSymbol ? '₹ 0.00' : '0.00';
  }
  const isNegative = number < 0;
  const numAbs = Math.abs(number);
  const parts = numAbs.toFixed(decimals).split('.');
  let integerPart = parts[0];
  const decimalPart = decimals > 0 ? '.' + parts[1] : '';

  if (integerPart.length > 3) {
    const last3 = integerPart.substring(integerPart.length - 3);
    let remaining = integerPart.substring(0, integerPart.length - 3);
    const groups = [];
    while (remaining.length > 2) {
      groups.unshift(remaining.substring(remaining.length - 2));
      remaining = remaining.substring(0, remaining.length - 2);
    }
    if (remaining.length > 0) {
      groups.unshift(remaining);
    }
    integerPart = groups.join(',') + ',' + last3;
  }

  const formatted = integerPart + decimalPart;
  if (includeSymbol) {
    return isNegative ? `-₹ ${formatted}` : `₹ ${formatted}`;
  }
  return isNegative ? `-${formatted}` : formatted;
}

// Helper: Show & dismiss error banner
function showError(msg) {
  const banner = document.getElementById('errorBanner');
  const msgEl = document.getElementById('errorMessage');
  msgEl.innerText = msg;
  banner.classList.remove('hidden');
  banner.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function dismissError() {
  document.getElementById('errorBanner').classList.add('hidden');
}

// Toggle Nonlinear field display based on cost model
function toggleCostModel() {
  const model = document.querySelector('input[name="costModel"]:checked').value;
  const nonlinearGroup = document.getElementById('nonlinearFieldGroup');
  if (model === 'nonlinear') {
    nonlinearGroup.classList.remove('hidden');
  } else {
    nonlinearGroup.classList.add('hidden');
  }
}

// Prefill Arun's Sample Data
function loadSampleData() {
  document.getElementById('businessName').value = 'Arun Handicrafts';
  document.getElementById('productName').value = 'Handmade Leather Bags';
  document.getElementById('fixedCost').value = '60000';
  document.getElementById('sellingPrice').value = '1200';
  document.getElementById('varCostA').value = '700';
  document.getElementById('varCostB').value = '0.02';
  document.getElementById('expectedQuantity').value = '150';
  document.getElementById('desiredProfit').value = '40000';

  // Set Linear by default
  const linearRadio = document.querySelector('input[name="costModel"][value="linear"]');
  if (linearRadio) {
    linearRadio.checked = true;
    toggleCostModel();
  }
  dismissError();
}

// Gather form inputs into a JSON payload
function getFormData() {
  const costModel = document.querySelector('input[name="costModel"]:checked').value;
  return {
    business_name: document.getElementById('businessName').value.trim(),
    product_name: document.getElementById('productName').value.trim(),
    cost_model: costModel,
    fixed_cost: parseFloat(document.getElementById('fixedCost').value) || 0,
    price: parseFloat(document.getElementById('sellingPrice').value) || 0,
    var_cost_a: parseFloat(document.getElementById('varCostA').value) || 0,
    var_cost_b: costModel === 'nonlinear' ? (parseFloat(document.getElementById('varCostB').value) || 0) : 0,
    expected_quantity: parseFloat(document.getElementById('expectedQuantity').value) || 0,
    desired_profit: parseFloat(document.getElementById('desiredProfit').value) || 0
  };
}

// Handle Primary Calculate Action
async function handleCalculate(event) {
  if (event) event.preventDefault();
  dismissError();

  const btnCalc = document.getElementById('btnCalculate');
  const payload = getFormData();

  // Basic client validation
  if (payload.price <= 0) {
    showError('Selling price per unit must be greater than zero.');
    return;
  }
  if (payload.price <= payload.var_cost_a && payload.cost_model === 'linear') {
    showError(`Selling price (${formatINR(payload.price)}) must be higher than variable cost (${formatINR(payload.var_cost_a)}) to cover costs.`);
    return;
  }

  btnCalc.disabled = true;
  btnCalc.innerText = 'Calculating...';

  try {
    const response = await fetch('/api/calculate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      showError(data.error || 'Calculation failed. Please verify your input parameters.');
      btnCalc.disabled = false;
      btnCalc.innerText = 'Calculate Break-Even & Financials';
      return;
    }

    currentAnalysis = data;
    renderResults(data);
    initWhatIfInputs(data);
    renderChart(data.chart_data);

    // Reveal results section
    const resultsWrapper = document.getElementById('resultsWrapper');
    resultsWrapper.classList.remove('hidden');
    resultsWrapper.scrollIntoView({ behavior: 'smooth', block: 'start' });

  } catch (err) {
    showError('Network error or server unavailable: ' + err.message);
  } finally {
    btnCalc.disabled = false;
    btnCalc.innerText = 'Calculate Break-Even & Financials';
  }
}

// Render Results on Page
function renderResults(data) {
  const res = data.results;
  const f = res.formatted;

  // 1. Status Banner
  const statusBadge = document.getElementById('statusBadge');
  const statusTitle = document.getElementById('statusTitle');
  const statusDesc = document.getElementById('statusDescription');

  statusBadge.className = 'status-indicator-badge ' + res.status.badge_class;
  statusBadge.innerText = res.status.code.replace('_', ' ');
  statusTitle.innerText = res.status.label;
  statusDesc.innerText = res.status.description;

  // 2. Primary 6 Metric Cards
  document.getElementById('resBreakEvenQ').innerText = f.break_even_quantity;
  document.getElementById('resBreakEvenTurnover').innerText = `Turnover: ${f.break_even_revenue}`;

  document.getElementById('resExpectedRev').innerText = f.expected_revenue;
  document.getElementById('resRevSub').innerText = `At ${f.expected_revenue ? data.inputs.formatted.expected_quantity : 'planned output'}`;

  document.getElementById('resExpectedVC').innerText = f.expected_variable_cost;
  document.getElementById('resExpectedTC').innerText = f.expected_total_cost;

  // Profit / Loss with color styling
  const profitEl = document.getElementById('resExpectedProfit');
  profitEl.innerText = f.expected_profit_loss;
  if (res.expected_profit_loss > 1) {
    profitEl.className = 'metric-value text-green';
  } else if (res.expected_profit_loss < -1) {
    profitEl.className = 'metric-value text-red';
  } else {
    profitEl.className = 'metric-value text-slate';
  }
  document.getElementById('resProfitMargin').innerText = `Margin of safety: ${f.margin_of_safety_units}`;

  document.getElementById('resDesiredProfitQ').innerText = f.required_quantity_desired_profit;
  document.getElementById('resDesiredProfitSub').innerText = `Target: ${data.inputs.formatted.desired_profit}`;

  // 3. Secondary Indicators Strip
  document.getElementById('resUnitCM').innerText = f.unit_contribution_margin;
  document.getElementById('resCMRatio').innerText = f.cm_ratio;
  document.getElementById('resSafetyUnits').innerText = f.margin_of_safety_units;
  document.getElementById('resSafetyPercent').innerText = f.margin_of_safety_percent;

  // 4. Newton-Raphson Iteration Tables
  renderNewtonRaphsonTable('nrBeTableBody', data.newton_raphson_break_even);

  const profitSection = document.getElementById('nrProfitSection');
  if (data.newton_raphson_desired_profit && data.newton_raphson_desired_profit.success) {
    profitSection.classList.remove('hidden');
    renderNewtonRaphsonTable('nrProfitTableBody', data.newton_raphson_desired_profit);
  } else {
    profitSection.classList.add('hidden');
  }
}

// Render Newton-Raphson Iteration History Table
function renderNewtonRaphsonTable(tbodyId, nrResult) {
  const tbody = document.getElementById(tbodyId);
  tbody.innerHTML = '';

  if (!nrResult || !nrResult.history) return;

  nrResult.history.forEach(row => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${row.iteration}</strong></td>
      <td>${row.Q_current.toLocaleString('en-IN', { maximumFractionDigits: 4 })}</td>
      <td>${formatINR(row.f_Q)}</td>
      <td>${row.df_Q.toLocaleString('en-IN', { maximumFractionDigits: 4 })}</td>
      <td><strong>${row.Q_next.toLocaleString('en-IN', { maximumFractionDigits: 4 })}</strong></td>
      <td>${row.error.toLocaleString('en-IN', { maximumFractionDigits: 4 })}</td>
    `;
    tbody.appendChild(tr);
  });
}

// Render Interactive Chart using Chart.js or Canvas Fallback
function renderChart(chartData) {
  const canvas = document.getElementById('breakEvenChart');
  if (!canvas) return;

  // If Chart.js is loaded
  if (typeof Chart !== 'undefined') {
    if (chartInstance) {
      chartInstance.destroy();
    }

    const ctx = canvas.getContext('2d');

    // Create datasets
    const datasets = [
      {
        label: 'Total Revenue R(Q)',
        data: chartData.labels.map((q, idx) => ({ x: q, y: chartData.revenue[idx] })),
        borderColor: '#059669',
        backgroundColor: 'rgba(5, 150, 105, 0.08)',
        borderWidth: 2.5,
        tension: 0.1,
        pointRadius: 0,
        fill: false
      },
      {
        label: 'Total Production Cost TC(Q)',
        data: chartData.labels.map((q, idx) => ({ x: q, y: chartData.total_cost[idx] })),
        borderColor: '#dc2626',
        backgroundColor: 'rgba(220, 38, 38, 0.08)',
        borderWidth: 2.5,
        tension: 0.1,
        pointRadius: 0,
        fill: false
      },
      {
        label: 'Fixed Cost F',
        data: chartData.labels.map((q, idx) => ({ x: q, y: chartData.fixed_cost[idx] })),
        borderColor: '#64748b',
        borderWidth: 1.5,
        borderDash: [5, 5],
        pointRadius: 0,
        fill: false
      },
      {
        label: 'Break-Even Point',
        data: [{ x: chartData.break_even_point.x, y: chartData.break_even_point.y }],
        borderColor: '#1e40af',
        backgroundColor: '#1e40af',
        pointRadius: 7,
        pointHoverRadius: 9,
        type: 'scatter',
        showLine: false
      }
    ];

    // If expected point exists, add marker
    if (chartData.expected_point && chartData.expected_point.x > 0) {
      datasets.push({
        label: 'Expected Production',
        data: [{ x: chartData.expected_point.x, y: chartData.expected_point.y }],
        borderColor: '#7c3aed',
        backgroundColor: '#7c3aed',
        pointRadius: 6,
        pointStyle: 'rectRot',
        pointHoverRadius: 8,
        type: 'scatter',
        showLine: false
      });
    }

    chartInstance = new Chart(ctx, {
      type: 'line',
      data: { datasets },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        interaction: {
          mode: 'nearest',
          intersect: false
        },
        plugins: {
          legend: {
            display: true,
            position: 'top',
            labels: {
              boxWidth: 14,
              font: { family: 'inherit', size: 12, weight: 'bold' }
            }
          },
          tooltip: {
            callbacks: {
              label: function(context) {
                const datasetLabel = context.dataset.label || '';
                const yVal = context.parsed.y;
                return `${datasetLabel}: ${formatINR(yVal)}`;
              },
              title: function(context) {
                const xVal = context[0].parsed.x;
                return `Production Quantity: ${xVal.toLocaleString('en-IN')} Units`;
              }
            }
          }
        },
        scales: {
          x: {
            type: 'linear',
            title: {
              display: true,
              text: 'Production Quantity (Units)',
              font: { weight: 'bold', size: 12 }
            },
            ticks: {
              callback: function(value) {
                return value.toLocaleString('en-IN');
              }
            },
            grid: { color: '#f1f5f9' }
          },
          y: {
            title: {
              display: true,
              text: 'Amount (₹)',
              font: { weight: 'bold', size: 12 }
            },
            ticks: {
              callback: function(value) {
                return formatINR(value, true, 0);
              }
            },
            grid: { color: '#f1f5f9' }
          }
        }
      }
    });

  } else {
    // Canvas standalone rendering fallback for offline/sandboxed conditions
    renderCanvasFallback(canvas, chartData);
  }
}

// Standalone Canvas fallback when Chart.js CDN is unavailable
function renderCanvasFallback(canvas, data) {
  const ctx = canvas.getContext('2d');
  const width = canvas.width = canvas.parentElement.clientWidth || 800;
  const height = canvas.height = 360;

  ctx.clearRect(0, 0, width, height);

  const padLeft = 90;
  const padRight = 30;
  const padTop = 30;
  const padBottom = 50;

  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const maxX = Math.max(...data.labels);
  const maxY = Math.max(...data.revenue, ...data.total_cost) * 1.15;

  function toX(val) { return padLeft + (val / maxX) * plotW; }
  function toY(val) { return padTop + plotH - (val / maxY) * plotH; }

  // Draw Grid & Axes
  ctx.strokeStyle = '#e2e8f0';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 5; i++) {
    const yVal = (maxY / 5) * i;
    const yPx = toY(yVal);
    ctx.beginPath();
    ctx.moveTo(padLeft, yPx);
    ctx.lineTo(padLeft + plotW, yPx);
    ctx.stroke();

    ctx.fillStyle = '#64748b';
    ctx.font = '11px sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(formatINR(yVal, true, 0), padLeft - 8, yPx + 4);
  }

  // Revenue Line
  ctx.strokeStyle = '#059669';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  data.labels.forEach((q, i) => {
    const x = toX(q);
    const y = toY(data.revenue[i]);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // Total Cost Line
  ctx.strokeStyle = '#dc2626';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  data.labels.forEach((q, i) => {
    const x = toX(q);
    const y = toY(data.total_cost[i]);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // Break-even Point Marker
  const beX = toX(data.break_even_point.x);
  const beY = toY(data.break_even_point.y);
  ctx.fillStyle = '#1e40af';
  ctx.beginPath();
  ctx.arc(beX, beY, 7, 0, Math.PI * 2);
  ctx.fill();

  // Callout text
  ctx.fillStyle = '#0f172a';
  ctx.font = 'bold 11px sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`Break-Even: ${data.break_even_point.formatted_x} (${data.break_even_point.formatted_y})`, beX + 10, beY - 8);

  // X Axis Label
  ctx.fillStyle = '#0f172a';
  ctx.font = 'bold 12px sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('Production Quantity (Units)', padLeft + plotW / 2, height - 12);
}

// Initialize What-If input fields with current calculated numbers
function initWhatIfInputs(data) {
  document.getElementById('whatifPrice').value = data.inputs.price;
  document.getElementById('whatifVarCost').value = data.inputs.var_cost_a;
  document.getElementById('whatifFixedCost').value = data.inputs.fixed_cost;
  document.getElementById('whatifComparison').classList.add('hidden');
}

// Reset What-If fields
function resetWhatIf() {
  if (currentAnalysis) {
    initWhatIfInputs(currentAnalysis);
  }
}

// Handle What-If Scenario Calculation
async function handleWhatIf(event) {
  if (event) event.preventDefault();
  if (!currentAnalysis) return;

  const btn = document.getElementById('btnWhatIf');
  btn.disabled = true;
  btn.innerText = 'Recalculating...';

  const modified = {
    price: parseFloat(document.getElementById('whatifPrice').value) || 0,
    var_cost_a: parseFloat(document.getElementById('whatifVarCost').value) || 0,
    fixed_cost: parseFloat(document.getElementById('whatifFixedCost').value) || 0
  };

  try {
    const response = await fetch('/api/whatif', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        baseline: currentAnalysis.inputs,
        modified: modified
      })
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      showError(data.error || 'What-If calculation failed.');
      btn.disabled = false;
      btn.innerText = 'Recalculate Scenario';
      return;
    }

    renderWhatIfComparison(data.comparison);

  } catch (err) {
    showError('Error in What-If calculation: ' + err.message);
  } finally {
    btn.disabled = false;
    btn.innerText = 'Recalculate Scenario';
  }
}

// Render What-If Comparison Cards with deltas
function renderWhatIfComparison(comp) {
  const compWrapper = document.getElementById('whatifComparison');
  compWrapper.classList.remove('hidden');

  // Helper to format deltas
  function setCard(idPrefix, item, isCurrency = false) {
    document.getElementById(`${idPrefix}Orig`).innerText = item.formatted_baseline;
    document.getElementById(`${idPrefix}New`).innerText = item.formatted_whatif;
    const deltaEl = document.getElementById(`${idPrefix}Delta`);

    const delta = item.delta;
    if (delta.diff === null) {
      deltaEl.innerText = 'N/A';
      deltaEl.className = 'comp-delta delta-neutral';
      return;
    }

    const diffStr = isCurrency ? formatINR(delta.diff) : `${delta.diff > 0 ? '+' : ''}${delta.diff.toFixed(2)} Units`;
    deltaEl.innerText = `${diffStr} (${delta.formatted_pct})`;

    if (delta.direction === 'positive') {
      deltaEl.className = 'comp-delta delta-positive';
    } else if (delta.direction === 'negative') {
      deltaEl.className = 'comp-delta delta-negative';
    } else {
      deltaEl.className = 'comp-delta delta-neutral';
    }
  }

  setCard('compBe', comp.break_even_quantity, false);
  setCard('compTc', comp.expected_total_cost, true);
  setCard('compProf', comp.expected_profit_loss, true);
  setCard('compDes', comp.required_quantity_desired_profit, false);
}

// Download PDF Report
async function downloadPdfReport() {
  if (!currentAnalysis) {
    showError('Please calculate your break-even analysis first before downloading a report.');
    return;
  }

  const btn = document.getElementById('btnDownloadReport');
  const originalText = btn.innerHTML;
  btn.disabled = true;
  btn.innerText = 'Generating PDF Report...';

  try {
    const response = await fetch('/api/download-report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(currentAnalysis)
    });

    if (!response.ok) {
      const err = await response.json();
      showError(err.error || 'Failed to generate PDF report.');
      btn.disabled = false;
      btn.innerHTML = originalText;
      return;
    }

    const blob = await response.blob();
    const downloadUrl = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = downloadUrl;
    const filename = `BreakEven_Report_${(currentAnalysis.business_name || 'Business').replace(/\s+/g, '_')}.pdf`;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(downloadUrl);

  } catch (err) {
    showError('Failed to download report: ' + err.message);
  } finally {
    btn.disabled = false;
    btn.innerHTML = originalText;
  }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  toggleCostModel();
});
