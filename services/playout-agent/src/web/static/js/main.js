// ═══════════════════════════════════════════════════════
// MediaPlayout Web Dashboard — main.js
// Espelho funcional da interface QML Desktop
// ═══════════════════════════════════════════════════════
const urlParams = new URLSearchParams(window.location.search);
const tokenFromUrl = urlParams.get('token');
if (tokenFromUrl) {
    localStorage.setItem('remote_control_token', tokenFromUrl);
}
let remoteToken = localStorage.getItem('remote_control_token') || '';

const socket = io({
    auth: { token: remoteToken }
});

socket.on('connect_error', (err) => {
    if (err && err.message && err.message.toLowerCase().includes('authentication')) {
        const token = prompt('🔒 Digite o token de segurança para acessar o controle remoto:');
        if (token) {
            localStorage.setItem('remote_control_token', token);
            socket.auth = { token };
            socket.connect();
        }
    }
});
let currentVolume = 100;
let activeMainTab = 'playlist';
let activeSideTab = 'explorer';
let currentTrackTitle = "";
let currentExplorerPath = "D:/RME OK";
let dynamicStreamUrl = "";
let volumeDebounce = null;
let monitorPressTimer = null;
let monitorLongPressed = false;

// v7.1: File Picker state
let pickerTargetInput = null;   // ID of the input field to populate
let pickerCurrentPath = '';     // Current browsing path in the picker
let pickerActive = false;       // Whether the file picker is open

let appState = {
    isPlaying: false,
    isPaused: false,
    isLocutorMode: false,
    currentTrack: "",
    currentArtist: "",
    currentTrackPath: "",
    nextTrack: "",
    position: 0,
    duration: 0,
    currentRating: 0,
    currentIndex: -1
};

// ═══════════════════════════════════════════════════════
// CLOCK (StatusBar)
// ═══════════════════════════════════════════════════════
function updateClock() {
    const now = new Date();
    const h = String(now.getHours()).padStart(2, '0');
    const m = String(now.getMinutes()).padStart(2, '0');
    const s = String(now.getSeconds()).padStart(2, '0');
    const el = document.getElementById('clockLabel');
    if (el) el.textContent = `${h}:${m}:${s}`;
}
setInterval(updateClock, 1000);
updateClock();

// ═══════════════════════════════════════════════════════
// SOCKET EVENTS
// ═══════════════════════════════════════════════════════
socket.on('connect', () => {
    console.log("[Socket] Conectado ✅");
    const dot = document.getElementById('statusDot');
    dot.style.background = '#00ff00';
    dot.style.boxShadow = '0 0 8px #00ff00aa';
    document.getElementById('stationMode').textContent = 'RaaS • Online';
    const badge = document.getElementById('modeBadge');
    badge.textContent = 'ONLINE';
    badge.classList.add('online');
    socket.emit('command', { cmd: 'listSavedPlaylists', args: [] });
    loadExplorerPath(currentExplorerPath);
});

socket.on('disconnect', () => {
    const dot = document.getElementById('statusDot');
    dot.style.background = '#ff0000';
    dot.style.boxShadow = '0 0 8px #ff0000aa';
    document.getElementById('stationMode').textContent = 'RaaS • Desconectado';
    const badge = document.getElementById('modeBadge');
    badge.textContent = 'OFFLINE';
    badge.classList.remove('online');
});

socket.on('state_update', (data) => fullSync(data));
socket.on('player_state', (data) => updatePlayerState(data));
socket.on('track_changed', (data) => {
    Object.assign(appState, data);
    updateNowPlaying();
});
socket.on('playlist_update', (data) => updatePlaylist(data.items));
socket.on('position_update', (data) => {
    appState.position = data.position || 0;
    appState.duration = data.duration || appState.duration;
    updateProgress();
});
socket.on('search_results', (results) => displayLibraryResults(results));
socket.on('history_update', (data) => updateHistory(data.items));
socket.on('events_update', (data) => updateEvents(data.items));
socket.on('daily_queue_update', (data) => updateDailyQueue(data.items));
socket.on('cartridge_update', (data) => updateCartridge(data.items));
socket.on('rating_update', (data) => {
    if (appState.currentTrackPath === data.path) {
        appState.currentRating = data.score;
        updateNowPlaying();
    }
});

// v7.0: Settings sync em tempo real
socket.on('settings_sync', (data) => {
    console.log('[Socket] Settings sync received');
    populateSettingsForm(data);
});

// P1-3: silence (dead air) supervision from the playout
const DEAD_AIR_MESSAGES = {
    alert: (s) => `⚠️ SILÊNCIO NO AR há ${s}s`,
    skip: (s) => `⏭️ Silêncio há ${s}s: pulando para o próximo item`,
    emergency: (s) => `🚨 Silêncio há ${s}s: playlist de emergência no ar`,
    emergency_unavailable: (s) => `🚨 Silêncio há ${s}s e SEM playlist de emergência configurada!`,
    recovered: () => '✅ Áudio restabelecido',
    blind: () => 'ℹ️ Sem medição de nível: detecção de silêncio indisponível',
};
socket.on('dead_air', (data) => {
    const fmt = DEAD_AIR_MESSAGES[data && data.state];
    if (fmt) showToast(fmt(Number(data.seconds) || 0));
});

