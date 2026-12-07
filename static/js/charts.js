(function () {
  "use strict";

  const PRIMARY = '#c0f827';
  const PRIMARY_FILL = 'rgba(190, 253, 14, 0.14)';
  const RIGHT = '#FF4081';
  const RIGHT_FILL = 'rgba(255, 64, 129, 0.14)';

  function currentLang() {
    if (window.GC && typeof window.GC.getLang === 'function') {
      return window.GC.getLang();
    }
    return localStorage.getItem('gc-lang') === 'en' ? 'en' : 'id';
  }

  function buildAngleChart(canvas, angleData) {
    if (!canvas || !angleData || typeof Chart === 'undefined') return null;
    const left = Array.isArray(angleData.left) ? angleData.left : [];
    const right = Array.isArray(angleData.right) ? angleData.right : [];
    const n = Math.max(left.length, right.length);
    if (!n) return null;
    const lang = currentLang();
    const labels = Array.from({ length: n }, (_, index) => String(index + 1));
    const datasets = [];
    if (angleData.mode !== 'right') {
      datasets.push({
        label: lang === 'en' ? 'Left Side' : 'Sisi Kiri',
        data: left,
        borderColor: PRIMARY,
        backgroundColor: PRIMARY_FILL,
        fill: true,
        tension: 0.3,
        borderWidth: 2,
        pointRadius: 0,
        spanGaps: false
      });
    }
    if (angleData.mode !== 'left') {
      datasets.push({
        label: lang === 'en' ? 'Right Side' : 'Sisi Kanan',
        data: right,
        borderColor: RIGHT,
        backgroundColor: RIGHT_FILL,
        fill: true,
        tension: 0.3,
        borderWidth: 2,
        pointRadius: 0,
        spanGaps: false
      });
    }
    if (canvas._gcChart) canvas._gcChart.destroy();
    canvas._gcAngleData = angleData;
    canvas._gcChart = new Chart(canvas, {
      type: 'line',
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            display: datasets.length > 1,
            position: 'top',
            align: 'end',
            labels: {
              color: '#a1a1aa',
              boxWidth: 10,
              boxHeight: 10,
              font: { size: 10 }
            }
          },
          tooltip: {
            callbacks: {
              label: function (context) {
                return ' ' + context.dataset.label + ': ' + context.parsed.y + '\u00b0';
              }
            }
          }
        },
        scales: {
          x: {
            ticks: {
              color: '#a1a1aa',
              maxRotation: 60,
              minRotation: 45,
              autoSkip: true,
              font: { size: 9 }
            },
            grid: { display: false }
          },
          y: {
            ticks: { color: '#a1a1aa', font: { size: 9 } },
            grid: { color: 'rgba(255, 255, 255, 0.08)' }
          }
        }
      }
    });
    return canvas._gcChart;
  }

  function renderActivityCharts(root) {
    (root || document).querySelectorAll('.activity-chart').forEach(function (canvas) {
      if (canvas._gcAngleData) {
        buildAngleChart(canvas, canvas._gcAngleData);
        return;
      }
      let series = null;
      try {
        series = JSON.parse(canvas.dataset.series || 'null');
      } catch (_) {
        series = null;
      }
      if (series) buildAngleChart(canvas, series);
    });
  }

  function destroyWithin(root) {
    (root || document).querySelectorAll('canvas').forEach(function (canvas) {
      if (canvas._gcChart) {
        canvas._gcChart.destroy();
        canvas._gcChart = null;
      }
    });
  }

  function refreshLanguage() {
    document.querySelectorAll('.activity-chart, #angleChart').forEach(function (canvas) {
      if (canvas._gcAngleData) buildAngleChart(canvas, canvas._gcAngleData);
    });
  }

  window.GCCharts = {
    buildAngleChart,
    renderActivityCharts,
    destroyWithin,
    refreshLanguage
  };

  document.addEventListener('DOMContentLoaded', function () {
    renderActivityCharts(document);
    const script = document.getElementById('angle-data');
    if (script) {
      let data = null;
      try {
        data = JSON.parse(script.textContent || 'null');
      } catch (_) {
        data = null;
      }
      if (data) buildAngleChart(document.getElementById('angleChart'), data);
    }
  });

  document.addEventListener('gc:langchange', refreshLanguage);
})();
