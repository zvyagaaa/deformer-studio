/* DeFormer Studio — tiny zero-build SPA. */
(() => {
  'use strict';

  // ------------------------------------------------------------------ metadata
  const STEMS = [
    { name: 'drums', ru: 'Барабаны', en: 'Drums', color: '#ff7a8a' },
    { name: 'bass', ru: 'Бас', en: 'Bass', color: '#ffb547' },
    { name: 'vocals', ru: 'Вокал', en: 'Vocals', color: '#3dd6c6' },
    { name: 'piano', ru: 'Пианино', en: 'Piano', color: '#a78bfa' },
    { name: 'ac_guitar', ru: 'Акуст. гитара', en: 'Acoustic guitar', color: '#f472b6' },
    { name: 'e_guitar', ru: 'Электр. гитара', en: 'Electric guitar', color: '#fb923c' },
    { name: 'wind', ru: 'Духовые', en: 'Wind', color: '#60a5fa' },
    { name: 'pitched_perc', ru: 'Перкуссия (тоновая)', en: 'Pitched perc', color: '#facc15' },
    { name: 'keys', ru: 'Клавишные', en: 'Keys', color: '#34d399' },
    { name: 'sitar', ru: 'Ситар', en: 'Sitar', color: '#c084fc' },
    { name: 'sfx', ru: 'Эффекты / SFX', en: 'SFX', color: '#94a3b8' },
    { name: 'strings', ru: 'Струнные', en: 'Strings', color: '#38bdf8' },
  ];
  const STEM_BY_NAME = Object.fromEntries(STEMS.map(s => [s.name, s]));
  const DEFAULT_OUTPUTS = STEMS.map(s => s.name).concat('instrumental');

  const I18N = {
    ru: {
      tagline: '12 стэмов из одной песни — локально',
      modelLabel: 'Модель',
      gpuMode: 'Профиль GPU',
      perf_eco: 'Экономно · 4.6 ГБ',
      perf_fast: 'Крупные чанки · ≈5.8 ГБ',
      perf_hint_eco: 'Пик DeFormer-S ≈4.6 ГБ, DeFormer-M ≈7.4 ГБ (плюс ~0.4 ГБ на систему).',
      perf_hint_fast: 'Больше VRAM, но на RTX 3060 скорость почти та же. Применится к следующему треку.',
      engineNotLoaded: 'Движок DeFormer ещё не загружен',
      engineNotLoadedText: 'Для первого запуска скачайте веса модели — один раз (184 МБ). Без них разделение не начнётся.',
      addTitle: 'Добавить треки',
      dropTitle: 'Перетащите аудио сюда',
      dropSub: 'или нажмите, чтобы выбрать файлы',
      whatYouGet: 'Что получится',
      stemsHint: 'Нажмите на стэм, чтобы включить или выключить его. По умолчанию выбраны все.',
      stemsNone: 'Выберите хотя бы один стэм',
      startQueue: 'Запустить очередь',
      stopQueue: 'Остановить',
      modelMissing: 'Веса модели ещё не скачаны.',
      downloadModel: 'Скачать {name} · {size} МБ',
      downloadingModel: 'Скачиваю… {p}%',
      downloadFailed: 'Не удалось скачать: {err}',
      privacy: 'Аудио никуда не отправляется. Всё считается на этом компьютере.',
      queueTitle: 'Очередь',
      emptyTitle: 'Пока пусто',
      emptyText: 'Добавьте аудиофайл слева. DeFormer разложит его на 12 инструментальных дорожек и отдельно соберёт инструментал без вокала.',
      footnote: 'DeFormer Studio · работает офлайн · модель DeFormer: CC-BY-NC 4.0',
      openFolder: 'Открыть папку',
      loadingStems: 'Загружаю стэмы для прослушивания…',
      transportHint: 'S — соло, M — заглушить',
      stemCol: 'Дорожка',
      waveCol: 'Волна / громкость',
      mixerNote: 'Instrumental по умолчанию заглушён: он собран из этих же стэмов без вокала, чтобы не суммироваться с ними. Нажмите S на instrumental, чтобы услышать минус.',
      ready: 'Готов к запуску',
      queued: 'В очереди',
      running: 'Разделяю…',
      done: 'Готово',
      failed: 'Ошибка',
      cancelled: 'Отменено',
      stage_loading_model: 'Загружаю модель DeFormer…',
      stage_reading: 'Читаю аудиофайл…',
      stage_separating: 'Разделяю на 12 стэмов…',
      stage_writing: 'Записываю дорожки…',
      stage_queued: 'Ждёт своей очереди',
      stage_done: 'Готово',
      stage_failed: 'Ошибка',
      stage_cancelled: 'Отменено',
      stage_ready: 'Готов к запуску',
      openResults: 'Открыть результат',
      cancel: 'Отменить',
      rerun: 'Повторить',
      remove: 'Убрать из списка',
      progress: '{p}%',
      metaReady: '{dur} · {size}',
      metaDone: '{dur} · {size} · файлов: {n} · {elapsed} с',
      metaModel: '{model}',
      queueMetaIdle: 'треков: {total}',
      queueMetaActive: 'выполняется: {running} · в очереди: {queued}',
      uploadOne: 'Загружаю {name}…',
      uploadingCount: 'Загружаю файл {i} из {n}…',
      noTracksToStart: 'Нет треков, которые можно запустить',
      started: 'Очередь запущена',
      stopped: 'Очередь остановлена',
      removed: 'Трек убран из списка',
      uploadFailed: 'Не удалось добавить «{name}»: {err}',
      noFolder: 'Папка с результатом не найдена',
      resultMeta: '{model} · {dur} · {elapsed} с · {sr} Гц',
      instrumental: 'Инструментал',
      instrumentalTag: 'всё, кроме вокала',
      model_s_note: 'Быстрая и экономная — влезает в 12 ГБ VRAM.',
      model_m_note: 'Качество выше, но памяти и времени нужно больше.',
      params: '{params} параметров',
      download: '↓ WAV',
      modelNotReady: 'Модель не скачана',
      audioFailed: 'Не удалось загрузить аудио для микшера: {err}',
    },
    en: {
      tagline: '12 stems from one song — locally',
      modelLabel: 'Model',
      gpuMode: 'GPU profile',
      perf_eco: 'Economy · 4.6 GB',
      perf_fast: 'Large chunks · ≈5.8 GB',
      perf_hint_eco: 'Peak DeFormer-S ≈4.6 GB, DeFormer-M ≈7.4 GB (plus ~0.4 GB for the system).',
      perf_hint_fast: 'More VRAM, but on an RTX 3060 speed is about the same. Applies to the next track.',
      engineNotLoaded: 'DeFormer engine is not loaded yet',
      engineNotLoadedText: 'On first launch download the model weights once (184 MB). Without them separation cannot start.',
      addTitle: 'Add tracks',
      dropTitle: 'Drop audio here',
      dropSub: 'or click to choose files',
      whatYouGet: 'What you get',
      stemsHint: 'Click a stem to toggle it on or off. All are selected by default.',
      stemsNone: 'Select at least one output',
      startQueue: 'Start queue',
      stopQueue: 'Stop',
      modelMissing: 'Model weights are not downloaded yet.',
      downloadModel: 'Download {name} · {size} MB',
      downloadingModel: 'Downloading… {p}%',
      downloadFailed: 'Download failed: {err}',
      privacy: 'Audio never leaves this computer. Everything runs locally.',
      queueTitle: 'Queue',
      emptyTitle: 'Nothing here yet',
      emptyText: 'Add an audio file on the left. DeFormer will split it into 12 instrument stems and build an instrumental without vocals.',
      footnote: 'DeFormer Studio · offline · DeFormer model: CC-BY-NC 4.0',
      openFolder: 'Open folder',
      loadingStems: 'Loading stems for playback…',
      transportHint: 'S — solo, M — mute',
      stemCol: 'Track',
      waveCol: 'Waveform / volume',
      mixerNote: 'The instrumental is muted by default: it is built from these same stems without vocals, so it would double them. Hit S on instrumental to hear the karaoke track.',
      ready: 'Ready to run',
      queued: 'Queued',
      running: 'Separating…',
      done: 'Done',
      failed: 'Failed',
      cancelled: 'Cancelled',
      stage_loading_model: 'Loading DeFormer model…',
      stage_reading: 'Reading audio file…',
      stage_separating: 'Separating into 12 stems…',
      stage_writing: 'Writing tracks…',
      stage_queued: 'Waiting in queue',
      stage_done: 'Done',
      stage_failed: 'Failed',
      stage_cancelled: 'Cancelled',
      stage_ready: 'Ready to run',
      openResults: 'Open results',
      cancel: 'Cancel',
      rerun: 'Re-run',
      remove: 'Remove from list',
      progress: '{p}%',
      metaReady: '{dur} · {size}',
      metaDone: '{dur} · {size} · files: {n} · {elapsed} s',
      metaModel: '{model}',
      queueMetaIdle: 'tracks: {total}',
      queueMetaActive: 'running: {running} · queued: {queued}',
      uploadOne: 'Uploading {name}…',
      uploadingCount: 'Uploading file {i} of {n}…',
      noTracksToStart: 'No tracks to start',
      started: 'Queue started',
      stopped: 'Queue stopped',
      removed: 'Track removed',
      uploadFailed: 'Could not add “{name}”: {err}',
      noFolder: 'Results folder not found',
      resultMeta: '{model} · {dur} · {elapsed} s · {sr} Hz',
      instrumental: 'Instrumental',
      instrumentalTag: 'everything but vocals',
      model_s_note: 'Fast and economical — fits in 12 GB VRAM.',
      model_m_note: 'Better quality, but needs more memory and time.',
      params: '{params} params',
      download: '↓ WAV',
      modelNotReady: 'Model is not downloaded',
      audioFailed: 'Could not load audio into the mixer: {err}',
    },
  };

  let lang = localStorage.getItem('df_lang') || ((navigator.language || 'ru').toLowerCase().startsWith('ru') ? 'ru' : 'en');
  if (!I18N[lang]) lang = 'en';
  function t(key, vars) {
    let s = (I18N[lang] && I18N[lang][key]) || I18N.ru[key] || key;
    if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll('{' + k + '}', v);
    return s;
  }
  function stemLabel(name) {
    if (name === 'instrumental') return t('instrumental');
    const s = STEM_BY_NAME[name];
    return s ? s[lang] : name;
  }
  function stemColor(name) {
    if (name === 'instrumental') return '#f8fafc';
    return STEM_BY_NAME[name]?.color || '#ffb547';
  }
  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function fmtTime(sec) {
    if (sec == null || !isFinite(sec)) return '—';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${String(s).padStart(2, '0')}`;
  }
  function fmtSize(bytes) {
    if (!bytes) return '0 MB';
    if (bytes >= 1024 ** 3) return (bytes / 1024 ** 3).toFixed(2) + ' GB';
    return (bytes / 1024 ** 2).toFixed(1) + ' MB';
  }
  async function api(path, opts) {
    const res = await fetch(path, opts);
    let data = null;
    try { data = await res.json(); } catch (e) { /* ignore */ }
    if (!res.ok) throw new Error((data && data.error) || `HTTP ${res.status}`);
    return data;
  }

  // ------------------------------------------------------------------ dom refs
  const $ = id => document.getElementById(id);
  const tracksEl = $('tracks'), emptyEl = $('empty'), queueMetaEl = $('queueMeta');
  const modelSelect = $('modelSelect'), gpuPill = $('gpuPill'), gpuText = $('gpuText');
  const modelName = $('modelName'), modelParams = $('modelParams'), modelDesc = $('modelDesc');
  const modelDownload = $('modelDownload'), downloadBtn = $('downloadBtn');
  const downloadProgress = $('downloadProgress'), downloadStatus = $('downloadStatus');
  const perfSelect = $('perfSelect'), perfHint = $('perfHint');
  const engineBanner = $('engineBanner'), engineDownloadBtn = $('engineDownloadBtn');
  const startBtn = $('startBtn'), stopBtn = $('stopBtn');
  const dropzone = $('dropzone'), fileInput = $('fileInput'), uploading = $('uploading'), uploadingText = $('uploadingText');
  const modal = $('resultModal');

  let state = null;
  let tracksSig = '';
  let modelOptSig = '';
  let perfSig = '';
  let outputsSig = '';
  let lastRenderedTracks = [];
  let openTrackId = null;
  let mixer = null;
  let openToken = 0;
  let toastTimer = null;

  function toast(msg, isError) {
    const el = $('toast');
    el.textContent = msg;
    el.classList.toggle('error', !!isError);
    el.classList.remove('hidden');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add('hidden'), 3600);
  }

  // ------------------------------------------------------------------ i18n rendering
  function applyI18n() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach(el => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll('.lang-switch button').forEach(b => {
      b.classList.toggle('active', b.dataset.lang === lang);
    });
    renderStemChips();
  }
  function renderStemChips() {
    const box = $('stemChips');
    if (!box) return;
    const selected = new Set((state && state.outputs) || DEFAULT_OUTPUTS);
    const busy = !!(state && state.queue && (state.queue.running || state.queue.queued));
    const sig = [...DEFAULT_OUTPUTS].filter(n => selected.has(n)).join(',') + '|' + lang + '|' + busy;
    if (sig === outputsSig) return;
    outputsSig = sig;
    const title = esc(t('stemsHint'));
    const stemButtons = STEMS.map(s => {
      const on = selected.has(s.name);
      return `<button type="button" class="chip${on ? ' active' : ''}" data-stem="${s.name}" aria-pressed="${on}" title="${title}" ${busy ? 'disabled' : ''}><i style="background:${s.color}"></i>${esc(s[lang])}</button>`;
    }).join('');
    const instOn = selected.has('instrumental');
    const instButton = `<button type="button" class="chip extra${instOn ? ' active' : ''}" data-stem="instrumental" aria-pressed="${instOn}" title="${title}" ${busy ? 'disabled' : ''}>+ ${esc(t('instrumental'))}</button>`;
    box.innerHTML = stemButtons + instButton;
  }

  // ------------------------------------------------------------------ state → UI
  function updateGPU(app) {
    const g = app.gpu;
    if (g) {
      gpuText.textContent = `${g.name} · ${g.vram_gb} GB`;
      gpuPill.title = `GPU: ${g.name}, ${g.vram_gb} GB`;
      gpuPill.classList.remove('no-gpu');
    } else {
      gpuText.textContent = app.device === 'cpu' ? 'CPU' : 'GPU?';
      gpuPill.title = 'nvidia-smi not found; the worker decides CUDA/CPU';
      gpuPill.classList.add('no-gpu');
    }
  }

  function modelById(id) { return (state.models || []).find(m => m.id === id) || null; }

  function updateModelUI() {
    const sel = state.selected_model || 's';
    const sig = (state.models || []).map(m => `${m.id}:${m.available}:${m.download ? m.download.status + ':' + m.download.progress : ''}`).join('|') + '|' + sel;
    const optSig = (state.models || []).map(m => `${m.id}:${m.available}`).join('|') + '|' + sel;
    if (optSig !== modelOptSig) {
      modelOptSig = optSig;
      modelSelect.innerHTML = (state.models || []).map(m =>
        `<option value="${m.id}" ${m.id === sel ? 'selected' : ''}>${esc(m.name)} · ${esc(m.params)}${m.available ? '' : ' · ' + esc(t('modelNotReady'))}</option>`
      ).join('');
      modelSelect.value = sel;
    }
    const m = modelById(sel) || (state.models || [])[0];
    if (!m) return;
    modelName.textContent = m.name;
    modelParams.textContent = `${m.params} · ${lang === 'ru' ? m.vram : m.vram.replace('ГБ', 'GB')}`;
    modelDesc.textContent = t(`model_${m.id}_note`);
    const perf = state.performance || 'eco';
    const presets = state.performance_presets || ['eco', 'fast'];
    const perfKey = presets.join('|') + '|' + perf + '|' + lang;
    if (perfKey !== perfSig) {
      perfSig = perfKey;
      perfSelect.innerHTML = presets.map(id => `<option value="${id}">${esc(t('perf_' + id))}</option>`).join('');
    }
    perfSelect.value = perf;
    perfHint.textContent = t('perf_hint_' + perf);
    const busy = !!(state.queue && (state.queue.running || state.queue.queued));
    perfSelect.disabled = busy;
    const dl = m.download;
    if (!m.available || dl) {
      modelDownload.classList.remove('hidden');
      downloadBtn.disabled = !!(dl && dl.status === 'downloading');
      if (dl && dl.status === 'downloading') {
        const p = Math.round((dl.progress || 0) * 100);
        downloadBtn.textContent = t('downloadingModel', { p });
        downloadProgress.classList.remove('hidden');
        downloadProgress.firstElementChild.style.width = p + '%';
        downloadStatus.textContent = `${Math.round(m.size_mb)} MB`;
      } else {
        downloadBtn.textContent = t('downloadModel', { name: m.name, size: Math.round(m.size_mb) });
        downloadProgress.classList.add('hidden');
        if (dl && dl.status === 'error') downloadStatus.textContent = t('downloadFailed', { err: dl.error || '?' });
        else downloadStatus.textContent = '';
      }
    } else {
      modelDownload.classList.add('hidden');
    }
    const modelOk = !!m.available;
    engineBanner.classList.toggle('hidden', modelOk);
    if (!modelOk) {
      const downloadingNow = !!(dl && dl.status === 'downloading');
      engineDownloadBtn.disabled = downloadingNow;
      engineDownloadBtn.textContent = downloadingNow
        ? t('downloadingModel', { p: Math.round((dl.progress || 0) * 100) })
        : t('downloadModel', { name: m.name, size: Math.round(m.size_mb) });
    }
    // disable start if nothing startable or the engine weights are not available
    const startable = (state.tracks || []).filter(tr => ['ready', 'failed', 'cancelled'].includes(tr.status)).length;
    const hasOutputs = (state.outputs || DEFAULT_OUTPUTS).length > 0;
    startBtn.disabled = startable === 0 || !modelOk || !hasOutputs;
    startBtn.title = !modelOk ? t('modelNotReady') : (!hasOutputs ? t('stemsNone') : '');
    stopBtn.disabled = !busy;
    renderStemChips();
  }

  function trackSub(track) {
    const dur = track.duration != null ? fmtTime(track.duration) : '—';
    const size = fmtSize(track.size);
    if (track.status === 'done' && track.elapsed != null) {
      const n = (track.stems ? track.stems.length : 0) + (track.instrumental ? 1 : 0);
      return t('metaDone', { dur, size, n, elapsed: Number(track.elapsed).toFixed(1) })
        + (track.model_used ? ' · ' + track.model_used : '');
    }
    return t('metaReady', { dur, size }) + (track.model_used && track.status !== 'ready' ? ' · ' + track.model_used : '');
  }

  function renderTracks() {
    const tracks = state.tracks || [];
    lastRenderedTracks = tracks;
    const sig = JSON.stringify(tracks.map(tr => [tr.id, tr.name, tr.status, tr.progress, tr.stage, tr.error, tr.elapsed, tr.duration, tr.size, tr.model_used, tr.stems.length, tr.instrumental ? 1 : 0]));
    if (sig === tracksSig) return;
    tracksSig = sig;
    emptyEl.classList.toggle('hidden', tracks.length > 0);
    tracksEl.innerHTML = tracks.map(tr => {
      const st = tr.status;
      const statusText = t(st);
      const coverIcon = st === 'done' ? '✓' : st === 'failed' ? '!' : st === 'running' ? '◌' : '♪';
      const canStart = ['ready', 'failed', 'cancelled'].includes(st);
      const pct = Math.round((tr.progress || 0) * 100);
      let actions = '';
      if (st === 'done') actions += `<button class="btn tiny" data-action="open" data-id="${tr.id}">${esc(t('openResults'))}</button>`;
      if (st === 'running' || st === 'queued') actions += `<button class="btn tiny danger" data-action="cancel" data-id="${tr.id}">${esc(t('cancel'))}</button>`;
      if (canStart) actions += `<button class="btn tiny" data-action="rerun" data-id="${tr.id}" title="${esc(t('rerun'))}">↻ ${esc(t('rerun'))}</button>`;
      if (st === 'done') actions += `<button class="btn tiny" data-action="rerun" data-id="${tr.id}" title="${esc(t('rerun'))}">↻</button>`;
      actions += `<button class="btn tiny" data-action="remove" data-id="${tr.id}" title="${esc(t('remove'))}">✕</button>`;
      let progress = '';
      if (st === 'running' || st === 'queued') {
        const stage = t('stage_' + tr.stage) || tr.stage || '';
        progress = `<div class="progress-row"><div class="progress"><div class="progress-fill" style="width:${pct}%"></div></div><span class="progress-text">${t('progress', { p: pct })}</span></div>
          <div class="stage-text">${esc(stage)}</div>`;
      }
      const error = st === 'failed' && tr.error ? `<div class="track-error">${esc(tr.error)}</div>` : '';
      return `<article class="track ${st}">
        <div class="track-top">
          <div class="track-cover" aria-hidden="true">${coverIcon}</div>
          <div class="track-info">
            <div class="track-name" title="${esc(tr.name)}">${esc(tr.name)}</div>
            <div class="track-sub">${esc(trackSub(tr))}</div>
          </div>
          <span class="status-badge ${st}">${esc(statusText)}</span>
          <div class="track-actions">${actions}</div>
        </div>
        ${progress}${error}
      </article>`;
    }).join('');
    const running = (state.queue && state.queue.running) ? 1 : 0;
    const queued = (state.queue && state.queue.queued) || 0;
    queueMetaEl.textContent = (running || queued)
      ? t('queueMetaActive', { running, queued })
      : t('queueMetaIdle', { total: tracks.length });
  }

  async function refresh() {
    try {
      const s = await api('/api/state');
      state = s;
      updateGPU(s.app || {});
      updateModelUI();
      renderTracks();
      if (openTrackId && mixer && mixer.id === openTrackId) {
        const tr = (s.tracks || []).find(x => x.id === openTrackId);
        if (!tr || tr.status !== 'done') closeResult();
      }
    } catch (e) {
      // keep the UI alive if the server restarts
    }
  }

  async function poll() {
    await refresh();
    setTimeout(poll, state && (state.queue && (state.queue.running || state.queue.queued)) ? 600 : 1000);
  }

  // ------------------------------------------------------------------ uploads
  async function uploadFiles(files) {
    const list = Array.from(files || []);
    if (!list.length) return;
    uploading.classList.remove('hidden');
    for (let i = 0; i < list.length; i++) {
      const f = list[i];
      uploadingText.textContent = list.length > 1 ? t('uploadingCount', { i: i + 1, n: list.length }) : t('uploadOne', { name: f.name });
      try {
        await api(`/api/tracks?name=${encodeURIComponent(f.name)}`, {
          method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: f,
        });
        await refresh();
      } catch (e) {
        toast(t('uploadFailed', { name: f.name, err: e.message }), true);
      }
    }
    uploading.classList.add('hidden');
    fileInput.value = '';
  }
  dropzone.addEventListener('click', () => fileInput.click());
  dropzone.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileInput.click(); } });
  fileInput.addEventListener('change', () => uploadFiles(fileInput.files));
  ['dragenter', 'dragover'].forEach(ev => dropzone.addEventListener(ev, e => { e.preventDefault(); e.stopPropagation(); dropzone.classList.add('drag'); }));
  ['dragleave', 'drop'].forEach(ev => dropzone.addEventListener(ev, e => { e.preventDefault(); e.stopPropagation(); dropzone.classList.remove('drag'); }));
  dropzone.addEventListener('drop', e => { if (e.dataTransfer && e.dataTransfer.files) uploadFiles(e.dataTransfer.files); });
  window.addEventListener('dragover', e => e.preventDefault());
  window.addEventListener('drop', e => e.preventDefault());

  // ------------------------------------------------------------------ track actions
  tracksEl.addEventListener('click', async e => {
    const btn = e.target.closest('button[data-action]');
    if (!btn) return;
    const id = btn.dataset.id, action = btn.dataset.action;
    try {
      if (action === 'open') { openResult(id); return; }
      if (action === 'cancel') await api(`/api/tracks/${id}/cancel`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      if (action === 'rerun') await api(`/api/tracks/${id}/rerun`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      if (action === 'remove') {
        await api(`/api/tracks/${id}`, { method: 'DELETE' });
        toast(t('removed'));
        if (openTrackId === id) closeResult();
      }
      await refresh();
    } catch (err) { toast(err.message, true); }
  });

  startBtn.addEventListener('click', async () => {
    try {
      const ids = (state?.tracks || []).filter(tr => ['ready', 'failed', 'cancelled'].includes(tr.status)).map(tr => tr.id);
      if (!ids.length) { toast(t('noTracksToStart')); return; }
      const res = await api('/api/queue/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ids }) });
      if (res.queued && res.queued.length) toast(t('started'));
      await refresh();
    } catch (err) { toast(err.message, true); }
  });
  stopBtn.addEventListener('click', async () => {
    try {
      await api('/api/queue/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      toast(t('stopped'));
      await refresh();
    } catch (err) { toast(err.message, true); }
  });

  // ------------------------------------------------------------------ model / language
  modelSelect.addEventListener('change', async () => {
    try {
      await api('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model: modelSelect.value }) });
      await refresh();
    } catch (err) { toast(err.message, true); }
  });
  perfSelect.addEventListener('change', async () => {
    try {
      await api('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ performance: perfSelect.value }) });
      await refresh();
    } catch (err) { toast(err.message, true); }
  });
  async function startModelDownload() {
    try {
      const m = modelById(state && state.selected_model);
      await api('/api/models/download', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: m ? m.id : state.selected_model }) });
      await refresh();
    } catch (err) { toast(err.message, true); }
  }
  downloadBtn.addEventListener('click', startModelDownload);
  engineDownloadBtn.addEventListener('click', startModelDownload);
  $('stemChips').addEventListener('click', async ev => {
    const btn = ev.target.closest('button[data-stem]');
    if (!btn || btn.disabled || !state) return;
    const name = btn.dataset.stem;
    const next = new Set(state.outputs || DEFAULT_OUTPUTS);
    if (next.has(name)) next.delete(name); else next.add(name);
    if (!next.size) { toast(t('stemsNone'), true); return; }
    const prev = (state.outputs || DEFAULT_OUTPUTS).slice();
    state.outputs = DEFAULT_OUTPUTS.filter(n => next.has(n));
    outputsSig = '';
    updateModelUI();
    try {
      await api('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ outputs: state.outputs }) });
      await refresh();
    } catch (err) {
      state.outputs = prev;
      outputsSig = '';
      updateModelUI();
      toast(err.message, true);
    }
  });
  document.querySelectorAll('.lang-switch button').forEach(b => b.addEventListener('click', async () => {
    lang = b.dataset.lang;
    localStorage.setItem('df_lang', lang);
    applyI18n();
    if (openTrackId) closeResult();
    tracksSig = '';
    if (state) { updateGPU(state.app || {}); updateModelUI(); renderTracks(); }
    await refresh();
  }));

  // ------------------------------------------------------------------ results / Web Audio mixer
  function fmtGainUpdate() {
    if (!mixer) return;
    const anySolo = mixer.entries.some(e => e.solo);
    for (const e of mixer.entries) {
      const audible = anySolo ? e.solo : !e.muted;
      e.gain.gain.value = audible ? e.vol : 0;
      const row = $('stemRows').querySelector(`[data-stem="${e.name}"]`);
      if (row) {
        row.classList.toggle('muted', e.muted && !anySolo);
        row.classList.toggle('soloing', e.solo);
        row.classList.toggle('silent', !audible);
        const mb = row.querySelector('[data-act="mute"]');
        const sb = row.querySelector('[data-act="solo"]');
        if (mb) mb.classList.toggle('on', e.muted);
        if (sb) sb.classList.toggle('on', e.solo);
      }
    }
  }

  function drawWave(canvas, peaks, color) {
    const w = canvas.clientWidth || 300, h = canvas.clientHeight || 34;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.max(1, Math.floor(w * dpr));
    canvas.height = Math.max(1, Math.floor(h * dpr));
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, w, h);
    const n = peaks.length || 1;
    const gap = n > 80 ? 0 : 1;
    const bw = Math.max(1, (w - gap * (n - 1)) / n);
    ctx.fillStyle = color;
    for (let i = 0; i < n; i++) {
      const v = Math.max(0.04, peaks[i] || 0);
      const bh = Math.max(2, v * (h - 2));
      const x = i * (bw + gap);
      ctx.globalAlpha = 0.78;
      ctx.beginPath();
      ctx.roundRect ? ctx.roundRect(x, (h - bh) / 2, bw, bh, Math.min(2, bw / 2)) : ctx.rect(x, (h - bh) / 2, bw, bh);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }
  function redrawWaves() {
    if (!mixer) return;
    for (const e of mixer.entries) {
      const c = $('stemRows').querySelector(`[data-stem="${e.name}"] canvas`);
      if (c) drawWave(c, e.peaks, stemColor(e.name));
    }
  }
  window.addEventListener('resize', () => { if (mixer) redrawWaves(); });

  function buildMixerRows() {
    const rows = [];
    for (const e of mixer.entries) {
      const color = stemColor(e.name);
      const tag = e.name === 'instrumental' ? `<span class="stem-tag">${esc(t('instrumentalTag'))}</span>` : '';
      rows.push(`<div class="stem-row ${e.name === 'instrumental' ? 'instrumental' : ''}" data-stem="${e.name}">
        <div class="stem-id"><span class="stem-dot" style="background:${color};color:${color}"></span><span class="stem-name">${esc(stemLabel(e.name))}</span>${tag}</div>
        <div class="stem-mid">
          <div class="stem-buttons">
            <button class="mini-btn" type="button" data-act="mute" title="${esc(t('transportHint'))}">M</button>
            <button class="mini-btn solo" type="button" data-act="solo" title="${esc(t('transportHint'))}">S</button>
          </div>
          <div class="stem-wave"><canvas></canvas></div>
          <input class="slider" type="range" min="0" max="1" step="0.01" value="${e.vol}" aria-label="volume">
        </div>
        <div class="stem-download"><a class="btn tiny" href="${e.url}" download>${esc(t('download'))}</a></div>
      </div>`);
    }
    $('stemRows').innerHTML = rows.join('');
    // Restore control state then draw waves after layout.
    for (const e of mixer.entries) {
      const row = $('stemRows').querySelector(`[data-stem="${e.name}"]`);
      if (!row) continue;
      row.querySelector('[data-act="mute"]').addEventListener('click', () => { e.muted = !e.muted; fmtGainUpdate(); });
      row.querySelector('[data-act="solo"]').addEventListener('click', () => { e.solo = !e.solo; fmtGainUpdate(); });
      row.querySelector('.slider').addEventListener('input', ev => { e.vol = parseFloat(ev.target.value); fmtGainUpdate(); });
      const wave = row.querySelector('.stem-wave');
      wave.addEventListener('click', ev => {
        const r = wave.getBoundingClientRect();
        const frac = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width));
        setOffset(frac * mixer.duration);
      });
    }
    fmtGainUpdate();
    requestAnimationFrame(redrawWaves);
  }

  function stopSources() {
    if (!mixer) return;
    for (const e of mixer.entries) {
      if (e.src) { try { e.src.stop(); } catch (err) {} try { e.src.disconnect(); } catch (err) {} e.src = null; }
    }
  }
  function currentTime() {
    if (!mixer) return 0;
    if (mixer.playing) return Math.min(mixer.duration, mixer.ctx.currentTime - mixer.startedAt);
    return mixer.offset;
  }
  function restoreSources(offset) {
    stopSources();
    for (const e of mixer.entries) {
      const src = mixer.ctx.createBufferSource();
      src.buffer = e.buffer;
      src.connect(e.gain);
      src.start(0, Math.max(0, Math.min(offset, Math.max(0, mixer.duration - 0.01))));
      e.src = src;
    }
  }
  function startPlayback() {
    if (!mixer) return;
    mixer.ctx.resume();
    if (mixer.offset >= mixer.duration - 0.05) mixer.offset = 0;
    restoreSources(mixer.offset);
    mixer.startedAt = mixer.ctx.currentTime - mixer.offset;
    mixer.playing = true;
    $('playBtn').textContent = '❚❚';
    requestAnimationFrame(tickMixer);
  }
  function pausePlayback() {
    if (!mixer || !mixer.playing) return;
    mixer.offset = currentTime();
    mixer.playing = false;
    stopSources();
    $('playBtn').textContent = '▶';
    updateTransport();
  }
  function togglePlayback() {
    if (!mixer) return;
    if (mixer.playing) pausePlayback(); else startPlayback();
  }
  function setOffset(sec) {
    if (!mixer) return;
    mixer.offset = Math.max(0, Math.min(mixer.duration, sec));
    if (mixer.playing) {
      restoreSources(mixer.offset);
      mixer.startedAt = mixer.ctx.currentTime - mixer.offset;
    }
    updateTransport();
  }
  function updateTransport() {
    if (!mixer) return;
    const cur = currentTime();
    $('timeNow').textContent = fmtTime(cur);
    $('timeTotal').textContent = fmtTime(mixer.duration);
    if (document.activeElement !== $('seek') || !mixer.seeking) {
      $('seek').value = String(Math.round(1000 * cur / Math.max(0.001, mixer.duration)));
    }
  }
  function tickMixer() {
    if (!mixer) return;
    const cur = currentTime();
    $('timeNow').textContent = fmtTime(cur);
    if (mixer.playing) $('seek').value = String(Math.round(1000 * cur / Math.max(0.001, mixer.duration)));
    if (mixer.playing && cur >= mixer.duration - 0.03) {
      pausePlayback();
      mixer.offset = 0;
      updateTransport();
      return;
    }
    if (mixer.playing) requestAnimationFrame(tickMixer);
  }

  function destroyMixer() {
    if (!mixer) return;
    stopSources();
    try { mixer.ctx.close(); } catch (err) {}
    mixer = null;
  }
  function closeResult() {
    openToken++;
    destroyMixer();
    openTrackId = null;
    modal.classList.add('hidden');
    document.body.style.overflow = '';
    $('stemRows').innerHTML = '';
    $('playBtn').textContent = '▶';
  }
  $('closeResult').addEventListener('click', closeResult);
  $('closeResultX').addEventListener('click', closeResult);
  modal.addEventListener('click', e => { if (e.target.dataset && e.target.dataset.close) closeResult(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && openTrackId) closeResult(); });
  $('playBtn').addEventListener('click', togglePlayback);
  $('seek').addEventListener('input', e => { if (mixer) { mixer.seeking = true; setOffset(parseFloat(e.target.value) / 1000 * mixer.duration); } });
  $('seek').addEventListener('change', e => { if (mixer) { mixer.seeking = false; setOffset(parseFloat(e.target.value) / 1000 * mixer.duration); } });
  $('openFolderBtn').addEventListener('click', async () => {
    if (!openTrackId) return;
    try { await api(`/api/tracks/${openTrackId}/open-folder`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); }
    catch (err) { toast(err.message, true); }
  });

  async function openResult(id) {
    const tr = (state?.tracks || []).find(x => x.id === id);
    if (!tr || tr.status !== 'done') return;
    if (!tr.instrumental && (!tr.stems || !tr.stems.length)) return;
    destroyMixer();
    openTrackId = id;
    const token = ++openToken;
    $('resultTitle').textContent = tr.name;
    $('resultMeta').textContent = t('resultMeta', {
      model: tr.model_used || 'DeFormer', dur: fmtTime(tr.duration || 0), elapsed: Number(tr.elapsed || 0).toFixed(1),
      sr: tr.sr || 44100,
    });
    $('zipLink').href = tr.download_zip;
    $('resultError').classList.add('hidden');
    $('mixerWrap').classList.add('hidden');
    $('resultLoading').classList.remove('hidden');
    $('stemRows').innerHTML = '';
    modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) throw new Error('Web Audio API is not supported by this browser');
      const ctx = new AC();
      const list = [];
      if (tr.instrumental) {
        list.push({ name: 'instrumental', url: tr.instrumental.url, peaks: tr.instrumental.peaks || [] });
      }
      for (const s of tr.stems || []) {
        list.push({ name: s.name, url: s.url, peaks: s.peaks || [] });
      }
      const buffers = await Promise.all(list.map(async item => {
        const r = await fetch(item.url);
        if (!r.ok) throw new Error(`HTTP ${r.status} for ${item.name}`);
        const ab = await r.arrayBuffer();
        return await ctx.decodeAudioData(ab);
      }));
      if (token !== openToken) { try { ctx.close(); } catch (err) {} return; }
      const hasStems = (tr.stems || []).length > 0;
      const master = ctx.createGain();
      master.gain.value = 1;
      master.connect(ctx.destination);
      mixer = {
        id, ctx, master, playing: false, offset: 0, startedAt: 0,
        duration: Math.max(...buffers.map(b => b.duration), 0.01), entries: [],
      };
      list.forEach((item, i) => {
        const gain = ctx.createGain();
        gain.connect(master);
        mixer.entries.push({
          name: item.name, url: item.url, peaks: item.peaks, buffer: buffers[i], gain,
          vol: 1, muted: item.name === 'instrumental' && hasStems, solo: false, src: null,
        });
      });
      $('mixerNote').classList.toggle('hidden', !hasStems);
      $('resultLoading').classList.add('hidden');
      $('mixerWrap').classList.remove('hidden');
      buildMixerRows();
      updateTransport();
      mixer.offset = 0;
    } catch (err) {
      if (token !== openToken) return;
      $('resultLoading').classList.add('hidden');
      const box = $('resultError');
      box.textContent = t('audioFailed', { err: err.message || String(err) });
      box.classList.remove('hidden');
    }
  }

  // ------------------------------------------------------------------ boot
  applyI18n();
  refresh().then(poll);
  setInterval(() => { if (state && openTrackId && mixer && !modal.classList.contains('hidden')) {
    // keep result title in case track was renamed elsewhere (not used, harmless)
  } }, 5000);
})();
