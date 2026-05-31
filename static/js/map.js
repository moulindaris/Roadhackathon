/* ══════════════════════════════════════════════════════════════════════════════
   RoadWatch AI — Leaflet Map
   ══════════════════════════════════════════════════════════════════════════════ */

// ── Marker icon config ────────────────────────────────────────────────────────
const HAZARD_COLORS = {
  pothole:          { high:'#EF4444', medium:'#F97316', low:'#FCD34D' },
  speed_breaker:    { high:'#F97316', medium:'#FBBF24', low:'#FDE68A' },
  crack:            { high:'#F59E0B', medium:'#FCD34D', low:'#FEF08A' },
  waterlogging:     { high:'#3B82F6', medium:'#60A5FA', low:'#93C5FD' },
  missing_signage:  { high:'#8B5CF6', medium:'#A78BFA', low:'#C4B5FD' },
};

const STATUS_ICONS = {
  pending:  '⏳',
  probable: '🔶',
  verified: '✅',
  resolved: '✔️',
};

function markerColor(report) {
  const typeColors = HAZARD_COLORS[report.hazard_type] || { high:'#EF4444', medium:'#F59E0B', low:'#10B981' };
  return typeColors[report.severity] || typeColors.medium;
}

function makeIcon(report) {
  const color  = markerColor(report);
  const size   = report.severity === 'high' ? 14 : report.severity === 'medium' ? 11 : 9;
  const glow   = report.status === 'verified' ? `box-shadow:0 0 12px ${color};` : '';
  const border = report.status === 'resolved'
    ? 'border:2px solid rgba(96,165,250,0.8);'
    : `border:2px solid ${color};`;

  return L.divIcon({
    html: `<div style="
      width:${size}px;height:${size}px;border-radius:50%;
      background:${color};${border}${glow}
      transition:transform 0.15s;cursor:pointer;
    "></div>`,
    className: '',
    iconSize:   [size, size],
    iconAnchor: [size/2, size/2],
  });
}

// ── Popup HTML ────────────────────────────────────────────────────────────────
const HAZARD_EMOJIS = {
  pothole:'🕳️', speed_breaker:'🚧', crack:'🔍', waterlogging:'💧', missing_signage:'🚫',
};

const TIMELINE_ICONS = {
  reported:  { icon: '📍', color: '#00D4FF' },
  probable:  { icon: '🔶', color: '#F97316' },
  verified:  { icon: '✅', color: '#10B981' },
  resolved:  { icon: '✔️', color: '#3B82F6' },
  update:    { icon: '📝', color: '#A78BFA' },
  inspection:{ icon: '🔍', color: '#F59E0B' },
};