socket.on('command_result', (data) => {
    console.log(`[Socket] Result:`, data);
    if (data.cmd === 'listSavedPlaylists') {
        const targetId = document.getElementById('playlistModal').classList.contains('active') ? 'modalPlaylistList' : 'savedPlaylists';
        displaySavedPlaylists(data.result || [], targetId);
    } else if (data.cmd === 'savePlaylistByName') {
        showToast('Playlist salva ✅');
    } else if (data.cmd === 'loadPlaylistByName') {
        showToast('Playlist carregada 💿');
    } else if (data.cmd === 'listDir') {
        if (pickerActive) {
            displayPickerResults(data.result);
        } else {
            displayExplorerResults(data.result);
        }
    } else if (data.cmd === 'getParentDir') {
        if (pickerActive && data.result) {
            pickerLoadPath(data.result);
        } else if (data.result) {
            loadExplorerPath(data.result);
        }
    } else if (data.cmd === 'getHistory') {
        updateHistory(data.result || []);
    } else if (data.cmd === 'getEvents') {
        updateEvents(data.result || []);
    } else if (data.cmd === 'getCartridges') {
        updateCartridge(data.result || []);
    } else if (data.cmd === 'getRanking') {
        updateRanking(data.result || []);
    } else if (data.cmd === 'getNewsCategories') {
        displayNewsCategories(data.result || []);
    } else if (data.cmd === 'getFilteredNews') {
        displayNewsList(data.result || []);
    } else if (data.cmd === 'getSettings') {
        populateSettingsForm(data.result || {});
    } else if (data.cmd === 'listPresets') {
        populatePresetSelect(data.result || []);
    } else if (data.cmd === 'loadPreset') {
        showToast('Preset carregado ✅');
    } else if (data.cmd === 'savePreset') {
        showToast('Preset salvo 💾');
        socket.emit('command', { cmd: 'listPresets', args: [] });
    } else if (data.cmd === 'deletePreset') {
        showToast('Preset removido 🗑️');
        socket.emit('command', { cmd: 'listPresets', args: [] });
    }
});

// ═══════════════════════════════════════════════════════
// FULL SYNC
// ═══════════════════════════════════════════════════════
function fullSync(data) {
    Object.assign(appState, data);
    if (data.currentTrack) currentTrackTitle = data.currentTrack;
    updatePlayerState(appState);
    updateNowPlaying();
    if (data.playlist) updatePlaylist(data.playlist);
    if (data.history) updateHistory(data.history);
    if (data.events) updateEvents(data.events);
    if (data.cartridges) updateCartridge(data.cartridges);
    if (data.dailyQueue) updateDailyQueue(data.dailyQueue);
    if (data.volume !== undefined) {
        currentVolume = data.volume;
        document.getElementById('volumeRange').value = currentVolume;
        document.getElementById('volLabel').textContent = currentVolume + '%';
    }
    if (data.streamingUrl) dynamicStreamUrl = data.streamingUrl;
    if (data.station) {
        const name = data.station.empresa?.nome_fantasia || 'MediaPlayout';
        document.getElementById('stationName').textContent = name;
    }
    if (data.nextTrack) {
        document.getElementById('nextTrackLabel').textContent = `Próxima: ${data.nextTrack}`;
    }
    // v7.0: Load settings on connect
    if (data.settings) populateSettingsForm(data.settings);
    // Load ranking on connect
    socket.emit('command', { cmd: 'getRanking', args: [] });
}

// ═══════════════════════════════════════════════════════
// PLAYER STATE
// ═══════════════════════════════════════════════════════
function updatePlayerState(data) {
    if (data.hasOwnProperty('isPlaying')) {
        appState.isPlaying = !!data.isPlaying;
        document.getElementById('playIcon').style.display = appState.isPlaying ? 'none' : 'block';
        document.getElementById('pauseIcon').style.display = appState.isPlaying ? 'block' : 'none';
        document.getElementById('playBtn').classList.toggle('playing', appState.isPlaying);
    }
    if (data.hasOwnProperty('isLocutorMode')) {
        appState.isLocutorMode = !!data.isLocutorMode;
        document.getElementById('locutorBtn').classList.toggle('active', appState.isLocutorMode);
    }
    if (data.hasOwnProperty('volume')) {
        currentVolume = data.volume;
        document.getElementById('volumeRange').value = currentVolume;
        document.getElementById('volLabel').textContent = currentVolume + '%';
    }
}

