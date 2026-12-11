/* Google Flow 提示詞九件套：翻頁、目錄、一鍵複製（無相依套件） */
(function () {
  'use strict';
  var deck = document.getElementById('deck');
  var slides = Array.prototype.slice.call(deck.querySelectorAll('.slide'));
  var total = slides.length;
  var cur = 0;
  var prevBtn = document.getElementById('prev');
  var nextBtn = document.getElementById('next');
  var tocBtn = document.getElementById('tocbtn');
  var pgno = document.getElementById('pgno');
  var bar = document.getElementById('bar');
  var toc = document.getElementById('toc');
  var tocClose = document.getElementById('tocclose');
  var toast = document.getElementById('toast');
  var BASE_TITLE = 'Meta Muse 手機實作';

  /* ---------- 翻頁 ---------- */
  function clampPage(n) { n = parseInt(n, 10); if (isNaN(n)) return 1; return Math.min(total, Math.max(1, n)); }
  function pageFromHash() {
    var m = /^#?(\d+)$/.exec(location.hash || '');
    return m ? clampPage(m[1]) : 1;
  }
  function show(n, opts) {
    n = clampPage(n);
    cur = n - 1;
    slides.forEach(function (s, i) { s.classList.toggle('on', i === cur); });
    pgno.textContent = n + ' / ' + total;
    bar.style.width = (n / total * 100) + '%';
    prevBtn.disabled = n === 1;
    nextBtn.disabled = n === total;
    document.title = n + '/' + total + '｜' + slides[cur].getAttribute('data-title') + '｜' + BASE_TITLE;
    if (!opts || !opts.keepScroll) window.scrollTo(0, 0);
    var sel = window.getSelection && window.getSelection();
    if (sel && sel.removeAllRanges && !(opts && opts.keepSel)) sel.removeAllRanges();
    Array.prototype.forEach.call(toc.querySelectorAll('button[data-go]'), function (b) {
      if (+b.getAttribute('data-go') === n) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
    preload(n + 1); preload(n - 1);
  }
  var preloaded = {};
  function preload(n) {
    if (n < 1 || n > total || preloaded[n]) return;
    preloaded[n] = true;
    Array.prototype.forEach.call(slides[n - 1].querySelectorAll('img'), function (im) { var p = new Image(); p.src = im.currentSrc || im.src; });
  }
  function go(n) {
    n = clampPage(n);
    if (('#' + n) !== location.hash) { location.hash = '#' + n; }
    show(n);
  }
  window.addEventListener('hashchange', function () { var n = pageFromHash(); if (n - 1 !== cur) show(n); });
  prevBtn.addEventListener('click', function () { go(cur); });
  nextBtn.addEventListener('click', function () { go(cur + 2); });

  /* ---------- 選取文字時不翻頁 ---------- */
  function selectedText() {
    var s = window.getSelection && window.getSelection();
    return s ? String(s).replace(/\s/g, '') : '';
  }
  function selectionInBlock() {
    var s = window.getSelection && window.getSelection();
    if (!s || !s.anchorNode) return false;
    var n = s.anchorNode.nodeType === 1 ? s.anchorNode : s.anchorNode.parentElement;
    return !!(n && n.closest && n.closest('.pblock'));
  }
  function inBlock(el) { return !!(el && el.closest && el.closest('.pblock, .toc, #controls, details.more[open] p, select, input, textarea')); }

  document.addEventListener('keydown', function (ev) {
    if (ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
    if (!toc.hidden) { if (ev.key === 'Escape') { closeToc(); } return; }
    var t = ev.target;
    if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
    if (selectedText() && (inBlock(t) || selectionInBlock())) return;
    if (ev.key === 'ArrowRight') { go(cur + 2); ev.preventDefault(); }
    else if (ev.key === 'ArrowLeft') { go(cur); ev.preventDefault(); }
    else if (ev.key === 'Home' && !ev.target.closest('.pblock')) { go(1); }
    else if (ev.key === 'End' && !ev.target.closest('.pblock')) { go(total); }
  });

  /* 手機左右滑動：起點在提示詞區塊內、或放開時仍有選取文字，就不翻頁 */
  var tx = 0, ty = 0, tt = 0, tracking = false;
  document.addEventListener('touchstart', function (ev) {
    tracking = false;
    if (ev.touches.length !== 1 || !toc.hidden) return;
    if (inBlock(ev.target)) return;
    tx = ev.touches[0].clientX; ty = ev.touches[0].clientY; tt = Date.now(); tracking = true;
  }, { passive: true });
  document.addEventListener('touchend', function (ev) {
    if (!tracking) return; tracking = false;
    if (!toc.hidden) return;
    if (selectedText()) return;
    var t = ev.changedTouches[0];
    var dx = t.clientX - tx, dy = t.clientY - ty;
    if (Math.abs(dx) < 70 || Math.abs(dx) < Math.abs(dy) * 1.6 || Date.now() - tt > 900) return;
    if (dx < 0) go(cur + 2); else go(cur);
  }, { passive: true });
  document.addEventListener('touchcancel', function () { tracking = false; }, { passive: true });

  /* ---------- 目錄 ---------- */
  var lastFocus = null;
  function openToc() { lastFocus = document.activeElement; toc.hidden = false; var c = toc.querySelector('button[aria-current]') || tocClose; c.focus(); if (c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }
  function closeToc() { toc.hidden = true; if (lastFocus && lastFocus.focus) lastFocus.focus(); }
  tocBtn.addEventListener('click', openToc);
  tocClose.addEventListener('click', closeToc);
  toc.addEventListener('click', function (ev) { if (ev.target === toc) closeToc(); });
  toc.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('button[data-go]');
    if (b) { var n = +b.getAttribute('data-go'); closeToc(); go(n); }
  });
  toc.addEventListener('keydown', function (ev) {   // 焦點困在目錄內
    if (ev.key !== 'Tab') return;
    var f = toc.querySelectorAll('button'); if (!f.length) return;
    var first = f[0], last = f[f.length - 1];
    if (ev.shiftKey && document.activeElement === first) { last.focus(); ev.preventDefault(); }
    else if (!ev.shiftKey && document.activeElement === last) { first.focus(); ev.preventDefault(); }
  });

  /* ---------- 一鍵複製 ---------- */
  var toastTimer = null;
  function showToast(msg) {
    toast.textContent = msg; toast.classList.add('show');
    clearTimeout(toastTimer); toastTimer = setTimeout(function () { toast.classList.remove('show'); }, 1800);
  }
  /* 備援：隱藏 textarea + execCommand('copy')，iOS Safari／LINE 內建瀏覽器可用 */
  function legacyCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.setAttribute('aria-hidden', 'true');
    ta.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:1px;padding:0;border:0;outline:0;box-shadow:none;background:transparent;opacity:0;font-size:16px;';
    var holder = document.body;
    holder.appendChild(ta);
    var ok = false;
    try {
      var isIOS = /ipad|iphone|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
      if (isIOS) {
        ta.contentEditable = 'true'; ta.readOnly = false;
        var range = document.createRange(); range.selectNodeContents(ta);
        var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
        ta.setSelectionRange(0, text.length);
      } else { ta.focus(); ta.select(); }
      ok = document.execCommand('copy');
    } catch (e) { ok = false; }
    holder.removeChild(ta);
    var s2 = window.getSelection && window.getSelection(); if (s2 && s2.removeAllRanges) s2.removeAllRanges();
    return ok;
  }
  function copyText(text) {
    return new Promise(function (resolve) {
      function fallback() { resolve(legacyCopy(text)); }
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function' && window.isSecureContext !== false) {
        try { navigator.clipboard.writeText(text).then(function () { resolve(true); }, fallback); }
        catch (e) { fallback(); }
      } else { fallback(); }
    });
  }
  function selectNode(el) {
    try { var r = document.createRange(); r.selectNodeContents(el); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); } catch (e) {}
  }
  deck.addEventListener('click', function (ev) {
    var btn = ev.target.closest && ev.target.closest('.copy-btn');
    if (!btn) return;
    var block = btn.closest('.pblock');
    var pre = block.querySelector('.ptext');
    var text = pre.textContent;   // 只取提示詞本文，不含標籤與按鈕
    var label = btn.querySelector('.copy-txt');
    var orig = btn.getAttribute('data-label') || '一鍵複製';
    copyText(text).then(function (ok) {
      clearTimeout(btn._t);
      if (ok) {
        label.textContent = '已複製 ✓'; btn.classList.add('done'); btn.classList.remove('fail');
        showToast('已複製 ✓');
      } else {
        selectNode(pre);   // 讓使用者可長按手動複製
        label.textContent = '請長按複製'; btn.classList.add('fail'); btn.classList.remove('done');
        showToast('自動複製失敗，已選取文字，請長按後選「拷貝」');
      }
      btn._t = setTimeout(function () { label.textContent = orig; btn.classList.remove('done', 'fail'); }, 2200);
    });
  });

  show(pageFromHash(), { keepScroll: true });
  if (!/^#\d+$/.test(location.hash)) { try { history.replaceState(null, '', '#1'); } catch (e) {} }
})();
