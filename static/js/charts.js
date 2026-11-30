document.addEventListener('DOMContentLoaded', () => {
  const lang = ['en', 'id'].includes(localStorage.getItem('gc-lang'))
    ? localStorage.getItem('gc-lang') : 'id';
  // Chart.js 4.4 memakai parser warna internal yang tidak mengenal oklch().
  // Gunakan HEX sRGB dari --primary agar garis grafik selalu valid.
  const PRIMARY = '#befd0e';
  const PRIMARY_FILL = 'rgba(190, 253, 14, 0.14)';
  const PRIMARY_FILL_LIGHT = 'rgba(190, 253, 14, 0.12)';

  /* Mini chart per activity card (referensi overhaul) */
  document.querySelectorAll('.rep-chart').forEach(canvas => {
    let angles;
    try { angles = JSON.parse(canvas.dataset.angles || 'null'); } catch (_) { angles = null; }
    if (!Array.isArray(angles) || !angles.length) return;
    new Chart(canvas, {
      type: 'line',
      data: {
        labels: angles.map((_, i) => `${i + 1}`),
        datasets: [{
          data: angles,
          borderColor: PRIMARY,
          backgroundColor: PRIMARY_FILL_LIGHT,
          borderWidth: 2,
          pointRadius: 3,
          fill: true,
          tension: 0.35
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { display: false }, y: { display: false } }
      }
    });
  });

  /* Detail: joint angle chart (left/right series) */
  function buildDetailChart(canvas, angleData) {
    if (!angleData || typeof Chart === 'undefined') return;
    const n = Math.max(angleData.left.length, angleData.right.length);
    const labels = Array.from({ length: n }, (_, i) => i + 1);
    const datasets = [];
    if (angleData.mode !== 'right') {
      datasets.push({
        label: lang === 'en' ? 'Left Side' : 'Sisi Kiri',
        data: angleData.left,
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
        data: angleData.right,
        borderColor: '#FF4081',
        backgroundColor: 'rgba(255, 64, 129, 0.14)',
        fill: true,
        tension: 0.3,
        borderWidth: 2,
        pointRadius: 0,
        spanGaps: false
      });
    }
    new Chart(canvas, {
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
            labels: { color: '#a1a1aa', boxWidth: 10, boxHeight: 10, font: { size: 10 } }
          },
          tooltip: {
            callbacks: { label: ctx => ` ${ctx.dataset.label}: ${ctx.parsed.y}°` }
          }
        },
        scales: {
          x: {
            ticks: { color: '#a1a1aa', maxRotation: 60, minRotation: 45, autoSkip: true, font: { size: 9 } },
            grid: { display: false }
          },
          y: {
            ticks: { color: '#a1a1aa', font: { size: 9 } },
            grid: { color: 'rgba(255, 255, 255, 0.08)' }
          }
        }
      }
    });
  }

  const angleData = JSON.parse(document.getElementById('angle-data')?.textContent || 'null');
  if (angleData) buildDetailChart(document.getElementById('angleChart'), angleData);
});