// ═══════════════════════════════════════════════════════
// NOW PLAYING & PROGRESS
// ═══════════════════════════════════════════════════════
function formatTime(ms) {
    if (!ms || isNaN(ms)) return "00:00";
    const totalSeconds = Math.floor(ms / 1000);
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

function updateNowPlaying() {
    const titleEl = document.getElementById('currentTrack');
    const artistEl = document.getElementById('currentArtist');
    const ratingEl = document.getElementById('currentRatingStars');

    if (appState.currentTrack) {
        currentTrackTitle = appState.currentTrack;
        titleEl.textContent = appState.currentTrack;
        artistEl.textContent = appState.currentArtist || "Artista Desconhecido";
        if (appState.currentTrackPath) {
            ratingEl.innerHTML = renderStars(appState.currentRating || 0, true, appState.currentTrackPath);
        } else {
            ratingEl.innerHTML = '';
        }
        document.getElementById('nextTrackLabel').textContent = `Próxima: ${appState.nextTrack || '--'}`;
    } else {
        currentTrackTitle = "";
        titleEl.textContent = "Nenhuma música";
        artistEl.textContent = "";
        ratingEl.innerHTML = '';
    }
    updateProgress();
    highlightCurrentTrack();
}

function updateProgress() {
    const pos = appState.position || 0;
    const dur = appState.duration || 0;
    const pct = dur > 0 ? (pos / dur) * 100 : 0;
    document.getElementById('progressBar').style.width = `${pct}%`;
    document.getElementById('timeElapsed').textContent = formatTime(pos);
    document.getElementById('timeDuration').textContent = formatTime(dur);
}

// ═══════════════════════════════════════════════════════
// RATING STARS
// ═══════════════════════════════════════════════════════
function renderStars(score, interactive, path) {
    let html = '';
    for (let i = 1; i <= 5; i++) {
        const clazz = i <= score ? 'star filled' : 'star';
        if (interactive && path) {
            html += `<span class="${clazz}" onclick="setRating('${path.replace(/\\/g, '/')}', ${i})">★</span>`;
        } else {
            html += `<span class="${clazz}">★</span>`;
        }
    }
    return html;
}

window.setRating = function (path, score) {
    socket.emit('command', { cmd: 'setRating', args: [path, score] });
    showToast(`Nota ${score} ★`);
};

// ═══════════════════════════════════════════════════════
// PLAYLIST
// ═══════════════════════════════════════════════════════
function escapeHtml(str) {
    return String(str ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function updatePlaylist(items) {
    const container = document.getElementById('playlistResults');
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Playlist vazia.</p>';
        return;
    }
    items.forEach((item, index) => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        if (item.title === currentTrackTitle || index === appState.currentIndex) {
            div.classList.add('active', 'playing-now');
        }
        const safeTitle = escapeHtml(item.title || 'Sem título');
        const safeArtist = escapeHtml(item.artist || '');
        const safeDuration = escapeHtml(item.duration || '');
        const ratingHtml = item.rating > 0 ? `<div class="rating-stars">${renderStars(item.rating, false)}</div>` : '';
        div.innerHTML = `
            <span class="item-index">${index + 1}</span>
            <div class="item-info">
                <span class="item-title">${safeTitle}</span>
                <span class="item-sub">${safeArtist}</span>
                ${ratingHtml}
            </div>
            <div class="item-actions">
                <span class="item-duration">${safeDuration}</span>
                <button class="icon-btn delete" title="Remover">
                    <svg viewBox="0 0 24 24" width="16" height="16"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
                </button>
            </div>
        `;
        const delBtn = div.querySelector('.icon-btn.delete');
        if (delBtn) delBtn.onclick = () => confirmRemove(index, item.title || '');
        div.ondblclick = () => { socket.emit('command', { cmd: 'playAtIndex', args: [index] }); };
        container.appendChild(div);
    });
}

function highlightCurrentTrack() {
    document.querySelectorAll('#playlistResults .item-card').forEach((card, i) => {
        const isActive = i === appState.currentIndex || card.querySelector('.item-title')?.innerText === currentTrackTitle;
        card.classList.toggle('active', isActive);
        card.classList.toggle('playing-now', isActive);
    });
}

// ═══════════════════════════════════════════════════════
// HISTORY
// ═══════════════════════════════════════════════════════
function updateHistory(items) {
    const container = document.getElementById('historyResults');
    if (!container) return;
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhuma música tocada ainda.</p>';
        return;
    }
    items.forEach((item, i) => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        div.innerHTML = `
            <span class="item-index" style="color: var(--text-muted);">${i + 1}</span>
            <div class="item-info">
                <span class="item-title">${item.title || item.name || 'Sem título'}</span>
                <span class="item-sub">${item.artist || ''} ${item.time ? '• ' + item.time : ''}</span>
            </div>
            <span class="item-duration">${item.duration || ''}</span>
        `;
        container.appendChild(div);
    });
}

function clearHistory() {
    if (confirm('Limpar todo o histórico?')) {
        socket.emit('command', { cmd: 'clearHistory', args: [] });
        showToast('Histórico limpo 🗑️');
    }
}

// ═══════════════════════════════════════════════════════
// EVENTS / AGENDA
// ═══════════════════════════════════════════════════════
function updateEvents(items) {
    const container = document.getElementById('eventsResults');
    if (!container) return;
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhum evento agendado.</p>';
        return;
    }
    // Store events data globally for edit access
    window._eventsData = items;
    items.forEach((item, i) => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        const isEnabled = item.enabled !== false;
        const opacityStyle = isEnabled ? '' : 'style="opacity:0.4"';
        // Format times
        const times = item.times || (item.time ? [item.time] : []);
        const timeStr = times.map(t => t.substring(0, 5)).join(', ');
        // Priority label
        const prioLabel = item.priority === 'high' ? '🔴' : '🟢';
        // Category label
        const catLabels = { playlist: '🎵', comercial: '📢', vinhetas: '🔔', noticias: '📰' };
        const catIcon = catLabels[item.category] || '📋';
        div.innerHTML = `
            <div class="item-info" ${opacityStyle}>
                <span class="item-title">${catIcon} ${item.name || 'Evento'}</span>
                <span class="item-sub">⏰ ${timeStr || '--:--'} ${prioLabel} ${item.category || ''}</span>
            </div>
            <div class="item-actions">
                <button class="icon-btn" onclick="openEventModal(${i})" title="Editar">✏️</button>
                <button class="icon-btn" onclick="toggleEvent(${i})" title="${isEnabled ? 'Desativar' : 'Ativar'}">
                    ${isEnabled ? '✅' : '⏸️'}
                </button>
                <button class="icon-btn delete" onclick="removeEvent(${i})" title="Remover">
                    <svg viewBox="0 0 24 24" width="16" height="16"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
                </button>
            </div>
        `;
        container.appendChild(div);
    });
}

function updateDailyQueue(items) {
    const container = document.getElementById('dailyQueueResults');
    if (!container) return;
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhum evento na fila de hoje.</p>';
        return;
    }
    items.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        const triggerTime = (item.trigger_time || '').substring(0, 5);
        const statusIcon = item.status === 'Reproduzido' ? '✅' : '⏳';
        const opacity = item.status === 'Reproduzido' ? 'style="opacity:0.5"' : '';
        div.innerHTML = `
            <div class="item-info" ${opacity}>
                <span class="item-title">${item.name || 'Evento'}</span>
                <span class="item-sub">⏰ ${triggerTime} ${statusIcon} ${item.status || ''}</span>
            </div>
        `;
        container.appendChild(div);
    });
}

function addEvent() { openEventModal(); }
function toggleEvent(index) { socket.emit('command', { cmd: 'toggleEvent', args: [index] }); }
function removeEvent(index) {
    if (confirm('Remover este evento?')) {
        socket.emit('command', { cmd: 'removeEvent', args: [index] });
        showToast('Evento removido 🗑️');
    }
}

