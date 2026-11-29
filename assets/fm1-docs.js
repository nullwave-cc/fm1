// nullwave fm1's guide and manual: the section you're reading marked in the contents (sidebar and sheet), the phone's
// contents sheet opened and closed (tools/site_look.py builds the markup; fm1-docs.css styles it).
(function () {
  'use strict';
  const heads = [...document.querySelectorAll('.nw-doc h2[id], .nw-doc h3[id]')];
  const links = id => document.querySelectorAll('.nw-toc a[href="#' + CSS.escape(id) + '"]');
  const here = document.querySelector('.nw-bar .here');
  let cur = null;
  function mark(h) {
    if (!h || h === cur) return;
    if (cur) links(cur.id).forEach(a => a.removeAttribute('aria-current'));
    cur = h;
    links(h.id).forEach(a => a.setAttribute('aria-current', 'true'));
    if (here) here.textContent = h.dataset.title || h.textContent.replace(/#$/, '').trim();
    const side = document.querySelector('.nw-docwrap > .nw-toc a[aria-current]');   // (kept in view in a long list)
    if (side && side.scrollIntoView) {
      const box = side.closest('.nw-toc').getBoundingClientRect(), r = side.getBoundingClientRect();
      if (r.top < box.top + 40 || r.bottom > box.bottom - 40) side.scrollIntoView({ block: 'center' });
    }
  }
  function update() {                       // the last heading above a line a third down the window
    const y = innerHeight / 3;
    let h = heads[0];
    for (const x of heads) { if (x.getBoundingClientRect().top <= y) h = x; else break; }
    mark(h);
  }
  let busy = false;
  addEventListener('scroll', () => { if (!busy) { busy = true; requestAnimationFrame(() => { busy = false; update(); }); } }, { passive: true });
  update();
  const sheet = document.querySelector('dialog.nw-sheet');
  const open = document.querySelector('.nw-bar button');
  if (sheet && open) {
    open.addEventListener('click', () => {
      sheet.showModal();
      const a = sheet.querySelector('a[aria-current]') || sheet.querySelector('a');
      if (a) a.focus();
    });
    sheet.addEventListener('click', e => { if (e.target === sheet || e.target.closest('a, .close')) sheet.close(); });
  }
})();


// the manual (tools/manual_page.py builds it): the FM-1 drawn in 3D shows each answer. The answer in the middle of
// the window (or the one tapped) plays on the drawing beside it, its press list marked step by step; a reference
// table's row lights the controls it names; a tap on the drawing explains a control; the search finds any answer,
// section or question, in the words people use.
(function () {
  'use strict';
  const root = document.querySelector('main[data-manual]');
  if (!root || !window.FM1) return;
  const words = JSON.parse((document.getElementById('mt-words') || {}).textContent || '{}');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mount = el => window.FM1.mount(el);

  // the answers: each group's drawing plays the answer that is current
  document.querySelectorAll('.mt-how .mt-split').forEach(split => {
    const el = split.querySelector('.fm1-3d'), now = split.querySelector('.mt-now');
    const cards = [...split.querySelectorAll('.mt-card')];
    if (!el || !cards.length) return;
    const fm1 = mount(el);
    let cur = null, pinned = 0;
    function show(c) {
      if (c === cur) return;
      if (cur) { cur.classList.remove('on'); cur.querySelectorAll('.mt-press li').forEach(li => li.removeAttribute('aria-current')); }
      cur = c; c.classList.add('on');
      if (now) now.textContent = c.querySelector('h4').firstChild.textContent;
      let steps = [];
      try { steps = JSON.parse(c.dataset.steps); } catch (e) { /* none */ }
      fm1.play(steps, { interval: 1700, loop: true });
    }
    el.addEventListener('fm1step', e => {
      if (!cur) return;
      cur.querySelectorAll('.mt-press li').forEach((li, k) => {
        if (k === e.detail.index) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
      });
    });
    cards.forEach(c => {
      c.addEventListener('click', e => { if (e.target.closest('a')) return; pinned = Date.now(); show(c); });
      c.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pinned = Date.now(); show(c); } });
    });
    const io = new IntersectionObserver(es => {
      if (Date.now() - pinned < 1500) return;      // (a tap wins over the scroll that follows it)
      es.forEach(e => { if (e.isIntersecting) show(e.target); });
    }, { rootMargin: '-40% 0px -50% 0px' });
    cards.forEach(c => io.observe(c));
    show(cards[0]);
  });

  // the reference: a row lights what it names
  document.querySelectorAll('.mt-ref').forEach(ref => {
    const el = ref.querySelector('.fm1-3d'), now = ref.querySelector('.mt-now');
    if (!el) return;
    const fm1 = mount(el);
    let cur = null;
    function light(tr) {
      if (tr === cur) return;
      if (cur) cur.classList.remove('on');
      cur = tr; tr.classList.add('on');
      fm1.set({ on: tr.dataset.on, press: reduce ? '' : (tr.dataset.press || '') });
      if (now) now.textContent = (tr.cells ? tr.cells[0] : tr.querySelector('h4')).textContent;
    }
    ref.querySelectorAll('tr[data-on], .mt-row[data-on]').forEach(tr => {
      tr.addEventListener('mouseenter', () => light(tr));
      tr.addEventListener('focus', () => light(tr));
      tr.addEventListener('click', () => light(tr));
    });
  });

  // explore: a tap on a control (device.js's fm1part), or its chip, shows its card
  const pick = document.getElementById('mt-pick'), box = document.getElementById('mt-pcard');
  const cards = JSON.parse((document.getElementById('mt-cards') || {}).textContent || '{}');
  function card(name) {
    const c = cards[name];
    if (!c || !box) return;
    box.textContent = '';
    const k = document.createElement('div'); k.className = 'kicker'; k.textContent = name === 'PLAY STOP' ? 'PLAY' : name.replace('-', '−');
    const h = document.createElement('h3'); h.textContent = c.term;
    const p = document.createElement('p'); p.textContent = c.plain;
    const t = document.createElement('p'); t.className = 'try';
    const b = document.createElement('b'); b.textContent = document.documentElement.lang === 'es' ? 'Prueba: ' : 'Try this: ';
    t.append(b, c.try);
    const a = document.createElement('a'); a.href = '#' + c.at; a.textContent = document.documentElement.lang === 'es' ? 'Leer más →' : 'Read more →';
    box.append(k, h, p, t, a);
    document.querySelectorAll('.mt-chips button').forEach(x => x.setAttribute('aria-pressed', x.dataset.part === name ? 'true' : 'false'));
  }
  if (pick) pick.addEventListener('fm1part', e => card(e.detail.name));
  document.querySelectorAll('.mt-chips button').forEach(x => x.addEventListener('click', () => {
    card(x.dataset.part);
    if (pick) mount(pick).set({ on: x.dataset.part, press: x.dataset.part === 'SCREEN' || x.dataset.part === 'KEYS' ? '' : x.dataset.part });
  }));

  // a link to a question opens it
  function openHash() {
    const t = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (t && t.tagName === 'DETAILS') t.open = true;
  }
  addEventListener('hashchange', openHash); openHash();

  // the search
  const q = document.getElementById('mt-q'), hits = document.getElementById('mt-hits');
  if (!q || !hits) return;
  const narrow = matchMedia('(max-width: 860px)'), long = q.placeholder;   // (a phone: the short placeholder)
  const ph = () => { q.placeholder = narrow.matches ? (q.dataset.short || long) : long; };
  narrow.addEventListener('change', ph); ph();
  const syn = JSON.parse((document.getElementById('mt-syn') || {}).textContent || '{}');
  const norm = t => t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9&+#.\/ -]+/g, ' ').replace(/\s+/g, ' ').trim();
  const items = [...root.querySelectorAll('[data-search]')].map(n => {
    let title, text;
    const txt = el => [...el.querySelectorAll('p, li, td, dt, dd, h4')].map(x => x.textContent.replace(/#$/, '').trim()).join(' · ');
    if (n.tagName === 'ARTICLE') { title = n.querySelector('h4').firstChild.textContent; text = txt(n); }
    else if (n.tagName === 'DETAILS') { title = n.querySelector('summary').textContent; text = txt(n); }
    else {
      title = n.firstChild.textContent; text = '';
      let x = n.nextElementSibling;
      while (x && !/^H[23]$/.test(x.tagName) && !x.classList.contains('mt-split')) { text += ' ' + txt(x); x = x.nextElementSibling; }
      if (x && x.classList.contains('mt-ref')) text += ' ' + txt(x);
    }
    return { id: n.id, title: title.trim(), t: norm(title), x: norm(text), raw: text.replace(/\s+/g, ' ').trim(), kind: n.tagName };
  }).filter(i => i.id);
  function terms(s) {
    const n = norm(s), out = new Set(n.split(' ').filter(w => w.length > 1));
    Object.keys(syn).forEach(k => { if (n.includes(norm(k))) syn[k].forEach(w => out.add(norm(w))); });
    return [...out];
  }
  function search() {
    const s = q.value.trim();
    hits.textContent = '';
    if (s.length < 2) return;
    const ws = terms(s), ph = norm(s);
    const r = items.map(i => {
      let sc = i.t.includes(ph) ? 30 : 0;
      ws.forEach(w => { if (i.t.includes(w)) sc += 8; sc += Math.min(i.x.split(w).length - 1, 5); });
      if (i.kind === 'ARTICLE' || i.kind === 'DETAILS') sc *= 1.4;   // (an answer before a table, a section last)
      else if (i.kind === 'H2') sc *= 0.5;
      return { i, sc };
    }).filter(r => r.sc > 0).sort((a, b) => b.sc - a.sc).slice(0, 8);
    if (!r.length) { const li = document.createElement('li'); li.textContent = words.none || ''; hits.append(li); return; }
    r.forEach(({ i }) => {
      const li = document.createElement('li'), a = document.createElement('a'), p = document.createElement('span');
      a.href = '#' + i.id; a.textContent = i.title;
      const low = i.raw.toLowerCase(), at = ws.map(w => low.indexOf(w)).filter(k => k >= 0).sort((a, b) => a - b)[0] || 0;
      p.textContent = (at > 40 ? '… ' : '') + i.raw.slice(Math.max(0, at - 40), at + 110) + ' …';
      li.append(a, p); hits.append(li);
    });
  }
  // the results under the search box: arrows move through them, Enter goes, Escape or a tap elsewhere closes them
  let sel = -1;
  function mark(k) {
    const as = [...hits.querySelectorAll('a')];
    if (!as.length) return;
    sel = (k + as.length) % as.length;
    as.forEach((a, i) => a.setAttribute('aria-selected', i === sel ? 'true' : 'false'));
    as[sel].scrollIntoView({ block: 'nearest' });
  }
  function go(a) {
    hits.hidden = true;
    q.blur();
    const id = a.getAttribute('href').slice(1), d = document.getElementById(id);
    if (!d) return;
    history.pushState(null, '', '#' + id);
    openHash();
    if (d.classList.contains('mt-card')) d.click();   // (an answer: played on the drawing at once)
    requestAnimationFrame(() => d.scrollIntoView({ block: 'start', behavior: 'instant' }));
  }
  q.addEventListener('input', () => { hits.hidden = false; sel = -1; search(); });
  q.addEventListener('focus', () => { if (q.value.trim().length > 1) { hits.hidden = false; search(); } });
  q.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown') { e.preventDefault(); mark(sel + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); mark(sel - 1); }
    else if (e.key === 'Enter') { const a = hits.querySelectorAll('a')[Math.max(sel, 0)]; if (a) { e.preventDefault(); go(a); } }
    else if (e.key === 'Escape') { hits.hidden = true; q.blur(); }
  });
  hits.addEventListener('click', e => { const a = e.target.closest('a'); if (a) { e.preventDefault(); go(a); } });
  document.addEventListener('pointerdown', e => { if (!e.target.closest('.mt-search')) hits.hidden = true; });
  document.addEventListener('keydown', e => {   // ("/" anywhere: to the search)
    if (e.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); q.select(); }
  });
})();

