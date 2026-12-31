'use strict';
/* Uangku: pencatat keuangan pribadi. Semua data tersimpan di localStorage perangkat ini. */

const KEY = 'uangku_v1';
const APP_VERSION = '1.8';
const $ = s => document.querySelector(s);
const pad = n => String(n).padStart(2, '0');
const ymd = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const parse = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const today = () => ymd(new Date());
const addDays = (s, n) => { const d = parse(s); d.setDate(d.getDate() + n); return ymd(d); };
const diffDays = (a, b) => Math.round((parse(b) - parse(a)) / 864e5);
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const num = s => Number(String(s).replace(/\D/g, '')) || 0;
const BLN = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
const BLN_L = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
const HARI = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];

function rp(n) { const s = n < 0 ? '−' : ''; return s + 'Rp' + Math.abs(Math.round(n)).toLocaleString('id-ID'); }
// Versi singkat yang tidak pernah membulatkan: 300.000 -> 300rb, 100.700 -> 100,7rb.
// Kalau singkatannya tidak persis (985.571), tampilkan penuh.
function rpS(n) {
  const a = Math.abs(n);
  for (const [unit, dec, suf] of [[1e9, 2, 'M'], [1e6, 2, 'jt'], [1e3, 1, 'rb']])
    if (a >= unit && a < unit * 1000 && a % (unit / 10 ** dec) === 0) return (n < 0 ? '−' : '') + 'Rp' + (a / unit).toLocaleString('id-ID', { maximumFractionDigits: dec }) + suf;
  return rp(n);
}
function fdate(s, withYear) {
  const d = parse(s); const y = withYear || d.getFullYear() !== new Date().getFullYear();
  return `${d.getDate()} ${BLN[d.getMonth()]}${y ? ' ' + d.getFullYear() : ''}`;
}
function dayLabel(s) {
  const t = today();
  if (s === t) return 'Hari ini';
  if (s === addDays(t, -1)) return 'Kemarin';
  return `${HARI[parse(s).getDay()]}, ${fdate(s)}`;
}

/* ---------- ikon ---------- */
const P = {
  food: '<path d="M4 3v8a3 3 0 0 0 6 0V3M7 3v18M17 3c-2 2-3 5-3 8h3v10"/>',
  fuel: '<path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M3 21h12M14 9h2a2 2 0 0 1 2 2v5a1.5 1.5 0 0 0 3 0V8l-3-3M7 8h4"/>',
  wifi: '<path d="M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0M12 19.5h.01M2 9a15 15 0 0 1 20 0"/>',
  home: '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
  bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
  cart: '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.4a2 2 0 0 0 2 1.6h7.6a2 2 0 0 0 2-1.5L21 8H6"/>',
  coffee: '<path d="M4 8h13v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM17 9h1.5a2.5 2.5 0 0 1 0 5H17M7 2v3M11 2v3M15 2v3"/>',
  sparkle: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
  film: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M17 9h4M3 15h4M17 15h4"/>',
  pill: '<path d="M10.5 20.5a5 5 0 0 1-7-7l10-10a5 5 0 0 1 7 7zM8.5 8.5l7 7"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2 20a7 7 0 0 1 14 0M16 4.5a3.5 3.5 0 0 1 0 7M18 13.5a6.5 6.5 0 0 1 4 6.5"/>',
  dots: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
  briefcase: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
  gift: '<rect x="3" y="8" width="18" height="5" rx="1"/><path d="M5 13v8h14v-8M12 8v13M12 8S10.5 3 8 3a2.5 2.5 0 0 0 0 5M12 8s1.5-5 4-5a2.5 2.5 0 0 1 0 5"/>',
  trend: '<path d="M3 17l6-6 4 4 8-8M15 7h6v6"/>',
  hand: '<path d="M11 14h2a2 2 0 0 0 0-4h-3c-.6 0-1.1.2-1.4.6L3 16M7 20l1.6-1.4c.3-.4.8-.6 1.4-.6h4c1.1 0 2.1-.4 2.8-1.2l4.6-4.4a2 2 0 0 0-2.8-2.9l-4.2 3.9M2 15l6 6"/>',
  question: '<circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
  wallet: '<path d="M3 7a2 2 0 0 1 2-2h13v4M3 7v10a2 2 0 0 0 2 2h15V9H5a2 2 0 0 1-2-2zM16 14h.01"/>',
  swap: '<path d="M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  piggy: '<path d="M19 10c0-3.3-3.1-6-7-6S5 6.7 5 10c0 2 1 3.7 2.6 4.8L7 19h3l.5-2h3l.5 2h3l-.6-4.2C18 13.7 19 12 19 10zM2 9c0 1.5 1 2 3 2M15 9h.01"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-2.9 1.2V21a2 2 0 0 1-4 0v-.1a1.7 1.7 0 0 0-2.9-1.2l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1A1.7 1.7 0 0 0 3 14a2 2 0 0 1 0-4h.1a1.7 1.7 0 0 0 1.2-2.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1A1.7 1.7 0 0 0 10 3.1V3a2 2 0 0 1 4 0v.1a1.7 1.7 0 0 0 2.9 1.2l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0 1.2 2.9h.1a2 2 0 0 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  back: '<path d="M15 18l-6-6 6-6"/>',
  next: '<path d="M9 18l6-6-6-6"/>',
  x: '<path d="M18 6L6 18M6 6l12 12"/>',
  trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6"/>',
  cal: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
  note: '<path d="M4 20h4L19 9l-4-4L4 16zM14 6l4 4"/>',
  alert: '<path d="M12 3l10 18H2zM12 10v4M12 17.5h.01"/>',
  repeat: '<path d="M17 2l4 4-4 4M3 11V9a3 3 0 0 1 3-3h15M7 22l-4-4 4-4M21 13v2a3 3 0 0 1-3 3H3"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',
  upload: '<path d="M12 21V9M7 14l5-5 5 5M4 3h16"/>',
  share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5zM4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>',
  shirt: '<path d="M8 3l-5 3 2 5 3-1v11h8V10l3 1 2-5-5-3a4 4 0 0 1-8 0z"/>',
  phone: '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
  game: '<rect x="2" y="7" width="20" height="11" rx="5"/><path d="M7 11v3M5.5 12.5h3M15 12h.01M18 13h.01"/>',
  paw: '<circle cx="5" cy="10" r="2"/><circle cx="9" cy="5" r="2"/><circle cx="15" cy="5" r="2"/><circle cx="19" cy="10" r="2"/><path d="M12 12c-3 0-6 4-6 6.5S8 21 12 19.5c4 1.5 6 1.5 6-1S15 12 12 12z"/>',
  plane: '<path d="M17.8 19.2L16 11l3.5-3.5c1.5-1.5 2-3.5 1.5-4-.5-.5-2.5 0-4 1.5L13 8.5 4.8 6.7c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
  tool: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>',
  baby: '<circle cx="12" cy="12" r="9"/><path d="M9 10h.01M15 10h.01M9.5 15a3.5 3.5 0 0 0 5 0"/>',
  heart: '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/>',
  bus: '<rect x="4" y="3" width="16" height="15" rx="2"/><path d="M4 11h16M8 18v3M16 18v3M8 14.5h.01M16 14.5h.01"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
  ring: '<circle cx="12" cy="15" r="6"/><path d="M9 4h6l-1.5 5h-3z"/>',
  bank: '<path d="M3 10l9-6 9 6M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 21h18"/>',
  cash: '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/>',
  check: '<path d="M20 6L9 17l-5-5"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
};
const ic = k => `<svg viewBox="0 0 24 24" aria-hidden="true">${P[k] || P.dots}</svg>`;
const ICON_CHOICES = ['food', 'fuel', 'bus', 'wifi', 'phone', 'home', 'bolt', 'cart', 'coffee', 'sparkle', 'shirt', 'film', 'game', 'pill', 'heart', 'users', 'baby', 'paw', 'book', 'plane', 'tool', 'shield', 'ring', 'gift', 'briefcase', 'trend', 'hand', 'target', 'dots'];
const ICON_NAMES = { food: 'Makan', fuel: 'Bensin', bus: 'Bus', wifi: 'Internet', phone: 'HP', home: 'Rumah', bolt: 'Listrik', cart: 'Belanja', coffee: 'Kopi', sparkle: 'Perawatan', shirt: 'Baju', film: 'Film', game: 'Game', pill: 'Obat', heart: 'Hati', users: 'Keluarga', baby: 'Bayi', paw: 'Hewan', book: 'Buku', plane: 'Liburan', tool: 'Servis', shield: 'Asuransi', ring: 'Cincin', gift: 'Hadiah', briefcase: 'Kerja', trend: 'Investasi', hand: 'Pemberian', target: 'Target', dots: 'Lainnya' };
const PAL = ['#2457d6', '#e08a00', '#0f9e8f', '#7c4ddb', '#d9534f', '#0b8fd6', '#d63d8a', '#1f9d4c', '#e0642a', '#5257d6', '#5b6b82', '#9a6b12'];

const OUT_CATS = [['makan', 'Makan & minum', 'food'], ['transport', 'Bensin & transport', 'fuel'], ['kuota', 'Kuota & pulsa', 'wifi'], ['kos', 'Kos / tempat tinggal', 'home'], ['listrik', 'Listrik & air', 'bolt'], ['belanja', 'Belanja kebutuhan', 'cart'], ['jajan', 'Jajan & ngopi', 'coffee'], ['rawat', 'Perawatan diri', 'sparkle'], ['hiburan', 'Hiburan', 'film'], ['sehat', 'Kesehatan', 'pill'], ['keluarga', 'Keluarga / kasih orang', 'users'], ['lain', 'Lainnya', 'dots']];
const IN_CATS = [['gaji', 'Gaji', 'briefcase'], ['kembali', 'Uang kembali (pinjaman)', 'repeat'], ['bonus', 'Bonus', 'gift'], ['sampingan', 'Sampingan', 'trend'], ['dikasih', 'Dikasih orang', 'hand'], ['lainin', 'Lainnya', 'dots']];
const WAL = { cash: 'Cash', bank: 'Bank', tab: 'Tabungan' };
const WCOL = { cash: '#e9a83a', bank: '#3d8bff', tab: '#1fae7e' };
const MOVES = [
  { w: 'bank', to: 'cash', name: 'Tarik tunai', ico: 'cash' },
  { w: 'cash', to: 'bank', name: 'Setor tunai', ico: 'bank' },
  { w: 'bank', to: 'tab', name: 'Nabung dari Bank', ico: 'piggy' },
  { w: 'cash', to: 'tab', name: 'Nabung dari Cash', ico: 'piggy' },
  { w: 'tab', to: 'bank', name: 'Ambil tabungan', ico: 'swap' },
  { w: 'tab', to: 'cash', name: 'Ambil tabungan (tunai)', ico: 'swap' },
];