// ═══════════════════════════════════════════════════════
// CARTRIDGE
// ═══════════════════════════════════════════════════════
function updateCartridge(items) {
    const container = document.getElementById('cartridgeGrid');
    if (!container) return;
    container.innerHTML = '';
    const count = (items && items.length > 0) ? items.length : 12;
    for (let i = 0; i < count; i++) {
        const item = items ? items[i] : null;
        const slot = document.createElement('div');
        const hasFile = item && (item.slotName || item.path);
        slot.className = 'cartridge-slot' + (hasFile ? ' loaded' : '');
        if (item && item.slotColor) slot.style.borderColor = item.slotColor;
        const label = (item && item.slotName) ? item.slotName : 'Vazio';
        slot.innerHTML = `
            <span class="slot-index">Slot ${i + 1}</span>
            <span class="slot-label">${label}</span>
            <span class="slot-key">${item ? item.slotKey || 'F' + (i + 1) : 'F' + (i + 1)}</span>
            <button class="slot-config" onclick="event.stopPropagation(); openCartridgeModal(${i}, '${(item && item.slotName || '').replace(/'/g, "\\'")}', '${item && item.slotColor || '#cc0000'}')" title="Configurar">⚙️</button>
        `;
        slot.onclick = () => {
            if (hasFile) {
                socket.emit('command', { cmd: 'playSlot', args: [i] });
                showToast(`Tocando Slot ${i + 1} 🎚️`);
            } else {
                openCartridgeModal(i, '', '#cc0000');
            }
        };
        container.appendChild(slot);
    }
}

// ═══════════════════════════════════════════════════════
// RANKING
// ═══════════════════════════════════════════════════════
function updateRanking(items) {
    const container = document.getElementById('rankingResults');
    if (!container) return;
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Sem dados de ranking ainda.</p>';
        return;
    }
    items.forEach((item, i) => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        const medal = i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : '';
        div.innerHTML = `
            <span class="item-index">${medal || (i + 1)}</span>
            <div class="item-info">
                <span class="item-title">${item.title || item.name || 'Sem título'}</span>
                <span class="item-sub">${item.artist || ''}</span>
            </div>
            <div class="item-actions">
                <span class="item-duration">${item.plays || item.count || 0}x</span>
                ${item.rating > 0 ? `<div class="rating-stars">${renderStars(item.rating, false)}</div>` : ''}
            </div>
        `;
        container.appendChild(div);
    });
}

// ═══════════════════════════════════════════════════════
// NEWS
// ═══════════════════════════════════════════════════════
function displayNewsCategories(categories) {
    // Simple implementation placeholder
}

function displayNewsList(items) {
    const container = document.getElementById('newsContent');
    if (!container) return;
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhuma notícia disponível.</p>';
        return;
    }
    items.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        div.innerHTML = `
            <div class="item-info">
                <span class="item-title">${item.title || 'Sem título'}</span>
                <span class="item-sub">${item.source || ''} ${item.time ? '• ' + item.time : ''}</span>
            </div>
        `;
        container.appendChild(div);
    });
}

// ═══════════════════════════════════════════════════════
// EXPLORER (Navegador de Pastas)
// ═══════════════════════════════════════════════════════
function loadExplorerPath(path) {
    currentExplorerPath = path;
    document.getElementById('explorerPath').innerText = path;
    socket.emit('command', { cmd: 'listDir', args: [path, "", "all"] });
}

function navigateUp() {
    socket.emit('command', { cmd: 'getParentDir', args: [currentExplorerPath] });
}

function displayExplorerResults(items) {
    const container = document.getElementById('explorerResults');
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Pasta vazia.</p>';
        return;
    }
    items.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        if (item.isFolder) {
            div.innerHTML = `
                <div class="item-info folder-icon" onclick="loadExplorerPath('${item.path}')">
                    <svg viewBox="0 0 24 24"><path d="M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z"></path></svg>
                    <span class="item-title" style="color:var(--accent);">${item.name}</span>
                </div>
            `;
        } else {
            div.innerHTML = `
                <div class="item-info">
                    <span class="item-title">${item.title || item.name}</span>
                    <span class="item-sub">${item.duration || '--:--'}</span>
                </div>
                <button class="icon-btn add" onclick="addToPlaylist('${item.path}')" title="Adicionar">
                    <svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"></path></svg>
                </button>
            `;
        }
        container.appendChild(div);
    });
}

// ═══════════════════════════════════════════════════════
// SEARCH & LIBRARY
// ═══════════════════════════════════════════════════════
function searchLibrary() {
    const query = document.getElementById('searchInput').value;
    if (!query || query.length < 2) return;
    // Mostrar skeleton no explorer results
    const container = document.getElementById('explorerResults');
    container.innerHTML = '<div class="skeleton"></div>'.repeat(5);
    // Atualizar path para indicar busca
    document.getElementById('explorerPath').innerText = `Buscando: "${query}"`;
    console.log('[Search] Sending query:', query);
    socket.emit('command', { cmd: 'searchLibrary', args: [query] });
}

function displayLibraryResults(results) {
    const container = document.getElementById('explorerResults');
    container.innerHTML = '';
    if (!results || results.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhum resultado.</p>';
        return;
    }
    results.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        div.innerHTML = `
            <div class="item-info">
                <span class="item-title">${item.title || item.name}</span>
                <span class="item-sub">${item.artist || ''}</span>
            </div>
            <button class="icon-btn add" onclick="addToPlaylist('${item.path}')" title="Adicionar">
                <svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"></path></svg>
            </button>
        `;
        container.appendChild(div);
    });
}

