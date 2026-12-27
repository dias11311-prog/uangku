/* Bot Telegram pengingat paket data. Panduan pasang: README.md di folder ini. */

const ZONA = 'Asia/Jakarta';
const JAM_PENGINGAT = 8;
const SEMBUNYIKAN_SETELAH = 7; // hari sejak habis, paket tidak lagi tampil di Info Status

const OPERATOR = {
  tsel: 'Telkomsel', telkomsel: 'Telkomsel', simpati: 'Telkomsel', byu: 'by.U', 'by.u': 'by.U',
  xl: 'XL', axis: 'Axis', tri: 'Tri', three: 'Tri', 3: 'Tri',
  indosat: 'Indosat', isat: 'Indosat', im3: 'Indosat', smartfren: 'Smartfren', sf: 'Smartfren'
};
const BULAN = ['jan', 'feb', 'mar', 'apr', 'mei', 'jun', 'jul', 'agu', 'sep', 'okt', 'nov', 'des'];

const TOMBOL = { kuota: '📊 Cek Kuota', status: '📱 Info Status', tambah: '➕ Tambah Paket' };
const MENU = {
  keyboard: [[TOMBOL.kuota, TOMBOL.status], [TOMBOL.tambah]], resize_keyboard: true, is_persistent: true
};

/* Server pihak ketiga tidak resmi, bukan milik XL. Nomor yang dicek dikirim ke sana. */
const API_KUOTA = 'https://api.khfy-store.com:8443/cek_kuota?msisdn=';
const PREFIKS = {
  XL: ['0817', '0818', '0819', '0859', '0877', '0878', '0879'], Axis: ['0831', '0832', '0833', '0838']
};
const MAKS_NOMOR = 6;
const WARNA = {
  Telkomsel: '🟥', 'by.U': '🟩', XL: '🟦', Axis: '🟪', Indosat: '🟨', Tri: '⬛', Smartfren: '🟧'
};
const PILIHAN_OPERATOR = ['Telkomsel', 'by.U', 'XL', 'Axis', 'Indosat', 'Tri', 'Smartfren'];
const PILIHAN_HARI = [1, 3, 7, 14, 28, 30];

const BANTUAN = [
  'Pencet tombol di bawah, atau ketik langsung kalau mau lengkap:',
  'tsel 25GB 28 hari 75rb',
  'xl modem 10GB sampai 20/1 50rb'
].join('\n');

/* Halaman pemasangan: buka URL aplikasi web, tempel token, selesai. */
function doGet() {
  const props = PropertiesService.getScriptProperties();
  if (props.getProperty('TOKEN')) return halaman('<p>Bot sudah terpasang. Halaman ini boleh ditutup.</p>');
  return halaman(formToken(''));
}

function formToken(pesan) {
  return (pesan ? '<p class="salah">' + aman(pesan) + '</p>' : '') +
    '<p>Tempel token dari @BotFather.</p>' +
    '<form method="post" target="_top" action="' + aman(ScriptApp.getService().getUrl()) + '">' +
    '<label for="t">Token bot</label><input id="t" name="token" required autocomplete="off">' +
    '<button>Pasang bot</button></form>';
}