/* ---------- data ---------- */
function fresh() {
  const mk = (arr, off) => arr.map(([id, name, icon], i) => ({ id, name, icon, color: PAL[(i + off) % PAL.length], budget: null }));
  return {
    v: 1, setup: false,
    settings: { payday: 0, glass: true, lastBackup: null, lastWallet: 'cash', catKembali: true },
    cats: { out: mk(OUT_CATS, 0), in: mk(IN_CATS, 7) },
    tx: [], periods: [],
    goal: { name: 'Lamaran', target: null, deadline: null },
    recurring: [], recurDone: {},
  };
}
let S;
try { S = JSON.parse(localStorage.getItem(KEY)); } catch (e) { S = null; }
if (!S || !Array.isArray(S.tx)) S = fresh();
// Data dari versi < 1.2 belum punya kategori "Uang kembali". Ditambahkan sekali saja, jadi kalau dihapus tidak muncul lagi.
function migrate() {
  S.settings = S.settings || {};
  if (S.settings.catKembali) return;
  if (!S.cats.in.some(c => c.id === 'kembali')) S.cats.in.splice(1, 0, { id: 'kembali', name: 'Uang kembali (pinjaman)', icon: 'repeat', color: '#0b8fd6', budget: null });
  S.settings.catKembali = true;
}
migrate();
function save() {
  try { localStorage.setItem(KEY, JSON.stringify(S)); }
  catch (e) { toast('Gagal menyimpan. Memori HP penuh?', 'danger'); }
}

function catOf(t, id) {
  if (id === '_adj') return { name: 'Tidak tercatat', icon: 'question', color: '#5b6b82' };
  if (id === '_init') return { name: 'Saldo awal', icon: 'wallet', color: '#5b6b82' };
  return (S.cats[t] || []).find(c => c.id === id) || { name: 'Kategori terhapus', icon: 'dots', color: '#8a94a6' };
}
// Pemasukan yang boleh menambah jatah: masuk ke Cash/Bank dan bukan Gaji (Gaji memulai periode baru).
const canJatah = t => t.t === 'in' && t.w !== 'tab' && t.cat !== 'gaji' && t.cat !== '_init';
// Bawaan: sisa jatah = uang Cash + Bank. Kalau dimatikan di Atur, jatah jadi batas tetap per periode.
const follow = () => S.settings.follow !== false;
function balances(list = S.tx) {
  const b = { cash: 0, bank: 0, tab: 0 };
  for (const t of list) {
    if (t.t === 'in') b[t.w] += t.amt;
    else if (t.t === 'out') b[t.w] -= t.amt;
    else { b[t.w] -= t.amt; b[t.to] += t.amt; }
  }
  return b;
}
const sortTx = L => L.slice().sort((a, b) => a.d < b.d ? 1 : a.d > b.d ? -1 : (b.ts || 0) - (a.ts || 0));
function periodRange(i) {
  const p = S.periods[i], n = S.periods[i + 1];
  return { start: p.start, end: n ? n.start : null, jatah: p.jatah, p, n };
}
// Transaksi di hari yang sama dengan awal periode dibedakan lewat waktu pencatatan (ts).
const after = (t, p) => t.d > p.start || (t.d === p.start && (t.ts || 0) >= (p.ts || 0));
const txIn = r => S.tx.filter(t => after(t, r.p) && !(r.n && after(t, r.n)));
function pstats(i) {
  const r = periodRange(i), L = txIn(r);
  let spent = 0, fromTab = 0, income = 0, toTab = 0, tabSpent = 0, back = 0;
  const byCat = {};
  for (const t of L) {
    if (t.t === 'out' && t.w !== 'tab') { spent += t.amt; byCat[t.cat] = (byCat[t.cat] || 0) + t.amt; }
    if (t.t === 'out' && t.w === 'tab') tabSpent += t.amt;
    if (t.t === 'in' && t.cat !== '_init') income += t.amt;
    if (t.j && canJatah(t)) back += t.amt;
    if (t.t === 'move' && t.w === 'tab' && t.to !== 'tab' && t.sys !== 'realloc') fromTab += t.amt;
    if (t.t === 'move' && t.to === 'tab' && t.w !== 'tab' && t.sys !== 'realloc') toTab += t.amt;
  }
  let budget = r.jatah + fromTab + back;
  if (follow()) { const b = balances(r.n ? S.tx.filter(t => !after(t, r.n)) : S.tx); budget = spent + b.cash + b.bank; }
  return { r, L, spent, fromTab, back, income, toTab, tabSpent, byCat, budget, sisa: budget - spent };
}
const curIdx = () => S.periods.length - 1;

function paydayIn(y, m) {
  const last = new Date(y, m + 1, 0).getDate(), p = S.settings.payday;
  return ymd(new Date(y, m, p && p < last ? p : last));
}
function nextPayday() {
  const t = today(), d = parse(t), start = S.periods.at(-1)?.start || t;
  let c = paydayIn(d.getFullYear(), d.getMonth());
  if (c < t || diffDays(start, c) < 7) c = paydayIn(d.getFullYear(), d.getMonth() + 1);
  return c;
}
function dueRecurring() {
  const t = parse(today()), key = `${t.getFullYear()}-${pad(t.getMonth() + 1)}`;
  const last = new Date(t.getFullYear(), t.getMonth() + 1, 0).getDate();
  return S.recurring.filter(r => Math.min(r.day, last) <= t.getDate() && !S.recurDone[r.id + ':' + key]).map(r => ({ ...r, key: r.id + ':' + key }));
}

/* ---------- UI helpers ---------- */
let page = 'home', statsIdx = null, sheetOpen = false, dlgCb = null, draft = null, toastT;
function toast(msg, kind) {
  const el = $('#toast'); el.textContent = msg; el.className = 'on ' + (kind || '');
  clearTimeout(toastT); toastT = setTimeout(() => el.className = kind || '', 2600);
}
// Isi di belakang formulir/dialog dimatikan supaya Tab dan pembaca layar tidak nyasar ke sana.
function syncInert() {
  const dlg = $('#dlg').classList.contains('on');
  $('#app').inert = $('#nav').inert = sheetOpen || dlg;
  $('#sheetWrap').inert = !sheetOpen || dlg;
}
// Tampilan digambar ulang tiap ada aksi, jadi fokus dikembalikan ke tombol yang sama.
let opener = null;
function refocus(ds) {
  const dlg = $('#dlg').classList.contains('on'), root = dlg ? $('#dlg') : sheetOpen ? $('#sheet') : document;
  const cur = document.activeElement;
  if (cur && cur !== document.body && root.contains(cur) && !cur.closest('[inert]')) return;
  const find = d => d && [...root.querySelectorAll('[data-act]')].find(n => !n.disabled && !n.closest('[inert]') && JSON.stringify({ ...n.dataset }) === JSON.stringify(d));
  const el = find(ds) || (root === document ? find(opener) : dlg ? root.querySelector('button') : root);
  if (el) el.focus({ preventScroll: true });
}
function openSheet(html) {
  const el = $('#sheet');
  el.innerHTML = '<div class="grab"></div><button class="icbtn shx" data-act="closeSheet" aria-label="Tutup">' + ic('x') + '</button>' + html;
  el.setAttribute('aria-label', el.querySelector('.sh-title')?.textContent || 'Catat transaksi');
  el.scrollTop = 0;
  if (!sheetOpen) { sheetOpen = true; history.pushState({ sheet: 1 }, ''); }
  $('#sheetWrap').classList.add('on'); syncInert();
}
function closeSheet(fromPop) {
  if (!sheetOpen) return;
  sheetOpen = false; $('#sheetWrap').classList.remove('on'); syncInert();
  if (!fromPop && history.state && history.state.sheet) history.back();
}
window.addEventListener('popstate', () => {
  if ($('#dlg').classList.contains('on')) { closeDlg(); if (sheetOpen) history.pushState({ sheet: 1 }, ''); refocus(); return; }
  if (sheetOpen) { closeSheet(true); refocus(); }
});
function ask(title, msg, ok, cb, danger) {
  $('#dlg').innerHTML = `<div class="dlgbox" role="alertdialog" aria-modal="true" aria-labelledby="dlgT" aria-describedby="dlgM"><h3 id="dlgT">${title}</h3><p id="dlgM">${msg}</p>
    <div class="rowb"><button class="btn ghost grow" data-act="dlgNo">Batal</button><button class="btn grow ${danger ? 'danger' : 'primary'}" data-act="dlgYes">${ok}</button></div></div>`;
  dlgCb = cb; $('#dlg').classList.add('on'); syncInert();
}
function closeDlg() { $('#dlg').classList.remove('on'); dlgCb = null; syncInert(); }
const tile = (icon, color, cls = '') => `<span class="ic ${cls}"${color ? ` style="--c:${color}"` : ''}>${ic(icon)}</span>`;
const dot = color => `<i class="dot" style="--c:${color}"></i>`;
const moneyInput = (id, val, ph) => `<input class="field" id="${id}" inputmode="numeric" autocomplete="off" placeholder="${ph || 'Rp0'}" value="${val ? 'Rp' + Number(val).toLocaleString('id-ID') : ''}">`;

