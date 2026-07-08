// --- State ---
let alarmEnabled = true;
let alarmAudioCtx = null;
let isAlarmPlaying = false;
let earChart = null;
const MAX_DATA_POINTS = 60; // 6 detik di 10fps

// --- Init Chart (Hanya jalan di halaman Statistik) ---
function initChart() {
    const canvas = document.getElementById('earChart');
    if (!canvas) return; // Skip if not on stats page

    const ctx = canvas.getContext('2d');
    const gradientBlue = ctx.createLinearGradient(0, 0, 0, 300);
    gradientBlue.addColorStop(0, 'rgba(59, 130, 246, 0.4)');
    gradientBlue.addColorStop(1, 'rgba(59, 130, 246, 0.0)');

    earChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'EAR',
                    data: [],
                    borderColor: '#3b82f6',
                    backgroundColor: gradientBlue,
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                },
                {
                    label: 'Threshold',
                    data: [],
                    borderColor: '#ef4444',
                    borderWidth: 1.5,
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 0 },
            scales: {
                x: { display: false },
                y: { min: 0, max: 0.45 }
            },
            plugins: { legend: { display: false } }
        }
    });
}

function updateChart(ear, threshold) {
    if (!earChart) return;

    const now = new Date();
    const label = now.toLocaleTimeString('id-ID');

    earChart.data.labels.push(label);
    earChart.data.datasets[0].data.push(ear);
    earChart.data.datasets[1].data.push(threshold);

    if (earChart.data.labels.length > MAX_DATA_POINTS) {
        earChart.data.labels.shift();
        earChart.data.datasets[0].data.shift();
        earChart.data.datasets[1].data.shift();
    }

    if (ear < threshold) {
        earChart.data.datasets[0].borderColor = '#ef4444';
    } else {
        earChart.data.datasets[0].borderColor = '#3b82f6';
    }

    earChart.update('none');
}

// --- Audio Alarm Objects ---
const audioMengantuk = new Audio('/static/audio/NOTIF_MENGANTUK.mp3');
const audioSirine = new Audio('/static/audio/sirine.m4a');
audioSirine.loop = true; // Sirine terus berbunyi selama bahaya
audioMengantuk.loop = false; // Notif mengantuk bunyi sekali saja

// Buka kunci (unlock) audio browser saat pengguna klik di mana saja (wajib untuk kebijakan Autoplay modern)
document.addEventListener('click', function unlockAudio() {
    audioMengantuk.play().then(() => audioMengantuk.pause()).catch(e=>{});
    audioSirine.play().then(() => audioSirine.pause()).catch(e=>{});
    document.removeEventListener('click', unlockAudio);
}, { once: true });

function playMengantuk() {
    if (!alarmEnabled) return;
    if (audioMengantuk.paused && audioSirine.paused) {
        audioMengantuk.currentTime = 0; // Rewind ke awal
        audioMengantuk.play().catch(e => console.log("Audio play blocked:", e));
    }
}

function playSirine() {
    if (!alarmEnabled) return;
    audioMengantuk.pause();
    if (audioSirine.paused) {
        audioSirine.currentTime = 0; // Rewind ke awal
        audioSirine.play().catch(e => console.log("Audio play blocked:", e));
    }
}

function stopAlarm() {
    if (!audioMengantuk.paused) {
        audioMengantuk.pause();
        audioMengantuk.currentTime = 0;
    }
    if (!audioSirine.paused) {
        audioSirine.pause();
        audioSirine.currentTime = 0;
    }
}

function toggleAlarm() {
    alarmEnabled = !alarmEnabled;
    const btn = document.getElementById('btn-alarm-toggle');
    if(!btn) return;
    
    const label = document.getElementById('alarm-label');
    if (alarmEnabled) {
        btn.classList.remove('muted');
        label.textContent = 'Alarm Aktif';
    } else {
        btn.classList.add('muted');
        label.textContent = 'Alarm Dimatikan';
    }
}