function halaman(isi) {
  return HtmlService.createHtmlOutput('<style>body{font:17px/1.5 sans-serif;max-width:420px;margin:32px auto;padding:0 20px}' +
    'input,button,a.tombol{box-sizing:border-box;display:block;width:100%;padding:14px;margin:8px 0 16px;font:inherit;border-radius:8px}' +
    'input{border:1px solid #767676}button,a.tombol{background:#0b57d0;color:#fff;border:0;text-align:center;text-decoration:none}' +
    '.salah{color:#b3261e}</style><h1>Bot Paket</h1>' + isi)
    .setTitle('Bot Paket').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function aman(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function pasang(token) {
  const props = PropertiesService.getScriptProperties();
  if (props.getProperty('TOKEN')) return halaman('<p>Bot sudah terpasang.</p>');
  if (!/^\d+:[\w-]{30,}$/.test(token)) return halaman(formToken('Tokennya tidak lengkap. Salin lagi dari @BotFather.'));
  props.setProperty('TOKEN', token);
  try {
    const bot = telegram('getMe', {});
    ScriptApp.getProjectTriggers().forEach(t => {
      if (t.getHandlerFunction() === 'kirimPengingat') ScriptApp.deleteTrigger(t);
    });
    ScriptApp.newTrigger('kirimPengingat').timeBased().atHour(JAM_PENGINGAT).everyDays(1).inTimezone(ZONA).create();
    telegram('setMyCommands', { commands: [{ command: 'menu', description: 'Tampilkan tombol' }] });

    const kode = Utilities.getUuid().slice(0, 8);
    props.setProperty('KODE', kode);
    // Apps Script tidak bisa membaca header, jadi kunci webhook dititipkan di URL.
    const kunci = Utilities.getUuid();
    props.setProperty('KUNCI', kunci);
    const url = ScriptApp.getService().getUrl();
    telegram('setWebhook', {
      url: url + '?k=' + kunci, max_connections: 1, allowed_updates: ['message', 'callback_query']
    });
    if (!terbuka(url)) {
      props.deleteProperty('TOKEN');
      return halaman(formToken('Telegram belum bisa masuk ke skrip ini. Buka Terapkan > Kelola deployment > Edit, ' +
        'pilih Jalankan sebagai: Saya dan Akses: Siapa saja, lalu Terapkan dan coba lagi.'));
    }
    return halaman('<p>Berhasil. Pencet tombol ini, lalu pencet <b>Mulai</b> di Telegram.</p>' +
      '<a class="tombol" target="_top" href="https://t.me/' + aman(bot.username) + '?start=' + kode + '">Buka bot</a>');
  } catch (e) {
    props.deleteProperty('TOKEN');
    console.error(e.message);
    return halaman(formToken('Gagal: ' + e.message));
  }
}

/* Tanpa akses "Siapa saja", Google mengalihkan pengunjung tanpa login ke halaman masuk. */
function terbuka(url) {
  try {
    const r = UrlFetchApp.fetch(url, { followRedirects: false, muteHttpExceptions: true });
    const tujuan = String(r.getHeaders().Location || '');
    return ![401, 403].includes(r.getResponseCode()) && !tujuan.includes('accounts.google.com');
  } catch (e) {
    return true; // Pemeriksaan gagal bukan bukti aksesnya tertutup.
  }
}

/* Jalankan dari editor kalau bot tidak membalas. */
function periksaWebhook() {
  const w = telegram('getWebhookInfo', {});
  console.log('Terpasang: ' + (w.url ? 'ya' : 'tidak') + ', antrean: ' + w.pending_update_count +
    ', error terakhir: ' + (w.last_error_message || 'tidak ada'));
}

/* Dipanggil Telegram. Balasannya HtmlService karena ContentService memberi redirect 302 yang dianggap gagal. */
function doPost(e) {
  if (e && e.parameter && e.parameter.token) return pasang(e.parameter.token.trim());
  const selesai = HtmlService.createHtmlOutput('ok');
  const kunci = PropertiesService.getScriptProperties().getProperty('KUNCI');
  if (!kunci || !e || !e.parameter || e.parameter.k !== kunci) return selesai;
  const lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    prosesUpdate(JSON.parse(e.postData.contents));
  } catch (err) {
    console.error(err.message);
  } finally {
    lock.releaseLock();
  }
  return selesai;
}

function prosesUpdate(u) {
  // Telegram mengirim ulang update yang dianggap gagal; tanpa ini paket bisa tercatat dua kali.
  if (!sekali('u' + u.update_id)) return;
  const cb = u.callback_query;
  const pesan = cb ? cb.message : u.message;
  if (!pesan || pesan.chat.type !== 'private') return;
  const chatId = String(pesan.chat.id);
  const pemilik = PropertiesService.getScriptProperties().getProperty('CHAT_ID');
  try {
    if (cb) {
      if (chatId === pemilik) tanganiTombol(chatId, pesan.message_id, cb);
    } else if (pesan.text) {
      tanganiPesan(chatId, pesan.text.trim());
    }
  } catch (err) {
    console.error(err.message);
    if (chatId === pemilik) kirim(chatId, 'Gagal diproses. Lihat Info Status dulu sebelum mengulang.');
  }
}

function sekali(kunci) {
  const cache = CacheService.getScriptCache();
  if (cache.get(kunci)) return false;
  cache.put(kunci, '1', 21600);
  return true;
}

/* Trigger harian. */
function kirimPengingat() {
  const chatId = PropertiesService.getScriptProperties().getProperty('CHAT_ID');
  if (!chatId) return;
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    const kini = hariIni();
    const perlu = bacaPaket()
      .map(p => ({ p, sisa: selisihHari(kini, p.habis) }))
      .map(x => ({ p: x.p, sisa: x.sisa, tahap: tahapPengingat(x.sisa) }))
      .filter(x => x.tahap && x.tahap !== x.p.pengingat);
    if (!perlu.length) return;
    kirim(chatId, 'Pengingat paket\n\n' + perlu.map(x => barisPaket(x.p, x.sisa)).join('\n\n'));
    // Ditandai setelah terkirim: kalau Telegram gagal, besok dicoba lagi.
    perlu.forEach(x => tulisPaket(Object.assign({}, x.p, { pengingat: x.tahap })));
  } finally {
    lock.releaseLock();
  }
}