function txRow(t) {
  let icon, name, sub, amt, cls, color;
  if (t.t === 'move') {
    icon = 'swap'; cls = 'mv'; color = '#5b6b82'; amt = rp(t.amt);
    name = t.sys === 'sweep' ? 'Kelebihan ke tabungan' : t.sys === 'realloc' ? 'Atur ulang bagian tabungan' : t.to === 'tab' ? 'Nabung' : t.w === 'tab' ? 'Ambil tabungan' : t.w === 'bank' && t.to === 'cash' ? 'Tarik tunai' : 'Setor tunai';
    sub = `${WAL[t.w]} → ${WAL[t.to]}${t.note ? ' · ' + esc(t.note) : ''}`;
  } else {
    const c = catOf(t.t, t.cat); icon = c.icon; name = esc(c.name); color = c.color; cls = t.t;
    sub = WAL[t.w] + (!follow() && t.j && canJatah(t) ? ' · tambah jatah' : '') + (t.note ? ' · ' + esc(t.note) : '');
    amt = (t.t === 'out' ? '−' : '+') + rp(t.amt);
  }
  return `<button class="tx" data-act="editTx" data-id="${t.id}">${tile(icon, color)}
    <span class="m"><b>${name}</b><small>${sub}</small></span><span class="a ${cls}">${amt}</span></button>`;
}
function groupedList(L, empty) {
  if (!L.length) return `<div class="empty">${empty}</div>`;
  let out = '', cur = null;
  for (const t of sortTx(L)) {
    if (t.d !== cur) {
      cur = t.d;
      const tot = L.filter(x => x.d === cur && x.t === 'out').reduce((a, x) => a + x.amt, 0);
      out += `<div class="dhead"><span>${dayLabel(cur)}</span><span>${tot ? '−' + rp(tot) : ''}</span></div>`;
    }
    out += txRow(t);
  }
  return out;
}

/* ---------- halaman ---------- */
function vSetup() {
  const d = new Date(); const lastPay = paydayIn(d.getFullYear(), d.getMonth() - 1);
  const guess = paydayIn(d.getFullYear(), d.getMonth()) <= today() ? paydayIn(d.getFullYear(), d.getMonth()) : lastPay;
  return `<div class="setup">
  <h1>Halo!</h1>
  <p class="lead">Isi sekali ini aja, habis itu tinggal pilih-pilih. Semua angka bisa diubah nanti.</p>
  <button class="btn ghost full" data-act="restore">${ic('upload')}Sudah punya backup? Pulihkan</button>
  <input type="file" id="restoreIn" accept="application/json,.json" hidden>
  <section class="card">
    <h2>1. Uang kamu sekarang</h2>
    <label class="fl" for="suCash">Uang tunai di dompet</label>${moneyInput('suCash', '', 'contoh: Rp150.000')}
    <label class="fl" for="suRek">Saldo rekening bank <small>(angka yang muncul di m-banking)</small></label>${moneyInput('suRek', '', 'contoh: Rp5.000.000')}
    <label class="fl" for="suTab">Dari saldo rekening itu, berapa yang kamu anggap tabungan?</label>${moneyInput('suTab', '', 'contoh: Rp3.000.000')}
    <p class="hint">Contoh: m-banking Rp5 juta, yang mau disimpan Rp3 juta → isi Rp3.000.000. Belum punya tabungan? Kosongkan.</p>
  </section>
  <section class="card">
    <h2>2. Jatah (batas belanja)</h2>
    <label class="fl" for="suJatah">Batas belanja dari gajian ke gajian berikutnya</label>${moneyInput('suJatah', '', 'contoh: Rp2.000.000')}
    <p class="hint">Uang yang boleh habis dalam sebulan, <b>bukan</b> jumlah gajimu. Setiap gajian, uang di atas batas ini otomatis pindah ke Tabungan.</p>
    <label class="fl" for="suStart">Kapan gaji terakhir masuk?</label><input class="field" type="date" id="suStart" value="${guess}" max="${today()}">
    <p class="hint">Contoh: gaji masuk 30 November → pilih 30/11.</p>
    <label class="fl" for="suUsed">Sejak gaji itu masuk, sudah habis berapa?</label>${moneyInput('suUsed', '', 'Kira-kira saja, boleh kosong')}
    <p class="hint">Contoh: sudah belanja sekitar Rp1.200.000 → isi itu.<br><b>Nggak ingat?</b> Ganti tanggal di atas jadi hari ini, kosongkan kolom ini, dan isi batas belanja dengan uang yang boleh dipakai sampai gajian berikutnya.</p>
    <label class="fl" for="suPay">Biasanya gajian tanggal berapa?</label>${paydaySelect('suPay')}
    <div class="sumbox" id="suSum" style="display:none"></div>
  </section>
  <div class="rowb"><button class="btn primary grow" data-act="finishSetup">Mulai pakai</button></div>
  <p class="hint center">Data cuma tersimpan di HP ini. Rajin backup ya.</p>
  </div>`;
}
function updSetupSum() {
  const box = $('#suSum'); if (!box) return;
  const rek = num($('#suRek').value), tab = num($('#suTab').value), jat = num($('#suJatah').value), used = num($('#suUsed').value);
  if (!jat) { box.style.display = 'none'; return; }
  box.style.display = '';
  box.innerHTML = `<div><span>Uang Bank (di luar tabungan)</span><b style="color:${rek - tab < 0 ? 'var(--danger)' : ''}">${rp(rek - tab)}</b></div>
    <div><span>Sisa jatah sampai gajian</span><b style="color:${jat - used < 0 ? 'var(--danger)' : 'var(--ok)'}">${rp(jat - used)}</b></div>`;
}
function paydaySelect(id) {
  let o = `<option value="0"${!S.settings.payday ? ' selected' : ''}>Akhir bulan</option>`;
  for (let i = 1; i <= 31; i++) o += `<option value="${i}"${S.settings.payday === i ? ' selected' : ''}>Tanggal ${i}</option>`;
  return `<select class="field" id="${id}">${o}</select>`;
}

function vHome() {
  const b = balances(), st = pstats(curIdx());
  const pct = st.budget > 0 ? st.spent / st.budget * 100 : (st.spent > 0 ? 100 : 0);
  const np = nextPayday(), dl = Math.max(1, diffDays(today(), np));
  const perDay = Math.max(0, st.sisa) / dl;
  const now = new Date();
  // Garis "hari ini" di bar: dibandingkan dengan bagian jatah yang sudah terpakai.
  const total = Math.max(1, diffDays(st.r.start, np)), dayNo = Math.min(total, diffDays(st.r.start, today()) + 1), mark = dayNo / total * 100;
  const pace = pct >= 100 ? '' : pct > mark ? ', belanja lebih cepat dari seharusnya' : ', belanja masih sesuai laju';
  const alert = (kind, icon, title, text, acts = '') => `<div class="alert ${kind}">${ic(icon)}<div class="m"><b>${title}</b>${text}</div>${acts && `<div class="acts">${acts}</div>`}</div>`;
  let alerts = '';
  if (pct >= 100) alerts += alert('danger', 'alert', 'Jatah sudah habis', 'Kalau perlu, kamu bisa ambil dari tabungan, nanti tercatat.');
  else if (pct >= 80) alerts += alert('warn', 'alert', `Jatah terpakai ${Math.floor(pct)}%`, 'Pelan-pelan dulu ya sampai gajian.');
  for (const c of S.cats.out) if (c.budget && (st.byCat[c.id] || 0) >= c.budget * .8) {
    const p = Math.floor((st.byCat[c.id] || 0) / c.budget * 100);
    alerts += alert(p >= 100 ? 'danger' : 'warn', 'alert', `${esc(c.name)}: ${p}% dari jatah`, `${rp(st.byCat[c.id])} dari ${rp(c.budget)}`);
  }
  for (const r of dueRecurring())
    alerts += alert('', 'repeat', `${esc(r.name)} · ${rp(r.amt)}`, `Tagihan rutin tanggal ${r.day} · ${WAL[r.w]}`,
      `<button class="btn sm ghost" data-act="skipRec" data-key="${r.key}">Lewati</button><button class="btn sm primary" data-act="payRec" data-id="${r.id}" data-key="${r.key}">Catat</button>`);
  if (diffDays(S.periods.at(-1).start, today()) >= 27 && today() >= paydayIn(now.getFullYear(), now.getMonth()))
    alerts += alert('', 'briefcase', 'Sudah gajian?', 'Catat Pemasukan → Gaji, periode baru otomatis dimulai.');
  const lb = S.settings.lastBackup;
  if (S.tx.length > 15 && (!lb || diffDays(lb, today()) > 30))
    alerts += alert('', 'download', lb ? 'Sudah lama belum backup' : 'Belum pernah backup', 'Kalau HP rusak/hilang, data ikut hilang.', '<button class="btn sm primary" data-act="backupSheet">Backup</button>');

  const recent = sortTx(S.tx.filter(t => t.cat !== '_init')).slice(0, 6);
  const amt = n => `<b class="${n < 0 ? 'neg' : ''}">${rp(n)}</b>`;
  const sub = k => `<button class="srow sub" data-act="adjust" data-w="${k}"><span class="m">${dot(WCOL[k])}${WAL[k]}</span>${amt(b[k])}</button>`;
  return `
  <section class="hero">
    <div class="herotop"><h1>Uangku</h1><span>${HARI[now.getDay()]}, ${fdate(today())}</span></div>
    <div class="lbl">${st.sisa < 0 ? 'Lewat dari jatah' : 'Sisa jatah sampai gajian'}</div>
    <div class="big" style="--n:${rp(st.sisa).length}">${rp(st.sisa)}</div>
    <div class="pace"><div class="bar ${pct >= 100 ? 'over' : pct >= 80 ? 'warn' : ''}"><i style="width:${Math.min(100, pct)}%"></i></div><span class="tick" style="left:${mark}%"></span></div>
    <div class="row"><span>Terpakai <b>${rpS(st.spent)}</b></span><span>dari ${rp(st.budget)}</span></div>
    <div class="paceline"><i></i><span>Hari ke-${dayNo} dari ${total}${pace}</span></div>
    <div class="perday"><span>Aman dipakai per hari<small>${dl} hari lagi ke gajian (${fdate(np)})</small></span><b>${rp(perDay)}</b></div>
    ${follow() ? '<div class="note">Sisa jatah sama dengan uang Cash + Bank kamu sekarang.</div>' : ''}
    ${!follow() && st.fromTab ? `<div class="note">Termasuk ambil dari tabungan ${rp(st.fromTab)} periode ini.</div>` : ''}
    ${!follow() && st.back ? `<div class="note">Termasuk uang masuk yang menambah jatah ${rp(st.back)}.</div>` : ''}
  </section>
  <div class="btns">
    <button class="btn ghost grow" data-act="add" data-t="in">${ic('plus')}Pemasukan</button>
    <button class="btn primary grow" data-act="add" data-t="out">${ic('minus')}Pengeluaran</button>
    <button class="btn ghost sq" data-act="add" data-t="move" aria-label="Pindah uang">${ic('swap')}</button>
  </div>
  ${alerts}
  <section class="card saldo" aria-label="Saldo. Ketuk untuk menyesuaikan">
    <button class="srow" data-act="adjust" data-w="cash">${tile('cash', WCOL.cash)}<span class="m">Cash</span>${amt(b.cash)}</button>
    <hr>
    <button class="srow" data-act="adjust" data-w="bank" data-from="rek">${tile('bank', WCOL.bank)}<span class="m">Rekening<small>Total di m-banking</small></span>${amt(b.bank + b.tab)}</button>
    <div class="match"><span>${matchText()}</span><button class="btn sm ghost" data-act="adjust" data-w="bank" aria-label="Cocokkan saldo dengan m-banking">Cocokkan</button></div>
    ${sub('bank')}${sub('tab')}
  </section>
  <section class="card"><h2>Terbaru <button data-act="go" data-p="stats">Lihat semua</button></h2>
    ${recent.length ? recent.map(txRow).join('') : '<div class="empty">Belum ada catatan. Tekan Pengeluaran atau Pemasukan.</div>'}
  </section>`;
}