// ═══════════════════════════════════════════════════════
// PLAYLISTS SALVAS
// ═══════════════════════════════════════════════════════
function displaySavedPlaylists(files, targetId = 'savedPlaylists') {
    const container = document.getElementById(targetId);
    if (!container) return;
    container.innerHTML = '';
    if (!files || files.length === 0) {
        container.innerHTML = '<p class="empty-state" style="padding:10px;">Nenhuma playlist salva.</p>';
        return;
    }
    files.forEach(file => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        div.innerHTML = `
            <div class="item-info">
                <span class="item-title" style="font-size:0.82rem;">${file}</span>
            </div>
            <button class="icon-btn add" onclick="loadPlaylist('${file}')" title="Carregar">
                <svg viewBox="0 0 24 24"><polyline points="9 11 12 14 22 4"></polyline><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"></path></svg>
            </button>
        `;
        container.appendChild(div);
    });
}

function openPlaylistModal() {
    document.getElementById('playlistModal').classList.add('active');
    socket.emit('command', { cmd: 'listSavedPlaylists', args: [] });
}
function closePlaylistModal() {
    document.getElementById('playlistModal').classList.remove('active');
}

function loadPlaylist(name) {
    socket.emit('command', { cmd: 'loadPlaylistByName', args: [name] });
    showToast(`Carregando: ${name} 💿`);
    closePlaylistModal();
    switchMainTab('playlist');
}

function saveCurrentPlaylist() {
    const name = prompt("Nome da Playlist:");
    if (name) {
        socket.emit('command', { cmd: 'savePlaylistByName', args: [name] });
        showToast(`Playlist salva: ${name} ✅`);
        setTimeout(() => socket.emit('command', { cmd: 'listSavedPlaylists', args: [] }), 500);
    }
}

// ═══════════════════════════════════════════════════════
// PLAYLIST ACTIONS
// ═══════════════════════════════════════════════════════
function addToPlaylist(path) {
    socket.emit('command', { cmd: 'addToPlaylist', args: [path] });
    showToast('Adicionado ✅');
}

function confirmRemove(index, title) {
    if (confirm(`Remover "${title}"?`)) {
        socket.emit('command', { cmd: 'removeFromPlaylist', args: [index] });
        showToast('Removido 🗑️');
    }
}

// ═══════════════════════════════════════════════════════
// TRANSPORT CONTROLS
// ═══════════════════════════════════════════════════════
function sendCmd(cmd) {
    socket.emit('command', { cmd: cmd, args: [] });
}

function togglePlay() {
    const nextCmd = appState.isPlaying ? 'pause' : 'play';
    sendCmd(nextCmd);
}

function setVolume(val) {
    const v = Math.round(Number(val));
    if (isNaN(v)) return;
    currentVolume = v;
    document.getElementById('volLabel').textContent = v + '%';
    // Debounce: enviar no máximo a cada 100ms
    if (volumeDebounce) clearTimeout(volumeDebounce);
    volumeDebounce = setTimeout(() => {
        console.log('[Volume] Sending to backend:', v);
        socket.emit('command', { cmd: 'setVolume', args: [v] });
    }, 100);
}

function toggleLocutor() {
    socket.emit('command', { cmd: 'toggleLocutorMode', args: [] });
}

// ═══════════════════════════════════════════════════════
// MONITOR (Live Stream)
// ═══════════════════════════════════════════════════════
function toggleMonitor() {
    if (monitorLongPressed) {
        monitorLongPressed = false;
        return;
    }
    const audio = document.getElementById('audioMonitor');
    const btn = document.getElementById('monitorBtn');
    if (!audio || !btn) return;
    if (audio.paused) {
        const customUrl = localStorage.getItem('customStreamUrl');
        const urlToPlay = customUrl || dynamicStreamUrl;
        if (!urlToPlay) {
            showToast("Streaming não disponível 📡");
            return;
        }
        audio.src = urlToPlay;
        audio.play().then(() => {
            btn.classList.add('active');
            showToast("Ouvindo ao vivo 🎧");
        }).catch(() => showToast("Erro ao conectar no áudio."));
    } else {
        audio.pause();
        audio.src = "";
        btn.classList.remove('active');
        showToast("Monitor desligado.");
    }
}

// ═══════════════════════════════════════════════════════
// TAB SWITCHING
// ═══════════════════════════════════════════════════════
function switchMainTab(tab) {
    activeMainTab = tab;
    document.querySelectorAll('.main-tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
    document.getElementById('playlistSection').classList.toggle('active', tab === 'playlist');
    document.getElementById('newsSection').classList.toggle('active', tab === 'news');
    if (tab === 'news') {
        socket.emit('command', { cmd: 'getFilteredNews', args: ['geral', '', [], 'nacional'] });
    }
}

function switchSideTab(tab) {
    activeSideTab = tab;
    document.querySelectorAll('.side-tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
    document.querySelectorAll('.side-content').forEach(s => s.classList.remove('active'));
    document.getElementById(tab + 'Tab').classList.add('active');

    // Lazy-load data
    if (tab === 'history') socket.emit('command', { cmd: 'getHistory', args: [] });
    if (tab === 'events') {
        socket.emit('command', { cmd: 'getEvents', args: [] });
        socket.emit('command', { cmd: 'getDailyQueue', args: [] });
    }
    if (tab === 'cartridge') socket.emit('command', { cmd: 'getCartridges', args: [] });
    if (tab === 'ranking') socket.emit('command', { cmd: 'getRanking', args: [] });
    if (tab === 'explorer') {
        loadExplorerPath(currentExplorerPath);
        socket.emit('command', { cmd: 'listSavedPlaylists', args: [] });
    }
    if (tab === 'settings') {
        socket.emit('command', { cmd: 'getSettings', args: [] });
        socket.emit('command', { cmd: 'listPresets', args: [] });
    }
}

// ═══════════════════════════════════════════════════════
// TOAST
// ═══════════════════════════════════════════════════════
function showToast(msg) {
    const old = document.querySelector('.toast');
    if (old) old.remove();
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerText = msg;
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.classList.add('fade-out');
        setTimeout(() => toast.remove(), 400);
    }, 2200);
}

