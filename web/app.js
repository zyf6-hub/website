/* ============================================================
   商科奶娃 · 前端逻辑（原生 JS，无外部依赖）
   ============================================================ */
(() => {
  'use strict';

  // ------------------------------------------------ 图标
  const PATHS = {
    refresh: '<path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v5h-5"/>',
    bell: '<path d="M18 8.5a6 6 0 1 0-12 0c0 6-2.5 7.5-2.5 7.5h17S18 14.5 18 8.5Z"/><path d="M10 19.5a2.2 2.2 0 0 0 4 0"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v5M14 11v5"/>',
    alarm: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 1.5M5 3 2 6M22 6l-3-3"/>',
    external: '<path d="M14 4h6v6M20 4l-9 9M18 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h6"/>',
    chevDown: '<path d="m6 9 6 6 6-6"/>',
    chevRight: '<path d="m9 6 6 6-6 6"/>',
    sparkles: '<path d="m12 3 1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8L12 3Z"/><path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z"/>',
    send: '<path d="m22 2-7 20-4-9-9-4 20-7Z"/><path d="M22 2 11 13"/>',
    news: '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h10A1.5 1.5 0 0 1 17 5.5V18a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2V5.5Z"/><path d="M17 8h1.5A1.5 1.5 0 0 1 20 9.5V18a2 2 0 0 1-2 2"/><path d="M7.5 8.5h6M7.5 12h6M7.5 15.5h4"/>',
    notice: '<path d="M6 3.5h9l4 4V19a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 19V5A1.5 1.5 0 0 1 6.5 3.5Z"/><path d="M14.5 3.5V8H19"/><path d="M8.5 12h7M8.5 15.5h7M8.5 8.5h3"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    alert: '<path d="M12 3 2 20h20L12 3Z"/><path d="M12 9v5M12 17h.01"/>',
    checkCircle: '<circle cx="12" cy="12" r="9"/><path d="m8 12 2.5 2.5L16 9"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
    fileText: '<path d="M6 3.5h9l4 4V19a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 19V5A1.5 1.5 0 0 1 6.5 3.5Z"/><path d="M14.5 3.5V8H19"/><path d="M8.5 12h7M8.5 15.5h5"/>',
    arrowUp: '<path d="M12 19V5M5 12l7-7 7 7"/>',
    phone: '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
    download: '<path d="M12 3v12M7 10l5 5 5-5M4 20h16"/>',
  };
  const RADAR_MINI = '<svg viewBox="0 0 40 40" fill="none"><circle cx="20" cy="20" r="15" stroke="rgba(255,255,255,.35)" stroke-width="1.6"/><circle cx="20" cy="20" r="9.5" stroke="rgba(255,255,255,.55)" stroke-width="1.6"/><circle cx="20" cy="20" r="3.2" fill="#ff7a3c"/><path d="M20 20 L31 11" stroke="#ff9a63" stroke-width="2.2" stroke-linecap="round"/><circle cx="29.5" cy="26.5" r="2" fill="#7fe3d4"/></svg>';

  function ic(name, cls) {
    return `<svg class="${cls || ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${PATHS[name] || ''}</svg>`;
  }

  // ------------------------------------------------ 基础工具
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function pad(n) { return String(n).padStart(2, '0'); }
  function parseDT(s) {
    if (!s) return null;
    const d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
  }
  function fmtDT(s) {
    const d = parseDT(s);
    if (!d) return '';
    return `${d.getMonth() + 1}月${d.getDate()}日 ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }
  function fmtDue(s) {
    const d = parseDT(s);
    if (!d) return '';
    const wk = '日一二三四五六'[d.getDay()];
    return `${d.getMonth() + 1}月${d.getDate()}日 周${wk} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }
  function fmtDate(s) {
    const d = parseDT(s);
    if (!d) return '';
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }
  function relTime(s) {
    const d = parseDT(s);
    if (!d) return '';
    const diff = Date.now() - d.getTime();
    if (diff < 0) return fmtDT(s);
    if (diff < 60 * 1000) return '刚刚';
    if (diff < 3600 * 1000) return Math.floor(diff / 60000) + ' 分钟前';
    if (diff < 24 * 3600 * 1000) return Math.floor(diff / 3600000) + ' 小时前';
    if (diff < 48 * 3600 * 1000) return '昨天 ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
    return `${d.getMonth() + 1}月${d.getDate()}日 ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }
  function countdownText(s) {
    const d = parseDT(s);
    if (!d) return '';
    const diff = d.getTime() - Date.now();
    if (diff <= 0) {
      const late = -diff;
      if (late < 60000) return '已到时间';
      if (late < 3600000) return '已逾期 ' + Math.floor(late / 60000) + ' 分钟';
      if (late < 86400000) return '已逾期 ' + Math.floor(late / 3600000) + ' 小时';
      return '已逾期 ' + Math.floor(late / 86400000) + ' 天';
    }
    const m = Math.floor(diff / 60000);
    if (m < 1) return '不到 1 分钟';
    if (m < 60) return '还有 ' + m + ' 分钟';
    const h = Math.floor(m / 60), rm = m % 60;
    if (h < 24) return '还有 ' + h + ' 小时' + (rm ? ' ' + rm + ' 分' : '');
    const days = Math.floor(h / 24), rh = h % 24;
    return '还有 ' + days + ' 天' + (rh ? ' ' + rh + ' 小时' : '');
  }
  function todayLabel() {
    const d = new Date();
    const wk = '日一二三四五六'[d.getDay()];
    return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 周${wk}`;
  }
  function greeting() {
    const h = new Date().getHours();
    if (h < 6) return '夜深了';
    if (h < 12) return '上午好';
    if (h < 14) return '中午好';
    if (h < 18) return '下午好';
    return '晚上好';
  }
  function impOf(it) {
    const n = parseInt((it.analysis || {}).importance || 2, 10);
    return Math.max(1, Math.min(5, isNaN(n) ? 2 : n));
  }
  function impLabel(n) {
    return { 5: '重大', 4: '重点', 3: '关注', 2: '一般', 1: '一般' }[n] || '一般';
  }
  function llmOn() { return !!(state.data && state.data.config && state.data.config.llm_ready); }
  function splitList(s) {
    return String(s || '').split(/[,，、;；\n]+/).map(x => x.trim()).filter(Boolean);
  }
  function isoLocal(d) {
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:00`;
  }

  // ------------------------------------------------ 雷霆音效（视频《35个雷霆音效》切片，每个按钮一个独立音效）
  const SFX_FILES = Array.from({ length: 35 }, (_, i) => 'n' + String(i + 1).padStart(2, '0'));
  const sfxUrl = (name) => '/assets/sfx/' + name + '.mp3?v=4';
  // 重点按钮的固定音效（与语义或之前偏好一致，各不重复）
  const SFX_FIXED = {
    'id:btn-run': 'n33',          // 刷新 → 一大波僵尸即将来袭
    'id:btn-bell': 'n30',         // 消息铃铛 → MAN!
    'id:btn-sound': 'n35',        // 顶部静音键 → 马
    'id:btn-sound-side': 'n34',   // 侧栏静音键 → 你又叹
    'id:btn-settings': 'n18',     // 设置 → 附魔
    'id:btn-share': 'n26',        // 手机扫码 → 拍照
    'id:chat-send-btn': 'n17',    // 发送 → 开门
    'nav:overview': 'n06',        // 总览 → 咚
    'nav:news': 'n09',            // 新闻情报 → ohohohoh
    'nav:notices': 'n27',         // 公文通 → 打字
    'nav:reminders': 'n28',       // 提醒事项 → 打呼噜
    'nav:traces': 'n19',          // 运行轨迹 → 跑
    'stat:news': 'n23',           // 统计卡·新闻资讯 → 歪比巴布
    'stat:notices': 'n25',        // 统计卡·公文 → 吃东西2
    'stat:reminders': 'n20',      // 统计卡·提醒 → 海豚
    'action:focus-chat': 'n29',   // 问问 Agent → 笑
    'action:run-all': 'n31',      // 运行完整任务 → 起飞
    'action:run-news': 'n11',     // 刷新资讯 → 爆炸
    'action:run-notices': 'n12',  // 刷新公文 → 爆炸2
  };
  // 其余按钮按首次出现顺序依次分配尚未使用过的音效（35 个循环）
  const SFX_SEQ = SFX_FILES.filter(n => !Object.values(SFX_FIXED).includes(n));
  let sfxCursor = 0;
  const sfxAssigned = new Map();

  // 播放引擎：用 Web Audio 把 35 个短音效提前下载并解码进内存，点击时直接起播（无网络等待、无解码延迟）
  const SFX_VOL = 0.55;
  let sfxCtx = null;
  let sfxGain = null;
  const sfxBuffers = {};   // name -> AudioBuffer（已解码）
  const sfxLoading = {};   // name -> Promise
  const sfxQueue = [];
  let sfxWorkers = 0;
  const sfxFallback = {};  // 不支持 Web Audio 时的 HTMLAudio 兜底

  function getSfxCtx() {
    if (sfxCtx) return sfxCtx;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try {
      sfxCtx = new AC();
      sfxGain = sfxCtx.createGain();
      sfxGain.gain.value = SFX_VOL;
      sfxGain.connect(sfxCtx.destination);
    } catch (e) { sfxCtx = null; }
    return sfxCtx;
  }

  function resumeSfxCtx() {
    const ctx = getSfxCtx();
    if (ctx && ctx.state === 'suspended') {
      try { ctx.resume(); } catch (e) { /* ignore */ }
    }
    return ctx;
  }

  function decodeSfx(name) {
    if (sfxBuffers[name]) return Promise.resolve(sfxBuffers[name]);
    if (sfxLoading[name]) return sfxLoading[name];
    const ctx = getSfxCtx();
    if (!ctx) return Promise.reject(new Error('no webaudio'));
    sfxLoading[name] = fetch(sfxUrl(name), { cache: 'force-cache' })
      .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => new Promise((res, rej) => {
        try { ctx.decodeAudioData(buf, res, rej); } catch (e) { rej(e); }
      }))
      .then(ab => { sfxBuffers[name] = ab; delete sfxLoading[name]; return ab; })
      .catch(err => { delete sfxLoading[name]; throw err; });
    return sfxLoading[name];
  }

  function playSfxBuffer(name) {
    const ctx = sfxCtx;
    const buf = sfxBuffers[name];
    if (!ctx || !buf) return false;
    if (ctx.state === 'suspended') {
      try { ctx.resume(); } catch (e) { /* ignore */ }
    }
    try {
      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.connect(sfxGain || ctx.destination);
      src.start(0);
      return true;
    } catch (e) { return false; }
  }

  function playSfxFallback(name) {
    try {
      let base = sfxFallback[name];
      if (!base) {
        base = sfxFallback[name] = new Audio(sfxUrl(name));
        base.preload = 'auto';
        base.volume = SFX_VOL;
        base.load();
      }
      if (base.paused) {
        base.currentTime = 0;
        const p = base.play();
        if (p && p.catch) p.catch(() => {});
      } else {
        const c = base.cloneNode();
        c.volume = SFX_VOL;
        const p = c.play();
        if (p && p.catch) p.catch(() => {});
      }
    } catch (e) { /* 浏览器限制自动播放时静默失败 */ }
  }

  function preloadSfx() {
    if (!getSfxCtx()) {
      // 没有 Web Audio：退回 HTMLAudio 预加载
      SFX_FILES.forEach(name => { try { playSfxFallbackWarm(name); } catch (e) { /* ignore */ } });
      return;
    }
    sfxQueue.length = 0;
    SFX_FILES.forEach(n => sfxQueue.push(n));
    const pump = () => {
      while (sfxWorkers < 4 && sfxQueue.length) {
        const name = sfxQueue.shift();
        sfxWorkers++;
        decodeSfx(name).catch(() => { /* 单个失败不影响其他 */ }).then(() => { sfxWorkers--; pump(); });
      }
    };
    pump();
  }

  function playSfxFallbackWarm(name) {
    if (sfxFallback[name]) return;
    const a = new Audio(sfxUrl(name));
    a.preload = 'auto';
    a.volume = SFX_VOL;
    a.load();
    sfxFallback[name] = a;
  }

  function playSfx(name) {
    if (!state.soundOn || !name) return;
    resumeSfxCtx();
    if (playSfxBuffer(name)) return;               // 已解码：立刻出声
    if (!sfxCtx) { playSfxFallback(name); return; } // 不支持 Web Audio：HTMLAudio 兜底
    // 还没解码完（极少见，通常是刚打开页面就点了）：解码好马上补播，失败再走兜底
    decodeSfx(name)
      .then(() => { if (state.soundOn) playSfxBuffer(name); })
      .catch(() => { if (state.soundOn) playSfxFallback(name); });
  }

  function sfxElKey(el) {
    if (el.id) return 'id:' + el.id;
    if (el.classList.contains('stat-card') && el.dataset.page) return 'stat:' + el.dataset.page;
    if (el.classList.contains('nav-item') && el.dataset.page) return 'nav:' + el.dataset.page;
    const act = el.dataset.action || '';
    if (act) {
      const parts = ['type', 'level', 'cat', 'company', 'tab', 'preset', 'id', 'text', 'url', 'page']
        .map(k => (el.dataset[k] ? k + '=' + el.dataset[k] : ''))
        .filter(Boolean).join('&');
      if (parts) return 'act:' + act + '|' + parts;
      const same = document.querySelectorAll('[data-action="' + act + '"]');
      return 'act:' + act + '|#' + Array.prototype.indexOf.call(same, el);
    }
    const cls = String(el.className || el.tagName).split(' ')[0];
    const same = document.querySelectorAll('.' + cls);
    return 'cls:' + el.className + '|#' + Array.prototype.indexOf.call(same, el);
  }

  function sfxForClick(target) {
    const el = target && target.closest ? target.closest('button, [data-action], a.btn') : null;
    if (!el) return null;
    if (el.id === 'btn-sound' || el.id === 'btn-sound-side') return null;
    const idKey = el.id ? 'id:' + el.id : '';
    const pageKey = (el.dataset.page && el.classList.contains('stat-card')) ? 'stat:' + el.dataset.page
      : (el.dataset.page && el.classList.contains('nav-item')) ? 'nav:' + el.dataset.page : '';
    const actKey = el.dataset.action ? 'action:' + el.dataset.action : '';
    const fixed = SFX_FIXED[idKey] || SFX_FIXED[pageKey] || SFX_FIXED[actKey];
    if (fixed) return fixed;
    const key = sfxElKey(el);
    if (!sfxAssigned.has(key)) {
      sfxAssigned.set(key, SFX_SEQ[sfxCursor % SFX_SEQ.length]);
      sfxCursor++;
    }
    return sfxAssigned.get(key);
  }

  function renderSoundBtn() {
    const onSvg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.5 5.5a9 9 0 0 1 0 13"/></svg>';
    const offSvg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="m16 9 5 6M21 9l-5 6"/></svg>';
    const btn = $('#btn-sound');
    if (btn) {
      btn.innerHTML = (state.soundOn ? onSvg : offSvg) + '<span>' + (state.soundOn ? '音效开' : '已静音') + '</span>';
      btn.classList.toggle('muted', !state.soundOn);
      btn.title = state.soundOn ? '点击关闭全部按钮音效' : '已静音，点击重新开启按钮音效';
    }
    const side = $('#btn-sound-side');
    if (side) {
      side.innerHTML = (state.soundOn ? onSvg : offSvg) + '<span>' + (state.soundOn ? '静音' : '开启音效') + '</span>';
      side.title = state.soundOn ? '点击关闭全部按钮音效' : '点击开启按钮音效';
    }
  }

  async function api(path, body) {
    const opts = { headers: { 'Content-Type': 'application/json' } };
    if (body !== undefined) { opts.method = 'POST'; opts.body = JSON.stringify(body); }
    const resp = await fetch(path, opts);
    let data;
    try { data = await resp.json(); } catch (e) { data = { ok: false, error: '响应解析失败' }; }
    if (!resp.ok && data && data.ok === undefined) data.ok = false;
    return data;
  }

  // ------------------------------------------------ 状态
  const state = {
    data: null,
    page: 'overview',
    booted: false,
    job: null,
    jobTimer: null,
    seenNotifIds: new Set(),
    firstStateLoaded: false,
    bellOpen: false,
    reminderQueue: [],
    reminderModalOpen: false,
    reloadTimer: null,
    soundOn: true,
    ui: {
      news: { type: '全部', cat: '全部', onlyKey: false, q: '', limit: 20, expanded: new Set() },
      notices: { level: '全部', expanded: new Set() },
      reminders: { tab: 'nl', draft: '', showDone: true },
      traces: { openId: null, initialized: false },
    },
    chat: { messages: [], busy: false, draft: '', open: false },
  };

  // ------------------------------------------------ Toast
  function showToast(title, message, type) {
    const stack = $('#toast-stack');
    if (!stack) return;
    const icons = { success: 'checkCircle', error: 'alert', warn: 'alert', reminder: 'bell', info: 'info' };
    const el = document.createElement('div');
    el.className = `toast ${type || ''}`;
    el.innerHTML = `<div class="toast-ico">${ic(icons[type] || 'info')}</div>
      <div class="toast-body"><strong>${esc(title)}</strong>${message ? `<p>${esc(message)}</p>` : ''}</div>
      <button class="toast-x" aria-label="关闭">&times;</button>`;
    el.querySelector('.toast-x').addEventListener('click', () => el.remove());
    stack.appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; el.style.transform = 'translateX(16px)'; el.style.transition = 'all .25s'; setTimeout(() => el.remove(), 260); }, type === 'reminder' ? 6500 : 4500);
  }

  // ------------------------------------------------ 弹窗
  function openModalHtml(html) {
    $('#modal-root').innerHTML = html;
    document.body.style.overflow = 'hidden';
  }
  function closeModal() {
    if (state.reminderModalOpen) return;
    $('#modal-root').innerHTML = '';
    document.body.style.overflow = '';
  }
  function forceCloseModal() {
    state.reminderModalOpen = false;
    $('#modal-root').innerHTML = '';
    document.body.style.overflow = '';
    if (state.reminderQueue.length) setTimeout(showNextReminderModal, 200);
  }

  function showReminderModal(notif) {
    state.reminderModalOpen = true;
    const rid = String(notif.ref_id || '').split('@')[0];
    const title = String(notif.title || '').replace(/^提醒：/, '');
    const modal = `
      <div class="modal-mask">
        <div class="modal modal-sm">
          <div class="rem-modal">
            <div class="rem-pulse"><img src="/assets/naiwa/mascot.png" alt=""></div>
            <div class="eyebrow">提醒时间到了</div>
            <h3 class="rem-modal-title">${esc(title)}</h3>
            <div class="rem-modal-time">${esc(notif.body || '')}</div>
            <div class="rem-modal-note">已完成请点「标记完成」，需要晚点处理可以延后提醒。</div>
            <div class="rem-modal-actions">
              <button class="btn btn-amber-soft" data-action="rem-snooze" data-id="${esc(rid)}">${ic('alarm')} 延后提醒</button>
              <button class="btn btn-primary" data-action="rem-done" data-id="${esc(rid)}">${ic('check')} 标记完成</button>
              <button class="btn btn-ghost" data-action="rem-close">稍后处理</button>
            </div>
          </div>
        </div>
      </div>`;
    openModalHtml(modal);
  }
  function enqueueReminderModal(notif) {
    state.reminderQueue.push(notif);
    if (!state.reminderModalOpen) showNextReminderModal();
  }
  function showNextReminderModal() {
    const notif = state.reminderQueue.shift();
    if (!notif) return;
    showReminderModal(notif);
  }

  // ------------------------------------------------ 消息中心
  function renderBellState() {
    const unread = state.data && state.data.stats ? state.data.stats.unread : 0;
    const dot = $('#bell-dot');
    if (dot) dot.hidden = !unread;
    renderChromeBadges();
  }
  function renderBellPanel() {
    const panel = $('#bell-panel');
    if (!panel) return;
    const list = (state.data && state.data.notifications) || [];
    const sorted = list.slice().sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
    const typeName = { news: '商讯', notice: '公文', reminder: '提醒', system: '系统' };
    panel.innerHTML = `
      <div class="bell-head"><strong>消息中心</strong><button class="link-btn" data-action="bell-read-all">全部标为已读</button></div>
      <div class="bell-list">
        ${sorted.length ? sorted.map(n => `
          <div class="bell-item ${n.read ? '' : 'unread'}" data-action="bell-item" data-id="${esc(n.id)}">
            <div class="bell-ico ${esc(n.type)}">${ic(n.type === 'news' ? 'news' : n.type === 'notice' ? 'notice' : n.type === 'reminder' ? 'bell' : 'info')}</div>
            <div class="bell-body">
              <strong>${esc(n.title)}</strong>
              ${n.body ? `<p>${esc(n.body)}</p>` : ''}
              <time>${esc(typeName[n.type] || '消息')} · ${esc(relTime(n.created_at))}</time>
            </div>
          </div>`).join('') : `<div class="bell-empty">还没有消息</div>`}
      </div>`;
  }
  function toggleBell() {
    state.bellOpen = !state.bellOpen;
    const panel = $('#bell-panel');
    panel.hidden = !state.bellOpen;
    if (state.bellOpen) renderBellPanel();
  }
  function closeBell() {
    if (!state.bellOpen) return;
    state.bellOpen = false;
    $('#bell-panel').hidden = true;
  }
  async function markAllRead() {
    await api('/api/notifications/read', { all: true });
    if (state.data) {
      (state.data.notifications || []).forEach(n => n.read = true);
      if (state.data.stats) state.data.stats.unread = 0;
    }
    renderBellState(); renderBellPanel();
  }
  async function markRead(id) {
    const r = await api('/api/notifications/read', { ids: [id] });
    if (r.ok && state.data) {
      const n = (state.data.notifications || []).find(x => x.id === id);
      if (n && !n.read) { n.read = true; if (state.data.stats && state.data.stats.unread > 0) state.data.stats.unread--; }
      renderBellState(); renderBellPanel();
    }
  }
  async function pollNotifications(initial) {
    let r;
    try { r = await api('/api/notifications'); } catch (e) { return; }
    if (!r || r.ok === false) return;
    const list = r.notifications || [];
    let needReload = false;
    for (const n of list) {
      if (state.seenNotifIds.has(n.id)) continue;
      state.seenNotifIds.add(n.id);
      if (!initial && state.booted) {
        showToast(n.title, n.body, n.type === 'reminder' ? 'reminder' : n.type === 'notice' ? 'warn' : 'info');
        if (n.type === 'reminder') enqueueReminderModal(n);
        needReload = true;
      }
    }
    if (state.data) {
      state.data.notifications = list;
      if (state.data.stats) state.data.stats.unread = r.unread || 0;
    }
    renderBellState();
    if (state.bellOpen) renderBellPanel();
    if (needReload) scheduleReload();
  }
  function scheduleReload() {
    if (state.reloadTimer) return;
    state.reloadTimer = setTimeout(async () => {
      state.reloadTimer = null;
      const ae = document.activeElement;
      if (ae && (ae.tagName === 'INPUT' || ae.tagName === 'TEXTAREA' || ae.tagName === 'SELECT')) return;
      await reloadState(true);
    }, 700);
  }

  // ------------------------------------------------ 页面骨架
  function pageMeta(page) {
    return {
      overview: ['总览', '你的校园商科情报驾驶舱'],
      news: ['新闻情报', '商业财经 · 政策 · 国际局势 · 国内时政'],
      notices: ['公文通', '学院与教务通知 · 重要度排序'],
      reminders: ['提醒事项', '说一句话就能设置提醒'],
      traces: ['运行轨迹', 'Agent 的每一步工具调用都有记录'],
    }[page] || ['总览', ''];
  }
  function renderChromeBadges() {
    if (!state.data) return;
    const s = state.data.stats || {};
    const setBadge = (id, n) => { const el = $(id); if (!el) return; el.hidden = !n; el.textContent = n > 99 ? '99+' : n; };
    setBadge('#badge-news', s.news_important || 0);
    setBadge('#badge-notices', s.notices_high || 0);
    setBadge('#badge-reminders', s.reminders_pending || 0);
  }
  function renderChrome() {
    if (!state.data) return;
    const cfg = state.data.config;
    const [title, sub] = pageMeta(state.page);
    $('#page-title').textContent = title;
    $('#page-sub').textContent = sub;
    $$('.nav-item[data-page]').forEach(el => el.classList.toggle('active', el.dataset.page === state.page));
    renderChromeBadges();
    const engineCard = $('#engine-card');
    if (cfg.llm_ready) {
      engineCard.classList.add('llm');
      $('#engine-title').textContent = '大模型已连接';
      $('#engine-sub').textContent = `${cfg.llm.model} · 深度解析已开启`;
    } else {
      engineCard.classList.remove('llm');
      $('#engine-title').textContent = '规则引擎模式';
      $('#engine-sub').textContent = '点击设置可接入大模型';
    }
    const unread = state.data.stats ? state.data.stats.unread : 0;
    const dot = $('#bell-dot');
    if (dot) dot.hidden = !unread;
    updateJobUI();
  }

  function navigate(page) {
    state.page = page;
    closeBell();
    renderChrome();
    renderPage();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function renderPage() {
    const view = $('#view');
    if (!state.data) return;
    switch (state.page) {
      case 'overview': view.innerHTML = viewOverview(); afterRenderOverview(); break;
      case 'news': view.innerHTML = viewNews(); renderNewsList(); break;
      case 'notices': view.innerHTML = viewNotices(); break;
      case 'reminders': view.innerHTML = viewReminders(); break;
      case 'traces': view.innerHTML = viewTraces(); break;
      default: view.innerHTML = viewOverview(); afterRenderOverview();
    }
    updateCountdowns();
  }
  function afterRenderOverview() {
    const log = $('#chat-log');
    if (log) log.scrollTop = log.scrollHeight;
  }

  // ------------------------------------------------ 对话台展开/收起 + 雷达粒子特效
  const radarFx = { raf: 0, particles: [], w: 0, h: 0 };
  function buildRadarParticles(w, h) {
    const cx = w / 2, cy = h / 2;
    const palette = ['#ff7a3c', '#ffb057', '#ff8f4c', '#0071e3', '#2997ff', '#34c759', '#ffffff', '#c7c7cc'];
    const list = [];
    for (let i = 0; i < 160; i++) {
      const ang = Math.random() * Math.PI * 2;
      const edge = Math.random() < 0.62;
      const r = edge ? 127 + (Math.random() - 0.5) * 9 : Math.sqrt(Math.random()) * 118;
      const ang2 = ang + (Math.random() - 0.5);
      const dist = 190 + Math.random() * 230;
      list.push({
        bx: cx + Math.cos(ang) * r,
        by: cy + Math.sin(ang) * r,
        sx: cx + Math.cos(ang2) * dist * 1.1,
        sy: cy + Math.sin(ang2) * dist * 0.88 - 16 - Math.random() * 46,
        size: 1.1 + Math.random() * 2.3,
        color: palette[(Math.random() * palette.length) | 0],
        delay: Math.random() * 0.14,
        swirl: (Math.random() - 0.5) * 70,
      });
    }
    return list;
  }
  // 从两只奶娃的图片像素里采样出粒子，消散时按原色飘散、收起时重新聚成奶娃
  function buildMascotParticles(cv) {
    const cvRect = cv.getBoundingClientRect();
    const list = [];
    document.querySelectorAll('.hero .mascot').forEach(img => {
      const r = img.getBoundingClientRect();
      if (!r.width || !r.height || !img.naturalWidth) return;
      const big = r.width > 150;
      const sw = big ? 96 : 52;
      const sh = Math.max(1, Math.round(sw * r.height / r.width));
      const off = document.createElement('canvas');
      off.width = sw; off.height = sh;
      const octx = off.getContext('2d', { willReadFrequently: true });
      if (!octx) return;
      try {
        octx.drawImage(img, 0, 0, sw, sh);
        const data = octx.getImageData(0, 0, sw, sh).data;
        const step = big ? 2 : 1;
        const cx = r.left - cvRect.left + r.width / 2;
        const cy = r.top - cvRect.top + r.height / 2;
        for (let y = 0; y < sh; y += step) {
          for (let x = 0; x < sw; x += step) {
            const i = (y * sw + x) * 4;
            if (data[i + 3] < 70) continue;
            if (Math.random() < (big ? 0.52 : 0.45)) continue;
            const bx = r.left - cvRect.left + (x + 0.5) / sw * r.width;
            const by = r.top - cvRect.top + (y + 0.5) / sh * r.height;
            const ang = Math.atan2(by - cy, bx - cx) + (Math.random() - 0.5) * 0.9;
            const dist = (big ? 95 : 80) + Math.random() * 190;
            list.push({
              bx, by,
              sx: bx + Math.cos(ang) * dist * 1.25,
              sy: by + Math.sin(ang) * dist * 0.9 + 26 + Math.random() * 54,
              size: (big ? 1.3 : 1.1) + Math.random() * 1.5,
              color: 'rgb(' + data[i] + ',' + data[i + 1] + ',' + data[i + 2] + ')',
              delay: Math.random() * 0.16,
              swirl: (Math.random() - 0.5) * 64,
            });
          }
        }
      } catch (e) { /* 图片未加载完成时忽略 */ }
    });
    const max = 260;
    if (list.length > max) {
      for (let i = list.length - 1; i > 0; i--) {
        const j = (Math.random() * (i + 1)) | 0;
        const tmp = list[i]; list[i] = list[j]; list[j] = tmp;
      }
      list.length = max;
    }
    return list;
  }
  function runRadarFx(mode, done) {
    const cv = document.getElementById('hero-particles');
    if (!cv || !cv.getContext) { if (done) done(); return; }
    const rect = cv.getBoundingClientRect();
    if (!rect.width || !rect.height) { if (done) done(); return; }
    const ctx = cv.getContext('2d');
    if (!ctx) { if (done) done(); return; }
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = Math.round(rect.width), H = Math.round(rect.height);
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) {
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!radarFx.particles.length || radarFx.w !== W || radarFx.h !== H) {
      radarFx.particles = buildRadarParticles(W, H).concat(buildMascotParticles(cv));
      radarFx.w = W; radarFx.h = H;
    }
    const dur = mode === 'out' ? 760 : 880;
    const ease = mode === 'out'
      ? (t => 1 - Math.pow(1 - t, 3))
      : (t => t * t * (3 - 2 * t));
    cancelAnimationFrame(radarFx.raf);
    cv.style.opacity = '1';
    const start = performance.now();
    const frame = (now) => {
      const raw = Math.min(1, (now - start) / dur);
      ctx.clearRect(0, 0, W, H);
      for (const p of radarFx.particles) {
        const tRaw = Math.max(0, Math.min(1, (raw - p.delay) / (1 - p.delay)));
        const t = ease(tRaw);
        const arc = Math.sin(t * Math.PI) * p.swirl;
        let x, y, alpha, size;
        if (mode === 'out') {
          x = p.bx + (p.sx - p.bx) * t + arc * 0.35;
          y = p.by + (p.sy - p.by) * t - Math.abs(arc) * 0.2;
          alpha = Math.max(0, 1 - t * 0.95);
          size = p.size * (1 - t * 0.45);
        } else {
          x = p.sx + (p.bx - p.sx) * t + arc * 0.35;
          y = p.sy + (p.by - p.sy) * t + Math.abs(arc) * 0.2;
          alpha = Math.min(1, 0.15 + t * 1.1);
          size = p.size * (0.55 + t * 0.45);
        }
        ctx.globalAlpha = alpha;
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(x, y, size, 0, Math.PI * 2);
        ctx.fill();
      }
      if (raw < 1) {
        radarFx.raf = requestAnimationFrame(frame);
      } else {
        ctx.clearRect(0, 0, W, H);
        cv.style.opacity = '0';
        radarFx.raf = 0;
        if (done) done();
      }
    };
    radarFx.raf = requestAnimationFrame(frame);
  }
  function applyChatOpen(open, animate) {
    state.chat.open = open;
    const hero = document.querySelector('.hero');
    if (!hero) return;
    const btn = hero.querySelector('.hero-actions [data-action="focus-chat"]');
    if (btn) {
      btn.classList.toggle('is-open', open);
      const label = btn.querySelector('.chat-toggle-label');
      if (label) label.textContent = open ? '收起对话台' : '问问 Agent';
    }
    if (open) {
      hero.classList.remove('radar-wait');
      hero.classList.add('chat-open');
      if (animate) runRadarFx('out');
      setTimeout(() => {
        if (!state.chat.open) return;
        const card = document.getElementById('chat-card');
        if (card) card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        const input = document.getElementById('chat-input');
        if (input) input.focus({ preventScroll: true });
      }, 480);
    } else {
      hero.classList.remove('chat-open');
      if (animate) {
        hero.classList.add('radar-wait');
        runRadarFx('in', () => { if (!state.chat.open) hero.classList.remove('radar-wait'); });
      } else {
        hero.classList.remove('radar-wait');
      }
    }
  }

  // ------------------------------------------------ 运行面板
  function stepHtml(s, index) {
    let icoHtml;
    if (s.status === 'done') icoHtml = ic('check');
    else if (s.status === 'error') icoHtml = ic('x');
    else icoHtml = '<span class="spin"></span>';
    const detail = s.detail || (s.status === 'running' ? '执行中…' : '');
    return `<div class="step ${esc(s.status || '')}">
      <div class="step-ico">${icoHtml}</div>
      <div class="step-body">
        <div class="step-name">${index + 1}. ${esc(s.name || '')} <span class="step-tool">${esc(s.tool || '')}</span></div>
        ${detail ? `<div class="step-detail">${esc(detail)}</div>` : ''}
      </div>
      <div class="step-ms">${s.ms ? (s.ms / 1000).toFixed(1) + 's' : ''}</div>
    </div>`;
  }
  let jobBannerId = null;
  let jobBannerTimer = null;
  function updateJobUI() {
    const job = state.job;
    const running = !!(job && job.status === 'running');
    const labels = {
      'run-all': ['一键更新情报', '更新中…'],
      'run-news': ['刷新资讯', '刷新中…'],
      'run-notices': ['刷新公文', '刷新中…'],
    };
    Object.keys(labels).forEach(act => {
      document.querySelectorAll('[data-action="' + act + '"]').forEach(b => {
        b.disabled = running;
        b.classList.toggle('is-busy', running);
        const lb = b.querySelector('.run-label');
        if (lb) {
          if (!b.dataset.label) b.dataset.label = lb.textContent;
          lb.textContent = running ? labels[act][1] : b.dataset.label;
        }
      });
    });
    const banner = $('#job-banner');
    if (!banner) return;
    if (!job) {
      banner.hidden = true; banner.innerHTML = ''; jobBannerId = null;
      return;
    }
    const steps = job.steps || [];
    const total = ({ news: 6, notices: 5, all: 11 })[job.kind] || Math.max(steps.length, 1);
    const doneCount = steps.filter(s => s.status === 'done').length;
    const cur = steps.find(s => s.status === 'running') || steps[steps.length - 1];
    if (running) {
      if (jobBannerTimer) { clearTimeout(jobBannerTimer); jobBannerTimer = null; }
      const pct = Math.max(4, Math.min(96, Math.round((doneCount + (cur && cur.status === 'running' ? 0.45 : 0)) / total * 100)));
      if (jobBannerId !== job.id) {
        jobBannerId = job.id;
        banner.hidden = false;
        banner.classList.remove('done');
        banner.innerHTML = `<div class="job-banner-card">
          <div class="job-mascot-wrap"><img class="job-mascot" src="/assets/naiwa/mascot-b.png" alt=""></div>
          <div class="job-banner-main">
            <div class="job-banner-row"><strong>奶娃正在更新情报<span class="job-dots"></span></strong><span class="job-pct">0%</span></div>
            <div class="job-progress"><i></i></div>
            <div class="job-stage">正在准备…</div>
          </div>
        </div>`;
      }
      banner.querySelector('.job-pct').textContent = pct + '%';
      banner.querySelector('.job-progress i').style.width = pct + '%';
      const stageText = cur ? (cur.name || '处理中') + (cur.detail ? ' · ' + cur.detail : '…') : '正在唤醒奶娃…';
      banner.querySelector('.job-stage').textContent = stageText;
    } else if (jobBannerId === job.id) {
      // 刚结束：先把完成状态展示一下，再收起
      const ok = job.status === 'done';
      banner.classList.toggle('done', ok);
      const pctEl = banner.querySelector('.job-pct');
      const bar = banner.querySelector('.job-progress i');
      const stageEl = banner.querySelector('.job-stage');
      const title = banner.querySelector('.job-banner-row strong');
      if (pctEl) pctEl.textContent = ok ? '100%' : '—';
      if (bar) bar.style.width = '100%';
      if (title) title.innerHTML = ok ? '情报更新完成' : '更新未完成';
      if (stageEl) stageEl.textContent = ok ? '最新资讯与公文已整理好' : (job.error || '请稍后重试');
      const endedId = job.id;
      if (jobBannerTimer) clearTimeout(jobBannerTimer);
      jobBannerTimer = setTimeout(() => {
        if (jobBannerId === endedId) { banner.hidden = true; banner.innerHTML = ''; jobBannerId = null; }
      }, 1800);
    } else {
      banner.hidden = true;
    }
  }

  async function startJob(scope) {
    if (state.job && state.job.status === 'running') {
      showToast('任务进行中', '请等待当前任务完成', 'warn');
      return;
    }
    let r;
    try { r = await api('/api/agent/run', { scope: scope || 'all' }); }
    catch (e) { showToast('启动失败', '无法连接本地服务，请确认 app.py 正在运行', 'error'); return; }
    if (!r.ok) { showToast('启动失败', r.error || '', 'error'); return; }
    const titles = { news: '手动更新：新闻情报', notices: '手动更新：校园公文', all: '手动更新：新闻与公文' };
    state.job = { id: r.job_id, kind: scope || 'all', title: titles[scope || 'all'], status: 'running', steps: [], duration_ms: 0 };
    try { localStorage.setItem('bizradar_job', r.job_id); } catch (e) { /* ignore */ }
    updateJobUI();
    pollJob(r.job_id);
  }
  function pollJob(id) {
    clearTimeout(state.jobTimer);
    const tick = async () => {
      let r;
      try { r = await api('/api/job/' + id); }
      catch (e) { state.jobTimer = setTimeout(tick, 1400); return; }
      if (!r.ok) {
        try { localStorage.removeItem('bizradar_job'); } catch (e) { /* ignore */ }
        state.job = null;
        updateJobUI();
        return;
      }
      state.job = r.job;
      updateJobUI();
      if (r.job.status === 'running') {
        state.jobTimer = setTimeout(tick, 550);
        return;
      }
      try { localStorage.removeItem('bizradar_job'); } catch (e) { /* ignore */ }
      const job = r.job;
      if (job.status === 'done') {
        const s = job.result || {};
        const parts = [];
        if (s.news_total !== undefined) parts.push(`商讯 ${s.news_total} 条`);
        if (s.notices_total !== undefined) parts.push(`公文 ${s.notices_total} 条`);
        showToast('情报更新完成', parts.length ? `已为你更新：${parts.join('，')}` : '任务已完成', 'success');
      } else {
        showToast('任务未完成', job.error || '请稍后重试', 'error');
      }
      state.jobTimer = null;
      await reloadState(true);
    };
    tick();
  }

  // ------------------------------------------------ 状态加载
  async function reloadState(silent) {
    let data;
    try { data = await api('/api/state'); }
    catch (e) {
      if (!state.data) {
        $('#view').innerHTML = `<div class="empty"><div class="empty-ico"><img src="/assets/naiwa/empty.png" alt=""></div><div class="empty-title">无法连接本地服务</div><div class="empty-text">请确认已在项目目录运行 <b>python app.py</b>，然后刷新页面。</div></div>`;
      }
      return false;
    }
    if (data && data.ok === false) return false;
    state.data = data;
    if (!state.firstStateLoaded) {
      state.firstStateLoaded = true;
      state.booted = true;
      (data.notifications || []).forEach(n => state.seenNotifIds.add(n.id));
    }
    if (data.active_job && (!state.job || state.job.id !== data.active_job.id)) {
      state.job = data.active_job;
      pollJob(data.active_job.id);
    }
    renderChrome();
    renderPage();
    return true;
  }

  // ------------------------------------------------ 总览
  function viewOverview() {
    const d = state.data;
    const cfg = d.config;
    const s = d.stats;
    const news = d.news || [];
    const notices = d.notices || [];
    const pending = (d.reminders || []).filter(r => r.status === 'pending');
    const meta = d.meta || {};
    let sentence = '今天的情报已经为你整理好了。';
    if (s.notices_urgent > 0) sentence = `有 ${s.notices_urgent} 条公文将在 7 天内截止，记得及时处理。`;
    else if (s.news_important > 0) sentence = `今日有 ${s.news_important} 条重点商讯值得关注。`;

    const chatPanel = `
      <div class="hero-chat-wrap" id="chat-card">
        <div class="hero-chat-clip">
          <div class="hero-chat-inner">
            <div class="hero-chat">
              <div class="chat-head">
                <div class="chat-avatar"><img src="/assets/naiwa/icon-brand.png" alt=""></div>
                <div class="chat-head-text">
                  <h3>Agent 对话台</h3>
                  <p>用一句话下达任务，Agent 会自动调用抓取、解析、评分、提醒等工具完成</p>
                </div>
                <button class="chat-close" data-action="focus-chat" title="收起对话台" aria-label="收起对话台">${ic('x')}</button>
              </div>
              ${cfg.llm_ready
                ? `<div class="chat-api-tip ok">${ic('sparkles')}<span>已接入大模型 ${esc(cfg.llm.model || '')}，可直接对话下达任务。</span></div>`
                : `<div class="chat-api-tip">${ic('info')}<span>对话台需要先在「设置」中接入 AI API（如 DeepSeek）才能进行智能对话，当前为规则引擎模式。</span><button class="btn btn-soft btn-sm" data-action="open-settings">去设置接入</button></div>`}
              <div class="chat-log" id="chat-log">${renderChatLog()}</div>
              <div class="chat-foot">
                <div class="quick-chips">
                  <button class="quick-chip" data-action="chat-quick" data-text="来一份今日新闻简报">来一份今日新闻简报</button>
                  <button class="quick-chip" data-action="chat-quick" data-text="最近有哪些重要公文？">最近有哪些重要公文？</button>
                  <button class="quick-chip" data-action="chat-quick" data-text="明天下午3点提醒我交高数作业">明天下午3点提醒我交高数作业</button>
                  <button class="quick-chip" data-action="chat-quick" data-text="提醒我买牛奶">提醒我买牛奶</button>
                  <button class="quick-chip" data-action="chat-quick" data-text="把交高数作业改到后天下午4点">把交高数作业改到后天下午4点</button>
                </div>
                <div class="chat-input-row">
                  <input class="chat-input" id="chat-input" value="${esc(state.chat.draft || '')}" placeholder="例如：今天有哪些重要新闻 / 最近有什么重要公文 / 关注宁德时代 / 10分钟后提醒我取快递" autocomplete="off">
                  <button class="btn btn-primary chat-send" data-action="chat-send" id="chat-send-btn">${ic('send')} 发送</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>`;

    const hero = `
      <section class="hero fade-in ${state.chat.open ? 'chat-open' : ''}">
        <div class="hero-visual" aria-hidden="true">
          <span class="orb orb-a"></span><span class="orb orb-b"></span>
          <div class="radar">
            <span class="radar-sweep"></span>
            <span class="radar-ping"></span>
            <span class="radar-dot"></span>
            <span class="radar-blip blip-a"></span>
            <span class="radar-blip blip-b"></span>
          </div>
          <img class="mascot mascot-main" src="/assets/naiwa/mascot.png" alt="">
          <img class="mascot mascot-side" src="/assets/naiwa/mascot-b.png" alt="">
          <canvas class="hero-particles" id="hero-particles" aria-hidden="true"></canvas>
        </div>
        <div class="hero-inner">
          <div class="hero-eyebrow"><span class="live-dot"></span>${esc(todayLabel())} · ${esc(cfg.profile.school)}${esc(cfg.profile.college)} · ${esc(cfg.profile.grade)}</div>
          <h2>${greeting()}，<span class="grad">商科同学</span></h2>
          <p>商科奶娃正在为你监控 <b>${s.news_total}</b> 条多类型资讯、<b>${s.notices_total}</b> 条校园公文与 <b>${s.reminders_pending}</b> 个待办提醒。${esc(sentence)}</p>
          <div class="hero-actions">
            <button class="btn btn-primary btn-lg" data-action="run-all">${ic('refresh')} <span class="run-label">一键更新情报</span></button>
            <button class="btn btn-glass btn-lg ${state.chat.open ? 'is-open' : ''}" data-action="focus-chat">${ic('sparkles')} <span class="chat-toggle-label">${state.chat.open ? '收起对话台' : '问问 Agent'}</span></button>
          </div>
          <div class="hero-meta">
            <span class="hero-chip">${ic('sparkles')} ${cfg.llm_ready ? '大模型已连接：' + esc(cfg.llm.model) : '内置规则引擎 · 可在设置中接入大模型'}</span>
            <span class="hero-chip">${ic('clock')} 后台自动监控中</span>
          </div>
        </div>
        ${chatPanel}
      </section>`;

    const statNews = `
        <div class="stat-card" data-action="goto" data-page="news">
          <div class="stat-ico orange"><img src="/assets/naiwa/stat-news.png" alt=""></div>
          <div>
            <div class="stat-num">${s.news_total}<small>条</small></div>
            <div class="stat-label">新闻资讯</div>
            <div class="stat-sub">今日新增 ${s.news_today} 条 · <b>重点及以上 ${s.news_important} 条</b></div>
          </div>
        </div>`;
    const statNotices = `
        <div class="stat-card" data-action="goto" data-page="notices">
          <div class="stat-ico blue"><img src="/assets/naiwa/stat-notices.png" alt=""></div>
          <div>
            <div class="stat-num">${s.notices_total}<small>条</small></div>
            <div class="stat-label">校园公文与通知</div>
            <div class="stat-sub"><b>高重要 ${s.notices_high} 条</b> · 7 天内截止 ${s.notices_urgent} 条</div>
          </div>
        </div>`;
    const statReminders = `
        <div class="stat-card" data-action="goto" data-page="reminders">
          <div class="stat-ico teal"><img src="/assets/naiwa/stat-reminders.png" alt=""></div>
          <div>
            <div class="stat-num">${s.reminders_pending}<small>个</small></div>
            <div class="stat-label">待办提醒</div>
            <div class="stat-sub">今日待提醒 ${s.reminders_today} 个</div>
          </div>
        </div>`;

    const topNews = news.slice(0, 3);
    const topNotices = notices.slice(0, 3);
    const nextRems = pending.slice(0, 3);

    const newsCol = `
      <div class="section-card">
        <div class="card-head">
          <h3 class="card-title">今日要闻</h3>
          <button class="card-link" data-action="goto" data-page="news">全部商讯 ${ic('chevRight')}</button>
        </div>
        <div class="mini-news">
          ${topNews.length ? topNews.map((it, i) => {
            const a = it.analysis || {};
            const imp = impOf(it);
            const dirCls = a.direction === '利好' ? 'pos' : a.direction === '利空' ? 'neg' : 'flat';
            return `<div class="mini-news-item" data-action="goto-news" data-id="${esc(it.id)}" style="cursor:pointer">
              <div class="mini-rank">${i + 1}</div>
              <div class="mini-news-body">
                <div class="mini-news-title">
                  <span class="pill imp-${imp}">${impLabel(imp)}</span>
                  <span class="t">${esc(it.title)}</span>
                </div>
                <div class="mini-news-sum">${esc(a.summary || '')}</div>
                <div class="mini-news-meta">
                  <span>${esc(a.category || '综合')}</span><span>·</span><span>${esc(it.source || '')}</span><span>·</span><span>${esc(relTime(it.published_at))}</span>
                  ${a.direction ? `<span class="dir-pill ${dirCls}">${esc(a.direction)}</span>` : ''}
                </div>
              </div>
            </div>`;
          }).join('') : emptyHtml('news', '暂无新闻资讯', '点击右上角「刷新」立即抓取并解析')}
        </div>
      </div>`;

    const noticeCol = `
      <div class="section-card">
        <div class="card-head">
          <h3 class="card-title teal">公文重点</h3>
          <button class="card-link" data-action="goto" data-page="notices">全部公文 ${ic('chevRight')}</button>
        </div>
        <div>
          ${topNotices.length ? topNotices.map(n => {
            const a = n.analysis || {};
            const lv = a.level || '中';
            const dl = a.deadline || {};
            return `<div class="mini-notice" data-action="goto-notices" data-id="${esc(n.id)}" style="cursor:pointer">
              <div class="lv ${esc(lv)}">${esc(lv)}</div>
              <div style="min-width:0;flex:1">
                <div class="mini-notice-title">${esc(n.title)}</div>
                <div class="mini-notice-reason">${esc((a.reasons || [])[0] || a.summary || '')}</div>
                <div class="mini-notice-meta">
                  <span>${esc(n.source_name || '')}</span>
                  ${dl.date ? `<span>·</span><span>${esc(dl.label || '截止')} ${esc(fmtDT(dl.date))}</span>` : ''}
                </div>
              </div>
            </div>`;
          }).join('') : emptyHtml('notice', '暂无公文数据', '点击右上角「刷新」抓取学院与教务通知')}
        </div>
      </div>`;

    const remCol = `
      <div class="section-card">
        <div class="card-head">
          <h3 class="card-title blue">即将提醒</h3>
          <button class="card-link" data-action="goto" data-page="reminders">管理提醒 ${ic('chevRight')}</button>
        </div>
        <div>
          ${nextRems.length ? nextRems.map(r => `
            <div class="mini-rem">
              <div class="mini-rem-ico">${ic('alarm')}</div>
              <div class="mini-rem-body">
                <div class="mini-rem-title">${esc(r.title)}</div>
                <div class="mini-rem-meta">${esc(fmtDue(r.due_at))}</div>
              </div>
              <span class="countdown" data-due="${esc(r.due_at)}">${esc(countdownText(r.due_at))}</span>
            </div>`).join('') : `<div class="empty" style="padding:18px 10px"><div class="empty-title">暂无待办提醒</div><div class="empty-text">去「提醒事项」说一句话即可创建</div></div>`}
        </div>
      </div>`;

    // 每个「统计卡 + 对应列表」组成一个模块：桌面端还原三卡一行 + 左右分栏，手机端合并成一张连续的卡片
    const ovBody = `
      <div class="ov-body">
        <div class="ov-pair pair-news">${statNews}${newsCol}</div>
        <div class="ov-pair pair-notices">${statNotices}${noticeCol}</div>
        <div class="ov-pair pair-rems">${statReminders}${remCol}</div>
      </div>`;

    return hero + ovBody;
  }

  function emptyHtml(iconName, title, text) {
    return `<div class="empty"><div class="empty-ico"><img src="/assets/naiwa/empty.png" alt=""></div><div class="empty-title">${esc(title)}</div><div class="empty-text">${esc(text || '')}</div></div>`;
  }

  // ------------------------------------------------ 对话
  function renderChatLog() {
    const msgs = state.chat.messages;
    let html = '';
    for (const m of msgs) {
      if (m.role === 'user') {
        html += `<div class="msg user"><div class="msg-bubble">${esc(m.text)}</div></div>`;
      } else {
        const tools = m.tools && m.tools.length
          ? `<div class="msg-tools"><span class="msg-tools-label">调用工具</span>${m.tools.map(t => `<span class="tool-chip">${esc(t)}</span>`).join('')}</div>` : '';
        const items = m.items && m.items.length ? `<div class="msg-items">${m.items.map(it => `
          <div class="msg-item">
            <span class="pill imp-${it.importance || 2}">${esc(it.label || '')}</span>
            <span class="t">${esc(it.title || '')}</span>
            ${it.level ? `<span class="s">${esc(it.level)}重要 · ${esc(it.score || '')}分</span>` : ''}
          </div>`).join('')}</div>` : '';
        html += `<div class="msg agent ${m.error ? 'error' : ''}"><div class="msg-bubble">${tools}${esc(m.text)}${items}</div></div>`;
      }
    }
    if (state.chat.busy) {
      html += `<div class="msg agent"><div class="msg-bubble"><span class="typing"><i></i><i></i><i></i></span> 正在识别意图并调用工具处理…</div></div>`;
    }
    return html;
  }
  function updateChatLog() {
    const log = $('#chat-log');
    if (!log) return;
    log.innerHTML = renderChatLog();
    log.scrollTop = log.scrollHeight;
  }
  async function sendChat(text) {
    text = (text || '').trim();
    if (!text || state.chat.busy) return;
    state.chat.messages.push({ role: 'user', text });
    state.chat.busy = true;
    state.chat.draft = '';
    const input = $('#chat-input');
    if (input) input.value = '';
    const sendBtn = $('#chat-send-btn');
    if (sendBtn) sendBtn.disabled = true;
    updateChatLog();
    let r;
    try { r = await api('/api/agent/chat', { text }); }
    catch (e) { r = { ok: false, reply: '无法连接本地服务，请确认 app.py 正在运行。', steps: [] }; }
    state.chat.busy = false;
    if (sendBtn) sendBtn.disabled = false;
    const tools = [];
    (r.steps || []).forEach(s => { if (s.tool && tools.indexOf(s.tool) === -1) tools.push(s.tool); });
    state.chat.messages.push({
      role: 'agent', text: r.reply || '（没有返回内容）', tools,
      items: r.items || [], error: r.ok === false,
    });
    updateChatLog();
    await reloadState(true);
    if (state.chat.open) {
      const inp = $('#chat-input');
      if (inp) inp.focus({ preventScroll: true });
    }
  }

  // ------------------------------------------------ 商业新闻
  function currentNews() {
    const ui = state.ui.news;
    const all = state.data.news || [];
    let items = all;
    if (ui.type && ui.type !== '全部') items = items.filter(it => ((it.analysis || {}).news_type || '商业财经') === ui.type);
    if (ui.cat !== '全部') items = items.filter(it => (it.analysis || {}).category === ui.cat);
    if (ui.onlyKey) items = items.filter(it => impOf(it) >= 4);
    if (ui.q) {
      const q = ui.q.trim().toLowerCase();
      items = items.filter(it => ((it.title || '') + (it.content || '') + ((it.analysis || {}).summary || '')).toLowerCase().indexOf(q) !== -1);
    }
    return items;
  }
  // ------------------------------------------------ 关注公司
  function followedCompanies() {
    const arr = (state.data && state.data.config && state.data.config.watchlist && state.data.config.watchlist.companies) || [];
    return arr.map(x => String(x));
  }
  function isFollowing(name) {
    const low = String(name || '').toLowerCase();
    return followedCompanies().some(c => c.toLowerCase() === low);
  }
  function companySuggestions(limit) {
    const cnt = {};
    (state.data.news || []).forEach(it => {
      ((it.analysis || {}).companies || []).forEach(c => { cnt[c] = (cnt[c] || 0) + 1; });
    });
    return Object.keys(cnt).filter(c => !isFollowing(c)).sort((a, b) => cnt[b] - cnt[a]).slice(0, limit || 10);
  }
  function followBarHtml() {
    const followed = followedCompanies();
    const suggestions = companySuggestions(10);
    return `<div class="follow-bar fade-in">
      <div class="follow-head">
        <span class="follow-title">${ic('sparkles')} 关注公司</span>
        <span class="field-hint" style="margin:0">关注后，该公司的新闻会排在列表最前，并在更新时优先推送给你</span>
      </div>
      <div class="follow-chips">
        ${followed.length ? followed.map(c => `<span class="follow-tag">${esc(c)}<button data-action="follow-remove" data-company="${esc(c)}" title="取消关注" aria-label="取消关注">×</button></span>`).join('')
          : '<span class="follow-empty">还没有关注的公司，可以在下方输入名称，或点选当前新闻里的热门公司</span>'}
      </div>
      <div class="follow-input-row">
        <input class="input" id="follow-input" maxlength="20" placeholder="输入公司名称，例如：宁德时代、华为、比亚迪" autocomplete="off">
        <button class="btn btn-primary btn-sm" data-action="follow-add">${ic('plus')} 关注</button>
      </div>
      ${suggestions.length ? `<div class="follow-suggest"><span class="hint-label">当前新闻里的热门公司：</span>${suggestions.map(c => `<button class="quick-chip" data-action="follow-add" data-company="${esc(c)}">＋ ${esc(c)}</button>`).join('')}</div>` : ''}
    </div>`;
  }
  async function addFollowCompany(company) {
    company = String(company || '').trim();
    if (!company) { showToast('请输入公司名称', '例如：宁德时代、华为', 'warn'); return; }
    let r;
    try { r = await api('/api/follow', { company, action: 'add' }); }
    catch (e) { r = { ok: false, error: '请求失败' }; }
    if (!r.ok) { showToast('关注失败', r.error || '', 'error'); return; }
    const matched = (r.detail && r.detail.matched) || 0;
    showToast('已关注「' + company + '」', matched ? `当前命中 ${matched} 条相关新闻并已置顶；后续更新会优先推送` : '后续出现该公司的新闻时会置顶并优先推送', 'success');
    await reloadState(true);
  }

  function newsCardHtml(it) {
    const a = it.analysis || {};
    const imp = impOf(it);
    const open = state.ui.news.expanded.has(it.id);
    const isFollowed = !!(a.is_followed || (a.followed_companies && a.followed_companies.length));
    const ntype = a.news_type || '商业财经';
    const typeCls = { '商业财经': 'biz', '政策': 'policy', '国际局势': 'world', '国内时政': 'domestic' }[ntype] || 'biz';
    const companies = a.companies || [];
    const followSet = followedCompanies().map(x => x.toLowerCase());
    const companyRow = companies.length ? `<div class="company-row">${companies.slice(0, 4).map(c => {
      const on = followSet.indexOf(String(c).toLowerCase()) !== -1;
      return `<button class="company-chip ${on ? 'on' : ''}" data-action="toggle-follow" data-company="${esc(c)}" title="${on ? '点击取消关注' : '关注这家公司，优先推送它的新闻'}">${on ? '已关注' : '＋关注'} · ${esc(c)}</button>`;
    }).join('')}</div>` : '';
    const dirCls = a.direction === '利好' ? 'pos' : a.direction === '利空' ? 'neg' : 'flat';
    const engineTag = a.engine === 'llm'
      ? '<span class="pill engine llm">大模型解析</span>'
      : '<span class="pill engine">规则引擎解析</span>';
    const titleHtml = it.url
      ? `<a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(it.title)}</a>`
      : esc(it.title);
    const dots = `<span class="dots imp-${imp}"><i></i><i></i><i></i><i></i><i></i></span>`;
    const footHint = !open && a.direction
      ? `<span class="dir-pill ${dirCls}">${esc(a.direction)}</span><span class="muted" style="font-size:12.5px">${esc((a.impact || '').slice(0, 44))}${(a.impact || '').length > 44 ? '…' : ''}</span>` : '';
    const analysis = open ? `
      <div class="analysis">
        <div class="an-grid">
          <div class="an-block">
            <div class="an-label">核心要点</div>
            <ul>${(a.points || []).map(p => `<li>${esc(p)}</li>`).join('') || '<li>暂无</li>'}</ul>
          </div>
          <div class="an-block">
            <div class="an-label">影响研判 <span class="dir-pill ${dirCls}">${esc(a.direction || '中性')}</span></div>
            <p>${esc(a.impact || '')}</p>
          </div>
          <div class="an-block">
            <div class="an-label">关注行业 / 板块</div>
            <div class="tags">${(a.sectors || []).map(s => `<span class="tag">${esc(s)}</span>`).join('') || '<span class="tag">综合</span>'}</div>
          </div>
          <div class="an-block advice">
            <div class="an-label">给你的关注建议</div>
            <p>${esc(a.advice || '')}</p>
          </div>
        </div>
      </div>` : '';
    return `<article class="news-card imp-${imp}${isFollowed ? ' followed' : ''}" data-news-id="${esc(it.id)}">
      <div class="news-top">
        <span class="pill imp-${imp}">${impLabel(imp)}</span>
        <span class="pill type-${typeCls}">${esc(ntype)}</span>
        <span class="pill cat">${esc(a.category || '综合')}</span>
        ${isFollowed ? '<span class="pill follow">关注</span>' : ''}
        ${dots}
        ${engineTag}
        <span style="flex:1"></span>
        <span class="news-meta"><span>${esc(it.source || '')}</span><span class="sep"></span><span>${esc(relTime(it.published_at))}</span></span>
      </div>
      <h3 class="news-title">${titleHtml}</h3>
      <p class="news-summary">${esc(a.summary || '')}</p>
      ${companyRow}
      <div class="news-foot">
        <button class="btn btn-soft btn-sm" data-action="toggle-news" data-id="${esc(it.id)}">${open ? '收起解析' : '查看 AI 解析'} ${ic('chevDown', open ? 'rot' : '')}</button>
        ${it.url ? `<a class="btn btn-ghost btn-sm" href="${esc(it.url)}" target="_blank" rel="noopener">${ic('external')} 查看原文</a>` : ''}
        ${footHint}
      </div>
      ${analysis}
    </article>`;
  }
  function renderNewsList() {
    const slot = $('#news-list-slot');
    if (!slot) return;
    const ui = state.ui.news;
    const items = currentNews();
    if (!items.length) {
      slot.innerHTML = emptyHtml('news', '没有符合条件的资讯', ui.q || ui.onlyKey || ui.cat !== '全部' ? '换个筛选条件试试' : '点击「刷新商讯」抓取最新财经快讯');
      return;
    }
    const shown = items.slice(0, ui.limit);
    slot.innerHTML = `<div class="news-list">${shown.map(newsCardHtml).join('')}</div>
      ${items.length > ui.limit ? `<div class="load-more"><button class="btn btn-soft" data-action="load-more-news">加载更多（还有 ${items.length - ui.limit} 条）</button></div>` : ''}
      <div class="paste-hint" style="text-align:center;margin-top:14px">共 ${items.length} 条资讯 · 解析结果与排序会在每次更新时自动刷新</div>`;
  }
  function viewNews() {
    const all = state.data.news || [];
    const ui = state.ui.news;
    const cats = {};
    all.forEach(it => { const c = (it.analysis || {}).category || '综合'; cats[c] = (cats[c] || 0) + 1; });
    const catList = Object.keys(cats).sort((a, b) => cats[b] - cats[a]);
    if (ui.cat !== '全部' && !cats[ui.cat]) ui.cat = '全部';
    const important = all.filter(it => impOf(it) >= 4).length;
    const items = currentNews();
    const typeCounts = { '全部': all.length, '商业财经': 0, '政策': 0, '国际局势': 0, '国内时政': 0 };
    all.forEach(it => {
      const t = (it.analysis || {}).news_type || '商业财经';
      if (typeCounts[t] !== undefined) typeCounts[t]++;
    });
    const typeNames = ['商业财经', '政策', '国际局势', '国内时政'];
    const typeChips = ['全部'].concat(typeNames).map(t =>
      `<button class="chip type-chip ${ui.type === t ? 'active' : ''}" data-action="news-type" data-type="${esc(t)}">${t === '全部' ? '全部类型' : esc(t)}<span class="cnt">${typeCounts[t] || 0}</span></button>`
    ).join('');
    const chips = [`<button class="chip ${ui.cat === '全部' ? 'active' : ''}" data-action="news-cat" data-cat="全部">全部<span class="cnt">${all.length}</span></button>`]
      .concat(catList.map(c => `<button class="chip ${ui.cat === c ? 'active' : ''}" data-action="news-cat" data-cat="${esc(c)}">${esc(c)}<span class="cnt">${cats[c]}</span></button>`)).join('');
    const followBar = followBarHtml();
    const html = `
      <div class="page-intro fade-in">
        <p>已接入 <b>新浪财经 7×24</b>、<b>新浪财经滚动</b>、<b>新浪国际</b>、<b>中国政府网·政策</b>、<b>中新网·时政</b> 五个来源，当前共 <b>${all.length}</b> 条资讯（商业财经 ${typeCounts['商业财经']} · 政策 ${typeCounts['政策']} · 国际局势 ${typeCounts['国际局势']} · 国内时政 ${typeCounts['国内时政']}），其中重点及以上 <b>${important}</b> 条。每条资讯都由 Agent 解析摘要、影响逻辑与关注建议；关注公司后，该公司的新闻会置顶并优先推送。</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <a class="btn btn-soft" href="/api/export/news" data-action="export" data-type="news">${ic('download')} 导出简报</a>
          <button class="btn btn-soft" data-action="run-news">${ic('refresh')} <span class="run-label">刷新资讯</span></button>
        </div>
      </div>
      ${followBar}
      <div class="toolbar" style="margin-bottom:10px">
        <div class="filter-chips type-filter">${typeChips}</div>
      </div>
      <div class="toolbar">
        <div class="filter-chips">${chips}
          <button class="chip ${ui.onlyKey ? 'active' : ''}" data-action="news-only-key">只看重点 ≥4</button>
        </div>
        <div class="search-box">${ic('search')}<input id="news-search" value="${esc(ui.q)}" placeholder="搜索标题、摘要或关键词"></div>
      </div>
      <div id="news-list-slot"></div>`;
    return html;
  }

  // ------------------------------------------------ 公文通
  function scoreRing(level, score) {
    const color = level === '高' ? '#ff453a' : level === '中' ? '#ff9f0a' : '#8e8e93';
    const p = Math.max(0, Math.min(100, parseInt(score || 0, 10)));
    return `<div class="score-ring" style="--p:${p};--c:${color}"><div class="score-inner"><b>${esc(level || '低')}</b><span>${p}分</span></div></div>`;
  }
  function deadlinePill(dl) {
    if (!dl || !dl.date) return '';
    const d = parseDT(dl.date);
    if (!d) return '';
    const diff = d.getTime() - Date.now();
    let cls = 'normal';
    if (diff < 0) cls = 'past';
    else if (diff <= 3 * 86400000) cls = 'urgent';
    else if (diff <= 7 * 86400000) cls = 'soon';
    const text = `${dl.label || '截止'}：${fmtDT(dl.date)} · ${countdownText(dl.date)}`;
    return `<span class="deadline-pill ${cls}">${ic('clock')} ${esc(text)}</span>`;
  }
  function noticeCardHtml(n) {
    const a = n.analysis || {};
    const level = a.level || '低';
    const open = state.ui.notices.expanded.has(n.id);
    const dl = a.deadline || null;
    const dlFuture = dl && dl.date && (parseDT(dl.date) || new Date(0)).getTime() > Date.now();
    const titleHtml = n.url ? `<a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.title)}</a>` : esc(n.title);
    const reasons = (a.reasons || []).slice(0, 5).map(r => `<div class="reason ${String(r).indexOf('（-') !== -1 ? 'neg' : ''}">${esc(r)}</div>`).join('');
    const audience = (a.audience || []).map(x => `<span class="meta-chip">适用：${esc(x)}</span>`).join('');
    const engineTag = a.engine === 'llm' ? '<span class="pill engine llm">大模型解读</span>' : '<span class="pill engine">规则引擎评估</span>';
    const extra = open ? `
      <div class="analysis">
        <div class="an-grid">
          <div class="an-block">
            <div class="an-label">评估依据（完整）</div>
            <div class="reasons">${reasons || '<div class="reason">无</div>'}</div>
          </div>
          <div class="an-block">
            <div class="an-label">识别到的信息</div>
            <ul>
              <li>适用人群：${esc((a.audience || []).join('、') || '全体学生')}</li>
              <li>关键词：${esc((a.keywords || []).join('、') || '无')}</li>
              <li>截止时间：${dl && dl.date ? esc(fmtDT(dl.date) + (dl.raw ? '（原文：' + dl.raw + '）' : '')) : '未识别到'}</li>
              ${a.event_time && a.event_time.date ? `<li>活动时间：${esc(fmtDT(a.event_time.date))}</li>` : ''}
              <li>正文长度：${(n.content || '').length} 字${n.manual ? ' · 手动粘贴' : ''}</li>
            </ul>
          </div>
        </div>
      </div>` : '';
    return `<article class="notice-card" data-notice-id="${esc(n.id)}">
      ${scoreRing(level, a.score)}
      <div class="notice-main">
        <div class="notice-top">
          <span class="pill lv-${esc(level)}">${esc(level)}重要</span>
          <span class="pill cat">${esc(n.source_name || '校园通知')}</span>
          ${engineTag}
          <span style="flex:1"></span>
          <span class="news-meta">${esc(fmtDT(n.published_at))}</span>
        </div>
        <h3 class="notice-title">${titleHtml}</h3>
        <p class="notice-summary">${esc(a.summary || '')}</p>
        <div class="reasons">${(a.reasons || []).slice(0, 4).map(r => `<div class="reason ${String(r).indexOf('（-') !== -1 ? 'neg' : ''}">${esc(r)}</div>`).join('')}</div>
        <div class="notice-meta-row">
          ${deadlinePill(dl)}
          ${audience}
          ${dlFuture ? '' : '<span class="meta-chip">无临近截止时间</span>'}
        </div>
        <div class="notice-advice"><b>行动建议：</b>${esc(a.advice || '')}</div>
        <div class="notice-actions">
          ${n.url ? `<a class="btn btn-ghost btn-sm" href="${esc(n.url)}" target="_blank" rel="noopener">${ic('external')} 查看原文</a>` : ''}
          ${dlFuture ? `<button class="btn btn-teal-soft btn-sm" data-action="notice-remind" data-id="${esc(n.id)}">${ic('bell')} 设为提醒</button>` : ''}
          <button class="btn btn-soft btn-sm" data-action="toggle-notice" data-id="${esc(n.id)}">${open ? '收起详情' : '完整依据与识别信息'} ${ic('chevDown', open ? 'rot' : '')}</button>
        </div>
        ${extra}
      </div>
    </article>`;
  }
  function viewNotices() {
    const all = state.data.notices || [];
    const ui = state.ui.notices;
    const counts = { 全部: all.length, 高: 0, 中: 0, 低: 0 };
    all.forEach(n => { const lv = (n.analysis || {}).level; if (counts[lv] !== undefined) counts[lv]++; });
    const items = ui.level === '全部' ? all : all.filter(n => (n.analysis || {}).level === ui.level);
    const chips = ['全部', '高', '中', '低'].map(lv => `<button class="chip ${ui.level === lv ? 'active' : ''}" data-action="notice-level" data-level="${lv}">${lv === '全部' ? '全部' : lv + '重要'}<span class="cnt">${counts[lv]}</span></button>`).join('');
    return `
      <div class="page-intro fade-in">
        <p>当前共 <b>${all.length}</b> 条校园公文与通知，按“重要度得分”从高到低排序。评分综合了<b>学业关键词、截止时间紧迫度、学院与年级匹配度</b>，每条都有可核查的评分依据。</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <a class="btn btn-soft" href="/api/export/notices" data-action="export" data-type="notices">${ic('download')} 导出评估报告</a>
          <button class="btn btn-soft" data-action="run-notices">${ic('refresh')} <span class="run-label">刷新公文</span></button>
        </div>
      </div>
      <div class="banner">
        ${ic('info')}
        <div><b>关于校内公文通：</b>学校 OA 公文通需要登录才能访问，本模块已直接接入「商学院通知公告」与「教务部信息公告」；其他公文通内容可点击右侧按钮粘贴正文，由 Agent 识别截止时间、评估重要度并给出建议。</div>
        <button class="btn btn-soft btn-sm" data-action="paste-open">${ic('fileText')} 粘贴公文通</button>
      </div>
      <div class="toolbar"><div class="filter-chips">${chips}</div></div>
      <div class="notice-list">
        ${items.length ? items.map(noticeCardHtml).join('') : emptyHtml('notice', '暂无符合条件的公文', '点击「刷新公文」抓取通知，或粘贴一则公文通试试')}
      </div>`;
  }

  async function setReminderFromNotice(id) {
    const n = (state.data.notices || []).find(x => x.id === id);
    if (!n) return;
    const dl = ((n.analysis || {}).deadline) || {};
    const dt = parseDT(dl.date);
    if (!dt) { showToast('无法设置提醒', '这则公文没有识别到截止时间', 'warn'); return; }
    let due = new Date(dt.getTime() - 24 * 3600 * 1000);
    let label = '截止前 1 天 09:00';
    due.setHours(9, 0, 0, 0);
    if (due.getTime() <= Date.now()) {
      due = new Date(dt.getTime() - 3600 * 1000);
      label = '截止前 1 小时';
    }
    if (due.getTime() <= Date.now()) {
      due = new Date(Date.now() + 10 * 60000);
      label = '10 分钟后';
    }
    let title = '截止：' + n.title;
    if (title.length > 52) title = title.slice(0, 50) + '…';
    const r = await api('/api/reminders', { title, due_at: isoLocal(due), note: `来自公文：${n.title}（截止时间 ${fmtDT(dl.date)}）` });
    if (r.ok) {
      showToast('已设为提醒', `${label} · ${fmtDue(isoLocal(due))}`, 'success');
      await reloadState(true);
    } else {
      showToast('设置失败', r.error || '', 'error');
    }
  }

  function openPasteModal() {
    openModalHtml(`
      <div class="modal-mask" data-action="mask">
        <div class="modal">
          <div class="modal-head"><h3>粘贴公文通内容，由 Agent 解析</h3><button class="modal-close" data-action="modal-close">${ic('x')}</button></div>
          <div class="modal-body">
            <div class="banner" style="margin:0">${ic('info')}<div>把公文通里的正文复制粘贴到下方即可。Agent 会像处理站内通知一样：抽取正文 → 识别截止时间 → 结合你的学院/年级评估重要度 → 给出行动建议。</div></div>
            <div><label class="field-label">标题（可选，留空自动取正文第一行）</label><input class="input" id="paste-title" placeholder="例如：关于2026-2027学年第二学期选课工作的通知"></div>
            <div><label class="field-label">公文正文 <span style="color:var(--red)">*</span></label><textarea class="textarea" id="paste-text" placeholder="粘贴公文通正文，例如：&#10;关于2026-2027学年第二学期选课工作的通知&#10;各位同学：&#10;本学期选课将于12月25日12:00截止，请登录教务系统完成选课……"></textarea></div>
            <div><label class="field-label">原文链接（可选）</label><input class="input" id="paste-url" placeholder="https://..."></div>
          </div>
          <div class="modal-foot">
            <button class="btn btn-ghost" data-action="modal-close">取消</button>
            <button class="btn btn-primary" data-action="submit-paste" id="paste-submit">${ic('sparkles')} 开始解析</button>
          </div>
        </div>
      </div>`);
  }
  async function submitPaste() {
    const title = $('#paste-title') ? $('#paste-title').value.trim() : '';
    const text = $('#paste-text') ? $('#paste-text').value.trim() : '';
    const url = $('#paste-url') ? $('#paste-url').value.trim() : '';
    if (text.length < 8) { showToast('请粘贴公文正文', '正文至少需要 8 个字', 'warn'); return; }
    const btn = $('#paste-submit');
    if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spin"></span> Agent 解析中…'; }
    let r;
    try { r = await api('/api/notices/paste', { title, text, url }); }
    catch (e) { r = { ok: false, error: '请求失败，请确认服务正在运行' }; }
    if (r.ok) {
      closeModal();
      const n = r.notice || {};
      const a = n.analysis || {};
      showToast('公文解析完成', `${a.level || ''}重要 · ${a.score || ''}分（${r.engine_note || ''}）`, 'success');
      if (state.page !== 'notices') state.page = 'notices';
      state.ui.notices.level = '全部';
      await reloadState(true);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      showToast('解析失败', r.error || '请稍后重试', 'error');
      if (btn) { btn.disabled = false; btn.innerHTML = `${ic('sparkles')} 开始解析`; }
    }
  }

  // ------------------------------------------------ 提醒事项
  function reminderItemHtml(r, done) {
    const overdue = !done && (parseDT(r.due_at) || new Date(0)).getTime() <= Date.now();
    const snoozeMin = (state.data.config.reminders && state.data.config.reminders.snooze_minutes) || 10;
    if (done) {
      return `<div class="rem-item done">
        <div class="rem-check">${ic('check')}</div>
        <div class="rem-body">
          <div class="rem-title">${esc(r.title)}</div>
          <div class="rem-meta"><span>${ic('clock')} ${esc(fmtDue(r.due_at))}</span>${r.done_at ? `<span>· 完成于 ${esc(relTime(r.done_at))}</span>` : ''}</div>
          ${r.note ? `<div class="rem-note">备注：${esc(r.note)}</div>` : ''}
        </div>
        <div class="rem-actions">
          <button class="btn btn-ghost btn-sm" data-action="rem-undo" data-id="${esc(r.id)}">撤销</button>
          <button class="btn btn-ghost btn-sm" data-action="rem-delete" data-id="${esc(r.id)}">${ic('trash')} 删除</button>
        </div>
      </div>`;
    }
    return `<div class="rem-item ${overdue ? 'overdue' : ''}">
      <button class="rem-check" data-action="rem-done" data-id="${esc(r.id)}" title="标记完成">${ic('check')}</button>
      <div class="rem-body">
        <div class="rem-title">${esc(r.title)}</div>
        <div class="rem-meta">
          <span>${ic('clock')} ${esc(fmtDue(r.due_at))}</span>
          <span class="countdown ${overdue ? 'overdue' : ''}" data-due="${esc(r.due_at)}">${esc(countdownText(r.due_at))}</span>
          ${r.snooze_count ? `<span style="color:var(--muted-2)">已延后 ${r.snooze_count} 次</span>` : ''}
          ${r.reschedule_count ? `<span style="color:var(--muted-2)">已调整 ${r.reschedule_count} 次</span>` : ''}
          ${overdue ? '<span style="color:var(--red)">等待你确认处理</span>' : ''}
        </div>
        ${r.note ? `<div class="rem-note">备注：${esc(r.note)}</div>` : ''}
      </div>
      <div class="rem-actions">
        <button class="btn btn-soft btn-sm" data-action="rem-edit" data-id="${esc(r.id)}">${ic('clock')} 修改时间</button>
        <button class="btn btn-amber-soft btn-sm" data-action="rem-snooze" data-id="${esc(r.id)}">${ic('alarm')} 延后 ${snoozeMin} 分钟</button>
        <button class="btn btn-ghost btn-sm" data-action="rem-delete" data-id="${esc(r.id)}">${ic('trash')} 删除</button>
      </div>
    </div>`;
  }
  function viewReminders() {
    const all = state.data.reminders || [];
    const pending = all.filter(r => r.status === 'pending');
    const done = all.filter(r => r.status !== 'pending');
    const ui = state.ui.reminders;
    const nlTab = ui.tab === 'nl';
    return `
      <div class="page-intro fade-in">
        <p>用一句话描述<b>什么时候</b>要<b>做什么</b>，Agent 会解析成精确时间并写入提醒清单；到点后<b>页面弹窗 + Windows 系统通知</b>同时提醒。也可以从「公文通」把截止时间一键设为提醒。</p>
      </div>
      <div class="rem-add-card">
        <div class="tabs">
          <button class="tab ${nlTab ? 'active' : ''}" data-action="rem-tab" data-tab="nl">自然语言输入</button>
          <button class="tab ${nlTab ? '' : 'active'}" data-action="rem-tab" data-tab="exact">精确选择时间</button>
        </div>
        ${nlTab ? `
          <div class="nl-row">
            <input class="input" id="rem-nl-input" value="${esc(ui.draft || '')}" placeholder="例如：明天下午3点提醒我交高数作业 / 下周一上午9点开会 / 12月25日晚上8点半 小组汇报" autocomplete="off">
            <button class="btn btn-primary" data-action="rem-add-nl">${ic('plus')} 添加提醒</button>
          </div>
          <div class="hint-chips">
            <span class="hint-label">点击试用：</span>
            <button class="quick-chip" data-action="rem-fill" data-text="明天下午3点提醒我交高数作业">明天下午3点提醒我交高数作业</button>
            <button class="quick-chip" data-action="rem-fill" data-text="下周一上午9点 提交实践报告">下周一上午9点 提交实践报告</button>
            <button class="quick-chip" data-action="rem-fill" data-text="2分钟后提醒我检查系统通知">2分钟后提醒我检查系统通知</button>
          </div>
          <div class="field-hint">支持“今天 / 明天 / 后天 / 下周一 / 12月25日 / 3天后 / 2小时后 / 晚上8点半”等说法；缺少时间或事项时，Agent 会追问补充。</div>` : `
          <div class="form-grid">
            <div><label class="field-label">提醒事项</label><input class="input" id="rem-title-input" placeholder="例如：提交实践报告"></div>
            <div><label class="field-label">提醒时间</label><input class="input" type="datetime-local" id="rem-due-input"></div>
          </div>
          <div style="margin-top:12px"><button class="btn btn-primary" data-action="rem-add-exact">${ic('plus')} 创建提醒</button></div>`}
      </div>

      <div class="card-head" style="margin:4px 4px 10px">
        <h3 class="card-title blue">待提醒 <span style="font-size:12.5px;color:var(--muted-2);font-weight:600;margin-left:2px">${pending.length} 个</span></h3>
      </div>
      <div class="rem-list">
        ${pending.length ? pending.map(r => reminderItemHtml(r, false)).join('') : emptyHtml('bell', '还没有待办提醒', '在上方输入一句话即可创建，例如：明天下午3点提醒我交高数作业')}
      </div>
      ${done.length ? `
        <div class="done-group">
          <div class="done-group-head"><h3>已完成（${done.length}）</h3></div>
          <div class="rem-list">${done.map(r => reminderItemHtml(r, true)).join('')}</div>
        </div>` : ''}
      <div class="rem-tip">提示：保持本页面打开即可收到页面弹窗提醒；Windows 系统通知由后台服务在到点时发送。即使关闭浏览器，到点仍会发送系统通知，重新打开页面后在「待提醒」中会看到已到点的事项。也可以在「Agent 对话台」直接说“把交高数作业改到后天下午4点”来修改已有提醒。</div>`;
  }
  async function addReminderNL(text) {
    text = (text || '').trim();
    if (!text) { showToast('请输入提醒内容', '例如：明天下午3点提醒我交高数作业', 'warn'); return; }
    const r = await api('/api/reminders', { text });
    if (!r.ok) {
      showToast('还需要补充信息', r.error || '无法识别提醒内容', 'warn');
      return;
    }
    state.ui.reminders.draft = '';
    let msg = `${r.reminder.title} · ${fmtDue(r.reminder.due_at)}`;
    if (r.assumptions && r.assumptions.length) msg += `（${r.assumptions.join('；')}）`;
    showToast('提醒已创建', msg, 'success');
    await reloadState(true);
  }
  async function addReminderExact() {
    const title = $('#rem-title-input') ? $('#rem-title-input').value.trim() : '';
    const due = $('#rem-due-input') ? $('#rem-due-input').value : '';
    if (!title) { showToast('请填写提醒事项', '', 'warn'); return; }
    if (!due) { showToast('请选择提醒时间', '', 'warn'); return; }
    const r = await api('/api/reminders', { title, due_at: due.length === 16 ? due + ':00' : due });
    if (!r.ok) { showToast('创建失败', r.error || '', 'error'); return; }
    showToast('提醒已创建', `${r.reminder.title} · ${fmtDue(r.reminder.due_at)}`, 'success');
    await reloadState(true);
  }
  async function reminderAction(id, action) {
    if (!id) return;
    let r;
    try { r = await api(`/api/reminders/${id}/action`, { action }); }
    catch (e) { r = { ok: false, error: '请求失败' }; }
    if (!r.ok) { showToast('操作失败', r.error || '请稍后重试', 'error'); return; }
    if (action === 'snooze') showToast('已延后提醒', `将在 ${r.snooze_minutes} 分钟后再次提醒`, 'success');
    else if (action === 'done') showToast('已完成', '提醒已标记为完成', 'success');
    else if (action === 'delete') showToast('已删除', '', 'success');
    if (state.reminderModalOpen) forceCloseModal();
    await reloadState(true);
  }

  // ------------------------------------------------ 运行轨迹
  function viewTraces() {
    const traces = state.data.traces || [];
    if (!state.ui.traces.initialized) {
      state.ui.traces.initialized = true;
      state.ui.traces.openId = traces.length ? traces[0].id : null;
    }
    const kindLabel = { news: '新闻情报', notices: '校园公文', all: '新闻 + 公文', chat: 'Agent 对话' };
    const items = traces.map(t => {
      const open = state.ui.traces.openId === t.id;
      const statusText = t.status === 'done' ? '完成' : t.status === 'error' ? '失败' : '运行中';
      const dur = t.duration_ms ? (t.duration_ms / 1000).toFixed(1) + 's' : '—';
      return `<div class="trace-card ${open ? 'open' : ''}">
        <div class="trace-head" data-action="trace-toggle" data-id="${esc(t.id)}">
          <span class="trace-kind k-${esc(t.kind || 'news')}">${esc(kindLabel[t.kind] || t.kind || '任务')}</span>
          <div class="trace-title-wrap">
            <div class="trace-title">${esc(t.title || '未命名任务')}</div>
            <div class="trace-summary">${esc(t.summary || '')}</div>
          </div>
          <div class="trace-meta">
            <span class="trace-status ${esc(t.status || '')}">${statusText}</span>
            <span>${esc(relTime(t.started_at))}</span>
            <span>${dur}</span>
          </div>
          <span class="trace-chev">${ic('chevDown')}</span>
        </div>
        ${open ? `<div class="trace-steps">
          ${t.user_input ? `<div class="trace-user-input">用户输入：${esc(t.user_input)}</div>` : ''}
          ${(t.steps || []).length ? (t.steps || []).map((s, i) => stepHtml(s, i)).join('') : '<div class="run-empty">没有步骤记录</div>'}
          ${t.error ? `<div class="run-empty" style="color:var(--red)">错误：${esc(t.error)}</div>` : ''}
        </div>` : ''}
      </div>`;
    }).join('');
    return `
      <div class="page-intro fade-in">
        <p>这里记录 Agent 每次任务的<b>处理步骤、调用的工具与结果摘要</b>，可用于回溯判断依据，也可作为课程实践的过程证据。最多保留最近 30 条运行记录。</p>
        <button class="btn btn-soft" data-action="run-all">${ic('refresh')} <span class="run-label">立即运行一次</span></button>
      </div>
      <div class="trace-list">${items || emptyHtml('info', '暂无运行记录', '点击「立即运行一次」后回来查看')}</div>`;
  }

  // ------------------------------------------------ 设置弹窗
  function openSettings() {
    const cfg = state.data.config;
    const llm = cfg.llm || {};
    const p = cfg.profile || {};
    const rules = state.data.rules || {};
    const nr = rules.news || { weights: {} };
    const nt = rules.notices || { weights: {}, thresholds: {} };
    const nrw = nr.weights || {};
    const ntw = nt.weights || {};
    const nth = nt.thresholds || {};
    const presets = llm.llm_presets || {};
    const presetOptions = Object.keys(presets).map(k => `<option value="${esc(k)}" ${llm.provider === k ? 'selected' : ''}>${esc(presets[k].label)}</option>`).join('');
    openModalHtml(`
      <div class="modal-mask" data-action="mask">
        <div class="modal">
          <div class="modal-head"><h3>设置</h3><button class="modal-close" data-action="modal-close">${ic('x')}</button></div>
          <div class="modal-body">
            <div class="form-section">
              <div class="form-section-title">大模型配置（可选）
                <label class="switch"><input type="checkbox" id="set-llm-enabled" ${llm.enabled ? 'checked' : ''}><span></span></label>
              </div>
              <div class="form-section-desc">不配置也能用：默认由内置规则引擎解析。配置 OpenAI 兼容接口（DeepSeek / 通义千问 / OpenAI 等）后，新闻影响解析与公文解读由大模型生成；调用失败会自动降级为规则引擎。</div>
              <div class="form-row">
                <div><label class="field-label">服务商</label><select class="select" id="set-llm-provider">${presetOptions}</select></div>
                <div><label class="field-label">模型名称</label><input class="input" id="set-llm-model" value="${esc(llm.model || '')}" placeholder="deepseek-chat"></div>
              </div>
              <div><label class="field-label">接口地址（Base URL）</label><input class="input" id="set-llm-base" value="${esc(llm.base_url || '')}" placeholder="https://api.deepseek.com/v1"></div>
              <div>
                <label class="field-label">API Key</label>
                <input class="input" type="password" id="set-llm-key" autocomplete="off" placeholder="${llm.has_key ? '已保存：' + esc(llm.key_hint) + '（留空则不修改）' : '请输入 API Key，仅保存在本机 data/config.json'}">
                <div class="field-hint">${llm.has_key ? '已保存 Key（' + esc(llm.key_hint) + '），出于安全不回显；留空表示保持不变。' : 'Key 只保存在本机，不会上传到其他服务器。'}</div>
              </div>
              <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
                <button class="btn btn-soft btn-sm" data-action="test-llm">${ic('sparkles')} 测试连接</button>
                <label class="check-label"><input type="checkbox" id="set-llm-clear"> 清除已保存的 Key</label>
              </div>
              <div class="test-result" id="test-result"></div>
            </div>

            <div class="form-section">
              <div class="form-section-title">我的画像</div>
              <div class="form-section-desc">用于公文重要性判断（学院 / 年级 / 身份匹配）与新闻解析的关注方向。</div>
              <div class="form-row">
                <div><label class="field-label">学院</label><input class="input" id="set-college" value="${esc(p.college || '')}"></div>
                <div><label class="field-label">年级</label><input class="input" id="set-grade" value="${esc(p.grade || '')}" placeholder="例如：2026级"></div>
              </div>
              <div><label class="field-label">关注领域（用逗号分隔）</label><input class="input" id="set-interests" value="${esc((p.interests || []).join('，'))}"></div>
              <div><label class="field-label">公文关注点（用逗号分隔）</label><input class="input" id="set-focus" value="${esc((p.notice_focus || []).join('，'))}"></div>
              <div><label class="field-label">关注公司（用逗号分隔，相关新闻置顶并优先推送）</label><input class="input" id="set-watch" value="${esc(((cfg.watchlist || {}).companies || []).join('，'))}" placeholder="例如：宁德时代，华为，比亚迪"></div>
            </div>

            <div class="form-section">
              <div class="form-section-title">推送与自动更新</div>
              <div class="toggle-row"><div><div class="t">后台自动刷新</div><div class="d">按设定周期自动抓取商讯与公文（保持服务运行即可）</div></div><label class="switch"><input type="checkbox" id="set-auto" ${cfg.push.auto_refresh ? 'checked' : ''}><span></span></label></div>
              <div class="toggle-row"><div><div class="t">提醒到点发送系统通知</div><div class="d">Windows 桌面 Toast 通知 + 页面弹窗</div></div><label class="switch"><input type="checkbox" id="set-toast-rem" ${cfg.reminders.system_toast ? 'checked' : ''}><span></span></label></div>
              <div class="toggle-row"><div><div class="t">重点商讯 / 公文也发送系统通知</div><div class="d">默认只在应用内消息中心推送，开启后同步发送桌面通知</div></div><label class="switch"><input type="checkbox" id="set-toast-items" ${cfg.push.system_toast_items ? 'checked' : ''}><span></span></label></div>
              <div class="form-row">
                <div><label class="field-label">商讯刷新周期（分钟）</label><input class="input" type="number" min="5" id="set-news-min" value="${cfg.news.refresh_minutes}"></div>
                <div><label class="field-label">公文刷新周期（分钟）</label><input class="input" type="number" min="10" id="set-notice-min" value="${cfg.notices.refresh_minutes}"></div>
              </div>
            </div>

            <div class="form-section">
              <div class="form-section-title">业务规则（外置为 data/rules.json，可核查、可修改）</div>
              <div class="form-section-desc">保存后立即按新规则重算「规则引擎」解析的资讯与公文（大模型解析过的条目保持不变）。可以现场把某个词加进词表，或调整阈值观察排序变化。</div>
              <div class="form-row">
                <div><label class="field-label">商讯重点推送门槛（重要度 1–5）</label><input class="input" type="number" min="1" max="5" id="rule-push-threshold" value="${nr.push_threshold || 4}"></div>
                <div><label class="field-label">公文“高重要”阈值（分）</label><input class="input" type="number" min="0" max="100" id="rule-high" value="${nth.high != null ? nth.high : 70}"></div>
              </div>
              <div class="form-row">
                <div><label class="field-label">公文“中重要”阈值（分）</label><input class="input" type="number" min="0" max="100" id="rule-mid" value="${nth.mid != null ? nth.mid : 45}"></div>
                <div><label class="field-label">商讯强信号词（逗号分隔）</label><textarea class="textarea sm" id="rule-strong">${esc((nr.strong_words || []).join('，'))}</textarea></div>
              </div>
              <div class="form-row">
                <div><label class="field-label">公文核心关键词（学业关键事项）</label><textarea class="textarea sm" id="rule-core">${esc((nt.core_keywords || []).join('，'))}</textarea></div>
                <div><label class="field-label">公文行动关键词（报名/竞赛/实习等）</label><textarea class="textarea sm" id="rule-action">${esc((nt.action_keywords || []).join('，'))}</textarea></div>
              </div>
              <details class="rules-more">
                <summary>展开更多权重与词表（利好/利空词、基础分等）</summary>
                <div class="form-row">
                  <div><label class="field-label">商讯基础分</label><input class="input" type="number" step="0.05" id="rule-news-base" value="${nrw.base}"></div>
                  <div><label class="field-label">每个强信号词加分</label><input class="input" type="number" step="0.05" id="rule-news-strong" value="${nrw.strong_each}"></div>
                </div>
                <div class="form-row">
                  <div><label class="field-label">商讯宏观/金融类加分</label><input class="input" type="number" step="0.05" id="rule-news-macro" value="${nrw.macro_bonus}"></div>
                  <div><label class="field-label">商讯含数字/金额加分</label><input class="input" type="number" step="0.05" id="rule-news-number" value="${nrw.number_bonus}"></div>
                </div>
                <div class="form-row">
                  <div><label class="field-label">公文基础分</label><input class="input" type="number" id="rule-notice-base" value="${ntw.base}"></div>
                  <div><label class="field-label">公文核心词每个加分</label><input class="input" type="number" id="rule-notice-core" value="${ntw.core_each}"></div>
                </div>
                <div class="form-row">
                  <div><label class="field-label">公文行动词每个加分</label><input class="input" type="number" id="rule-notice-action" value="${ntw.action_each}"></div>
                  <div><label class="field-label">公文一般词每个加分</label><input class="input" type="number" id="rule-notice-mid" value="${ntw.mid_each}"></div>
                </div>
                <div class="form-row one">
                  <div><label class="field-label">商讯利好词（逗号分隔）</label><textarea class="textarea sm" id="rule-pos">${esc((nr.pos_words || []).join('，'))}</textarea></div>
                </div>
                <div class="form-row one">
                  <div><label class="field-label">商讯利空词（逗号分隔）</label><textarea class="textarea sm" id="rule-neg">${esc((nr.neg_words || []).join('，'))}</textarea></div>
                </div>
                <div class="form-row one">
                  <div><label class="field-label">公文一般关注词（逗号分隔）</label><textarea class="textarea sm" id="rule-midkw">${esc((nt.mid_keywords || []).join('，'))}</textarea></div>
                </div>
              </details>
              <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
                <button class="btn btn-ghost btn-sm" data-action="reset-rules">恢复默认规则</button>
                <span class="field-hint" style="margin:0">完整规则（含行业映射、建议模板）见 data/rules.json</span>
              </div>
            </div>
          </div>
          <div class="modal-foot">
            <span class="left">设置保存在本机 data/config.json，规则保存在 data/rules.json</span>
            <button class="btn btn-ghost" data-action="modal-close">取消</button>
            <button class="btn btn-primary" data-action="save-settings">保存设置</button>
          </div>
        </div>
      </div>`);
    const sel = $('#set-llm-provider');
    if (sel) {
      sel.addEventListener('change', () => {
        const preset = (state.data.config.llm.llm_presets || {})[sel.value];
        if (preset && preset.base_url) {
          $('#set-llm-base').value = preset.base_url;
          $('#set-llm-model').value = preset.model;
        }
      });
    }
  }
  function collectLlmForm() {
    return {
      enabled: $('#set-llm-enabled') ? $('#set-llm-enabled').checked : false,
      provider: $('#set-llm-provider') ? $('#set-llm-provider').value : 'deepseek',
      base_url: $('#set-llm-base') ? $('#set-llm-base').value.trim() : '',
      model: $('#set-llm-model') ? $('#set-llm-model').value.trim() : '',
      api_key: $('#set-llm-key') ? $('#set-llm-key').value.trim() : '',
      clear_key: $('#set-llm-clear') ? $('#set-llm-clear').checked : false,
    };
  }
  async function testLlm() {
    const btn = $('[data-action="test-llm"]');
    const box = $('#test-result');
    if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spin"></span> 正在测试…'; }
    const llmForm = collectLlmForm();
    let r;
    try { r = await api('/api/config/test-llm', { llm: llmForm }); }
    catch (e) { r = { ok: false, error: '请求失败，请确认服务正在运行' }; }
    if (btn) { btn.disabled = false; btn.innerHTML = `${ic('sparkles')} 测试连接`; }
    if (box) {
      box.className = 'test-result ' + (r.ok ? 'ok' : 'err');
      box.textContent = r.ok ? (r.message || '连接成功') : (r.error || '连接失败');
    }
  }
  function collectRulesForm() {
    const rules = state.data.rules || {};
    const nr = rules.news || {};
    const nt = rules.notices || {};
    const nw = nr.weights || {};
    const tw = nt.weights || {};
    const num = (id, fallback) => {
      const el = document.getElementById(id);
      if (!el) return fallback;
      const v = parseFloat(el.value);
      return isNaN(v) ? fallback : v;
    };
    const list = (id, fallback) => {
      const el = document.getElementById(id);
      return el ? splitList(el.value) : fallback;
    };
    return {
      news: {
        push_threshold: Math.round(num('rule-push-threshold', nr.push_threshold || 4)),
        strong_words: list('rule-strong', nr.strong_words || []),
        pos_words: list('rule-pos', nr.pos_words || []),
        neg_words: list('rule-neg', nr.neg_words || []),
        weights: {
          base: num('rule-news-base', nw.base != null ? nw.base : 2.0),
          strong_each: num('rule-news-strong', nw.strong_each != null ? nw.strong_each : 0.8),
          macro_bonus: num('rule-news-macro', nw.macro_bonus != null ? nw.macro_bonus : 0.4),
          number_bonus: num('rule-news-number', nw.number_bonus != null ? nw.number_bonus : 0.35),
        },
      },
      notices: {
        core_keywords: list('rule-core', nt.core_keywords || []),
        action_keywords: list('rule-action', nt.action_keywords || []),
        mid_keywords: list('rule-midkw', nt.mid_keywords || []),
        weights: {
          base: num('rule-notice-base', tw.base != null ? tw.base : 28),
          core_each: num('rule-notice-core', tw.core_each != null ? tw.core_each : 16),
          action_each: num('rule-notice-action', tw.action_each != null ? tw.action_each : 9),
          mid_each: num('rule-notice-mid', tw.mid_each != null ? tw.mid_each : 6),
        },
        thresholds: {
          high: num('rule-high', (nt.thresholds || {}).high != null ? nt.thresholds.high : 70),
          mid: num('rule-mid', (nt.thresholds || {}).mid != null ? nt.thresholds.mid : 45),
        },
      },
    };
  }
  async function saveSettings() {
    const llmForm = collectLlmForm();
    const payload = {
      llm: {
        enabled: llmForm.enabled, provider: llmForm.provider, base_url: llmForm.base_url,
        model: llmForm.model, api_key: llmForm.api_key, clear_key: llmForm.clear_key,
      },
      profile: {
        college: ($('#set-college') ? $('#set-college').value.trim() : ''),
        grade: ($('#set-grade') ? $('#set-grade').value.trim() : ''),
        interests: splitList($('#set-interests') ? $('#set-interests').value : ''),
        notice_focus: splitList($('#set-focus') ? $('#set-focus').value : ''),
      },
      reminders: { system_toast: $('#set-toast-rem') ? $('#set-toast-rem').checked : true },
      push: {
        auto_refresh: $('#set-auto') ? $('#set-auto').checked : true,
        system_toast_items: $('#set-toast-items') ? $('#set-toast-items').checked : false,
      },
      news: { refresh_minutes: Math.max(5, parseInt(($('#set-news-min') || {}).value || '30', 10) || 30) },
      notices: { refresh_minutes: Math.max(10, parseInt(($('#set-notice-min') || {}).value || '60', 10) || 60) },
      watchlist: { companies: splitList($('#set-watch') ? $('#set-watch').value : '') },
    };
    let r;
    try { r = await api('/api/config', payload); }
    catch (e) { showToast('保存失败', '无法连接本地服务', 'error'); return; }
    if (!r.ok) { showToast('保存失败', r.error || '', 'error'); return; }
    let rr = null;
    try { rr = await api('/api/rules', { rules: collectRulesForm() }); } catch (e) { rr = null; }
    closeModal();
    let msg = r.config.llm_ready ? '大模型已启用，下次更新将使用大模型解析' : '当前仍使用内置规则引擎';
    if (rr && rr.ok) {
      const re = rr.reapplied || {};
      msg += `；已按新规则重算：商讯 ${re.news || 0} 条、公文 ${re.notices || 0} 条`;
    }
    showToast('设置已保存', msg, 'success');
    await reloadState(true);
  }

  // ------------------------------------------------ 修改提醒时间 / 分享
  function openRescheduleModal(id) {
    const r = (state.data.reminders || []).find(x => x.id === id);
    if (!r) return;
    const d = parseDT(r.due_at) || new Date();
    const val = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
    openModalHtml(`
      <div class="modal-mask" data-action="mask">
        <div class="modal modal-sm">
          <div class="modal-head"><h3>修改提醒时间</h3><button class="modal-close" data-action="modal-close">${ic('x')}</button></div>
          <div class="modal-body">
            <div><div class="field-label">提醒事项</div><div class="resched-title">${esc(r.title)}</div></div>
            <div><label class="field-label">新的提醒时间</label><input class="input" type="datetime-local" id="resched-due" value="${val}"></div>
            <div class="hint-chips">
              <span class="hint-label">快速调整：</span>
              <button class="quick-chip" data-action="resched-preset" data-preset="30">30 分钟后</button>
              <button class="quick-chip" data-action="resched-preset" data-preset="60">1 小时后</button>
              <button class="quick-chip" data-action="resched-preset" data-preset="tomorrow9">明天 09:00</button>
            </div>
            <div class="field-hint">保存后按新时间重新计时并重新通知；也可以在「Agent 对话台」直接说“把交高数作业改到后天下午4点”。</div>
          </div>
          <div class="modal-foot">
            <input type="hidden" id="resched-id" value="${esc(r.id)}">
            <button class="btn btn-ghost" data-action="modal-close">取消</button>
            <button class="btn btn-primary" data-action="resched-save">${ic('check')} 保存新时间</button>
          </div>
        </div>
      </div>`);
  }
  async function copyText(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (e) { /* fallthrough */ }
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) {
      return false;
    }
  }
  async function openShareModal() {
    openModalHtml(`
      <div class="modal-mask" data-action="mask">
        <div class="modal modal-sm">
          <div class="modal-head"><h3>手机扫码访问</h3><button class="modal-close" data-action="modal-close">${ic('x')}</button></div>
          <div class="modal-body" id="share-body">
            <div class="empty" style="padding:18px 0"><div class="loader" style="margin:0 auto 10px"></div><div class="empty-text">正在获取局域网地址…</div></div>
          </div>
        </div>
      </div>`);
    let r = null;
    try { r = await api('/api/share'); } catch (e) { r = null; }
    const body = $('#share-body');
    if (!body) return;
    if (!r || !r.ok) {
      body.innerHTML = `<div class="banner" style="margin:0">${ic('alert')}<div>获取分享信息失败，请确认本地服务正在运行。</div></div>`;
      return;
    }
    if (r.lan_enabled) {
      const isPublic = /^https:\/\//.test(r.lan_url || '');
      body.innerHTML = isPublic ? `
        <div class="share-box">
          <div class="qr-box">${r.qr_svg || ''}</div>
          <div class="share-url">${esc(r.lan_url)}</div>
          <button class="btn btn-soft btn-sm" data-action="copy-url" data-url="${esc(r.lan_url)}">${ic('copy')} 复制链接</button>
        </div>
        <div class="share-steps">
          <div>1. 这是<b>公网地址</b>，任何拿到链接的人都能用浏览器打开；</div>
          <div>2. 手机相机、微信扫码或直接发送链接都可以；</div>
          <div>3. 大家共用同一份数据；公网环境请勿填写个人 API Key，浏览器通知仅在页面打开时有效。</div>
        </div>
        <div class="field-hint">免费实例闲置约 15 分钟会休眠，首次打开可能需要等待约 1 分钟唤醒。</div>` : `
        <div class="share-box">
          <div class="qr-box">${r.qr_svg || ''}</div>
          <div class="share-url">${esc(r.lan_url)}</div>
          <button class="btn btn-soft btn-sm" data-action="copy-url" data-url="${esc(r.lan_url)}">${ic('copy')} 复制链接</button>
        </div>
        <div class="share-steps">
          <div>1. 让同学连接与这台电脑<b>相同的 Wi-Fi</b>；</div>
          <div>2. 用手机相机或微信扫上方二维码，或直接打开链接；</div>
          <div>3. 可查看商讯、公文与提醒（共用同一份数据）；<b>Windows 桌面通知只在这台电脑弹出</b>。</div>
        </div>
        <div class="field-hint">如果手机打不开：请确认手机与电脑在同一网段，并在 Windows 防火墙中允许 Python 的专用网络访问。</div>`;
    } else {
      body.innerHTML = `
        <div class="banner" style="margin:0">${ic('info')}<div>当前服务<b>只监听本机</b>，手机无法访问。请关闭后使用 <b>启动商科奶娃-局域网.bat</b>（或执行 <b>python app.py --lan</b>）重新启动，再回到这里获取二维码。</div></div>
        <div class="share-box dim">
          <div class="qr-box">${r.qr_svg || ''}</div>
          <div class="share-url">${esc(r.local_url)}</div>
          <div class="field-hint">这是本机地址的二维码（仅本机可用）</div>
        </div>`;
    }
  }

  // ------------------------------------------------ 倒计时刷新
  function updateCountdowns() {
    $$('[data-due]').forEach(el => {
      const due = el.getAttribute('data-due');
      const d = parseDT(due);
      if (!d) return;
      const overdue = d.getTime() <= Date.now();
      el.textContent = countdownText(due);
      if (el.classList.contains('countdown')) el.classList.toggle('overdue', overdue);
    });
  }

  // ------------------------------------------------ 事件委托
  async function handleAction(el) {
    const action = el.dataset.action;
    switch (action) {
      case 'goto': navigate(el.dataset.page); break;
      case 'goto-news': {
        const id = el.dataset.id;
        state.ui.news.expanded.add(id);
        state.ui.news.type = '全部'; state.ui.news.cat = '全部'; state.ui.news.onlyKey = false; state.ui.news.q = '';
        navigate('news');
        break;
      }
      case 'news-type': {
        state.ui.news.type = el.dataset.type || '全部';
        state.ui.news.cat = '全部';
        state.ui.news.limit = 20;
        renderPage();
        break;
      }
      case 'goto-notices': {
        const id = el.dataset.id;
        state.ui.notices.expanded.add(id);
        state.ui.notices.level = '全部';
        navigate('notices');
        break;
      }
      case 'run-all': startJob('all'); break;
      case 'run-news': startJob('news'); break;
      case 'run-notices': startJob('notices'); break;
      case 'focus-chat': {
        if (state.page !== 'overview') {
          state.chat.open = true;
          navigate('overview');
          break;
        }
        applyChatOpen(!state.chat.open, true);
        break;
      }
      case 'chat-quick': {
        const text = el.dataset.text || '';
        await sendChat(text);
        break;
      }
      case 'chat-send': {
        const input = $('#chat-input');
        if (input) await sendChat(input.value);
        break;
      }
      case 'news-cat': {
        state.ui.news.cat = el.dataset.cat || '全部';
        state.ui.news.limit = 20;
        renderPage();
        break;
      }
      case 'news-only-key': {
        state.ui.news.onlyKey = !state.ui.news.onlyKey;
        state.ui.news.limit = 20;
        renderPage();
        break;
      }
      case 'load-more-news': {
        state.ui.news.limit += 20;
        renderNewsList();
        break;
      }
      case 'toggle-news': {
        const id = el.dataset.id;
        if (state.ui.news.expanded.has(id)) state.ui.news.expanded.delete(id);
        else state.ui.news.expanded.add(id);
        renderNewsList();
        break;
      }
      case 'follow-add': {
        const input = $('#follow-input');
        const company = (el.dataset.company || (input ? input.value : '') || '').trim();
        await addFollowCompany(company);
        break;
      }
      case 'follow-remove':
      case 'toggle-follow': {
        const company = el.dataset.company || '';
        if (!company) break;
        const wantAdd = action === 'toggle-follow' ? !isFollowing(company) : false;
        if (wantAdd) { await addFollowCompany(company); break; }
        let r;
        try { r = await api('/api/follow', { company, action: 'remove' }); }
        catch (e) { r = { ok: false, error: '请求失败' }; }
        if (!r.ok) { showToast('操作失败', r.error || '', 'error'); break; }
        showToast('已取消关注', company, 'success');
        await reloadState(true);
        break;
      }
      case 'notice-level': {
        state.ui.notices.level = el.dataset.level || '全部';
        renderPage();
        break;
      }
      case 'toggle-notice': {
        const id = el.dataset.id;
        if (state.ui.notices.expanded.has(id)) state.ui.notices.expanded.delete(id);
        else state.ui.notices.expanded.add(id);
        renderPage();
        break;
      }
      case 'notice-remind': await setReminderFromNotice(el.dataset.id); break;
      case 'paste-open': openPasteModal(); break;
      case 'submit-paste': await submitPaste(); break;
      case 'rem-tab': {
        state.ui.reminders.tab = el.dataset.tab || 'nl';
        renderPage();
        break;
      }
      case 'rem-add-nl': {
        const input = $('#rem-nl-input');
        await addReminderNL(input ? input.value : state.ui.reminders.draft);
        break;
      }
      case 'rem-fill': {
        state.ui.reminders.draft = el.dataset.text || '';
        const input = $('#rem-nl-input');
        if (input) { input.value = state.ui.reminders.draft; input.focus(); }
        break;
      }
      case 'rem-add-exact': await addReminderExact(); break;
      case 'rem-done': await reminderAction(el.dataset.id, 'done'); break;
      case 'rem-undo': await reminderAction(el.dataset.id, 'undo'); break;
      case 'rem-delete': await reminderAction(el.dataset.id, 'delete'); break;
      case 'rem-snooze': await reminderAction(el.dataset.id, 'snooze'); break;
      case 'rem-edit': openRescheduleModal(el.dataset.id); break;
      case 'rem-close': forceCloseModal(); break;
      case 'resched-preset': {
        const input = $('#resched-due');
        if (!input) break;
        const preset = el.dataset.preset || '';
        let d = new Date();
        if (preset === 'tomorrow9') {
          d = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1, 9, 0, 0);
        } else {
          d = new Date(Date.now() + (parseInt(preset, 10) || 30) * 60000);
        }
        input.value = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
        break;
      }
      case 'resched-save': {
        const rid = $('#resched-id') ? $('#resched-id').value : '';
        const dv = $('#resched-due') ? $('#resched-due').value : '';
        if (!dv) { showToast('请选择新的时间', '', 'warn'); break; }
        let res;
        try { res = await api(`/api/reminders/${rid}/action`, { action: 'reschedule', due_at: dv.length === 16 ? dv + ':00' : dv }); }
        catch (e) { res = { ok: false, error: '请求失败' }; }
        if (!res.ok) { showToast('修改失败', res.error || '', 'error'); break; }
        closeModal();
        showToast('提醒时间已修改', `新时间：${fmtDue(res.reminder.due_at)}`, 'success');
        await reloadState(true);
        break;
      }
      case 'export': {
        showToast('正在生成并下载', '同时在 data/exports/ 目录保存一份', 'info');
        break;
      }
      case 'copy-url': {
        const ok = await copyText(el.dataset.url || '');
        if (ok) showToast('已复制链接', el.dataset.url || '', 'success');
        else showToast('复制失败', '请手动选中链接复制', 'warn');
        break;
      }
      case 'reset-rules': {
        let res;
        try { res = await api('/api/rules', { reset: true }); }
        catch (e) { res = { ok: false, error: '请求失败' }; }
        if (!res.ok) { showToast('恢复失败', res.error || '', 'error'); break; }
        const re = res.reapplied || {};
        showToast('已恢复默认规则', `已重新评估：商讯 ${re.news || 0} 条、公文 ${re.notices || 0} 条`, 'success');
        await reloadState(true);
        openSettings();
        break;
      }
      case 'trace-toggle': {
        const id = el.dataset.id;
        state.ui.traces.openId = state.ui.traces.openId === id ? null : id;
        state.ui.traces.initialized = true;
        renderPage();
        break;
      }
      case 'test-llm': await testLlm(); break;
      case 'save-settings': await saveSettings(); break;
      case 'open-settings': openSettings(); break;
      case 'modal-close': closeModal(); break;
      case 'mask':
        if (el.classList.contains('modal-mask')) closeModal();
        break;
      case 'bell-read-all': await markAllRead(); break;
      case 'bell-item': {
        const id = el.dataset.id;
        await markRead(id);
        break;
      }
      default: break;
    }
  }

  function bindStatic() {
    $('#nav').addEventListener('click', (e) => {
      const item = e.target.closest('.nav-item[data-page]');
      if (!item) return;
      state.ui.traces.initialized = false;
      navigate(item.dataset.page);
    });
    $('#btn-bell').addEventListener('click', (e) => { e.stopPropagation(); toggleBell(); });
    $('#btn-settings').addEventListener('click', openSettings);
    $('#btn-share').addEventListener('click', openShareModal);

    // 首次触摸/按键时就解锁音频上下文，保证随后的 click 能立刻出声
    window.addEventListener('pointerdown', resumeSfxCtx, true);
    window.addEventListener('keydown', resumeSfxCtx, true);

    // 全局点击音效（捕获阶段触发，先于按钮自身回调；每个按钮按类型播放不同音效）
    document.addEventListener('click', (e) => {
      try {
        const name = sfxForClick(e.target);
        if (name) playSfx(name);
      } catch (err) { /* ignore */ }
    }, true);
    const toggleSound = (e) => {
      if (e) e.stopPropagation();
      // 静音键本身不发声：点下去立即关闭全部按钮音效，再点恢复
      state.soundOn = !state.soundOn;
      try { localStorage.setItem('naiwa_sound', state.soundOn ? 'on' : 'off'); } catch (err) { /* ignore */ }
      renderSoundBtn();
      showToast(state.soundOn ? '音效已开启' : '已静音', state.soundOn ? '35 个雷霆音效已恢复，每个按钮声音都不同' : '所有按钮音效已关闭，点右上角「已静音」或侧边栏「开启音效」可恢复', state.soundOn ? 'success' : 'info');
    };
    ['btn-sound', 'btn-sound-side'].forEach(id => {
      const b = document.getElementById(id);
      if (b) b.addEventListener('click', toggleSound);
    });

    document.addEventListener('click', async (e) => {
      if (!e.target.closest('#bell-panel') && !e.target.closest('#btn-bell')) closeBell();
      const el = e.target.closest('[data-action]');
      if (!el) return;
      // 点击遮罩本身才关闭弹窗，点击弹窗内部不触发
      if (el.dataset.action === 'mask' && e.target !== el) return;
      // 避免按钮重复触发
      if (el.disabled) return;
      try { await handleAction(el); }
      catch (err) { console.error(err); showToast('操作出错', String(err && err.message || err), 'error'); }
    });

    document.addEventListener('input', (e) => {
      const t = e.target;
      if (!t || !t.id) return;
      if (t.id === 'news-search') {
        state.ui.news.q = t.value;
        state.ui.news.limit = 20;
        renderNewsList();
      } else if (t.id === 'rem-nl-input') {
        state.ui.reminders.draft = t.value;
      } else if (t.id === 'chat-input') {
        state.chat.draft = t.value;
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        if ($('#modal-root').innerHTML) { if (!state.reminderModalOpen) closeModal(); else forceCloseModal(); }
        else if (state.bellOpen) closeBell();
        return;
      }
      if (e.key === 'Enter' && !e.shiftKey) {
        if (e.target.id === 'chat-input') { e.preventDefault(); sendChat(e.target.value); }
        else if (e.target.id === 'rem-nl-input') { e.preventDefault(); addReminderNL(e.target.value); }
        else if (e.target.id === 'follow-input') { e.preventDefault(); addFollowCompany(e.target.value); }
        else if (e.target.id === 'news-search') { e.preventDefault(); }
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && e.target && e.target.id === 'paste-text' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault(); submitPaste();
      }
    });
  }

  // ------------------------------------------------ 启动
  async function init() {
    try { state.soundOn = localStorage.getItem('naiwa_sound') !== 'off'; } catch (e) { /* ignore */ }
    bindStatic();
    renderSoundBtn();
    preloadSfx();
    const ok = await reloadState();
    if (!ok) return;
    try {
      const jid = localStorage.getItem('bizradar_job');
      if (jid && (!state.job || state.job.id !== jid)) {
        state.job = { id: jid, title: 'Agent 正在工作', status: 'running', steps: [] };
        updateJobUI();
        pollJob(jid);
      }
    } catch (e) { /* ignore */ }
    setInterval(updateCountdowns, 1000);
    setInterval(() => { pollNotifications(false); }, 2500);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