function buildPopup(r) {
  const emoji    = HAZARD_EMOJIS[r.hazard_type] || '⚠️';
  const label    = (r.hazard_type || '').replace('_',' ').replace(/\b\w/g, c => c.toUpperCase());
  const sev      = (r.severity || 'medium');
  const sevColor = sev === 'high' ? '#EF4444' : sev === 'medium' ? '#F59E0B' : '#10B981';
  const conf     = r.confidence ? `${(r.confidence * (r.confidence > 1 ? 1 : 100)).toFixed(0)}%` : '—';
  const date     = r.created_at ? r.created_at.split(' ')[0] : '—';
  const priority = r.priority || 'moderate';
  const pColor   = { emergency:'#EF4444', high:'#F97316', moderate:'#F59E0B', low:'#10B981' }[priority] || '#F59E0B';

  // Data confidence badge
  const confNum  = r.confidence ? Math.round(r.confidence * (r.confidence > 1 ? 1 : 100)) : 0;
  const confColor = confNum >= 85 ? '#10B981' : confNum >= 65 ? '#F59E0B' : '#EF4444';
  const verifyCount = r.verify_count || 0;
  const trustLabel = r.status === 'verified' ? 'VERIFIED' : r.status === 'probable' ? 'PROBABLE' : 'UNVERIFIED';
  const trustColor = r.status === 'verified' ? '#10B981' : r.status === 'probable' ? '#F97316' : '#6B7280';

  // Freshness
  let freshLabel = '—';
  if (r.created_at) {
    const ageDays = Math.floor((Date.now() - new Date(r.created_at).getTime()) / 86400000);
    freshLabel = ageDays === 0 ? 'Today' : ageDays === 1 ? 'Yesterday' : `${ageDays}d ago`;
  }

  return `
    <div class="popup-title">${emoji} ${label}</div>

    <!-- Data Confidence Banner -->
    <div style="margin:8px 0 10px;padding:8px 10px;border-radius:8px;background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08)">
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
        <span style="color:${trustColor};font-weight:700;font-size:10px;letter-spacing:.08em">
          ${r.status === 'verified' ? '✅' : r.status === 'probable' ? '🔶' : '⏳'} ${trustLabel}
        </span>
        <span style="color:rgba(255,255,255,0.2);font-size:10px">·</span>
        <span style="color:${confColor};font-weight:700;font-size:10px">${confNum}% AI Confidence</span>
        <span style="color:rgba(255,255,255,0.2);font-size:10px">·</span>
        <span style="color:rgba(255,255,255,0.45);font-size:10px">${verifyCount} citizen${verifyCount !== 1 ? 's' : ''}</span>
        <span style="color:rgba(255,255,255,0.2);font-size:10px">·</span>
        <span style="color:rgba(255,255,255,0.35);font-size:10px">${freshLabel}</span>
      </div>
      <div style="margin-top:5px;height:3px;border-radius:3px;background:rgba(255,255,255,0.06);overflow:hidden">
        <div style="height:100%;width:${confNum}%;background:${confColor};border-radius:3px;transition:width 0.6s"></div>
      </div>
    </div>

    <div class="popup-addr">${r.address || `${r.city || '?'} · ${r.district || ''}`}</div>
    <div class="popup-row">
      <span class="popup-label">Severity</span>
      <span style="color:${sevColor};font-weight:600">${sev.toUpperCase()}</span>
    </div>
    <div class="popup-row">
      <span class="popup-label">Priority</span>
      <span style="color:${pColor};font-weight:600">${priority.toUpperCase()}</span>
    </div>
    <div class="popup-row">
      <span class="popup-label">Source</span>
      <span class="popup-value" style="color:rgba(255,255,255,0.5)">Hybrid Vision AI + Community</span>
    </div>
    <div class="popup-row">
      <span class="popup-label">Reported</span>
      <span class="popup-value">${date}</span>
    </div>

    <!-- Timeline -->
    <div style="margin:10px 0 6px;font-size:11px;color:rgba(255,255,255,0.4);font-weight:600;letter-spacing:.05em">
      CONDITION TIMELINE
    </div>
    <div id="timeline-${r.id}" style="font-size:11px;color:rgba(255,255,255,0.5)">Loading…</div>

    <div class="popup-actions">
      <button class="popup-btn popup-btn-confirm" onclick="verifyReport(${r.id},'confirm')">
        ✅ Confirm
      </button>
      <button class="popup-btn popup-btn-reject" onclick="verifyReport(${r.id},'reject')">
        ❌ Reject
      </button>
    </div>
  `;
}

function loadTimeline(reportId) {
  fetch(`/api/reports/${reportId}/timeline`)
    .then(r => r.json())
    .then(events => {
      const el = document.getElementById(`timeline-${reportId}`);
      if (!el) return;
      if (!events.length) { el.textContent = 'No events yet.'; return; }
      el.innerHTML = events.map(e => {
        const meta = TIMELINE_ICONS[e.event_type] || { icon: '•', color: '#fff' };
        const d    = (e.created_at || '').split(' ')[0];
        return `<div style="display:flex;gap:6px;margin-bottom:5px;align-items:flex-start">
          <span>${meta.icon}</span>
          <div>
            <span style="color:${meta.color};font-weight:600">${e.event_type.toUpperCase()}</span>
            <span style="color:rgba(255,255,255,0.3);margin-left:4px">${d}</span>
            ${e.note ? `<div style="color:rgba(255,255,255,0.45);margin-top:2px">${e.note}</div>` : ''}
          </div>
        </div>`;
      }).join('');
    })
    .catch(() => {
      const el = document.getElementById(`timeline-${reportId}`);
      if (el) el.textContent = '—';
    });
}

