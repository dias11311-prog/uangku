'use strict';
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
// 1 MB = 1.000.000 byte, supaya hasil "2 MB" pasti lolos batas upload versi mana pun.
const size = n => n >= 1e6 ? (n / 1e6).toLocaleString('id-ID', { maximumFractionDigits: 2 }) + ' MB' : Math.max(1, Math.round(n / 1e3)) + ' KB';
const base = n => n.replace(/\.[^.]+$/, '');
const cleanName = s => s.replace(/[\\/:*?"<>|]/g, ' ').trim();

const TOOLS = {
  kompres: { title: 'Kecilkan ukuran file', hint: 'PDF, JPG, PNG, HEIC, WebP. Bisa beberapa sekaligus.', accept: 'application/pdf,image/*,.heic,.heif', go: 'Kompres' },
  gabung: { title: 'Jadikan satu PDF', hint: 'PDF dan foto boleh dicampur. Urutan di daftar jadi urutan halaman.', accept: 'application/pdf,image/*,.heic,.heif', go: 'Gabungkan' },
  foto: { title: 'Ubah foto jadi PDF', hint: 'JPG, PNG, HEIC, WebP, GIF, BMP, SVG.', accept: 'image/*,.heic,.heif', go: 'Ubah ke PDF' }
};
const state = {};
for (const k in TOOLS) state[k] = { files: [], results: [], error: '', busy: false, progress: 0, label: '' };
Object.assign(state.kompres, { target: '2' });
Object.assign(state.gabung, { name: 'gabungan' });
Object.assign(state.foto, { fit: 'a4', split: false });

let tab = 'kompres', nextId = 1;
const say = t => { $('#live').textContent = t; };
const targetBytes = () => parseFloat(state.kompres.target.replace(',', '.')) * 1e6;

function options(s) {
  if (tab === 'kompres') return `<div class="field"><label for="target">Ukuran maksimal per file (MB)</label>
    <div class="row"><input id="target" inputmode="decimal" autocomplete="off" value="${esc(s.target)}">${['1', '2', '5'].map(v => `<button class="chip" data-act="preset" data-v="${v}" aria-pressed="${s.target === v}">${v} MB</button>`).join('')}</div></div>`;
  if (tab === 'gabung') return `<div class="field"><label for="name">Nama file hasil</label><input id="name" autocomplete="off" value="${esc(s.name)}"></div>`;
  const radio = (n, v, on, t) => `<label class="opt"><input type="radio" name="${n}" value="${v}" ${on ? 'checked' : ''}>${t}</label>`;
  return `<fieldset><legend>Ukuran halaman</legend>${radio('fit', 'a4', s.fit === 'a4', 'A4, siap cetak')}${radio('fit', 'photo', s.fit === 'photo', 'Pas foto, tanpa tepi')}</fieldset>
    <fieldset><legend>Hasil</legend>${radio('split', '', !s.split, 'Semua jadi satu PDF')}${radio('split', '1', s.split, 'Satu PDF per foto')}</fieldset>`;
}

function fileRow(f, i, n) {
  const move = tab !== 'kompres' && n > 1;
  return `<li><span class="m"><b>${esc(f.file.name)}</b><small>${size(f.file.size)}</small></span>
    ${move ? `<button class="sq" data-act="up" data-i="${i}" aria-label="Naikkan ${esc(f.file.name)}" ${i ? '' : 'disabled'}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg></button>
    <button class="sq" data-act="down" data-i="${i}" aria-label="Turunkan ${esc(f.file.name)}" ${i < n - 1 ? '' : 'disabled'}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>` : ''}
    <button class="sq" data-act="remove" data-i="${i}" aria-label="Hapus ${esc(f.file.name)} dari daftar"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></li>`;
}

function note(r) {
  const out = [];
  if (r.before) {
    if (r.same && r.hit) out.push('File ini sudah di bawah target, jadi tidak diubah.');
    else if (r.noImages && !r.hit) out.push('Tidak ada foto yang bisa dikecilkan di PDF ini: isinya teks, atau gambar jenis hitam-putih/CMYK. Target tidak tercapai.');
    else if (!r.hit && r.forced) out.push('Ini sudah paling kecil yang bisa dibuat. Target tidak tercapai.');
    else if (!r.hit) out.push(`Ini batas kecil yang kualitasnya masih bagus. Ke ${size(r.target)} bakal kelihatan turun.`);
    else if (r.low) out.push('Target tercapai, tapi kualitas gambarnya turun. Cek dulu sebelum dikirim.');
    if (!r.same && r.converted) out.push('Hasilnya jadi JPG.' + (/\.(png|webp|gif)$/i.test(r.source.name) ? ' Kalau ada bagian transparan, jadi putih.' : ''));
  }
  if (r.signed) out.push('Ada tanda tangan digital di file asal. Di hasil ini tanda tangannya tidak valid lagi.');
  return out.map(t => `<p class="note">${t}</p>`).join('');
}

function resultCard(r) {
  if (r.error) return `<article class="result"><h3>${esc(r.name)}</h3><p class="err">${esc(r.error)}</p></article>`;
  const pct = r.before ? Math.max(1.5, r.size / r.before * 100) : 0;
  const share = navigator.canShare?.({ files: [r.file] });
  const canForce = r.before && !r.hit && !r.forced && !r.noImages;
  return `<article class="result"><h3>${esc(r.name)}</h3>
    ${r.before ? `<div class="bars"><div><span style="width:100%"></span><em>${size(r.before)}</em></div><div class="after"><span style="width:${pct}%"></span><em>${size(r.size)}</em></div></div>` : `<p class="big">${size(r.size)}<small>${r.pages} halaman</small></p>`}
    ${note(r)}
    <div class="acts"><a class="btn primary" href="${r.url}" download="${esc(r.name)}">Simpan</a>
    ${share ? `<button class="btn" data-act="share" data-id="${r.id}">Bagikan</button>` : ''}
    ${canForce ? `<button class="btn" data-act="force" data-id="${r.id}">Paksa ke ${size(r.target)}</button>` : ''}
    ${!r.before ? `<button class="btn" data-act="shrink" data-id="${r.id}">Kompres hasil ini</button>` : ''}</div></article>`;
}

function render() {
  const t = TOOLS[tab], s = state[tab], n = s.files.length;
  document.querySelectorAll('nav a').forEach(a => a.hash === '#' + tab ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  $('#app').innerHTML = `<section class="card"><h2>${t.title}</h2>
    <input id="pick" class="vh" type="file" multiple accept="${t.accept}" ${s.busy ? 'disabled' : ''}>
    <label for="pick" class="drop${n ? ' small' : ''}"><b>${n ? 'Tambah file' : 'Pilih file'}</b>${n ? '' : `<span>${t.hint}</span>`}</label>
    ${n ? `<ol class="files">${s.files.map((f, i) => fileRow(f, i, n)).join('')}</ol>${options(s)}` : ''}
    ${s.error ? `<p class="err" role="alert">${esc(s.error)}</p>` : ''}
    ${s.busy ? `<div class="prog"><p id="plabel">${esc(s.label)}</p><progress id="pbar" max="1" value="${s.progress}" aria-labelledby="plabel"></progress></div>`
      : n ? `<button class="btn primary wide" data-act="go" ${tab === 'gabung' && n < 2 ? 'disabled' : ''}>${t.go}${tab === 'gabung' && n < 2 ? ' (minimal 2 file)' : ''}</button>` : ''}
    </section>${s.results.length ? `<section class="results"><h2>Hasil</h2>${s.results.map(resultCard).join('')}</section>` : ''}`;
  if (s.busy) $('#app').querySelectorAll('button,input').forEach(e => { e.disabled = true; });
}

function dropResults(s) { s.results.forEach(r => r.url && URL.revokeObjectURL(r.url)); s.results = []; }
function progress(key, label, v) {
  const s = state[key];
  s.label = label; s.progress = v;
  if (tab === key && $('#pbar')) { $('#pbar').value = v; $('#plabel').textContent = label; }
}
const result = (r, name, extra) => {
  const file = new File([r.blob], name, { type: r.blob.type });
  return { ...r, ...extra, blob: undefined, file, name, url: URL.createObjectURL(file), id: nextId++ };
};
const message = e => {
  if (e instanceof Engine.FileError) return e.message;
  console.error(e);
  return 'Gagal diproses. File mungkin terlalu besar untuk memori HP ini.';
};

async function squeeze(file, target, forced, label) {
  const r = await Engine.compress(file, target, forced, v => progress('kompres', label, v));
  const isPdf = r.blob.type === 'application/pdf';
  const name = r.same ? file.name : `${base(file.name)}-kecil.${r.ext}`;
  return result(r, name, { before: file.size, source: file, target, forced, converted: !isPdf && !/jpe?g$/i.test(file.name) });
}

async function run() {
  const key = tab, s = state[key], files = s.files.map(f => f.file);
  s.error = '';
  if (key === 'kompres' && !(targetBytes() >= 5e4)) { s.error = 'Isi ukuran maksimal, paling kecil 0,05 MB.'; return render(); }
  const target = targetBytes();
  dropResults(s);
  s.busy = true; s.progress = 0; s.label = 'Memproses'; render(); say('Memproses');
  try {
    if (key === 'kompres') {
      for (const [i, f] of files.entries()) {
        const label = files.length > 1 ? `File ${i + 1} dari ${files.length}: ${f.name}` : f.name;
        progress(key, label, 0);
        try { s.results.push(await squeeze(f, target, false, label)); }
        catch (e) { s.results.push({ name: f.name, error: message(e) }); }
      }
    } else if (key === 'foto' && s.split) {
      for (const [i, f] of files.entries()) {
        progress(key, f.name, i / files.length);
        try { s.results.push(result(await Engine.build([f], s.fit), base(f.name) + '.pdf')); }
        catch (e) { s.results.push({ name: f.name, error: message(e) }); }
      }
    } else {
      const name = key === 'gabung' ? cleanName(s.name).replace(/\.pdf$/i, '') || 'gabungan' : files.length > 1 ? 'foto' : base(files[0].name);
      s.results.push(result(await Engine.build(files, key === 'foto' ? s.fit : 'a4', v => progress(key, `Menyusun ${files.length} file`, v)), name + '.pdf'));
    }
  } catch (e) { s.error = message(e); }
  s.busy = false;
  if (tab === key) { render(); $('.results')?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
  say(s.error || 'Selesai');
}

async function force(id) {
  const s = state.kompres, i = s.results.findIndex(r => r.id === id), r = s.results[i];
  s.busy = true; s.progress = 0; s.label = r.source.name; render(); say('Memproses');
  try { const x = await squeeze(r.source, r.target, true, r.source.name); URL.revokeObjectURL(r.url); s.results[i] = x; }
  catch (e) { s.error = message(e); }
  s.busy = false;
  if (tab === 'kompres') render();
  say(s.error || 'Selesai');
}

function addFiles(list) {
  const s = state[tab];
  if (s.busy || !list.length) return;
  s.files.push(...[...list].map(file => ({ file })));
  s.error = ''; dropResults(s); render();
}

const ACT = {
  go: run,
  preset: d => { state.kompres.target = d.v; render(); $(`[data-v="${d.v}"]`).focus(); },
  remove: d => { const s = state[tab]; s.files.splice(+d.i, 1); dropResults(s); s.error = ''; render(); ($(`[data-act=remove][data-i="${d.i}"]`) || $('#pick')).focus(); },
  up: d => move(+d.i, -1),
  down: d => move(+d.i, 1),
  force: d => force(+d.id),
  share: async d => {
    const r = state[tab].results.find(x => x.id === +d.id);
    try { await navigator.share({ files: [r.file] }); } catch (e) { if (e.name !== 'AbortError') { state[tab].error = 'Tidak bisa membagikan file ini. Pakai Simpan.'; render(); } }
  },
  shrink: d => {
    if (state.kompres.busy) return;
    const f = state[tab].results.find(x => x.id === +d.id).file;
    dropResults(state.kompres); state.kompres.files = [{ file: f }]; state.kompres.error = '';
    location.hash = 'kompres'; scrollTo(0, 0);
  }
};
function move(i, by) {
  const s = state[tab], f = s.files;
  [f[i], f[i + by]] = [f[i + by], f[i]];
  dropResults(s); render();
  const act = by < 0 ? 'up' : 'down', b = $(`[data-act=${act}][data-i="${i + by}"]`);
  (b.disabled ? $(`[data-act=${act === 'up' ? 'down' : 'up'}][data-i="${i + by}"]`) : b).focus();
}

$('#app').addEventListener('click', e => { const b = e.target.closest('[data-act]'); if (b && !b.disabled) ACT[b.dataset.act](b.dataset); });
$('#app').addEventListener('input', e => {
  const { id, name, value } = e.target;
  if (id === 'target') { state.kompres.target = value; document.querySelectorAll('.chip').forEach(c => c.setAttribute('aria-pressed', c.dataset.v === value)); }
  if (id === 'name') state.gabung.name = value;
  if (name === 'fit') state.foto.fit = value;
  if (name === 'split') state.foto.split = !!value;
});
$('#app').addEventListener('change', e => { if (e.target.id === 'pick') addFiles(e.target.files); });
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', e => { e.preventDefault(); addFiles(e.dataTransfer.files); });
function route() { const h = location.hash.slice(1); tab = TOOLS[h] ? h : 'kompres'; render(); }
addEventListener('hashchange', route);
route();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