/* Hari H hanya diingatkan kalau pengingat H-1 belum sempat terkirim. */
function tahapPengingat(sisa) {
  if (sisa > 2 || sisa < 0) return '';
  return sisa === 2 ? 'H-2' : 'H-1';
}

function tanganiPesan(chatId, teks) {
  const props = PropertiesService.getScriptProperties();
  const pemilik = props.getProperty('CHAT_ID');

  if (!pemilik) {
    const [perintah, kode] = teks.toLowerCase().split(/\s+/);
    if (perintah !== '/start' || !kode || kode !== props.getProperty('KODE')) return;
    props.setProperty('CHAT_ID', chatId);
    props.deleteProperty('KODE');
    kirim(chatId, 'Terhubung. Bot ini sekarang hanya merespons akunmu.\n\n' + BANTUAN);
    return;
  }
  if (chatId !== pemilik) return;

  if (teks === TOMBOL.kuota) {
    const nomor = nomorTersimpan();
    kirim(chatId, (nomor.length ? 'Pencet nomornya, atau ketik nomor lain.' : 'Ketik nomor XL atau Axis kamu, contoh: 0817xxxxxxx') +
      '\n\nNomor dikirim ke server pihak ketiga (khfy-store), bukan server resmi XL.',
      nomor.length ? tombolNomor(nomor) : null);
  } else if (teks === TOMBOL.status) {
    const s = infoStatus();
    kirim(chatId, s.teks, s.tombol);
  } else if (teks === TOMBOL.tambah) {
    kirim(chatId, 'Operatornya apa?', baris2(PILIHAN_OPERATOR.map(o => ({ text: berwarna(o, o), callback_data: 'op:' + o }))));
  } else if (teks.startsWith('/')) {
    kirim(chatId, BANTUAN);
  } else if (/^\+?[\d\s-]{9,20}$/.test(teks)) {
    kirim(chatId, cekKuota(rapikanNomor(teks)));
  } else {
    const hasil = uraikan(teks, hariIni());
    kirim(chatId, hasil.error ? hasil.error + '\n\n' + BANTUAN : simpanPaket(hasil));
  }
}

