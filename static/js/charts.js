document.addEventListener('DOMContentLoaded', () => {
  const lang = ['en', 'id'].includes(localStorage.getItem('gc-lang'))
    ? localStorage.getItem('gc-lang') : 'id';
  // Chart.js 4.4 memakai parser warna internal yang tidak mengenal oklch().
  // Gunakan HEX sRGB dari --primary agar garis grafik selalu valid.
  const PRIMARY = '#c0f827';
  const PRIMARY_FILL = 'rgba(190, 253, 14, 0.14)';
  const RIGHT = '#FF4081';
  const RIGHT_FILL = 'rgba(255, 64, 129, 0.14)';

  function buildAngleChart(canvas, angleData) {
    if (!canvas || !angleData || typeof Chart === 'undefined') return;
    const left = Array.isArray(angleData.left) ? angleData.left : [];
    const right = Array.isArray(angleData.right) ? angleData.right : [];
    const n = Math.max(left.length, right.length);
    if (!n) return;
    const labels = Array.from({ length: n }, (_, i) => `${i + 1}`);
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

  /* Chart dua sisi per kartu activity (gaya history lama). */
  document.querySelectorAll('.activity-chart').forEach(canvas => {
    let series;
    try { series = JSON.parse(canvas.dataset.series || 'null'); } catch (_) { series = null; }
    if (series) buildAngleChart(canvas, series);
  });

  /* Detail: joint angle chart (left/right series). */
  const angleData = JSON.parse(document.getElementById('angle-data')?.textContent || 'null');
  if (angleData) buildAngleChart(document.getElementById('angleChart'), angleData);
});