// ═══════════════════════════════════════════════════════
// SETTINGS (v7.0)
// ═══════════════════════════════════════════════════════
let _settingsData = {};

function populateSettingsForm(data) {
    _settingsData = data;
    // String fields
    const strings = ['stationName', 'masterFolder', 'startupMode', 'audioMode', 'weatherCity', 'newsHourSource'];
    strings.forEach(k => {
        const el = document.getElementById('cfg_' + k);
        if (el && data[k] !== undefined) el.value = data[k];
    });
    // Number fields
    const nums = { audioPreamp: 1, songAnnouncerFrequency: 1, newsHourMaxNews: 1, newsCacheInterval: 1 };
    Object.keys(nums).forEach(k => {
        const el = document.getElementById('cfg_' + k);
        if (el && data[k] !== undefined) {
            el.value = data[k];
            if (el.nextElementSibling) el.nextElementSibling.textContent = data[k] + (k === 'audioPreamp' ? 'dB' : '');
        }
    });
    // Fade (ms -> s)
    const fadeIn = document.getElementById('cfg_fadeInDuration');
    if (fadeIn && data.fadeInDuration !== undefined) fadeIn.value = (data.fadeInDuration / 1000).toFixed(1);
    const fadeOut = document.getElementById('cfg_fadeOutDuration');
    if (fadeOut && data.fadeOutDuration !== undefined) fadeOut.value = (data.fadeOutDuration / 1000).toFixed(1);
    // Boolean fields
    const bools = ['lowCutEnabled', 'aiEnabled', 'songAnnouncerEnabled', 'weatherEnabled', 'newsHourEnabled'];
    bools.forEach(k => {
        const el = document.getElementById('cfg_' + k);
        if (el && data[k] !== undefined) el.checked = !!data[k];
    });
}

function toggleSettingsGroup(titleEl) {
    titleEl.parentElement.classList.toggle('open');
}

function updateSetting(key, value) {
    const data = {};
    data[key] = value;
    socket.emit('command', { cmd: 'updateSettings', args: [data] });
}

function updateSettingNum(key, value) {
    const data = {};
    data[key] = parseFloat(value);
    socket.emit('command', { cmd: 'updateSettings', args: [data] });
}

function updateSettingBool(key, value) {
    const data = {};
    data[key] = !!value;
    socket.emit('command', { cmd: 'updateSettings', args: [data] });
}

// Presets
function populatePresetSelect(presets) {
    const sel = document.getElementById('presetSelect');
    sel.innerHTML = '<option value="">Selecionar preset...</option>';
    presets.forEach(p => {
        const opt = document.createElement('option');
        opt.value = p.name;
        opt.textContent = p.name;
        sel.appendChild(opt);
    });
}

function saveNewPreset() {
    const name = document.getElementById('presetNameInput').value.trim();
    if (!name) { showToast('Digite um nome para o preset'); return; }
    socket.emit('command', { cmd: 'savePreset', args: [name] });
    document.getElementById('presetNameInput').value = '';
}

function loadSelectedPreset() {
    const name = document.getElementById('presetSelect').value;
    if (!name) { showToast('Selecione um preset primeiro'); return; }
    socket.emit('command', { cmd: 'loadPreset', args: [name] });
}

function deleteSelectedPreset() {
    const name = document.getElementById('presetSelect').value;
    if (!name) { showToast('Selecione um preset primeiro'); return; }
    if (confirm(`Excluir preset "${name}"?`)) {
        socket.emit('command', { cmd: 'deletePreset', args: [name] });
    }
}