// ── Global verify from popup ──────────────────────────────────────────────────
async function verifyReport(reportId, action) {
  try {
    const res  = await fetch(`/api/reports/${reportId}/verify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action }),
    });
    const data = await res.json();
    if (data.success) {
      window.showToast(`Report ${action === 'confirm' ? 'confirmed' : 'rejected'}! Status: ${data.new_status}`, 'success');
      if (window._rwMap) {
        window._rwMap.closePopup();
        loadReports();
      }
    } else {
      window.showToast(data.error || 'Action failed', 'error');
    }
  } catch {
    window.showToast('Network error', 'error');
  }
}
window.verifyReport = verifyReport;

// ── Map init ──────────────────────────────────────────────────────────────────
const map = L.map('map', {
  center: [20.5937, 78.9629], // India center
  zoom:   5,
  zoomControl: false,
  preferCanvas: true,
});
window._rwMap = map;

const _darkTileInitial = L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
  attribution: '© OpenStreetMap © CARTO',
  maxZoom: 19,
  subdomains: 'abcd',
}).addTo(map);

L.control.zoom({ position: 'bottomright' }).addTo(map);

// ── Marker cluster layer ──────────────────────────────────────────────────────
let markerCluster = L.markerClusterGroup({
  maxClusterRadius:    50,
  spiderfyOnMaxZoom:   true,
  showCoverageOnHover: false,
  zoomToBoundsOnClick: true,
  iconCreateFunction(cluster) {
    const count = cluster.getChildCount();
    const size  = count > 50 ? 44 : count > 20 ? 36 : 28;
    return L.divIcon({
      html: `<div style="
        width:${size}px;height:${size}px;border-radius:50%;
        background:rgba(0,212,255,0.15);
        border:2px solid rgba(0,212,255,0.5);
        display:flex;align-items:center;justify-content:center;
        font-family:Space Grotesk,sans-serif;font-weight:700;
        color:#00D4FF;font-size:${size/3}px;
        backdrop-filter:blur(8px);
      ">${count}</div>`,
      className: '',
      iconSize: [size, size],
    });
  },
});

let allMarkers   = [];
let heatLayer    = null;
let blackspotLayer = null;

// ── Active filters ────────────────────────────────────────────────────────────
let activeStatus   = new Set(['all']);
let activeType     = new Set(['all']);
let activeSeverity = new Set(['all']);
let useClusters    = true;
let allReports     = [];

// ── Load reports ──────────────────────────────────────────────────────────────
async function loadReports() {
  try {
    const res = await fetch('/api/reports');
    allReports = await res.json();
    renderMarkers(allReports);
    updateSidebarStats(allReports);
    const loading = document.getElementById('map-loading');
    if (loading) loading.style.display = 'none';
  } catch (err) {
    console.error('Load reports failed:', err);
    window.showToast('Failed to load hazard data', 'error');
  }
}

function filterReports(reports) {
  return reports.filter(r => {
    const statusOk   = activeStatus.has('all')   || activeStatus.has(r.status);
    const typeOk     = activeType.has('all')      || activeType.has(r.hazard_type);
    const severityOk = activeSeverity.has('all')  || activeSeverity.has(r.severity);
    return statusOk && typeOk && severityOk;
  });
}

function renderMarkers(reports) {
  // Clear existing
  markerCluster.clearLayers();
  allMarkers.forEach(m => map.removeLayer(m));
  allMarkers = [];

  const filtered = filterReports(reports);

  filtered.forEach(r => {
    if (!r.latitude || !r.longitude) return;
    const marker = L.marker([r.latitude, r.longitude], { icon: makeIcon(r) });
    marker.bindPopup(buildPopup(r), {
      maxWidth:   280,
      className:  'rw-popup',
      autoPanPadding: [20, 20],
    });
    marker.on('popupopen', () => loadTimeline(r.id));
    if (useClusters) {
      markerCluster.addLayer(marker);
    } else {
      allMarkers.push(marker);
      marker.addTo(map);
    }
  });

  if (useClusters && !map.hasLayer(markerCluster)) {
    map.addLayer(markerCluster);
  }
  if (!useClusters && map.hasLayer(markerCluster)) {
    map.removeLayer(markerCluster);
  }

  updateSidebarStats(filtered);
}

function updateSidebarStats(filtered) {
  document.getElementById('visible-count').textContent  = filtered.length;
  document.getElementById('high-count').textContent     = filtered.filter(r => r.severity === 'high').length;
  document.getElementById('verified-count').textContent = filtered.filter(r => r.status  === 'verified').length;
}