// the manual's contents: the bar's button names the section you're in and opens the list of every section (a panel
// on a computer, a sheet from the bottom on a phone), the one you're in marked
(function () {
  'use strict';
  const btn = document.querySelector('.mt-tocbtn'), sheet = document.getElementById('mt-sheet');
  if (!btn || !sheet) return;
  const here = btn.querySelector('.here');
  const links = [...sheet.querySelectorAll('a')];
  const targets = links.map(a => document.getElementById(a.getAttribute('href').slice(1))).filter(Boolean);
  let cur = null;
  function update() {
    const y = Math.max(200, innerHeight * .35);
    let t = null;
    for (const x of targets) { if (x.getBoundingClientRect().top <= y) t = x; }
    if (t === cur) return;
    cur = t;
    links.forEach(a => a.setAttribute('aria-current', t && a.getAttribute('href') === '#' + t.id ? 'true' : 'false'));
    const top = t && links.find(a => a.getAttribute('href') === '#' + t.id);
    if (here) here.textContent = top ? top.textContent : '';
  }
  let busy = false;
  addEventListener('scroll', () => { if (!busy) { busy = true; requestAnimationFrame(() => { busy = false; update(); }); } }, { passive: true });
  update();
  function close() { if (sheet.open) sheet.close(); }
  btn.addEventListener('click', () => {
    if (sheet.open) { close(); return; }
    sheet.showModal();
    btn.setAttribute('aria-expanded', 'true');
    const a = sheet.querySelector('a[aria-current="true"]') || links[0];
    if (a) { a.scrollIntoView({ block: 'center' }); a.focus({ preventScroll: true }); }
  });
  sheet.addEventListener('close', () => btn.setAttribute('aria-expanded', 'false'));
  sheet.addEventListener('click', e => {
    if (e.target === sheet || e.target.closest('.close')) close();
    const a = e.target.closest('a');
    if (a) {                               // (closed first, then there: the dialog's focus going back would undo it)
      e.preventDefault();
      close();
      const id = a.getAttribute('href').slice(1), d = document.getElementById(id);
      if (!d) return;
      if (d.tagName === 'DETAILS') d.open = true;
      history.pushState(null, '', '#' + id);
      requestAnimationFrame(() => d.scrollIntoView({ block: 'start', behavior: 'instant' }));
    }
  });
})();

// the manual's language switch: to the same place in the other language (the anchors are the same in both)
(function () {
  'use strict';
  const a = document.querySelector('.mt-lang');
  if (!a) return;
  a.addEventListener('click', () => {
    const base = a.getAttribute('href').split('#')[0];
    a.setAttribute('href', base + (location.hash || '#top'));
  });
})();
