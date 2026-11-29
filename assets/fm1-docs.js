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

// the manual's "Find anything" (tools/manual_plus.py builds it): the search, with the words people use for things;
// the FM-1 drawn in 3D, a tap on a control (device.js's fm1part) showing its card, a card's control lit on it
(function () {
  'use strict';
  const q = document.getElementById('nw-q'), hits = document.getElementById('nw-hits');
  if (!q || !hits) return;
  const syn = JSON.parse((document.getElementById('nw-syn') || {}).textContent || '{}');
  const cards = JSON.parse((document.getElementById('nw-cards') || {}).textContent || '{}');
  const norm = t => t.toLowerCase().replace(/[^a-z0-9&+#.\/ -]+/g, ' ').replace(/\s+/g, ' ').trim();
  // the sections: each heading and its text, up to the next heading
  const secs = [...document.querySelectorAll('.nw-doc h2[id], .nw-doc h3[id]')].filter(h => h.id !== 'find-anything')
    .map(h => {
      let t = '', n = h.nextElementSibling;
      while (n && !/^H[23]$/.test(n.tagName)) { t += ' ' + n.textContent; n = n.nextElementSibling; }
      return { id: h.id, title: h.textContent.replace(/#$/, '').trim(), text: norm(t), raw: t.replace(/\s+/g, ' ').trim() };
    });
  function words(s) {
    const n = norm(s), out = new Set(n.split(' ').filter(w => w.length > 1));
    Object.keys(syn).forEach(k => { if (n.includes(k)) syn[k].forEach(w => out.add(w)); });
    return [...out];
  }
  function search() {
    const s = q.value.trim();
    hits.textContent = '';
    if (s.length < 2) return;
    const ws = words(s), phrase = norm(s);
    const scored = secs.map(x => {
      const tl = norm(x.title);
      let sc = tl.includes(phrase) ? 20 : 0;
      ws.forEach(w => { if (tl.includes(w)) sc += 6; const m = x.text.split(w).length - 1; sc += Math.min(m, 6); });
      return { x, sc };
    }).filter(r => r.sc > 0).sort((a, b) => b.sc - a.sc).slice(0, 8);
    if (!scored.length) { const li = document.createElement('li'); li.textContent = 'Nothing yet: try another word (lfo, filter, record).'; hits.append(li); return; }
    scored.forEach(({ x }) => {
      const li = document.createElement('li'), a = document.createElement('a'), p = document.createElement('span');
      a.href = '#' + x.id; a.textContent = x.title;
      const i = ws.map(w => x.raw.toLowerCase().indexOf(w)).filter(i => i >= 0).sort((a, b) => a - b)[0] || 0;
      p.textContent = (i > 40 ? '… ' : '') + x.raw.slice(Math.max(0, i - 40), i + 110) + ' …';
      li.append(a, p); hits.append(li);
    });
  }
  q.addEventListener('input', search);
  q.addEventListener('keydown', e => { if (e.key === 'Enter') { const a = hits.querySelector('a'); if (a) location.hash = a.getAttribute('href'); } });

  const pick = document.getElementById('nw-pick'), box = document.getElementById('nw-card');
  function show(name) {
    const c = cards[name];
    if (!c || !box) return;
    box.innerHTML = '';
    const k = document.createElement('div'); k.className = 'kicker'; k.textContent = 'Control';
    const h = document.createElement('h3'); h.textContent = c.term;
    const p = document.createElement('p'); p.textContent = c.plain;
    const t = document.createElement('p'); t.className = 'try'; t.innerHTML = '<b>Try this:</b> '; t.append(c.try);
    const a = document.createElement('a'); a.href = '#' + c.at; a.textContent = 'Read more →';
    box.append(k, h, p, t, a);
    document.querySelectorAll('.nw-chip').forEach(b => b.setAttribute('aria-pressed', b.dataset.part === name ? 'true' : 'false'));
  }
  if (pick) pick.addEventListener('fm1part', e => show(e.detail.name));
  document.querySelectorAll('.nw-chip').forEach(b => b.addEventListener('click', () => {
    show(b.dataset.part);
    if (pick && pick.fm1) pick.fm1.set({ on: b.dataset.part, press: b.dataset.part === 'SCREEN' ? '' : b.dataset.part });
  }));
})();