function matchText() {
  const d = S.settings.lastMatch;
  if (!d) return 'Belum dicocokkan dengan m-banking';
  const n = diffDays(d, today());
  return `Dicocokkan ${n <= 0 ? 'hari ini' : n === 1 ? 'kemarin' : n + ' hari lalu'}`;
}
function donut(items, total) {
  const R = 52, C = 2 * Math.PI * R; let off = 0;
  const segs = items.map(it => {
    const len = it.v / total * C;
    const s = `<circle class="seg-a" style="--c:${it.color}" r="${R}" cx="64" cy="64" fill="none" stroke-width="16" stroke-dasharray="${Math.max(0.5, len - 1.5)} ${C}" stroke-dashoffset="${-off}"/>`;
    off += len; return s;
  }).join('');
  return `<svg viewBox="0 0 128 128" class="donut" aria-hidden="true"><g transform="rotate(-90 64 64)"><circle class="track" r="${R}" cx="64" cy="64" fill="none" stroke-width="16"/>${segs}</g></svg>`;
}
function vStats() {
  if (statsIdx === null || statsIdx > curIdx()) statsIdx = curIdx();
  const st = pstats(statsIdx), r = st.r;
  const items = Object.entries(st.byCat).map(([id, v]) => ({ id, v, ...catOf('out', id) })).sort((a, b) => b.v - a.v);
  const budgeted = S.cats.out.filter(c => c.budget && !st.byCat[c.id]).map(c => ({ id: c.id, v: 0, ...c }));
  const rows = items.concat(budgeted).map(it => {
    const bud = catOf('out', it.id).budget;
    const p = bud ? it.v / bud * 100 : (st.spent ? it.v / st.spent * 100 : 0);
    return `<div class="crow"><div class="t">${dot(it.color)}<span>${esc(it.name)}</span><b>${rp(it.v)}</b></div>
      <div class="bar ${bud && p >= 100 ? 'over' : bud && p >= 80 ? 'warn' : ''}"><i style="width:${Math.min(100, p)}%${bud ? '' : ';--c:' + it.color}"></i></div>
      <div class="sub">${bud ? `${Math.round(p)}% dari jatah ${rp(bud)}` : `${Math.round(p)}% dari total pengeluaran`}</div></div>`;
  }).join('');
  const first = Math.max(0, curIdx() - 5);
  const trendIdx = []; for (let i = first; i <= curIdx(); i++) trendIdx.push(i);
  const tstats = trendIdx.map(i => pstats(i));
  const maxV = Math.max(1, ...tstats.map(s => Math.max(s.spent, s.budget)));
  const trend = tstats.map((s, k) => `<button class="tcol ${trendIdx[k] === statsIdx ? 'cur' : ''}" data-act="setStats" data-i="${trendIdx[k]}">
    <span class="tv">${rpS(s.spent).replace('Rp', '')}</span><span class="tb ${s.spent > s.budget ? 'over' : ''}" style="height:${s.spent / maxV * 100}%"></span><small>${fdate(s.r.start).replace(/ \d{4}$/, '')}</small></button>`).join('');
  const nonInit = st.L.filter(t => t.cat !== '_init');
  return `
  <div class="top"><h1>Ke mana uangku?</h1></div>
  <div class="persel"><button class="icbtn" data-act="statsPrev" ${statsIdx <= 0 ? 'disabled' : ''} aria-label="Periode sebelumnya">${ic('back')}</button>
    <b>${fdate(r.start)} – ${r.end ? fdate(r.end) : 'sekarang'}</b>
    <button class="icbtn" data-act="statsNext" ${statsIdx >= curIdx() ? 'disabled' : ''} aria-label="Periode berikutnya">${ic('next')}</button></div>
  <section class="card flow" aria-label="Uang keluar dan masuk">
    <div><small>Pengeluaran</small><b>${rp(st.spent)}</b></div>
    <div><small>Pemasukan</small><b class="in">${rp(st.income)}</b></div>
    <div class="s"><small>Masuk tabungan</small><b>${rp(st.toTab)}</b></div>
    <div class="s"><small>Ambil tabungan</small><b>${rp(st.fromTab + st.tabSpent)}</b></div>
  </section>
  <section class="card"><h2>Per kategori</h2>
    ${items.length ? `<div class="donutwrap">${donut(items, st.spent)}<div class="donutc"><small>Total</small><b>${rpS(st.spent)}</b><small>jatah ${rpS(st.budget)}</small></div></div>` : ''}
    ${rows || '<div class="empty">Belum ada pengeluaran di periode ini.</div>'}
  </section>
  ${tstats.length > 1 ? `<section class="card"><h2>Pengeluaran per periode</h2><div class="trend">${trend}</div></section>` : ''}
  <section class="card"><h2>Riwayat</h2>${groupedList(nonInit, 'Belum ada catatan di periode ini.')}</section>`;
}

function vTab() {
  const b = balances(), g = S.goal;
  let goal = '';
  if (g && g.name) {
    let body = '';
    if (g.target) {
      const pct = Math.min(100, Math.max(0, b.tab / g.target * 100)), rem = Math.max(0, g.target - b.tab);
      body = `<div class="bar"><i style="width:${pct}%"></i></div><div class="row"><span>${Math.floor(pct)}% · kurang ${rp(rem)}</span><span>target ${rpS(g.target)}</span></div>`;
      if (g.deadline && rem > 0) {
        const [y, m] = g.deadline.split('-').map(Number), n = new Date();
        const months = (y * 12 + m) - (n.getFullYear() * 12 + n.getMonth() + 1);
        body += months > 0 ? `<div class="perday"><span>Perlu nabung per bulan<small>sampai ${BLN_L[m - 1]} ${y} (${months} bulan)</small></span><b>${rp(rem / months)}</b></div>`
          : `<div class="note">Tenggat ${BLN_L[m - 1]} ${y} sudah lewat. Ubah tenggatnya kalau perlu.</div>`;
      } else if (rem <= 0) body += `<div class="note done">Target tercapai!</div>`;
    } else body = `<div class="note">Belum ada nominal target. Isi kalau sudah tahu perkiraan biayanya.</div>`;
    goal = `<section class="card"><h2>Target tabungan <button data-act="goalSheet">Ubah</button></h2>
      <div class="gt">${esc(g.name)}</div>${body}</section>`;
  } else goal = `<section class="card"><h2>Target tabungan</h2><div class="empty">Belum ada target.</div><button class="btn ghost full" data-act="goalSheet">${ic('target')}Buat target</button></section>`;
  const st = pstats(curIdx());
  const L = S.tx.filter(t => t.w === 'tab' || t.to === 'tab');
  return `
  <div class="top"><h1>Celengan</h1></div>
  <section class="card total"><div class="lbl">Total tabungan</div><div class="big ${b.tab < 0 ? 'neg' : ''}" style="--n:${rp(b.tab).length}">${rp(b.tab)}</div>
    <div class="row"><span>Periode ini masuk ${rpS(st.toTab)}</span><span>diambil ${rpS(st.fromTab + st.tabSpent)}</span></div>
    <div class="note">Fisiknya ada di rekening bank yang sama. Ingat: aplikasi cuma memisahkan angkanya.</div></section>
  <div class="btns"><button class="btn primary grow" data-act="tabMove" data-dir="in">${ic('plus')}Nabung</button><button class="btn ghost grow" data-act="tabMove" data-dir="out">${ic('minus')}Ambil</button></div>
  ${goal}
  <section class="card"><h2>Riwayat tabungan</h2>${groupedList(L.filter(t => t.cat !== '_init'), 'Belum ada.')}</section>`;
}

