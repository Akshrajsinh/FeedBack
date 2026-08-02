/**
 * Chart.js Visualizations for Dashboard & Analytics Pages with Auto-Rendering
 */

let dailyChart, facultyChart, deptChart, satisfactionChart;

function fetchAndRenderDashboardCharts() {
  if (typeof Chart === 'undefined') return;

  fetch('/api/admin/dashboard-charts')
    .then(res => res.json())
    .then(data => {
      // 1. Daily Trend Chart
      const dailyCtx = document.getElementById('dailyFeedbackChart');
      if (dailyCtx) {
        if (dailyChart) {
          dailyChart.data.labels = data.daily.labels;
          dailyChart.data.datasets[0].data = data.daily.counts;
          dailyChart.update();
        } else {
          dailyChart = new Chart(dailyCtx, {
            type: 'line',
            data: {
              labels: data.daily.labels,
              datasets: [{
                label: 'Daily Responses',
                data: data.daily.counts,
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.08)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#2563eb',
                pointRadius: 5
              }]
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: {
                y: { beginAtZero: true, ticks: { precision: 0 } },
                x: { grid: { display: false } }
              }
            }
          });
        }
      }

      // 2. Faculty Performance Chart
      const facultyCtx = document.getElementById('facultyPerformanceChart');
      if (facultyCtx) {
        if (facultyChart) {
          facultyChart.data.labels = data.faculty.labels;
          facultyChart.data.datasets[0].data = data.faculty.scores;
          facultyChart.update();
        } else {
          facultyChart = new Chart(facultyCtx, {
            type: 'bar',
            data: {
              labels: data.faculty.labels,
              datasets: [{
                label: 'Avg Score (%)',
                data: data.faculty.scores,
                backgroundColor: '#3b82f6',
                borderRadius: 8
              }]
            },
            options: {
              indexAxis: 'y',
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: { x: { max: 100, min: 0 } }
            }
          });
        }
      }

      // 3. Department Performance Chart
      const deptCtx = document.getElementById('deptPerformanceChart');
      if (deptCtx) {
        if (deptChart) {
          deptChart.data.labels = data.department.labels;
          deptChart.data.datasets[0].data = data.department.scores;
          deptChart.update();
        } else {
          deptChart = new Chart(deptCtx, {
            type: 'bar',
            data: {
              labels: data.department.labels,
              datasets: [{
                label: 'Dept Score (%)',
                data: data.department.scores,
                backgroundColor: ['#2563eb', '#0284c7', '#0d9488', '#059669', '#7c3aed'],
                borderRadius: 8
              }]
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: { y: { max: 100, min: 0 } }
            }
          });
        }
      }

      // 4. Satisfaction Pie Chart
      const pieCtx = document.getElementById('satisfactionPieChart');
      if (pieCtx) {
        if (satisfactionChart) {
          satisfactionChart.data.labels = data.satisfaction.labels;
          satisfactionChart.data.datasets[0].data = data.satisfaction.counts;
          satisfactionChart.update();
        } else {
          satisfactionChart = new Chart(pieCtx, {
            type: 'doughnut',
            data: {
              labels: data.satisfaction.labels,
              datasets: [{
                data: data.satisfaction.counts,
                backgroundColor: ['#16a34a', '#2563eb', '#ca8a04', '#ea580c', '#dc2626'],
                borderWidth: 2,
                borderColor: '#ffffff'
              }]
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: {
                legend: { position: 'bottom' }
              },
              cutout: '70%'
            }
          });
        }
      }
    })
    .catch(err => console.error("Error loading dashboard charts:", err));
}

document.addEventListener('DOMContentLoaded', function() {
  fetchAndRenderDashboardCharts();
  
  // Auto-render charts periodically (every 15 seconds)
  setInterval(fetchAndRenderDashboardCharts, 15000);
});
