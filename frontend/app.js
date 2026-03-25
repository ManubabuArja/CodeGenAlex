/**
 * Real-Time Accident Detection - Frontend Application
 */

const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:5050/api' : '/api';
const LOCATION_STORAGE_KEY = 'cctv_locked_location_v1';

let incidents = [];
let clientLocation = null;

const uploadZone = document.getElementById('uploadZone');
const videoInput = document.getElementById('videoInput');
const progressContainer = document.getElementById('progressContainer');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const resultContainer = document.getElementById('resultContainer');
const locationStatus = document.getElementById('locationStatus');
const locationCoords = document.getElementById('locationCoords');
const refreshLocationBtn = document.getElementById('refreshLocationBtn');

function updateLocationUI(text, coords = '') {
  if (locationStatus) locationStatus.textContent = text;
  if (!locationCoords) return;
  if (coords) {
    locationCoords.textContent = coords;
    locationCoords.classList.remove('hidden');
  } else {
    locationCoords.classList.add('hidden');
  }
}

function formatCoord(value) {
  return Number(value).toFixed(6);
}

async function fetchReadableAddress(lat, lng) {
  try {
    const response = await fetch(`https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lng}`);
    if (!response.ok) return null;
    const data = await response.json();
    return data.display_name || null;
  } catch (_) {
    return null;
  }
}

function loadSavedLocation() {
  try {
    const raw = localStorage.getItem(LOCATION_STORAGE_KEY);
    if (!raw) return;
    const parsed = JSON.parse(raw);
    if (typeof parsed.lat === 'number' && typeof parsed.lng === 'number' && typeof parsed.address === 'string') {
      clientLocation = parsed;
      updateLocationUI(
        'Locked laptop location loaded. Click button to refresh.',
        `Coordinates: ${formatCoord(parsed.lat)}, ${formatCoord(parsed.lng)}`
      );
    }
  } catch (_) {}
}

async function captureCurrentLocation() {
  if (!navigator.geolocation) {
    updateLocationUI('Geolocation is not supported by this browser.');
    return false;
  }
  updateLocationUI('Requesting laptop location permission...');
  return new Promise((resolve) => {
    navigator.geolocation.getCurrentPosition(async (position) => {
      const lat = position.coords.latitude;
      const lng = position.coords.longitude;
      const resolvedAddress = await fetchReadableAddress(lat, lng);
      clientLocation = {
        lat,
        lng,
        address: resolvedAddress || `Lat ${formatCoord(lat)}, Lng ${formatCoord(lng)}`,
      };
      localStorage.setItem(LOCATION_STORAGE_KEY, JSON.stringify(clientLocation));
      updateLocationUI(
        'Laptop location locked for CCTV demo.',
        `Coordinates: ${formatCoord(lat)}, ${formatCoord(lng)}`
      );
      resolve(true);
    }, (error) => {
      clientLocation = null;
      if (error.code === 1) {
        updateLocationUI('Location permission denied. Allow access to show exact CCTV map location.');
      } else if (error.code === 2) {
        updateLocationUI('Unable to detect location. Check internet/GPS and retry.');
      } else {
        updateLocationUI('Location request timed out. Try again.');
      }
      resolve(false);
    }, { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 });
  });
}

async function fetchIncidents() {
  try {
    const res = await fetch(`${API_BASE}/incidents`);
    const data = await res.json();
    if (data.incidents) incidents = data.incidents;
  } catch (_) {}
}

document.querySelectorAll('.nav-item').forEach((item) => {
  item.addEventListener('click', (e) => {
    e.preventDefault();
    const view = item.dataset.view;
    document.querySelectorAll('.nav-item').forEach((n) => n.classList.remove('active'));
    item.classList.add('active');
    document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
    document.getElementById(`view-${view}`).classList.add('active');
    if (view === 'dashboard') renderDashboard();
    if (view === 'police') renderPoliceAlerts();
    if (view === 'hospital') renderHospitalAlerts();
  });
});