function vSet() {
  const st = pstats(curIdx());
  const li = (act, icon, title, sub, val, extra = '') => `<button class="li" data-act="${act}" ${extra}>${tile(icon)}<span class="m"><b>${title}</b>${sub ? `<small>${sub}</small>` : ''}</span>${val ? `<span class="val">${val}</span>` : ''}</button>`;
  const sw = (act, icon, title, sub, on) => `<button class="li" data-act="${act}" role="switch" aria-checked="${on}">${tile(icon)}<span class="m"><b>${title}</b><small>${sub}</small></span><span class="switch ${on ? 'on' : ''}"></span></button>`;
  const theme = S.settings.theme || 'auto';
  const th = (k, l) => `<button class="${theme === k ? 'on' : ''}" data-act="setTheme" data-k="${k}" aria-pressed="${theme === k}">${l}</button>`;
  return `
  <div class="top"><h1>Atur</h1></div>
  <h2 class="sec" style="margin-top:0">Jatah</h2>
  <div class="list">
    ${sw('toggleFollow', 'cash', 'Sisa jatah ikut uang Cash + Bank', 'Matikan kalau mau batas belanja tetap', follow())}
    ${follow() ? li('jatahSheet', 'wallet', 'Jatah tiap gajian', 'Kelebihannya masuk tabungan saat gajian', rp(st.r.jatah)) : li('jatahSheet', 'wallet', 'Jatah periode ini', `Mulai ${fdate(st.r.start)}`, rp(st.r.jatah))}
    ${li('paydaySheet', 'cal', 'Tanggal gajian', 'Untuk hitung sisa hari', S.settings.payday ? 'Tgl ' + S.settings.payday : 'Akhir bulan')}
    ${li('catSheet', 'chart', 'Kategori & jatah per kategori', 'Opsional: batasi per kategori', '', 'data-t="out"')}
    ${li('catSheet', 'briefcase', 'Kategori pemasukan', '', '', 'data-t="in"')}
    ${li('recSheet', 'repeat', 'Tagihan rutin', 'Kos, cicilan, langganan', S.recurring.length ? S.recurring.length + ' aktif' : '')}
    ${li('newPeriod', 'trend', 'Mulai periode baru sekarang', 'Biasanya otomatis saat catat Gaji')}
    ${S.periods.length > 1 ? li('undoPeriod', 'back', 'Batalkan periode terakhir', `Kalau salah mulai periode (${fdate(st.r.start)})`) : ''}
  </div>
  <h2 class="sec">Tampilan</h2>
  <div class="list">
    <div class="li col"><span class="m"><b>Mode warna</b><small>Otomatis mengikuti pengaturan HP</small></span><div class="themes" role="group" aria-label="Mode warna">${th('auto', 'Otomatis')}${th('light', 'Terang')}${th('dark', 'Gelap')}</div></div>
    ${sw('toggleGlass', 'phone', 'Efek kaca di menu bawah', 'Matikan kalau HP terasa lambat', !!S.settings.glass)}
  </div>
  <h2 class="sec">Saldo</h2>
  <div class="list">
    ${li('adjust', 'cash', 'Sesuaikan saldo Cash', 'Kalau beda dengan uang asli', '', 'data-w="cash"')}
    ${li('adjust', 'bank', 'Sesuaikan saldo Bank', '', '', 'data-w="bank"')}
    ${li('adjust', 'piggy', 'Sesuaikan saldo Tabungan', '', '', 'data-w="tab"')}
  </div>
  <h2 class="sec">Data</h2>
  <div class="list">
    ${li('backupSheet', 'download', 'Backup data', S.settings.lastBackup ? 'Terakhir ' + fdate(S.settings.lastBackup, true) : 'Belum pernah')}
    ${li('restore', 'upload', 'Pulihkan dari file backup', 'Untuk pindah HP')}
    <button class="li red" data-act="reset">${tile('trash')}<span class="m"><b>Hapus semua data</b></span></button>
  </div>
  <p class="hint center" style="margin-top:20px">Uangku versi ${APP_VERSION} · data tersimpan hanya di perangkat ini</p>
  <input type="file" id="restoreIn" accept="application/json,.json" hidden>`;
}

function renderNav() {
  const b = (p, icon, label) => `<button class="navb ${page === p ? 'on' : ''}" data-act="go" data-p="${p}" ${page === p ? 'aria-current="page"' : ''}>${ic(icon)}<span>${label}</span></button>`;
  $('#nav').innerHTML = b('home', 'home', 'Beranda') + b('stats', 'chart', 'Ringkasan') +
    `<button class="navb add" data-act="add" data-t="out" data-from="nav" aria-label="Catat pengeluaran">${ic('plus')}</button>` + b('tab', 'piggy', 'Tabungan') + b('set', 'gear', 'Atur');
}
const sysDark = matchMedia('(prefers-color-scheme: dark)');
function applyTheme() {
  const t = S.settings.theme || 'auto', dark = t === 'dark' || (t === 'auto' && sysDark.matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  $('meta[name=theme-color]').content = dark ? '#1c429f' : '#1f4fc4';
}
sysDark.addEventListener('change', applyTheme);
function render() {
  applyTheme();
  document.body.classList.toggle('noglass', !S.settings.glass);
  document.body.classList.toggle('nonav', !S.setup);
  $('#app').innerHTML = !S.setup ? vSetup() : page === 'stats' ? vStats() : page === 'tab' ? vTab() : page === 'set' ? vSet() : vHome();
  if (S.setup) renderNav();
}

/* ---------- catat transaksi ---------- */
function openAdd(t, edit) {
  if (edit) draft = { ...edit };
  else draft = { t, cat: null, w: t === 'in' ? 'bank' : S.settings.lastWallet || 'cash', to: null, amt: 0, note: '', d: today() };
  edit ? stepAmount() : stepCat();
}
function stepCat() {
  const tab = (t, l) => `<button class="${draft.t === t ? 'on' : ''}" data-act="setType" data-t="${t}" aria-pressed="${draft.t === t}">${l}</button>`;
  let body;
  if (draft.t === 'move') {
    body = `<div class="movegrid">${MOVES.map((m, i) => `<button class="cat" data-act="pickMove" data-i="${i}">${tile(m.ico, WCOL[m.to])}<span>${m.name}<small>${WAL[m.w]} → ${WAL[m.to]}</small></span></button>`).join('')}</div>`;
  } else {
    body = `<div class="catgrid">${S.cats[draft.t].map(c => `<button class="cat" data-act="pickCat" data-id="${c.id}">${tile(c.icon, c.color)}${esc(c.name)}</button>`).join('')}</div>`;
  }
  openSheet(`<div class="tabs" role="group" aria-label="Jenis catatan">${tab('out', 'Pengeluaran')}${tab('in', 'Pemasukan')}${tab('move', 'Pindah')}</div>${body}`);
}
function quickAmounts() {
  const base = draft.t === 'out' ? [10000, 20000, 50000, 100000] : draft.t === 'in' ? [50000, 100000, 500000, 1000000] : [50000, 100000, 200000, 500000];
  const cnt = {};
  for (const t of S.tx) if (t.t === draft.t && (draft.t === 'move' ? t.w === draft.w && t.to === draft.to && !t.sys : t.cat === draft.cat)) cnt[t.amt] = (cnt[t.amt] || 0) + 1;
  const fav = Object.entries(cnt).filter(([a, n]) => n >= 2 && !base.includes(+a)).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([a]) => +a);
  return { fav, base };
}
function stepAmount() {
  let head;
  if (draft.t === 'move') {
    const m = MOVES.find(m => m.w === draft.w && m.to === draft.to) || { name: 'Pindah uang', ico: 'swap' };
    head = `${tile(m.ico)}<b>${m.name} · ${WAL[draft.w]} → ${WAL[draft.to]}</b>`;
  } else {
    const c = catOf(draft.t, draft.cat);
    head = `${tile(c.icon, c.color)}<b>${esc(c.name)}</b>`;
  }
  const { fav, base } = quickAmounts();
  const seg = draft.t === 'move' ? '' : `<div class="seg" role="group" aria-label="Dompet">${['cash', 'bank', 'tab'].map(w => `<button class="${draft.w === w ? 'on' : ''}" data-act="setW" data-w="${w}" aria-pressed="${draft.w === w}">${dot(WCOL[w])}${WAL[w]}</button>`).join('')}</div>`;
  const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '000', '0', 'del'].map(k => `<button class="key ${k === 'del' || k === '000' ? 'fn' : ''}" data-act="key" data-k="${k}" aria-label="${k === 'del' ? 'Hapus angka' : k}">${k === 'del' ? ic('back') : k}</button>`).join('');
  openSheet(`
    <div class="sh-head">${draft.id ? '' : `<button class="icbtn" data-act="toCat" aria-label="Kembali ke kategori">${ic('back')}</button>`}
      <button class="catpick" data-act="toCat" data-from="head">${head}</button></div>
    ${seg}
    ${draft.t === 'out' && draft.w === 'tab' ? '<p class="hint center">Dibayar langsung dari tabungan, tidak mengurangi jatah.</p>' : ''}
    ${!follow() && canJatah(draft) ? `<button class="li jsw" data-act="toggleJ" role="switch" aria-checked="${!!draft.j}"><span class="m"><b>Tambahkan ke jatah</b><small>Nyalakan untuk uang yang balik, misalnya pinjaman dibayar</small></span><span class="switch ${draft.j ? 'on' : ''}"></span></button>` : ''}
    <div class="amt"><span class="rp">Rp</span><span id="amtV" aria-live="polite">${draft.amt.toLocaleString('id-ID')}</span></div>
    <div class="chips">${fav.map(a => `<button class="chip fav" data-act="setAmt" data-a="${a}">${rpS(a)}</button>`).join('')}${base.map(a => `<button class="chip" data-act="setAmt" data-a="${a}">${rpS(a)}</button>`).join('')}</div>
    <div class="meta"><label class="chip2">${ic('cal')}<span id="dateL">${dayLabel(draft.d)}</span><input type="date" id="dateIn" value="${draft.d}" max="${today()}" aria-label="Tanggal"></label>
      <button class="chip2" data-act="toggleNote">${ic('note')}<span>${draft.note ? 'Catatan ✓' : 'Catatan'}</span></button></div>
    <input class="field" id="noteIn" aria-label="Catatan" placeholder="Catatan (opsional)" maxlength="60" value="${esc(draft.note)}" style="${draft.note ? '' : 'display:none'}">
    <div class="keypad">${keys}</div>
    <div class="rowb" style="margin-top:0">${draft.id ? `<button class="btn ghost sq del" data-act="delTx" aria-label="Hapus catatan">${ic('trash')}</button>` : ''}
      <button class="btn primary grow" id="saveBtn" data-act="saveTx" ${draft.amt ? '' : 'disabled'}>Simpan</button></div>`);
}
function updAmt() { $('#amtV').textContent = draft.amt.toLocaleString('id-ID'); $('#saveBtn').disabled = !draft.amt; }