// ── Heatmap ───────────────────────────────────────────────────────────────────
async function toggleHeatmap(enabled) {
  if (!enabled) {
    if (heatLayer) { map.removeLayer(heatLayer); heatLayer = null; }
    return;
  }
  if (heatLayer) return;
  const res  = await fetch('/api/heatmap');
  const data = await res.json();
  if (data.length) {
    heatLayer = L.heatLayer(data, {
      radius: 25, blur: 20, maxZoom: 15,
      gradient: { 0.2:'#3B82F6', 0.5:'#F59E0B', 0.8:'#EF4444', 1.0:'#7F1D1D' },
    }).addTo(map);
  }
}

// ── Blackspots ────────────────────────────────────────────────────────────────
async function toggleBlackspots(enabled) {
  if (!enabled) {
    if (blackspotLayer) { map.removeLayer(blackspotLayer); blackspotLayer = null; }
    return;
  }
  if (blackspotLayer) return;
  const res  = await fetch('/api/blackspots');
  const data = await res.json();
  blackspotLayer = L.layerGroup();
  data.forEach(spot => {
    const radius = 200 + spot.count * 40;
    L.circle([spot.lat, spot.lon], {
      radius,
      color:       '#EF4444',
      fillColor:   '#EF4444',
      fillOpacity: 0.08,
      weight:      1.5,
      dashArray:   '4 4',
    })
    .bindPopup(`<div class="popup-title">⚡ Blackspot Zone</div>
      <div class="popup-row"><span class="popup-label">Hazards</span><span class="popup-value">${spot.count}</span></div>
      <div class="popup-row"><span class="popup-label">High sev.</span><span style="color:#EF4444;font-weight:600">${spot.high}</span></div>
      <div class="popup-row"><span class="popup-label">Types</span><span class="popup-value">${spot.types.join(', ')}</span></div>
    `)
    .addTo(blackspotLayer);
  });
  blackspotLayer.addTo(map);
}

// ── Satellite + Drone Fusion Layer ───────────────────────────────────────────
let satelliteTile  = null;
let darkTile       = null;
let satelliteFusionGroup = null;

const SATELLITE_ANOMALIES = [
  { lat: 13.0827, lng: 80.2707, city: 'Chennai', type: 'Thermal stress crack', severity: 'high',   conf: 88 },
  { lat: 12.9716, lng: 77.5946, city: 'Bengaluru', type: 'Subsidence zone',   severity: 'medium', conf: 74 },
  { lat: 28.6139, lng: 77.2090, city: 'Delhi',    type: 'Water ingress',     severity: 'high',   conf: 91 },
  { lat: 19.0760, lng: 72.8777, city: 'Mumbai',   type: 'Pavement fatigue',  severity: 'medium', conf: 67 },
  { lat: 17.3850, lng: 78.4867, city: 'Hyderabad',type: 'Pothole cluster',   severity: 'high',   conf: 93 },
  { lat: 13.0550, lng: 80.2707, city: 'Chennai',  type: 'Crack network',     severity: 'low',    conf: 61 },
  { lat: 12.9400, lng: 77.6000, city: 'Bengaluru',type: 'Road subsidence',   severity: 'medium', conf: 78 },
  { lat: 28.5900, lng: 77.2300, city: 'Delhi',    type: 'Surface erosion',   severity: 'low',    conf: 55 },
];

const DRONE_CORRIDORS = [
  { path: [[13.0827,80.2600],[13.0827,80.2707],[13.0827,80.2900]], city: 'Chennai NH-32' },
  { path: [[12.9716,77.5700],[12.9716,77.5946],[12.9716,77.6200]], city: 'Bengaluru ORR' },
  { path: [[28.6000,77.2000],[28.6139,77.2090],[28.6300,77.2200]], city: 'Delhi NH-44' },
];

