/* Bot Telegram pengingat paket data. Panduan pasang: README.md di folder ini. */

const ZONA = 'Asia/Jakarta';
const JAM_PENGINGAT = 8;
const NAMA_SHEET = 'Paket';
const KOLOM = ['ID', 'Operator', 'Nama', 'Kuota', 'Harga', 'Dicatat', 'Habis', 'Pengingat terakhir'];
const SEMBUNYIKAN_SETELAH = 7; // hari sejak habis, paket tidak lagi tampil di /cek

const OPERATOR = {
  tsel: 'Telkomsel', telkomsel: 'Telkomsel', simpati: 'Telkomsel', byu: 'by.U', 'by.u': 'by.U',
  xl: 'XL', axis: 'Axis', tri: 'Tri', three: 'Tri', 3: 'Tri',
  indosat: 'Indosat', isat: 'Indosat', im3: 'Indosat', smartfren: 'Smartfren', sf: 'Smartfren'
};
const BULAN = ['jan', 'feb', 'mar', 'apr', 'mei', 'jun', 'jul', 'agu', 'sep', 'okt', 'nov', 'des'];

const BANTUAN = [
  'Catat paket:',
  'tsel 25GB 28 hari 75rb',
  'xl modem 10GB sampai 20/1 50rb',
  '',
  'Wajib: operator dan masa aktif. Nama, kuota, dan harga boleh dilewati.',
  '',
  '/cek - lihat semua paket',
  '/hapus 2 - hapus paket nomor 2',
  '/bantuan - tampilkan pesan ini'
].join('\n');

/* Jalankan sekali dari editor. Aman dijalankan ulang. */
function setup() {
  const props = PropertiesService.getScriptProperties();
  const bot = telegram('getMe', {});
  telegram('deleteWebhook', {});
  telegram('setMyCommands', {
    commands: [
      { command: 'cek', description: 'Lihat semua paket' },
      { command: 'hapus', description: 'Hapus paket, contoh: /hapus 2' },
      { command: 'bantuan', description: 'Cara pakai' }
    ]
  });
  ambilSheet();

  ScriptApp.getProjectTriggers().forEach(t => {
    if (['cekPesan', 'kirimPengingat'].includes(t.getHandlerFunction())) ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('cekPesan').timeBased().everyMinutes(1).create();
  ScriptApp.newTrigger('kirimPengingat').timeBased().atHour(JAM_PENGINGAT).everyDays(1).inTimezone(ZONA).create();

  if (props.getProperty('CHAT_ID')) {
    console.log('Selesai. Bot @' + bot.username + ' sudah terhubung ke akunmu.');
    return;
  }
  const kode = Utilities.getUuid().slice(0, 8);
  props.setProperty('KODE', kode);
  console.log('Buka @' + bot.username + ' di Telegram, lalu kirim:  /start ' + kode);
}

/* Trigger tiap menit. */
function cekPesan() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const props = PropertiesService.getScriptProperties();
    const updates = telegram('getUpdates', {
      offset: Number(props.getProperty('OFFSET') || 0), timeout: 0, allowed_updates: ['message']
    });
    updates.forEach(u => {
      // Offset maju lebih dulu supaya satu pesan bermasalah tidak diproses berulang selamanya.
      props.setProperty('OFFSET', String(u.update_id + 1));
      if (!u.message || !u.message.text || u.message.chat.type !== 'private') return;
      const chatId = String(u.message.chat.id);
      try {
        const balasan = tanganiPesan(chatId, u.message.text.trim());
        if (balasan) kirim(chatId, balasan);
      } catch (e) {
        console.error(e.message);
        if (chatId === props.getProperty('CHAT_ID')) {
          try { kirim(chatId, 'Gagal memproses pesan itu. Cek /cek dulu sebelum mengirim ulang.'); } catch (e2) { console.error(e2.message); }
        }
      }
    });
  } finally {
    lock.releaseLock();
  }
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
      .filter(x => x.tahap && x.tahap !== x.p.pengingat && x.sisa >= -SEMBUNYIKAN_SETELAH);
    if (!perlu.length) return;
    kirim(chatId, 'Pengingat paket\n\n' + perlu.map(x => barisPaket(x.p, x.sisa)).join('\n\n'));
    // Ditandai setelah terkirim: kalau Telegram gagal, besok dicoba lagi.
    perlu.forEach(x => ambilSheet().getRange(x.p.baris, KOLOM.length).setValue(x.tahap));
  } finally {
    lock.releaseLock();
  }
}

function tahapPengingat(sisa) {
  if (sisa > 3) return '';
  if (sisa > 1) return 'H-3';
  return sisa === 1 ? 'H-1' : 'H';
}