function warnSnap() {
  const st = pstats(curIdx()), cats = {};
  for (const c of S.cats.out) if (c.budget) cats[c.id] = (st.byCat[c.id] || 0) / c.budget;
  return { tot: st.budget ? st.spent / st.budget : 0, cats };
}
function warnMsg(a) {
  const b = warnSnap(), msgs = [];
  if (a.tot < 1 && b.tot >= 1) msgs.push('Jatah periode ini habis');
  else if (a.tot < .8 && b.tot >= .8) msgs.push('Jatah sudah terpakai 80%');
  for (const id in b.cats) {
    const x = a.cats[id] || 0, y = b.cats[id], n = catOf('out', id).name;
    if (x < 1 && y >= 1) msgs.push(`Jatah ${n} habis`); else if (x < .8 && y >= .8) msgs.push(`Jatah ${n} terpakai 80%`);
  }
  return msgs.join(' · ');
}
function commitTx(skipConfirm) {
  if (!draft.amt) return;
  const isNew = !draft.id;
  if (draft.t === 'move' && draft.w === 'tab' && !skipConfirm && isNew) {
    ask('Ambil dari tabungan?', `${rp(draft.amt)} dipindah ke ${WAL[draft.to]}. Jatah periode ini ikut bertambah, dan tercatat sebagai ambil tabungan.`, 'Ya, ambil', () => commitTx(true));
    return;
  }
  if (S.periods.length && draft.d < S.periods[0].start) { toast('Tanggal sebelum mulai pakai aplikasi', 'warn'); return; }
  const before = warnSnap();
  const rec = { id: draft.id || uid(), ts: draft.ts || Date.now(), t: draft.t, amt: draft.amt, cat: draft.t === 'move' ? null : draft.cat, w: draft.w, to: draft.t === 'move' ? draft.to : null, note: draft.note.trim(), d: draft.d };
  if (draft.sys) rec.sys = draft.sys;
  if (draft.j && canJatah(rec)) rec.j = true;
  if (isNew) S.tx.push(rec); else S.tx[S.tx.findIndex(t => t.id === rec.id)] = rec;
  if (rec.t === 'out' && rec.w !== 'tab') S.settings.lastWallet = rec.w;
  save();
  const bal = balances();
  if (isNew && rec.t === 'in' && rec.cat === 'gaji' && rec.d >= S.periods.at(-1).start) { render(); periodSheet(rec.d, true, rec.ts); return; }
  closeSheet(); render();
  const w = warnMsg(before);
  if (w) toast(w, 'warn');
  else if (bal[rec.w] < 0) toast(`Saldo ${WAL[rec.w]} jadi minus. Cek lagi atau sesuaikan saldo.`, 'warn');
  else toast((isNew ? 'Tersimpan' : 'Diperbarui') + ((follow() ? canJatah(rec) : rec.j) ? `. Jatah +${rp(rec.amt)}` : ''));
}

/* ---------- periode ---------- */
function periodSheet(start, fromGaji, ts) {
  const last = S.periods.at(-1), st = pstats(curIdx());
  openSheet(`
    <div class="sh-title">${fromGaji ? 'Gaji masuk! Mulai periode baru?' : 'Mulai periode baru'}</div>
    <div class="sh-sub">Periode lalu (${fdate(st.r.start)} – ${fdate(start)}): terpakai ${rp(st.spent)}, ${st.sisa >= 0 ? 'sisa jatah ' + rp(st.sisa) : 'lewat ' + rp(-st.sisa)}.</div>
    <label class="fl" for="pJatah">Jatah untuk periode baru</label>${moneyInput('pJatah', last.jatah)}
    <div class="sumbox" id="pSum"></div>
    <label class="check"><input type="checkbox" id="pSweep" checked> Pindahkan kelebihan ke Tabungan</label>
    <div class="rowb"><button class="btn ghost grow" data-act="closeSheet">Nanti saja</button><button class="btn primary grow" data-act="startPeriod" data-d="${start}" data-ts="${ts || Date.now()}">Mulai</button></div>`);
  updPeriodSum();
}
function sweepCalc(jat) { const b = balances(), harian = b.cash + b.bank; return { harian, sweep: Math.max(0, Math.min(b.bank, harian - jat)) }; }
function updPeriodSum() {
  const jat = num($('#pJatah').value), { harian, sweep } = sweepCalc(jat);
  $('#pSum').innerHTML = `<div><span>Uang harian sekarang (Cash + Bank)</span><b>${rp(harian)}</b></div><div><span>Jatah periode baru</span><b>${rp(jat)}</b></div>
    <div><span>Kelebihan → Tabungan</span><b style="color:var(--ok)">${rp(sweep)}</b></div>${harian < jat ? '<div style="color:var(--warn)">Uang harian kurang dari jatah, tidak ada yang dipindah.</div>' : ''}`;
}
function startPeriod(start, ts) {
  const jat = num($('#pJatah').value);
  if (!jat) { toast('Isi jatah dulu', 'warn'); return; }
  const { sweep } = sweepCalc(jat), last = S.periods.at(-1);
  if (start < last.start) start = today();
  if (last.start === start && (last.ts || 0) >= ts) last.jatah = jat; else S.periods.push({ start, jatah: jat, ts });
  if (sweep > 0 && $('#pSweep').checked) S.tx.push({ id: uid(), t: 'move', w: 'bank', to: 'tab', amt: sweep, d: start, sys: 'sweep', ts: ts + 1, note: 'Kelebihan uang harian', cat: null });
  save(); closeSheet(); page = 'home'; statsIdx = null; render();
  toast(sweep > 0 ? `Periode baru dimulai. ${rp(sweep)} masuk tabungan` : 'Periode baru dimulai');
}