function toggleSatelliteLayer(enabled) {
  if (!enabled) {
    if (satelliteTile) { map.removeLayer(satelliteTile); satelliteTile = null; }
    if (satelliteFusionGroup) { map.removeLayer(satelliteFusionGroup); satelliteFusionGroup = null; }
    if (darkTile && !map.hasLayer(darkTile)) darkTile.addTo(map);
    document.getElementById('satellite-panel')?.classList.add('hidden');
    return;
  }

  // Switch to satellite tiles (ESRI World Imagery - no key needed)
  if (darkTile) map.removeLayer(darkTile);
  satelliteTile = L.tileLayer(
    'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    { attribution: 'Tiles © Esri — Source: Esri, USGS, NOAA', maxZoom: 18, opacity: 0.85 }
  ).addTo(map);

  // Build fusion overlay group
  satelliteFusionGroup = L.layerGroup();

  // Satellite anomaly rings (thermal stress zones)
  SATELLITE_ANOMALIES.forEach((a, i) => {
    const sevColor = a.severity === 'high' ? '#a78bfa' : a.severity === 'medium' ? '#c4b5fd' : '#ddd6fe';
    const radius = a.severity === 'high' ? 600 : a.severity === 'medium' ? 400 : 250;

    // Outer detection ring
    L.circle([a.lat, a.lng], {
      radius,
      color:       sevColor,
      fillColor:   sevColor,
      fillOpacity: 0.06,
      weight:      1.5,
      dashArray:   '6 4',
    }).bindPopup(`
      <div class="popup-title">🛰️ Satellite Anomaly</div>
      <div class="popup-row"><span class="popup-label">Type</span><span class="popup-value">${a.type}</span></div>
      <div class="popup-row"><span class="popup-label">City</span><span class="popup-value">${a.city}</span></div>
      <div class="popup-row"><span class="popup-label">AI Confidence</span><span style="color:${sevColor};font-weight:700">${a.conf}%</span></div>
      <div class="popup-row"><span class="popup-label">Source</span><span class="popup-value">Sentinel-2 + Drone AI</span></div>
      <div style="margin-top:8px;font-size:10px;color:rgba(255,255,255,0.3)">Satellite pass: 2h ago · Unverified by citizen</div>
    `).addTo(satelliteFusionGroup);

    // Inner pulsing dot
    L.circleMarker([a.lat, a.lng], {
      radius: 5,
      color: sevColor,
      fillColor: sevColor,
      fillOpacity: 0.9,
      weight: 2,
    }).addTo(satelliteFusionGroup);
  });

  // Drone corridor paths
  DRONE_CORRIDORS.forEach(c => {
    L.polyline(c.path, {
      color: '#00D4FF',
      weight: 2,
      dashArray: '8 5',
      opacity: 0.6,
    }).bindPopup(`
      <div class="popup-title">🚁 Drone Corridor</div>
      <div class="popup-row"><span class="popup-label">Route</span><span class="popup-value">${c.city}</span></div>
      <div class="popup-row"><span class="popup-label">Status</span><span style="color:#00D4FF;font-weight:700">ACTIVE</span></div>
      <div class="popup-row"><span class="popup-label">Scan res.</span><span class="popup-value">0.5 m/px</span></div>
    `).addTo(satelliteFusionGroup);
  });

  satelliteFusionGroup.addTo(map);

  // Update panel
  const panel = document.getElementById('satellite-panel');
  if (panel) {
    panel.classList.remove('hidden');
    document.getElementById('sat-anomaly-count').textContent = SATELLITE_ANOMALIES.length;
    const list = document.getElementById('sat-anomaly-list');
    if (list) {
      list.innerHTML = SATELLITE_ANOMALIES.slice(0,4).map(a => {
        const c = a.severity === 'high' ? '#a78bfa' : a.severity === 'medium' ? '#c4b5fd' : '#ddd6fe';
        return `<div style="display:flex;justify-content:space-between;align-items:center;padding:4px 0;border-bottom:1px solid rgba(255,255,255,0.04)">
          <span style="color:rgba(255,255,255,0.55)">${a.city} · ${a.type}</span>
          <span style="color:${c};font-weight:700;font-size:10px">${a.conf}%</span>
        </div>`;
      }).join('');
    }
  }
}

// Store dark tile reference for toggling back from satellite
darkTile = _darkTileInitial;

// ── Filter checkbox handlers ──────────────────────────────────────────────────
function setupFilterGroup(selector, activeSet) {
  document.querySelectorAll(selector).forEach(cb => {
    cb.addEventListener('change', () => {
      const val = cb.value;
      if (val === 'all') {
        activeSet.clear();
        activeSet.add('all');
        document.querySelectorAll(selector).forEach(c => { c.checked = c.value === 'all'; });
      } else {
        activeSet.delete('all');
        document.querySelector(`${selector}[value="all"]`).checked = false;
        if (cb.checked) activeSet.add(val);
        else            activeSet.delete(val);
        if (activeSet.size === 0) {
          activeSet.add('all');
          document.querySelector(`${selector}[value="all"]`).checked = true;
        }
      }
      renderMarkers(allReports);
    });
  });
}