uploadZone.addEventListener('click', () => videoInput.click());
uploadZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadZone.classList.add('dragover');
});
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragover'));
uploadZone.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadZone.classList.remove('dragover');
  const file = e.dataTransfer.files[0];
  if (file && file.type.startsWith('video/')) handleUpload(file);
});
videoInput.addEventListener('change', (e) => {
  const file = e.target.files[0];
  if (file) handleUpload(file);
});
if (refreshLocationBtn) refreshLocationBtn.addEventListener('click', captureCurrentLocation);

async function handleUpload(file) {
  uploadZone.style.pointerEvents = 'none';
  uploadZone.style.opacity = '0.6';
  progressContainer.classList.remove('hidden');
  resultContainer.classList.add('hidden');
  progressFill.style.width = '20%';
  progressText.textContent = 'Preparing upload...';
  progressFill.style.background = 'linear-gradient(90deg, var(--accent), var(--accent-dim))';

  if (!clientLocation) {
    const ok = await captureCurrentLocation();
    if (!ok) {
      progressText.textContent = 'Location is required for CCTV map demo. Please allow location and retry.';
      progressFill.style.background = 'var(--accent-red)';
      uploadZone.style.pointerEvents = '';
      uploadZone.style.opacity = '1';
      return;
    }
  }

  const formData = new FormData();
  formData.append('video', file);
  formData.append('lat', clientLocation.lat);
  formData.append('lng', clientLocation.lng);
  formData.append('address', clientLocation.address);

  try {
    progressFill.style.width = '55%';
    progressText.textContent = 'Running fast accident detection model...';
    const res = await fetch(`${API_BASE}/upload`, { method: 'POST', body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Analysis failed');
    progressFill.style.width = '100%';
    progressText.textContent = 'Analysis complete';
    if (!incidents.find((i) => (i.incident_id || i.id) === data.incident_id)) incidents.push(data);
    renderResult(data);
    resultContainer.classList.remove('hidden');
    if (data.accident_detected) {
      renderPoliceAlerts();
      renderHospitalAlerts();
    }
  } catch (err) {
    progressText.textContent = `Error: ${err.message}`;
    progressFill.style.background = 'var(--accent-red)';
  }

  uploadZone.style.pointerEvents = '';
  uploadZone.style.opacity = '1';
}

function renderResult(data) {
  const accident = data.accident_detected;
  const baseUrl = API_BASE.replace('/api', '');
  const threatScore = Number(data.threat_score ?? data.confidence ?? 0).toFixed(1);
  let html = `
    <div class="result-card">
      <div class="result-header">
        <span class="result-badge ${accident ? 'accident' : 'no-accident'}">
          ${accident ? '⚠ ACCIDENT DETECTED' : '✓ NO ACCIDENT'}
        </span>
        <span class="result-header-metric">Accident Confidence: ${Number(data.confidence || 0).toFixed(1)}%</span>
        <span class="result-header-metric">Threat Score: ${threatScore}%</span>
      </div>
      <div class="result-body">
        <div class="result-stats">
          <div class="stat"><div class="stat-label">Severity</div><div class="stat-value">${(data.severity || 'none').toUpperCase()}</div></div>
          <div class="stat"><div class="stat-label">Frames Analyzed</div><div class="stat-value">${data.total_frames_analyzed || '-'}</div></div>
          <div class="stat"><div class="stat-label">Incident ID</div><div class="stat-value">${data.incident_id || '-'}</div></div>
          <div class="stat"><div class="stat-label">Threat Score</div><div class="stat-value">${threatScore}%</div></div>
        </div>`;

  if (data.location) {
    const lat = Number(data.location.lat);
    const lng = Number(data.location.lng);
    const bbox = `${lng - 0.01}%2C${lat - 0.01}%2C${lng + 0.01}%2C${lat + 0.01}`;
    const mapSrc = `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${lat}%2C${lng}`;
    html += `
      <div class="location-box">
        <h4>📍 Laptop-Based Camera Location</h4>
        <p class="location-address">${data.location.address}</p>
        <p style="margin-top:8px;font-size:0.85rem;color:var(--text-muted)">Coordinates: ${lat.toFixed(6)}, ${lng.toFixed(6)}</p>
        <div class="map-preview"><iframe title="Incident location map" src="${mapSrc}" loading="lazy"></iframe></div>
      </div>`;
  }

  if (accident && data.notifications && data.notifications.length) {
    html += `<h4 style="margin-bottom:12px;font-size:0.9rem">Notifications Sent</h4><div class="notifications-list">${
      data.notifications.map((n) => `
        <div class="notification-item ${n.recipient.toLowerCase().includes('police') ? 'police' : 'hospital'}">
          <div class="notification-content"><strong>${n.recipient}</strong><p>${n.message}</p></div>
        </div>
      `).join('')
    }</div>`;
  }

  if (data.processed_file) html += `<div class="video-preview"><video controls src="${baseUrl}/api/output/${data.processed_file}"></video></div>`;
  html += '</div></div>';
  resultContainer.innerHTML = html;
}

async function renderDashboard() {
  const container = document.getElementById('dashboardContent');
  await fetchIncidents();
  if (!incidents.length) {
    container.innerHTML = '<div class="empty-state"><p>No incidents yet. Upload a video to get started.</p></div>';
    return;
  }
  container.innerHTML = incidents.map((inc) => `
    <div class="incident-card ${inc.accident_detected ? 'accident' : 'no-accident'}">
      <div style="flex:1">
        <div class="incident-meta">ID: ${inc.incident_id || inc.id || '-'} • ${inc.timestamp ? new Date(inc.timestamp).toLocaleString() : ''}</div>
        <div class="incident-title">${inc.accident_detected ? '⚠ Accident Detected' : '✓ No Accident'}</div>
        <div class="incident-details">
          Confidence: ${inc.confidence}% • Threat: ${inc.threat_score ?? inc.confidence}% • Severity: ${(inc.severity || 'none').toUpperCase()}
          ${inc.location ? `<br>Location: ${inc.location.address}` : ''}
        </div>
      </div>
    </div>`).join('');
}

async function renderPoliceAlerts() {
  const container = document.getElementById('policeAlerts');
  await fetchIncidents();
  const alerts = incidents.filter((i) => i.accident_detected && i.location);
  if (!alerts.length) {
    container.innerHTML = '<div class="empty-state"><p>No accident alerts received. Alerts appear here when accidents are detected.</p></div>';
    return;
  }
  container.innerHTML = alerts.map((a) => `
    <div class="alert-card">
      <h3>Incident ${a.incident_id || a.id || '-'} <span class="severity-badge ${a.severity}">${(a.severity || 'medium').toUpperCase()}</span></h3>
      <div class="location">📍 ${a.location.address}</div>
      <p class="message">${a.notifications && a.notifications[0] ? a.notifications[0].message : 'Accident detected. Please dispatch units.'}</p>
      <p class="message">Threat score: ${a.threat_score ?? a.confidence}%</p>
      <div class="alert-meta">${a.timestamp ? new Date(a.timestamp).toLocaleString() : ''}</div>
    </div>`).join('');
}

async function renderHospitalAlerts() {
  const container = document.getElementById('hospitalAlerts');
  await fetchIncidents();
  const alerts = incidents.filter((i) => i.accident_detected && i.location);
  if (!alerts.length) {
    container.innerHTML = '<div class="empty-state"><p>No emergency alerts received. Alerts appear here when accidents are detected.</p></div>';
    return;
  }
  container.innerHTML = alerts.map((a) => `
    <div class="alert-card">
      <h3>Ambulance Request - Incident ${a.incident_id || a.id || '-'}</h3>
      <div class="location">📍 ${a.location.address}</div>
      <p class="message">${a.notifications && a.notifications[1] ? a.notifications[1].message : 'Road accident reported. Please dispatch ambulance.'}</p>
      <p class="message">Threat score: ${a.threat_score ?? a.confidence}%</p>
      <div class="alert-meta">${a.timestamp ? new Date(a.timestamp).toLocaleString() : ''}</div>
    </div>`).join('');
}

loadSavedLocation();