/* ---------- sheet pengaturan ---------- */
function catListSheet(t) {
  openSheet(`<div class="sh-title">${t === 'out' ? 'Kategori pengeluaran' : 'Kategori pemasukan'}</div>
    <div class="sh-sub">${t === 'out' ? 'Ketuk untuk ubah nama, ikon, atau jatah per kategori. Jatah per kategori opsional: kosongkan kalau tidak perlu.' : 'Kategori Gaji dipakai untuk memulai periode baru.'}</div>
    <div class="list">${S.cats[t].map(c => `<button class="li" data-act="catEdit" data-t="${t}" data-id="${c.id}">${tile(c.icon, c.color)}<span class="m"><b>${esc(c.name)}</b></span>${c.budget ? `<span class="val">${rpS(c.budget)}</span>` : ''}</button>`).join('')}</div>
    <div class="rowb"><button class="btn ghost grow" data-act="catEdit" data-t="${t}" data-id="">${ic('plus')}Tambah kategori</button></div>`);
}
let catDraft = null;
function catEditSheet(t, id) {
  const c = id ? S.cats[t].find(c => c.id === id) : { id: '', name: '', icon: 'dots', color: PAL[S.cats[t].length % PAL.length], budget: null };
  catDraft = { t, ...c };
  openSheet(`<div class="sh-head"><button class="icbtn" data-act="catSheet" data-t="${t}" aria-label="Kembali">${ic('back')}</button><div class="sh-title">${id ? 'Ubah kategori' : 'Kategori baru'}</div></div>
    <label class="fl" for="cName">Nama</label><input class="field" id="cName" maxlength="28" value="${esc(c.name)}" placeholder="contoh: Seserahan">
    <div class="fl" id="cIconL">Ikon</div><div class="catgrid icons" id="cIcons" role="group" aria-labelledby="cIconL">${ICON_CHOICES.map(k => `<button class="cat" data-act="cIcon" data-k="${k}" aria-label="${ICON_NAMES[k]}" aria-pressed="${k === c.icon}">${tile(k, c.color, k === c.icon ? 'sel' : '')}</button>`).join('')}</div>
    ${t === 'out' ? `<label class="fl" for="cBudget">Jatah per periode <small>(opsional)</small></label>${moneyInput('cBudget', c.budget, 'Kosongkan = tanpa batas')}` : ''}
    <div class="rowb">${id && id !== 'gaji' ? `<button class="btn ghost sq del" data-act="catDel" aria-label="Hapus kategori">${ic('trash')}</button>` : ''}<button class="btn primary grow" data-act="catSave">Simpan</button></div>`);
}
function recSheet() {
  openSheet(`<div class="sh-title">Tagihan rutin</div><div class="sh-sub">Muncul di Beranda saat tanggalnya tiba. Tinggal ketuk Catat.</div>
    ${S.recurring.length ? `<div class="list">${S.recurring.map(r => { const c = catOf('out', r.cat); return `<div class="li">${tile(c.icon, c.color)}<span class="m"><b>${esc(r.name)}</b><small>Tgl ${r.day} · ${WAL[r.w]} · ${rp(r.amt)}</small></span><button class="icbtn" data-act="recDel" data-id="${r.id}" aria-label="Hapus ${esc(r.name)}">${ic('trash')}</button></div>`; }).join('')}</div>` : '<div class="empty">Belum ada.</div>'}
    <h2 class="sec">Tambah baru</h2>
    <label class="fl" for="rName">Nama</label><input class="field" id="rName" maxlength="28" placeholder="contoh: Bayar kos">
    <label class="fl" for="rCat">Kategori</label><select class="field" id="rCat">${S.cats.out.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join('')}</select>
    <label class="fl" for="rAmt">Nominal</label>${moneyInput('rAmt')}
    <div class="two"><div><label class="fl" for="rDay">Tanggal</label><select class="field" id="rDay">${Array.from({ length: 31 }, (_, i) => `<option>${i + 1}</option>`).join('')}</select></div>
    <div><label class="fl" for="rW">Dari</label><select class="field" id="rW"><option value="bank">Bank</option><option value="cash">Cash</option></select></div></div>
    <div class="rowb"><button class="btn primary grow" data-act="recAdd">Tambah</button></div>`);
}
const ADJ = {
  cash: { title: 'Cocokkan uang tunai', label: 'Uang tunai di dompet sekarang', sub: b => `Di aplikasi: <b>${rp(b.cash)}</b>. Hitung uang di dompetmu lalu isi di bawah. Selisihnya dicatat sebagai "Tidak tercatat" dan ikut dihitung ke jatah.`, cur: b => b.cash },
  bank: { title: 'Cocokkan dengan m-banking', label: 'Saldo rekening di m-banking sekarang', sub: b => `Di aplikasi: Bank ${rp(b.bank)} + Tabungan ${rp(b.tab)} = <b>${rp(b.bank + b.tab)}</b>. Isi saldo yang tertulis di m-banking. Bagian tabungan tidak berubah, selisihnya masuk ke Bank sebagai "Tidak tercatat" dan ikut dihitung ke jatah. Kalau selisihnya karena gaji, catat lewat Pemasukan → Gaji.`, cur: b => b.bank + b.tab },
  tab: { title: 'Ubah bagian tabungan', label: 'Bagian rekening yang dianggap tabungan', sub: b => `Total rekening tetap ${rp(b.bank + b.tab)}. Di sini kamu cuma mengubah berapa bagiannya yang dihitung sebagai tabungan; sisanya jadi uang Bank. ${follow() ? 'Sisa jatah ikut berubah karena uang Bank berubah.' : 'Tidak mengubah jatah.'}`, cur: b => b.tab },
};
function adjustSheet(w) {
  const b = balances(), a = ADJ[w];
  openSheet(`<div class="sh-title">${a.title}</div>
    <div class="sh-sub">${a.sub(b)}</div>
    <label class="fl" for="adjV">${a.label}</label>${moneyInput('adjV', '', rp(a.cur(b)))}
    <div class="sumbox" id="adjSum" style="display:none"></div>
    <div class="rowb"><button class="btn ghost grow" data-act="closeSheet">Batal</button><button class="btn primary grow" data-act="adjSave" data-w="${w}">Simpan</button></div>`);
}
function backupSheet() {
  const canShare = !!(navigator.canShare && navigator.canShare({ files: [new File(['x'], 'x.json', { type: 'application/json' })] }));
  openSheet(`<div class="sh-title">Backup data</div><div class="sh-sub">File backup berisi semua catatanmu. Simpan di Google Drive / WhatsApp ke diri sendiri, jangan cuma di HP ini.</div>
    ${canShare ? `<button class="btn primary full" data-act="doBackup" data-mode="share">${ic('share')}Kirim ke Drive / WhatsApp / lainnya</button><div style="height:8px"></div>` : ''}
    <button class="btn ${canShare ? 'ghost' : 'primary'} full" data-act="doBackup" data-mode="file">${ic('download')}Simpan file ke HP</button>`);
}
async function doBackup(mode) {
  const name = `uangku-backup-${today()}.json`;
  const file = new File([JSON.stringify(S)], name, { type: 'application/json' });
  try {
    if (mode === 'share') await navigator.share({ files: [file], title: 'Backup Uangku' });
    else { const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }
    S.settings.lastBackup = today(); save(); closeSheet(); render(); toast('Backup dibuat');
  } catch (e) { if (e.name !== 'AbortError') toast('Gagal membuat backup', 'danger'); }
}
function goalSheet() {
  const g = S.goal || { name: '', target: null, deadline: null };
  openSheet(`<div class="sh-title">Target tabungan</div><div class="sh-sub">Nominal dan tenggat boleh dikosongkan dulu.</div>
    <label class="fl" for="gName">Nama target</label><input class="field" id="gName" maxlength="30" value="${esc(g.name)}" placeholder="contoh: Lamaran">
    <label class="fl" for="gTarget">Nominal target <small>(opsional)</small></label>${moneyInput('gTarget', g.target, 'Belum tahu? kosongkan')}
    <label class="fl" for="gDl">Tenggat <small>(opsional)</small></label><input class="field" type="month" id="gDl" value="${g.deadline || ''}">
    <div class="rowb">${S.goal ? `<button class="btn ghost sq del" data-act="goalDel" aria-label="Hapus target">${ic('trash')}</button>` : ''}<button class="btn primary grow" data-act="goalSave">Simpan</button></div>`);
}