function tanganiTombol(chatId, pesanId, cb) {
  // Hanya mematikan ikon loading di tombol; kalau kedaluwarsa, aksinya tetap jalan.
  try { telegram('answerCallbackQuery', { callback_query_id: cb.id }); } catch (e) { console.error(e.message); }
  const ganti = (text, tombol) => telegram('editMessageText', {
    chat_id: chatId, message_id: pesanId, text, reply_markup: tombol || { inline_keyboard: [] }
  });
  const [aksi, a, b] = String(cb.data || '').split(':');

  if (aksi === 'op' && PILIHAN_OPERATOR.includes(a)) {
    ganti(berwarna(a, a) + ', masa aktifnya berapa hari dari hari ini?\n\nPilihan lain? Ketik misalnya: ' + a.toLowerCase() + ' sampai 20/1',
      baris2(PILIHAN_HARI.map(h => ({ text: h + ' hari', callback_data: 'hr:' + a + ':' + h }))));
  } else if (aksi === 'hr' && PILIHAN_OPERATOR.includes(a) && PILIHAN_HARI.includes(Number(b))) {
    if (!sekali('simpan' + pesanId)) return; // pencet dua kali
    const kini = hariIni();
    ganti(simpanPaket({ operator: a, nama: '', kuota: '', harga: '', dicatat: kini, habis: tambahHari(kini, Number(b)) }));
  } else if (aksi === 'cek') {
    kirim(chatId, cekKuota(a));
  } else if (aksi === 'lupa') {
    PropertiesService.getScriptProperties().deleteProperty('NOMOR');
    ganti('Daftar nomor dihapus.');
  } else if (aksi === 'hapus') {
    const p = cariPaket(a);
    if (!p) return ganti('Paket itu sudah tidak ada.');
    ganti('Hapus ' + judul(p) + '?', baris2([
      { text: 'Ya, hapus', callback_data: 'ya:' + a }, { text: 'Batal', callback_data: 'batal' }
    ]));
  } else if (aksi === 'ya') {
    ganti(hapusPaket(a));
  } else if (aksi === 'batal') {
    ganti('Batal, tidak ada yang dihapus.');
  }
}

function rapikanNomor(teks) { return teks.replace(/\D/g, '').replace(/^62/, '0'); }

function operatorNomor(nomor) {
  if (!/^08\d{7,11}$/.test(nomor)) return '';
  return Object.keys(PREFIKS).find(o => PREFIKS[o].includes(nomor.slice(0, 4))) || '';
}

function nomorTersimpan() {
  return JSON.parse(PropertiesService.getScriptProperties().getProperty('NOMOR') || '[]');
}

function tombolNomor(nomor) {
  const t = baris2(nomor.map(n => ({ text: berwarna(n, operatorNomor(n)), callback_data: 'cek:' + n })));
  t.inline_keyboard.push([{ text: '🗑 Hapus daftar nomor', callback_data: 'lupa' }]);
  return t;
}

function cekKuota(nomor) {
  const operator = operatorNomor(nomor);
  if (!operator) return 'Itu bukan nomor XL atau Axis. Operator lain belum bisa dicek dari sini.';
  let respons;
  try {
    respons = UrlFetchApp.fetch(API_KUOTA + nomor, { muteHttpExceptions: true });
  } catch (e) {
    console.error('Server kuota tidak bisa dihubungi.'); // pesan aslinya memuat nomor HP
    return 'Server cek kuota tidak bisa dihubungi. Coba lagi nanti, atau cek di aplikasi resmi.';
  }
  let data;
  try { data = JSON.parse(respons.getContentText()); } catch (e) { data = null; }
  if (!data) return 'Server cek kuota sedang bermasalah (kode ' + respons.getResponseCode() + ').';
  const isi = data.data || {};
  const teks = htmlKeTeks(data.status === true ? isi.hasil : isi.keteranganError || data.message);
  if (data.status !== true) return 'Tidak berhasil dicek.' + (teks ? '\n\n' + teks : '');
  if (!teks) return 'Server menjawab, tapi tidak ada data kuotanya.';

  const daftar = [nomor].concat(nomorTersimpan().filter(n => n !== nomor)).slice(0, MAKS_NOMOR);
  PropertiesService.getScriptProperties().setProperty('NOMOR', JSON.stringify(daftar));
  return berwarna(operator + ' ' + nomor, operator) + '\n\n' + teks;
}