function tanganiPesan(chatId, teks) {
  const props = PropertiesService.getScriptProperties();
  const pemilik = props.getProperty('CHAT_ID');
  const [perintah, arg] = teks.toLowerCase().split(/\s+/);

  if (!pemilik) {
    if (perintah !== '/start' || !arg || arg !== props.getProperty('KODE')) return '';
    props.setProperty('CHAT_ID', chatId);
    props.deleteProperty('KODE');
    return 'Terhubung. Bot ini sekarang hanya merespons akunmu.\n\n' + BANTUAN;
  }
  if (chatId !== pemilik) return '';

  if (perintah === '/cek') return daftarPaket();
  if (perintah === '/hapus') return hapusPaket(arg);
  if (perintah.startsWith('/')) return BANTUAN;

  const hasil = uraikan(teks, hariIni());
  if (hasil.error) return hasil.error + '\n\n' + BANTUAN;
  return simpanPaket(hasil);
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
  // Tanda di depan dibuang supaya Google Sheet tidak membacanya sebagai rumus.
  const nama = kata.concat(hp ? hp[0].trim() : []).join(' ').replace(/^[=+\-@]+/, '');
  return { operator, nama, kuota, harga, dicatat: kini, habis };
}

function ambilSheet() {
  const ss = SpreadsheetApp.getActive();
  let sheet = ss.getSheetByName(NAMA_SHEET);
  if (!sheet) {
    sheet = ss.insertSheet(NAMA_SHEET);
    sheet.getRange(1, 1, 1, KOLOM.length).setValues([KOLOM]).setFontWeight('bold');
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function bacaPaket() {
  const sheet = ambilSheet();
  const n = sheet.getLastRow() - 1;
  if (n < 1) return [];
  return sheet.getRange(2, 1, n, KOLOM.length).getDisplayValues()
    .map((r, i) => ({
      baris: i + 2, id: Number(r[0]), operator: r[1], nama: r[2], kuota: r[3],
      harga: r[4], dicatat: r[5], habis: r[6], pengingat: r[7]
    }))
    .filter(p => p.id && /^\d{4}-\d\d-\d\d$/.test(p.habis));
}

function simpanPaket(d) {
  const props = PropertiesService.getScriptProperties();
  const id = Number(props.getProperty('ID_TERAKHIR') || 0) + 1;
  props.setProperty('ID_TERAKHIR', String(id));
  const sheet = ambilSheet();
  // Format teks menjaga tanggal tetap yyyy-mm-dd, apa pun locale spreadsheet-nya.
  sheet.getRange(sheet.getLastRow() + 1, 1, 1, KOLOM.length).setNumberFormat('@')
    .setValues([[id, d.operator, d.nama, d.kuota, d.harga, d.dicatat, d.habis, ''].map(String)]);
  return 'Tersimpan\n\n' + barisPaket(Object.assign({ id }, d), selisihHari(d.dicatat, d.habis)) +
    '\n\nTanggalnya beda dengan aplikasi operator? /hapus ' + id + ', lalu catat ulang pakai "sampai tgl/bln".';
}

function daftarPaket() {
  const kini = hariIni();
  const aktif = bacaPaket()
    .map(p => ({ p, sisa: selisihHari(kini, p.habis) }))
    .filter(x => x.sisa >= -SEMBUNYIKAN_SETELAH)
    .sort((a, b) => a.sisa - b.sisa);
  if (!aktif.length) return 'Belum ada paket aktif.\n\n' + BANTUAN;
  return potong(aktif.map(x => barisPaket(x.p, x.sisa)).join('\n\n'));
}

function hapusPaket(arg) {
  const p = bacaPaket().find(x => String(x.id) === String(arg || '').replace('#', ''));
  if (!p) return 'Nomor paketnya tidak ketemu. Lihat nomornya di /cek, lalu kirim misalnya /hapus 2.';
  ambilSheet().deleteRow(p.baris);
  return 'Dihapus: ' + judul(p);
}

function judul(p) {
  return '#' + p.id + ' ' + p.operator + (p.nama ? ' (' + p.nama + ')' : '');
}

function barisPaket(p, sisa) {
  const status = sisa > 0 ? 'sisa ' + sisa + ' hari' : sisa === 0 ? 'HABIS HARI INI' : 'sudah habis ' + -sisa + ' hari lalu';
  const rinci = [p.kuota, p.harga ? 'Rp' + String(p.harga).replace(/\B(?=(\d{3})+$)/g, '.') : ''].filter(Boolean).join(', ');
  return judul(p) + '\n' + (rinci ? rinci + '\n' : '') + 'Sampai ' + tampilTanggal(p.habis) + ', ' + status;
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

function kirim(chatId, teks) { return telegram('sendMessage', { chat_id: chatId, text: potong(teks) }); }

function telegram(metode, isi) {
  const token = PropertiesService.getScriptProperties().getProperty('TOKEN');
  if (!token) throw new Error('TOKEN belum diisi di Setelan Project > Properti Skrip.');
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