/* ---------- aksi ---------- */
const A = {
  go: d => { page = d.p; if (d.p === 'stats') statsIdx = null; closeSheet(); render(); scrollTo(0, 0); },
  closeSheet: () => closeSheet(),
  dlgNo: () => closeDlg(),
  dlgYes: () => { const cb = dlgCb; closeDlg(); cb && cb(); },
  add: d => openAdd(d.t),
  setType: d => { draft.t = d.t; draft.cat = null; if (d.t === 'in') draft.w = 'bank'; stepCat(); },
  toCat: () => { if (draft.sys) return; stepCat(); },
  pickCat: d => { if (draft.cat !== d.id) draft.j = draft.t === 'in' && d.id === 'kembali'; draft.cat = d.id; stepAmount(); },
  pickMove: d => { const m = MOVES[+d.i]; draft.w = m.w; draft.to = m.to; stepAmount(); },
  toggleJ: () => { draft.j = !draft.j; stepAmount(); },
  setW: d => { draft.w = d.w; const a = draft.amt; stepAmount(); draft.amt = a; updAmt(); },
  key: d => {
    if (d.k === 'del') draft.amt = Math.floor(draft.amt / 10);
    else if (String(draft.amt).length < 12) draft.amt = d.k === '000' ? draft.amt * 1000 : draft.amt * 10 + +d.k;
    updAmt();
  },
  setAmt: d => { draft.amt = +d.a; updAmt(); },
  toggleNote: () => { const n = $('#noteIn'); n.style.display = ''; n.focus(); },
  saveTx: () => commitTx(),
  editTx: d => { const t = S.tx.find(t => t.id === d.id); if (t) openAdd(null, t); },
  delTx: () => ask('Hapus catatan ini?', `${rp(draft.amt)} akan dihapus dari catatan.`, 'Hapus', () => { S.tx = S.tx.filter(t => t.id !== draft.id); save(); closeSheet(); render(); toast('Dihapus'); }, true),
  payRec: d => {
    const r = S.recurring.find(r => r.id === d.id); if (!r) return;
    const before = warnSnap();
    S.tx.push({ id: uid(), ts: Date.now(), t: 'out', amt: r.amt, cat: r.cat, w: r.w, to: null, note: r.name, d: today() });
    S.recurDone[d.key] = 1; save(); render(); toast(warnMsg(before) || 'Tercatat', warnMsg(before) ? 'warn' : '');
  },
  skipRec: d => { S.recurDone[d.key] = 1; save(); render(); },
  statsPrev: () => { statsIdx = Math.max(0, statsIdx - 1); render(); },
  statsNext: () => { statsIdx = Math.min(curIdx(), statsIdx + 1); render(); },
  setStats: d => { statsIdx = +d.i; render(); },
  tabMove: d => { openAdd('move'); if (d.dir === 'in') { draft.w = 'bank'; draft.to = 'tab'; } else { draft.w = 'tab'; draft.to = 'bank'; } stepAmount(); },
  goalSheet: () => goalSheet(),
  goalSave: () => {
    const name = $('#gName').value.trim(); if (!name) { toast('Isi nama target', 'warn'); return; }
    S.goal = { name, target: num($('#gTarget').value) || null, deadline: $('#gDl').value || null }; save(); closeSheet(); render(); toast('Target disimpan');
  },
  goalDel: () => ask('Hapus target?', 'Saldo tabungan tidak berubah.', 'Hapus', () => { S.goal = null; save(); closeSheet(); render(); }, true),
  jatahSheet: () => {
    const p = S.periods.at(-1);
    openSheet(`<div class="sh-title">${follow() ? 'Jatah tiap gajian' : 'Jatah periode ini'}</div><div class="sh-sub">${follow() ? 'Dipakai saat gajian berikutnya: uang Cash + Bank di atas angka ini dipindah ke Tabungan. Sisa jatah sekarang tidak berubah.' : `Berlaku untuk periode mulai ${fdate(p.start)}. Periode berikutnya memakai angka ini sebagai awal.`}</div>
      <label class="fl" for="jV">Jatah</label>      ${moneyInput('jV', p.jatah)}<div class="rowb"><button class="btn primary grow" data-act="jatahSave">Simpan</button></div>`);
  },
  jatahSave: () => { const v = num($('#jV').value); if (!v) return toast('Isi jatah', 'warn'); S.periods.at(-1).jatah = v; save(); closeSheet(); render(); toast('Jatah diperbarui'); },
  paydaySheet: () => openSheet(`<div class="sh-title">Tanggal gajian</div><div class="sh-sub">Dipakai untuk menghitung sisa hari dan "aman dipakai per hari". Kalau tanggal gajian lebih dari jumlah hari di bulan itu, dipakai hari terakhir.</div>
      <label class="fl" for="pdV">Tanggal</label>      ${paydaySelect('pdV')}<div class="rowb"><button class="btn primary grow" data-act="paydaySave">Simpan</button></div>`),
  paydaySave: () => { S.settings.payday = +$('#pdV').value; save(); closeSheet(); render(); },
  newPeriod: () => periodSheet(today(), false, Date.now()),
  undoPeriod: () => {
    if (S.periods.length < 2) return;
    const p = S.periods.at(-1);
    const sw = S.tx.filter(t => t.sys === 'sweep' && t.d === p.start && (t.ts || 0) >= (p.ts || 0));
    const swAmt = sw.reduce((a, t) => a + t.amt, 0);
    ask('Batalkan periode terakhir?', `Periode mulai ${fdate(p.start)} digabung lagi ke periode sebelumnya.${swAmt ? ` Pemindahan ${rp(swAmt)} ke Tabungan juga dibatalkan.` : ''} Catatan Gaji tetap ada. Hapus atau ubah sendiri kalau itu juga salah.`, 'Batalkan periode', () => {
      S.periods.pop(); S.tx = S.tx.filter(t => !sw.includes(t)); save(); statsIdx = null; render(); toast('Periode dibatalkan');
    }, true);
  },
  startPeriod: d => startPeriod(d.d, +d.ts),
  catSheet: d => catListSheet(d.t),
  catEdit: d => catEditSheet(d.t, d.id),
  cIcon: d => { catDraft.icon = d.k; catDraft.name = $('#cName').value; const bud = $('#cBudget') ? $('#cBudget').value : ''; catEditSheet2(); if ($('#cBudget')) $('#cBudget').value = bud; },
  catSave: () => {
    const name = $('#cName').value.trim(); if (!name) return toast('Isi nama kategori', 'warn');
    const list = S.cats[catDraft.t];
    const c = { id: catDraft.id || 'c' + uid(), name, icon: catDraft.icon, color: catDraft.color, budget: $('#cBudget') ? (num($('#cBudget').value) || null) : null };
    const i = list.findIndex(x => x.id === c.id); if (i >= 0) list[i] = c; else list.splice(Math.max(0, list.length - 1), 0, c);
    save(); render(); catListSheet(catDraft.t); toast('Kategori disimpan');
  },
  catDel: () => {
    const used = S.tx.some(t => t.cat === catDraft.id);
    ask('Hapus kategori?', used ? 'Catatan lama tetap ada, tapi tampil sebagai "Kategori terhapus".' : 'Kategori ini belum pernah dipakai.', 'Hapus', () => { S.cats[catDraft.t] = S.cats[catDraft.t].filter(c => c.id !== catDraft.id); S.recurring = S.recurring.filter(r => r.cat !== catDraft.id); save(); render(); catListSheet(catDraft.t); }, true);
  },
  recSheet: () => recSheet(),
  recAdd: () => {
    const amt = num($('#rAmt').value), cat = $('#rCat').value;
    if (!amt) return toast('Isi nominal', 'warn');
    S.recurring.push({ id: uid(), name: $('#rName').value.trim() || catOf('out', cat).name, cat, amt, day: +$('#rDay').value, w: $('#rW').value });
    save(); render(); recSheet(); toast('Tagihan rutin ditambahkan');
  },
  recDel: d => { S.recurring = S.recurring.filter(r => r.id !== d.id); save(); render(); recSheet(); },
  adjust: d => adjustSheet(d.w),
  adjSave: d => {
    const el = $('#adjV'); if (!el.value.trim()) return toast('Isi saldo sebenarnya', 'warn');
    const b = balances(), real = num(el.value), diff = real - ADJ[d.w].cur(b);
    if (d.w === 'bank') S.settings.lastMatch = today();
    if (diff === 0) { save(); closeSheet(); render(); return toast('Sudah cocok'); }
    if (d.w === 'tab') {
      if (real > b.bank + b.tab) return toast('Lebih besar dari total rekening', 'warn');
      S.tx.push({ id: uid(), ts: Date.now(), t: 'move', amt: Math.abs(diff), w: diff > 0 ? 'bank' : 'tab', to: diff > 0 ? 'tab' : 'bank', cat: null, sys: 'realloc', note: '', d: today() });
    } else S.tx.push({ id: uid(), ts: Date.now(), t: diff < 0 ? 'out' : 'in', amt: Math.abs(diff), cat: '_adj', w: d.w, to: null, note: 'Penyesuaian saldo', d: today(), ...(diff > 0 ? { j: true } : {}) });
    save(); closeSheet(); render(); toast('Saldo disesuaikan');
  },
  toggleFollow: () => { S.settings.follow = !follow(); save(); render(); },
  toggleGlass: () => { S.settings.glass = !S.settings.glass; save(); render(); },
  setTheme: d => { S.settings.theme = d.k; save(); render(); },
  backupSheet: () => backupSheet(),
  doBackup: d => doBackup(d.mode),
  restore: () => $('#restoreIn').click(),
  reset: () => ask('Hapus semua data?', 'Semua catatan, kategori, dan pengaturan akan hilang dan tidak bisa dikembalikan. Backup dulu kalau ragu.', 'Hapus semua', () => {
    ask('Yakin?', 'Ini langkah terakhir.', 'Ya, hapus', () => { S = fresh(); save(); page = 'home'; render(); }, true);
  }, true),
  finishSetup: () => {
    const cash = num($('#suCash').value), rek = num($('#suRek').value), tab = num($('#suTab').value), jat = num($('#suJatah').value), used = num($('#suUsed').value);
    const bank = rek - tab, start = $('#suStart').value || today();
    if (tab > rek) return toast('Bagian tabungan tidak boleh lebih besar dari saldo rekening', 'warn');
    if (!jat) return toast('Isi batas belanja dulu', 'warn');
    if (start > today()) return toast('Tanggal gajian terakhir tidak boleh di masa depan', 'warn');
    S.settings.payday = +$('#suPay').value;
    S.periods = [{ start, jatah: jat, ts: 0 }];
    const mk = (w, amt) => amt && S.tx.push({ id: uid(), ts: Date.now(), t: 'in', amt, cat: '_init', w, to: null, note: '', d: start });
    mk('cash', cash); mk('bank', bank + used); mk('tab', tab);
    if (used) S.tx.push({ id: uid(), ts: Date.now() + 1, t: 'out', amt: used, cat: '_adj', w: 'bank', to: null, note: 'Pemakaian sebelum pakai aplikasi', d: start });
    S.setup = true; S.settings.ver = APP_VERSION; save(); render(); scrollTo(0, 0);
    if (navigator.storage && navigator.storage.persist) navigator.storage.persist();
    toast('Siap dipakai!');
  },
};
function catEditSheet2() {
  const t = catDraft.t;
  const keep = { ...catDraft };
  catEditSheet(t, keep.id);
  catDraft = keep;
  $('#cName').value = keep.name;
  document.querySelectorAll('#cIcons .cat').forEach(el => {
    const on = el.dataset.k === keep.icon;
    el.setAttribute('aria-pressed', on); el.firstElementChild.classList.toggle('sel', on);
  });
}

document.addEventListener('click', e => {
  const el = e.target.closest('[data-act]'); if (!el || el.disabled) return;
  const f = A[el.dataset.act]; if (!f) return;
  e.preventDefault();
  const ds = { ...el.dataset };
  if (!sheetOpen && !$('#dlg').classList.contains('on')) opener = ds;
  f(el.dataset, el); refocus(ds);
});
document.addEventListener('input', e => {
  const el = e.target;
  if (el.getAttribute('inputmode') === 'numeric') {
    const v = num(el.value); el.value = v ? 'Rp' + v.toLocaleString('id-ID') : '';
    if (el.id === 'pJatah') updPeriodSum();
    if (el.id && el.id.startsWith('su')) updSetupSum();
    if (el.id === 'adjV') {
      const w = $('[data-act=adjSave]').dataset.w, diff = v - ADJ[w].cur(balances()), box = $('#adjSum');
      box.style.display = el.value ? '' : 'none';
      const info = diff === 0 ? 'Sudah cocok' : w === 'tab' ? (diff > 0 ? 'Dipindah dari Bank ke Tabungan' : 'Dipindah dari Tabungan ke Bank') : diff < 0 ? 'Dicatat sebagai pengeluaran tidak tercatat, jatah berkurang' : 'Dicatat sebagai pemasukan tidak tercatat, jatah bertambah';
      box.innerHTML = `<div><span>Selisih</span><b style="color:${diff < 0 ? 'var(--danger)' : 'var(--ok)'}">${diff < 0 ? '−' : '+'}${rp(Math.abs(diff))}</b></div><div style="color:var(--muted)">${info}</div>`;
    }
  }
  if (el.id === 'noteIn' && draft) draft.note = el.value;
});
document.addEventListener('change', async e => {
  const el = e.target;
  if (el.id === 'dateIn' && draft) { draft.d = el.value || today(); $('#dateL').textContent = dayLabel(draft.d); }
  if (el.id === 'restoreIn' && el.files[0]) {
    try {
      const data = JSON.parse(await el.files[0].text());
      if (!data || !Array.isArray(data.tx) || !data.cats || !Array.isArray(data.periods)) throw new Error('format');
      ask('Pulihkan backup?', `Data di HP ini akan diganti dengan isi file (${data.tx.length} catatan).`, 'Pulihkan', () => { S = data; migrate(); save(); page = 'home'; render(); toast('Data dipulihkan'); });
    } catch (err) { toast('File bukan backup Uangku yang valid', 'danger'); }
    el.value = '';
  }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Enter' && e.target.id === 'noteIn') { e.preventDefault(); commitTx(); return; }
  const dlg = $('#dlg').classList.contains('on');
  if (e.key === 'Escape' && (dlg || sheetOpen)) { e.preventDefault(); dlg ? closeDlg() : closeSheet(); refocus(); return; }
  // Di laptop, nominal bisa diketik langsung.
  if (dlg || !sheetOpen || !$('#amtV') || e.target.matches('input,select') || e.ctrlKey || e.metaKey || e.altKey) return;
  if (/^\d$/.test(e.key)) A.key({ k: e.key });
  else if (e.key === 'Backspace') { e.preventDefault(); A.key({ k: 'del' }); }
});

render();
if (S.setup && S.settings.ver !== APP_VERSION) {
  if (S.settings.ver || S.tx.length) setTimeout(() => toast(`Aplikasi diperbarui ke versi ${APP_VERSION}`), 600);
  S.settings.ver = APP_VERSION; save();
}
if ('serviceWorker' in navigator && location.protocol !== 'file:') {
  // Saat versi baru aktif, muat ulang sekali supaya langsung pakai file terbaru.
  const hadCtrl = !!navigator.serviceWorker.controller; let reloaded = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (hadCtrl && !reloaded && !sheetOpen) { reloaded = true; location.reload(); } });
  navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then(r => {
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') r.update().catch(() => {}); });
  }).catch(() => {});
}