setupFilterGroup('.status-filter', activeStatus);
setupFilterGroup('.type-filter',   activeType);
setupFilterGroup('.sev-filter',    activeSeverity);

document.getElementById('heatmap-toggle')?.addEventListener('change', e => toggleHeatmap(e.target.checked));
document.getElementById('blackspot-toggle')?.addEventListener('change', e => toggleBlackspots(e.target.checked));
document.getElementById('satellite-toggle')?.addEventListener('change', e => toggleSatelliteLayer(e.target.checked));
document.getElementById('cluster-toggle')?.addEventListener('change', e => {
  useClusters = e.target.checked;
  renderMarkers(allReports);
});

// ── Sidebar toggle (mobile) ───────────────────────────────────────────────────
document.getElementById('open-sidebar')?.addEventListener('click', () => {
  document.getElementById('sidebar').style.transform = 'translateX(0)';
});
document.getElementById('close-sidebar')?.addEventListener('click', () => {
  document.getElementById('sidebar').style.transform = 'translateX(-100%)';
});

// ── Live refresh ──────────────────────────────────────────────────────────────
const REFRESH_INTERVAL = 30_000; // 30 seconds
let   lastKnownMaxId   = 0;
let   refreshTimer     = null;
let   liveEnabled      = true;

function updateLiveIndicator(active) {
  const dot  = document.getElementById('live-dot');
  const text = document.getElementById('live-text');
  if (!dot || !text) return;
  if (active) {
    dot.style.animation  = 'livePulse 1.4s ease-in-out infinite';
    dot.style.background = '#10B981';
    text.textContent     = 'LIVE';
  } else {
    dot.style.animation  = 'none';
    dot.style.background = '#6B7280';
    text.textContent     = 'PAUSED';
  }
}

function updateLastRefreshed() {
  const el = document.getElementById('last-refreshed');
  if (el) el.textContent = new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

async function pollReports() {
  if (!liveEnabled) return;
  try {
    const res  = await fetch('/api/reports');
    const data = await res.json();

    const maxId = data.reduce((m, r) => Math.max(m, r.id || 0), 0);
    const newCount = maxId - lastKnownMaxId;

    if (lastKnownMaxId > 0 && newCount > 0) {
      allReports = data;
      renderMarkers(allReports);
      window.showToast(`${newCount} new report${newCount > 1 ? 's' : ''} added to map`, 'info');
    } else if (lastKnownMaxId === 0) {
      // First load already done by loadReports(); just track the ID
      allReports = data;
    }

    lastKnownMaxId = maxId;
    updateLastRefreshed();
  } catch {
    // Silent on poll errors — don't spam toasts on network blip
  }
}

function startLiveRefresh() {
  liveEnabled = true;
  updateLiveIndicator(true);
  refreshTimer = setInterval(pollReports, REFRESH_INTERVAL);
}

function stopLiveRefresh() {
  liveEnabled = false;
  updateLiveIndicator(false);
  clearInterval(refreshTimer);
  refreshTimer = null;
}

// Live toggle button (wired in map.html via id="live-toggle")
document.getElementById('live-toggle')?.addEventListener('click', () => {
  if (liveEnabled) stopLiveRefresh();
  else             startLiveRefresh();
});

// ── Boot ──────────────────────────────────────────────────────────────────────
loadReports().then(() => {
  lastKnownMaxId = allReports.reduce((m, r) => Math.max(m, r.id || 0), 0);
  updateLastRefreshed();
  startLiveRefresh();
});

// Auto-fit to India on first load after 1s
setTimeout(() => {
  if (allReports.length > 0) {
    try {
      const validPoints = allReports
        .filter(r => r.latitude && r.longitude)
        .map(r => [r.latitude, r.longitude]);
      if (validPoints.length > 1) map.fitBounds(L.latLngBounds(validPoints), { padding: [40, 40] });
    } catch {}
  }
}, 1500);