// Export / Import
function exportSettings() {
    socket.emit('command', { cmd: 'getSettings', args: [] });
    // Wait for result via command_result
    const handler = (data) => {
        if (data.cmd === 'getSettings') {
            socket.off('command_result', handler);
            const blob = new Blob([JSON.stringify(data.result, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'mediaplayout_config.json';
            a.click();
            URL.revokeObjectURL(url);
            showToast('Configurações exportadas 📤');
        }
    };
    socket.on('command_result', handler);
}

function importSettings(event) {
    const file = event.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            const data = JSON.parse(e.target.result);
            socket.emit('sync_config', data);
            showToast('Configurações importadas e sincronizadas 📥');
        } catch (err) {
            showToast('Erro ao importar: arquivo inválido');
        }
    };
    reader.readAsText(file);
    event.target.value = '';
}

// ═══════════════════════════════════════════════════════
// EVENT MODAL (v7.1)
// ═══════════════════════════════════════════════════════
function openEventModal(editIndex) {
    // editIndex = undefined -> criar novo; editIndex = number -> editar existente
    window._editingEventIndex = (editIndex !== undefined) ? editIndex : -1;
    const isEdit = window._editingEventIndex >= 0;
    const evt = isEdit ? (window._eventsData || [])[editIndex] : null;

    document.getElementById('evtName').value = evt ? evt.name || '' : '';
    document.getElementById('evtCategory').value = evt ? evt.category || 'playlist' : 'playlist';
    document.getElementById('evtTimes').value = evt ? (evt.times || []).map(t => t.substring(0, 5)).join(', ') : '';
    document.getElementById('evtPriority').value = evt ? evt.priority || 'low' : 'low';
    document.getElementById('evtPath').value = evt ? (evt.params && evt.params.path || '') : '';
    onEvtCategoryChange();
    // Set weekday checkboxes
    const weekdays = evt ? evt.weekdays || [0, 1, 2, 3, 4, 5, 6] : [0, 1, 2, 3, 4, 5, 6];
    document.querySelectorAll('#evtWeekdays input').forEach(cb => {
        cb.checked = weekdays.includes(parseInt(cb.value));
    });
    // Update modal title
    const titleEl = document.querySelector('#eventModal .modal-header h3');
    if (titleEl) titleEl.textContent = isEdit ? '✏️ Editar Evento' : '📅 Novo Evento';
    document.getElementById('eventModal').classList.add('active');
}

function closeEventModal() {
    document.getElementById('eventModal').classList.remove('active');
}

function onEvtCategoryChange() {
    const cat = document.getElementById('evtCategory').value;
    // Hide path for 'noticias' category (uses IA, no file path needed)
    document.getElementById('evtPathGroup').style.display = (cat === 'noticias') ? 'none' : '';
}

function submitEvent() {
    const name = document.getElementById('evtName').value.trim();
    if (!name) { showToast('Digite um nome para o evento'); return; }

    const timesRaw = document.getElementById('evtTimes').value.trim();
    if (!timesRaw) { showToast('Informe pelo menos um horário'); return; }

    const times = timesRaw.split(',').map(t => {
        t = t.trim();
        // Accept HH:MM and append :00
        if (/^\d{2}:\d{2}$/.test(t)) t += ':00';
        return t;
    });

    const weekdays = [];
    document.querySelectorAll('#evtWeekdays input:checked').forEach(cb => weekdays.push(parseInt(cb.value)));
    if (weekdays.length === 0) { showToast('Selecione pelo menos um dia da semana'); return; }

    const category = document.getElementById('evtCategory').value;
    const priority = document.getElementById('evtPriority').value;
    const path = document.getElementById('evtPath').value.trim();

    const eventData = {
        name: name,
        times: times,
        weekdays: weekdays,
        category: category,
        priority: priority,
        enabled: true,
        action: category === 'noticias' ? 'radio_ia' : 'play',
        params: { path: path }
    };

    const isEdit = window._editingEventIndex >= 0;
    if (isEdit) {
        socket.emit('command', { cmd: 'updateEvent', args: [window._editingEventIndex, eventData] });
        showToast('Evento atualizado ✅');
    } else {
        socket.emit('command', { cmd: 'addEvent', args: [eventData] });
        showToast('Evento criado ✅');
    }
    closeEventModal();

    // Refresh events list
    setTimeout(() => {
        socket.emit('command', { cmd: 'getEvents', args: [] });
        socket.emit('command', { cmd: 'getDailyQueue', args: [] });
    }, 500);
}

// ═══════════════════════════════════════════════════════
// CARTRIDGE MODAL (v7.1)
// ═══════════════════════════════════════════════════════
function openCartridgeModal(index, currentName, currentColor) {
    document.getElementById('cartSlotIndex').value = index;
    document.getElementById('cartSlotPath').value = '';
    document.getElementById('cartSlotColor').value = currentColor || '#cc0000';
    document.getElementById('cartridgeModalTitle').textContent = `Configurar Slot ${index + 1} (F${index + 1})`;
    document.getElementById('cartridgeModal').classList.add('active');
}

function closeCartridgeModal() {
    document.getElementById('cartridgeModal').classList.remove('active');
}

function submitCartridgeSlot() {
    const index = parseInt(document.getElementById('cartSlotIndex').value);
    const path = document.getElementById('cartSlotPath').value.trim();
    const color = document.getElementById('cartSlotColor').value;

    if (!path) { showToast('Informe o caminho do arquivo'); return; }

    socket.emit('command', { cmd: 'loadSlot', args: [index, path] });
    socket.emit('command', { cmd: 'setSlotColor', args: [index, color] });
    closeCartridgeModal();
    showToast(`Slot ${index + 1} configurado ✅`);

    // Refresh cartridge
    setTimeout(() => socket.emit('command', { cmd: 'getCartridges', args: [] }), 300);
}

function clearCartridgeSlot() {
    const index = parseInt(document.getElementById('cartSlotIndex').value);
    if (confirm(`Limpar Slot ${index + 1}?`)) {
        socket.emit('command', { cmd: 'clearSlot', args: [index] });
        closeCartridgeModal();
        showToast(`Slot ${index + 1} limpo 🗑️`);
        setTimeout(() => socket.emit('command', { cmd: 'getCartridges', args: [] }), 300);
    }
}

// ═══════════════════════════════════════════════════════
// FILE PICKER MODAL (v7.1)
// ═══════════════════════════════════════════════════════
function openFilePicker(targetInputId) {
    pickerTargetInput = targetInputId;
    pickerActive = true;
    // Start browsing from the current explorer path (user's library root)
    pickerCurrentPath = currentExplorerPath || 'D:/RME OK';
    document.getElementById('pickerPath').textContent = pickerCurrentPath;
    document.getElementById('pickerSearch').value = '';
    document.getElementById('pickerResults').innerHTML = '<div class="skeleton"></div>'.repeat(4);
    document.getElementById('filePickerModal').classList.add('active');
    // Load the initial directory
    socket.emit('command', { cmd: 'listDir', args: [pickerCurrentPath, '', 'all'] });
}

function closeFilePicker() {
    pickerActive = false;
    pickerTargetInput = null;
    document.getElementById('filePickerModal').classList.remove('active');
}

function pickerLoadPath(path) {
    pickerCurrentPath = path;
    document.getElementById('pickerPath').textContent = path;
    document.getElementById('pickerResults').innerHTML = '<div class="skeleton"></div>'.repeat(4);
    socket.emit('command', { cmd: 'listDir', args: [path, '', 'all'] });
}

function pickerNavigateUp() {
    socket.emit('command', { cmd: 'getParentDir', args: [pickerCurrentPath] });
}

function pickerSearchLibrary() {
    const query = document.getElementById('pickerSearch').value.trim();
    if (!query || query.length < 2) return;
    document.getElementById('pickerPath').textContent = `Buscando: "${query}"`;
    document.getElementById('pickerResults').innerHTML = '<div class="skeleton"></div>'.repeat(5);
    socket.emit('command', { cmd: 'listDir', args: [pickerCurrentPath, query, 'all'] });
}

function displayPickerResults(items) {
    const container = document.getElementById('pickerResults');
    container.innerHTML = '';
    if (!items || items.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhum arquivo encontrado.</p>';
        return;
    }
    items.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item-card pulse-in';
        const escapedPath = (item.path || '').replace(/\\/g, '/').replace(/'/g, "\\'");
        if (item.isFolder) {
            div.innerHTML = `
                <div class="item-info folder-icon" style="cursor:pointer;flex:1" onclick="pickerLoadPath('${escapedPath}')">
                    <svg viewBox="0 0 24 24"><path d="M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z"></path></svg>
                    <span class="item-title" style="color:var(--accent);">${item.name}</span>
                </div>
                <button class="icon-btn add" onclick="pickerSelectPath('${escapedPath}')" title="Selecionar esta pasta">
                    <svg viewBox="0 0 24 24"><path d="M5 12l5 5L20 7"></path></svg>
                </button>
            `;
        } else {
            div.innerHTML = `
                <div class="item-info" style="flex:1">
                    <span class="item-title">${item.title || item.name}</span>
                    <span class="item-sub">${item.duration || '--:--'}</span>
                </div>
                <button class="icon-btn add" onclick="pickerSelectPath('${escapedPath}')" title="Selecionar">
                    <svg viewBox="0 0 24 24"><path d="M5 12l5 5L20 7"></path></svg>
                </button>
            `;
        }
        container.appendChild(div);
    });
}