function htmlKeTeks(html) {
  return String(html || '')
    .replace(/<(style|script)[\s\S]*?<\/\1>/gi, '')
    .replace(/<br\s*\/?>|<\/(p|div|tr|li|h\d)>/gi, '\n')
    .replace(/<[^>]*>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/&amp;/g, '&')
    .replace(/[ \t]+/g, ' ').replace(/ *\n */g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}

function baris2(tombol) {
  const inline_keyboard = [];
  for (let i = 0; i < tombol.length; i += 2) inline_keyboard.push(tombol.slice(i, i + 2));
  return { inline_keyboard };
}

function uraikan(teks, kini) {
  let sisa = ' ' + teks.toLowerCase().replace(/\s+/g, ' ') + ' ';
  const ambil = pola => {
    const m = sisa.match(pola);
    if (m) sisa = sisa.replace(m[0], ' ');
    return m;
  };

  // Nomor HP diambil duluan supaya angkanya tidak terbaca sebagai harga.
  const hp = ambil(/(?:\+?62|0)[ -]?8\d{1,2}[ -]?\d{3,4}[ -]?\d{3,5}(?!\d)/);

  let habis = '';
  const tgl = ambil(/ (?:sampai|sampe|s\/d|sd|exp) (\d{1,2})[\/ -](\d{1,2}(?!\d)|[a-z]+)(?:[\/ -](20\d\d)(?!\d)|[\/-](\d\d)(?!\d))?/);
  if (tgl) {
    const bulan = /^\d/.test(tgl[2]) ? Number(tgl[2]) : BULAN.indexOf(tgl[2].slice(0, 3)) + 1;
    const tahun = tgl[3] || (tgl[4] ? '20' + tgl[4] : '');
    habis = buatTanggal(Number(tahun || kini.slice(0, 4)), bulan, Number(tgl[1]));
    if (habis && !tahun && habis < kini) habis = buatTanggal(Number(kini.slice(0, 4)) + 1, bulan, Number(tgl[1]));
    if (!habis) return { error: 'Tanggalnya tidak valid.' };
    if (habis < kini) return { error: 'Tanggal itu sudah lewat.' };
  } else {
    const d = ambil(/(\d{1,3}) ?(hari|hr|minggu|bulan|bln)(?![a-z])/);
    if (!d) return { error: 'Masa aktifnya belum ada. Tulis misalnya "28 hari" atau "sampai 20/1".' };
    const kali = d[2] === 'minggu' ? 7 : d[2][0] === 'b' ? 30 : 1;
    if (!Number(d[1])) return { error: 'Masa aktif minimal 1 hari.' };
    habis = tambahHari(kini, Number(d[1]) * kali);
  }

  const q = ambil(/(\d+(?:[.,]\d+)?) ?(gb|mb)(?![a-z])|unlimited/);
  const kuota = !q ? '' : q[1] ? q[1].replace(',', '.') + ' ' + q[2].toUpperCase() : 'Unlimited';

  let harga = '';
  const singkat = ambil(/(?:rp\.? ?)?(\d+(?:[.,]\d+)?) ?(rb|ribu|k|jt|juta)(?![a-z])/);
  if (singkat) {
    harga = Math.round(Number(singkat[1].replace(',', '.')) * (singkat[2][0] === 'j' ? 1e6 : 1e3));
  } else {
    const penuh = ambil(/ (?:rp\.? ?)?([1-9]\d{0,2}(?:\.\d{3})+|[1-9]\d{3,6})(?= )/);
    if (penuh) harga = Number(penuh[1].replace(/\./g, ''));
  }

  const kata = sisa.trim().split(/\s+/).filter(Boolean);
  const i = kata.findIndex(k => Object.prototype.hasOwnProperty.call(OPERATOR, k));
  if (i < 0) return { error: 'Operatornya tidak dikenali. Pakai tsel, xl, axis, tri, indosat, smartfren, atau byu.' };
  const operator = OPERATOR[kata.splice(i, 1)[0]];
  const nama = kata.concat(hp ? hp[0].trim() : []).join(' ').slice(0, 100);
  return { operator, nama, kuota, harga, dicatat: kini, habis };
}

/* Tiap paket disimpan sebagai satu Properti Skrip: P1, P2, dan seterusnya. */
function bacaPaket() {
  const semua = PropertiesService.getScriptProperties().getProperties();
  return Object.keys(semua).filter(k => /^P\d+$/.test(k)).map(k => JSON.parse(semua[k]));
}

function tulisPaket(p) {
  PropertiesService.getScriptProperties().setProperty('P' + p.id, JSON.stringify(p));
}

function simpanPaket(d) {
  const props = PropertiesService.getScriptProperties();
  const id = Number(props.getProperty('ID_TERAKHIR') || 0) + 1;
  props.setProperty('ID_TERAKHIR', String(id));
  tulisPaket(Object.assign({ id, pengingat: '' }, d));
  return 'Tersimpan\n\n' + barisPaket(Object.assign({ id }, d), selisihHari(d.dicatat, d.habis)) +
    '\n\nNanti diingatkan H-2 dan H-1.';
}

function infoStatus() {
  const kini = hariIni();
  const aktif = bacaPaket()
    .map(p => ({ p, sisa: selisihHari(kini, p.habis) }))
    .filter(x => x.sisa >= -SEMBUNYIKAN_SETELAH)
    .sort((a, b) => a.sisa - b.sisa);
  if (!aktif.length) return { teks: 'Belum ada paket. Pencet ' + TOMBOL.tambah + ' dulu.' };
  return {
    teks: aktif.map(x => barisPaket(x.p, x.sisa)).join('\n\n'),
    tombol: baris2(aktif.slice(0, 50).map(x => ({ text: '🗑 ' + judul(x.p).slice(0, 40), callback_data: 'hapus:' + x.p.id })))
  };
}

function cariPaket(id) { return bacaPaket().find(p => String(p.id) === String(id)); }

function hapusPaket(id) {
  const p = cariPaket(id);
  if (!p) return 'Paket itu sudah tidak ada.';
  PropertiesService.getScriptProperties().deleteProperty('P' + p.id);
  return 'Dihapus: ' + judul(p);
}

function berwarna(teks, operator) { return (WARNA[operator] ? WARNA[operator] + ' ' : '') + teks; }

function judul(p) {
  return berwarna(p.operator, p.operator) + (p.nama ? ' (' + p.nama + ')' : '') + ' #' + p.id;
}

function barisPaket(p, sisa) {
  const status = sisa > 0 ? 'sisa ' + sisa + ' hari' : sisa === 0 ? 'HABIS HARI INI' : 'sudah habis ' + -sisa + ' hari lalu';
  const rinci = [p.kuota, p.harga ? 'Rp' + String(p.harga).replace(/\B(?=(\d{3})+$)/g, '.') : ''].filter(Boolean).join(', ');
  const tanda = sisa > 2 ? '✅ ' : sisa >= 0 ? '⚠️ ' : '❌ ';
  return judul(p) + '\n' + (rinci ? rinci + '\n' : '') + tanda + 'Sampai ' + tampilTanggal(p.habis) + ', ' + status;
}

function hariIni() { return Utilities.formatDate(new Date(), ZONA, 'yyyy-MM-dd'); }
function selisihHari(dari, ke) { return Math.round((Date.parse(ke) - Date.parse(dari)) / 864e5); }
function tambahHari(tgl, n) { return new Date(Date.parse(tgl) + n * 864e5).toISOString().slice(0, 10); }
function buatTanggal(t, b, h) {
  const d = new Date(Date.UTC(t, b - 1, h));
  return d.getUTCMonth() === b - 1 && d.getUTCDate() === h ? d.toISOString().slice(0, 10) : '';
}
function tampilTanggal(tgl) {
  const [t, b, h] = tgl.split('-').map(Number);
  return h + ' ' + BULAN[b - 1][0].toUpperCase() + BULAN[b - 1].slice(1) + ' ' + t;
}
function potong(s) { return s.length > 4000 ? s.slice(0, 4000) + '\n...' : s; }

function kirim(chatId, teks, tombol) {
  return telegram('sendMessage', { chat_id: chatId, text: potong(teks), reply_markup: tombol || MENU });
}

function telegram(metode, isi) {
  const token = PropertiesService.getScriptProperties().getProperty('TOKEN');
  if (!token) throw new Error('Bot belum dipasang. Buka URL aplikasi web dulu.');
  let respons;
  try {
    respons = UrlFetchApp.fetch('https://api.telegram.org/bot' + token.trim() + '/' + metode, {
      method: 'post', contentType: 'application/json', payload: JSON.stringify(isi), muteHttpExceptions: true
    });
  } catch (e) {
    // Pesan error aslinya memuat URL beserta token, jadi tidak diteruskan ke log.
    throw new Error('Tidak bisa menghubungi Telegram (' + metode + ').');
  }
  let data;
  try { data = JSON.parse(respons.getContentText()); } catch (e) { data = {}; }
  if (!data.ok) throw new Error('Telegram menolak ' + metode + ': ' + (data.description || respons.getResponseCode()));
  return data.result;
}