// --- Status Updater (Untuk halaman Kamera) ---
function updateStatus(data) {
    const card = document.getElementById('status-card');
    if (!card) return;

    const text = document.getElementById('status-text');
    const sub = document.getElementById('status-sub');
    const earNumber = document.getElementById('ear-number');

    card.classList.remove('safe', 'warning', 'danger', 'critical');

    switch (data.severity) {
        case 'safe':
            card.classList.add('safe');
            text.textContent = 'Aman';
            sub.textContent = 'Pengemudi fokus';
            stopAlarm(); // Matikan suara jika kembali aman
            break;
        case 'warning':
            card.classList.add('warning');
            text.textContent = 'Mengantuk';
            sub.textContent = 'Terdeteksi mata terpejam';
            playMengantuk(); // Suara notif ringan
            break;
        case 'danger':
            card.classList.add('danger');
            text.textContent = 'Microsleep!';
            sub.textContent = 'Segera bangun dan menepi!';
            playSirine(); // Suara sirine keras
            break;
        case 'critical':
            card.classList.add('critical');
            text.textContent = 'Bahaya!';
            sub.textContent = 'Microsleep berat - GPS terkirim';
            playSirine(); // Suara sirine keras
            break;
        default:
            text.textContent = 'Menunggu';
            sub.textContent = 'Mencari wajah...';
            stopAlarm();
    }

    if(earNumber) earNumber.textContent = data.ear.toFixed(4);
}

// --- SSE Connection ---
function connectSSE() {
    const eventSource = new EventSource('/api/ear_data');
    
    eventSource.onmessage = function (event) {
        const data = JSON.parse(event.data);
        updateStatus(data);
        updateChart(data.ear, data.threshold);
        
        // Update EAR value in Stats page if exists
        const statEarDisplay = document.getElementById('ear-number');
        if(statEarDisplay && document.getElementById('earChart')) {
            statEarDisplay.textContent = data.ear.toFixed(4);
        }
    };
}

// --- Stats & Settings (Halaman Statistik) ---
async function loadStats() {
    try {
        const res = await fetch('/api/stats');
        const data = await res.json();
        
        const elTotal = document.getElementById('total-detections');
        if(elTotal) elTotal.textContent = data.total_detections;
        
        const elDur = document.getElementById('max-duration');
        if(elDur) elDur.textContent = data.max_duration + 's';
        
        const elEmerg = document.getElementById('active-emergencies');
        if(elEmerg) elEmerg.textContent = data.active_emergencies;
        
        // Navbar badge
        const badge = document.getElementById('emergency-count');
        if (badge) {
            badge.style.display = data.active_emergencies > 0 ? 'inline-flex' : 'none';
            badge.textContent = data.active_emergencies;
        }
    } catch(e) {}
}

function initSettings() {
    const ids = ['setting-ear', 'setting-microsleep', 'setting-severe'];
    ids.forEach(id => {
        const el = document.getElementById(id);
        if(el) {
            el.addEventListener('input', () => {
                document.getElementById(id + '-val').textContent = el.value;
            });
        }
    });
}

async function saveSettings() {
    const btn = document.getElementById('btn-save-settings');
    btn.textContent = 'Menyimpan...';
    
    const data = {
        ear_threshold: parseFloat(document.getElementById('setting-ear').value),
        microsleep_time: parseFloat(document.getElementById('setting-microsleep').value),
        severe_time: parseFloat(document.getElementById('setting-severe').value),
    };

    await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
    });
    
    btn.textContent = 'Tersimpan!';
    setTimeout(() => { btn.textContent = 'Simpan Pengaturan'; }, 2000);
}

// --- Initialization ---
document.addEventListener('DOMContentLoaded', () => {
    initChart();
    initSettings();
    connectSSE();
    loadStats();
    setInterval(loadStats, 10000);
});