function pickerSelectPath(path) {
    if (pickerTargetInput) {
        document.getElementById(pickerTargetInput).value = path;
    }
    closeFilePicker();
    showToast('Arquivo selecionado ✅');
}

// ═══════════════════════════════════════════════════════
// MONITOR LONG PRESS CONFIG (v7.7)
// ═══════════════════════════════════════════════════════
function initMonitorLongPress() {
    const btn = document.getElementById('monitorBtn');
    if (!btn) return;

    const startPress = (e) => {
        monitorLongPressed = false;
        if (monitorPressTimer) clearTimeout(monitorPressTimer);
        
        btn.style.transition = 'transform 3s linear, box-shadow 3s linear';
        btn.style.transform = 'scale(1.25)';
        btn.style.boxShadow = '0 0 20px rgba(255, 204, 0, 0.8)';
        
        monitorPressTimer = setTimeout(() => {
            monitorLongPressed = true;
            btn.style.transform = 'scale(1)';
            btn.style.boxShadow = 'none';
            btn.style.transition = 'all 0.2s ease';
            openMonitorSettingsModal();
        }, 3000);
    };

    const cancelPress = (e) => {
        if (monitorPressTimer) {
            clearTimeout(monitorPressTimer);
            monitorPressTimer = null;
        }
        btn.style.transform = 'scale(1)';
        btn.style.boxShadow = 'none';
        btn.style.transition = 'all 0.2s ease';
    };

    btn.addEventListener('mousedown', startPress);
    btn.addEventListener('touchstart', startPress, { passive: true });

    btn.addEventListener('mouseup', cancelPress);
    btn.addEventListener('mouseleave', cancelPress);
    btn.addEventListener('touchend', cancelPress);
    btn.addEventListener('touchcancel', cancelPress);
}

function openMonitorSettingsModal() {
    const modal = document.getElementById('monitorSettingsModal');
    if (!modal) return;
    
    // Escuta local
    const customUrl = localStorage.getItem('customStreamUrl') || "";
    document.getElementById('cfgListenUrl').value = customUrl;
    
    // Configurações globais do VPS (recebidas via appState.station)
    if (appState.station && appState.station.streaming) {
        const s = appState.station.streaming;
        document.getElementById('cfgServerAddress').value = s.servidor_endereco || "";
        document.getElementById('cfgServerPort').value = s.porta || "";
        document.getElementById('cfgServerMount').value = s.mount_point || "";
    }
    
    modal.classList.add('active');
    showToast("Configurações do Monitor 🎧");
}

function closeMonitorSettingsModal() {
    const modal = document.getElementById('monitorSettingsModal');
    if (modal) modal.classList.remove('active');
}

function saveMonitorSettings() {
    // 1. Salvar escuta local
    const customUrl = document.getElementById('cfgListenUrl').value.trim();
    if (customUrl) {
        localStorage.setItem('customStreamUrl', customUrl);
    } else {
        localStorage.removeItem('customStreamUrl');
    }
    
    // 2. Salvar VPS global no backend
    const host = document.getElementById('cfgServerAddress').value.trim();
    const portStr = document.getElementById('cfgServerPort').value.trim();
    const port = portStr ? parseInt(portStr) : 80;
    const mount = document.getElementById('cfgServerMount').value.trim();
    
    if (host) {
        socket.emit('command', { cmd: 'station_service.updateField', args: ['streaming', 'servidor_endereco', host] });
        socket.emit('command', { cmd: 'station_service.updateField', args: ['streaming', 'porta', port] });
        socket.emit('command', { cmd: 'station_service.updateField', args: ['streaming', 'mount_point', mount] });
        socket.emit('command', { cmd: 'station_service.saveProfile', args: [] });
    }
    
    // Atualizar URL local ativa imediatamente
    const finalUrl = customUrl || dynamicStreamUrl;
    
    showToast("Configurações salvas com sucesso ✅");
    closeMonitorSettingsModal();
    
    // Atualiza o estado forçando reload do streaming se ativo
    const audio = document.getElementById('audioMonitor');
    if (audio && !audio.paused) {
        audio.pause();
        audio.src = finalUrl;
        audio.play().catch(() => {});
    }
}

// Inicializa a escuta de clique longo no fone de ouvido
initMonitorLongPress();
