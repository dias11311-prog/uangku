'use strict';
// Mesin pengolah file. Semua jalan di perangkat, tidak ada yang di-upload.
const Engine = (() => {
  const { PDFDocument, PDFName, PDFArray, PDFDict, PDFRawStream, PDFNumber, PDFRef, PDFString, PDFHexString, decodePDFRawStream } = PDFLib;
  const N = s => PDFName.of(s);
  const MAX_PX = 16e6; // batas aman canvas di HP

  // Tangga kualitas: [sisi terpanjang px, kualitas JPEG]. Sampai SAFE masih tajam dibaca/dicetak A4 (sekitar 150 dpi).
  const LADDER = [[6000, .92], [5000, .86], [4000, .82], [3200, .8], [2700, .78], [2300, .75], [2000, .73], [1800, .7], [1500, .62], [1200, .55], [900, .45], [700, .38]];
  const SAFE = 7, LAST = LADDER.length - 1;
  const level = t => {
    const i = Math.min(Math.floor(t), LAST - 1), f = t - i, [e1, q1] = LADDER[i], [e2, q2] = LADDER[i + 1];
    return { edge: e1 + (e2 - e1) * f, q: q1 + (q2 - q1) * f };
  };

  class FileError extends Error {}
  const breathe = () => new Promise(r => setTimeout(r));
  const bytesOf = async f => new Uint8Array(await f.arrayBuffer());
  const has = (b, off, str) => [...str].every((c, i) => b[off + i] === c.charCodeAt(0));
  const contains = (b, str) => {
    const c0 = str.charCodeAt(0);
    for (let i = b.indexOf(c0); i >= 0; i = b.indexOf(c0, i + 1)) if (has(b, i, str)) return true;
    return false;
  };

  function kind(b) {
    for (let i = 0; i < Math.min(1024, b.length); i++) if (b[i] === 37 && has(b, i, '%PDF-')) return 'pdf';
    if (b[0] === 0xff && b[1] === 0xd8) return 'jpg';
    if (b[0] === 0x89 && has(b, 1, 'PNG')) return 'png';
    if (has(b, 4, 'ftyp') && ['heic', 'heix', 'hevc', 'heim', 'heis', 'mif1', 'msf1'].some(x => has(b, 8, x))) return 'heic';
    return 'other';
  }

  /* ---------- JPEG ---------- */
  function* segments(b) {
    let i = 2;
    while (i + 4 <= b.length && b[i] === 0xff) {
      const m = b[i + 1];
      if (m === 0xff) { i++; continue; }
      if (m === 0xda) return;
      const len = b[i + 2] << 8 | b[i + 3];
      yield { m, at: i, end: i + 2 + len };
      i += 2 + len;
    }
  }
  function jpegComponents(b) {
    for (const s of segments(b)) if (s.m >= 0xc0 && s.m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(s.m)) return b[s.at + 9];
    return 0;
  }
  function orientation(b) {
    for (const s of segments(b)) {
      if (s.m !== 0xe1 || !has(b, s.at + 4, 'Exif')) continue;
      const t = s.at + 10, v = new DataView(b.buffer, b.byteOffset, b.length), le = b[t] === 0x49;
      try {
        const ifd = t + v.getUint32(t + 4, le), n = v.getUint16(ifd, le);
        for (let k = 0; k < n; k++) if (v.getUint16(ifd + 2 + k * 12, le) === 0x112) return v.getUint16(ifd + 10 + k * 12, le);
      } catch { return 1; }
    }
    return 1;
  }
  // PDF mengabaikan EXIF & profil warna di dalam JPEG, sedangkan browser memakainya. Dibuang supaya hasilnya tidak miring/berubah warna.
  function stripApp(b) {
    const parts = [b.subarray(0, 2)];
    let last = 2;
    for (const s of segments(b)) {
      if (s.m !== 0xe1 && s.m !== 0xe2) parts.push(b.subarray(s.at, s.end));
      last = s.end;
    }
    parts.push(b.subarray(last));
    return new Blob(parts, { type: 'image/jpeg' });
  }

  /* ---------- gambar ---------- */
  let heifReady;
  function loadHeif() {
    return heifReady ||= new Promise((ok, no) => {
      const s = document.createElement('script');
      s.src = 'lib/libheif-bundle.js';
      s.onload = async () => { try { ok(await libheif()); } catch (e) { heifReady = null; no(e); } };
      s.onerror = () => { heifReady = null; s.remove(); no(new FileError('Pembaca HEIC belum ke-download. Sambungkan internet lalu coba lagi.')); };
      document.head.append(s);
    });
  }
  async function decodeHeic(b) {
    const lib = await loadHeif(), img = new lib.HeifDecoder().decode(b)[0];
    if (!img) throw new Error('heic');
    const w = img.get_width(), h = img.get_height(), data = new ImageData(w, h);
    await new Promise((ok, no) => img.display(data, d => d ? ok() : no(new Error('heic'))));
    img.free?.();
    return createImageBitmap(data);
  }
  async function decodeImage(b, type) {
    try { return await createImageBitmap(new Blob([b], { type: type || '' })); } catch {}
    try { if (kind(b) === 'heic') return await decodeHeic(b); } catch (e) { if (e instanceof FileError) throw e; }
    // SVG dan sejenisnya hanya bisa lewat <img>
    const url = URL.createObjectURL(new Blob([b], { type }));
    try {
      const im = new Image();
      im.src = url;
      await im.decode();
      if (!im.naturalWidth) throw 0;
      return im;
    } catch { throw new FileError('Formatnya tidak didukung atau filenya rusak.'); }
    finally { setTimeout(() => URL.revokeObjectURL(url), 1000); }
  }
  const dims = s => [s.naturalWidth || s.width, s.naturalHeight || s.height];
  async function toJpeg(src, edge, q) {
    const [w, h] = dims(src), k = Math.min(1, edge / Math.max(w, h), Math.sqrt(MAX_PX / (w * h)));
    const c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k));
    const g = c.getContext('2d', { alpha: false });
    g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height);
    g.imageSmoothingQuality = 'high';
    g.drawImage(src, 0, 0, c.width, c.height);
    const blob = await new Promise(r => c.toBlob(r, 'image/jpeg', q)), out = { w: c.width, h: c.height, blob };
    c.width = c.height = 0;
    if (!blob) throw new FileError('Memori HP tidak cukup untuk gambar ini.');
    return out;
  }

  /* ---------- cari kualitas tertinggi yang masih di bawah target ---------- */
  async function search(encode, target, force, tries) {
    let lo = 0, hi = SAFE, best = await encode(SAFE);
    if (best.size > target) {
      if (!force) return { ...best, hit: false, low: false };
      lo = SAFE; hi = LAST;
      best = await encode(LAST);
      if (best.size > target) return { ...best, hit: false, low: true };
    }
    const low = hi === LAST;
    for (let i = 0; i < tries && best.size < target * .92; i++) {
      const mid = (lo + hi) / 2, r = await encode(mid);
      if (r.size <= target) { best = r; hi = mid; } else lo = mid;
    }
    return { ...best, hit: true, low };
  }

  async function compressImage(b, type, target, force, tick) {
    const src = await decodeImage(b, type);
    let n = 0;
    const r = await search(async t => {
      const { edge, q } = level(t), o = await toJpeg(src, edge, q);
      tick(Math.min(.95, ++n / 8));
      return { size: o.blob.size, blob: o.blob };
    }, target, force, 6);
    src.close?.();
    return { ...r, ext: 'jpg' };
  }

  /* ---------- PDF ---------- */
  async function openPdf(b) {
    let doc;
    try { doc = await PDFDocument.load(b, { updateMetadata: false }); }
    catch (e) {
      if (/encrypt/i.test(e.message)) throw new FileError('PDF ini dikunci (ada password/proteksi). Buka kuncinya dulu.');
      throw new FileError('PDF ini rusak atau tidak bisa dibaca.');
    }
    if (doc.isEncrypted) throw new FileError('PDF ini dikunci (ada password/proteksi). Buka kuncinya dulu.');
    return doc;
  }
  const num = o => o instanceof PDFNumber ? o.asNumber() : undefined;
  const nameOf = o => o instanceof PDFName ? o.decodeText() : '';

  function colorSpace(ctx, cs) {
    cs = ctx.lookup(cs);
    if (cs instanceof PDFName) return { DeviceRGB: { n: 3 }, DeviceGray: { n: 1 } }[nameOf(cs)];
    if (!(cs instanceof PDFArray)) return;
    const head = nameOf(cs.lookup(0));
    if (head === 'CalRGB') return { n: 3 };
    if (head === 'CalGray') return { n: 1 };
    if (head === 'ICCBased') { const n = num(cs.lookup(1).dict.lookup(N('N'))); return n === 3 || n === 1 ? { n } : undefined; }
    if (head === 'Indexed') {
      const base = colorSpace(ctx, cs.get(1)), t = cs.lookup(3);
      const table = t instanceof PDFRawStream ? decodePDFRawStream(t).decode() : t instanceof PDFString || t instanceof PDFHexString ? t.asBytes() : null;
      return base && table ? { n: 1, table, base: base.n } : undefined;
    }
  }
  function unpredict(d, parms, n, w, h) {
    const p = parms ? num(parms.lookup(N('Predictor'))) || 1 : 1;
    if (p === 1) return d;
    if (p < 10) return null;
    const row = w * n, out = new Uint8Array(row * h);
    for (let y = 0; y < h; y++) {
      const f = d[y * (row + 1)], s = y * (row + 1) + 1, o = y * row;
      for (let x = 0; x < row; x++) {
        const a = x >= n ? out[o + x - n] : 0, u = y ? out[o + x - row] : 0, c = x >= n && y ? out[o + x - row - n] : 0;
        let add = 0;
        if (f === 1) add = a; else if (f === 2) add = u; else if (f === 3) add = a + u >> 1;
        else if (f === 4) { const k = a + u - c, pa = Math.abs(k - a), pu = Math.abs(k - u), pc = Math.abs(k - c); add = pa <= pu && pa <= pc ? a : pu <= pc ? u : c; }
        out[o + x] = d[s + x] + add;
      }
    }
    return out;
  }

  // Mengembalikan fungsi pembaca piksel, atau null kalau gambarnya lebih aman tidak disentuh.
  function imageReader(ctx, st) {
    const d = st.dict, w = num(d.lookup(N('Width'))), h = num(d.lookup(N('Height')));
    if (!w || !h || d.has(N('Decode')) || d.lookup(N('Mask')) instanceof PDFArray) return null;
    const sm = d.lookup(N('SMask'));
    if (sm?.dict?.has(N('Matte'))) return null;
    const F = d.lookup(N('Filter')), P = d.lookup(N('DecodeParms'));
    const filters = F instanceof PDFArray ? F.asArray().map(x => nameOf(ctx.lookup(x))) : F ? [nameOf(F)] : [];
    const cs = colorSpace(ctx, d.get(N('ColorSpace')));
    const last = filters[filters.length - 1];
    if (last === 'DCTDecode') {
      let raw = () => st.contents;
      if (filters.length > 1) {
        const pre = d.clone(ctx);
        pre.set(N('Filter'), ctx.obj(filters.slice(0, -1)));
        pre.delete(N('DecodeParms'));
        raw = () => decodePDFRawStream(PDFRawStream.of(pre, st.contents)).decode();
      }
      const n = jpegComponents(raw());
      if (!cs || cs.table || n !== cs.n) return null;
      return { keepCs: n === 3, read: () => createImageBitmap(stripApp(raw()), { colorSpaceConversion: 'none' }) };
    }
    if (!filters.every(f => ['FlateDecode', 'LZWDecode', 'ASCII85Decode', 'ASCIIHexDecode', 'RunLengthDecode'].includes(f)) || !cs || num(d.lookup(N('BitsPerComponent'))) !== 8 || w * h > 4e7) return null;
    const parms = P instanceof PDFArray ? P.lookup(P.size() - 1) : P;
    return { keepCs: cs.n === 3, read: async () => {
      const px = unpredict(decodePDFRawStream(st).decode(), parms instanceof PDFDict ? parms : null, cs.n, w, h);
      if (!px || px.length < w * h * cs.n) return null;
      const im = new ImageData(w, h), o = im.data;
      for (let i = 0, j = 0; i < w * h; i++, j += 4) {
        let src = px, k = i * cs.n, n = cs.n;
        if (cs.table) { src = cs.table; n = cs.base; k = px[i] * n; }
        o[j] = src[k]; o[j + 1] = src[n === 3 ? k + 1 : k]; o[j + 2] = src[n === 3 ? k + 2 : k]; o[j + 3] = 255;
      }
      return createImageBitmap(im);
    } };
  }

  async function compressPdf(b, target, force, tick) {
    const doc = await openPdf(b), ctx = doc.context, all = ctx.enumerateIndirectObjects(), masks = new Set();
    for (const [, o] of all) if (o instanceof PDFRawStream) for (const k of ['SMask', 'Mask']) {
      const r = o.dict.get(N(k));
      if (r instanceof PDFRef) masks.add(r.toString());
    }
    const imgs = [];
    for (const [ref, o] of all) {
      if (!(o instanceof PDFRawStream) || nameOf(o.dict.lookup(N('Subtype'))) !== 'Image' || o.contents.length < 15000) continue;
      if (masks.has(ref.toString()) || o.dict.has(N('ImageMask'))) continue;
      let rd = null;
      try { rd = imageReader(ctx, o); } catch {}
      if (rd) imgs.push({ ref, o, rd });
    }
    const save = async () => new Blob([await doc.save({ useObjectStreams: true, updateFieldAppearances: false })], { type: 'application/pdf' });
    let done = 0;
    const encode = async t => {
      const { edge, q } = level(t);
      for (const im of imgs) {
        ctx.assign(im.ref, im.o);
        try {
          const src = im.dead ? null : await im.rd.read();
          if (src) {
            const j = await toJpeg(src, edge, q);
            src.close();
            if (j.blob.size < im.o.contents.length) {
              const d = im.o.dict.clone(ctx);
              d.set(N('Filter'), N('DCTDecode')); d.delete(N('DecodeParms'));
              d.set(N('Width'), ctx.obj(j.w)); d.set(N('Height'), ctx.obj(j.h)); d.set(N('BitsPerComponent'), ctx.obj(8));
              if (!im.rd.keepCs) d.set(N('ColorSpace'), N('DeviceRGB'));
              ctx.assign(im.ref, PDFRawStream.of(d, await bytesOf(j.blob)));
            }
          } else im.dead = true;
        } catch { im.dead = true; }
        tick(Math.min(.97, ++done / (imgs.length * 6)));
        await breathe();
      }
      const blob = await save();
      return { size: blob.size, blob };
    };
    if (!imgs.length) { const blob = await save(); return { size: blob.size, blob, hit: blob.size <= target, low: false, noImages: true, ext: 'pdf' }; }
    return { ...await search(encode, target, force, 5), ext: 'pdf' };
  }

  async function compress(file, target, force, tick = () => {}) {
    const b = await bytesOf(file), k = kind(b), signed = k === 'pdf' && contains(b, '/ByteRange');
    if (k === 'pdf') await openPdf(b);
    if (k === 'other' && !file.type.startsWith('image/')) throw new FileError('Kompres cuma bisa untuk PDF dan gambar.');
    if (file.size <= target) return { size: file.size, blob: file, same: true, hit: true };
    const r = k === 'pdf' ? await compressPdf(b, target, force, tick) : await compressImage(b, file.type, target, force, tick);
    if (r.size >= file.size) return { ...r, size: file.size, blob: file, same: true, hit: false, ext: undefined };
    return { ...r, signed };
  }

  /* ---------- gabung & foto ke PDF ---------- */
  const A4 = [595.28, 841.89];
  async function addImage(doc, b, type, fit) {
    const k = kind(b);
    let im;
    if (k === 'jpg' && orientation(b) === 1) { try { im = await doc.embedJpg(b); } catch {} } // JPG dimasukkan utuh, tanpa kompres ulang
    if (!im) {
      const src = await decodeImage(b, type), [w, h] = dims(src);
      if (k === 'png' && w * h <= 4e6) { try { im = await doc.embedPng(b); } catch {} }
      im ||= await doc.embedJpg(await bytesOf((await toJpeg(src, Infinity, .93)).blob));
      src.close?.();
    }
    const land = im.width > im.height;
    if (fit === 'photo') {
      const s = A4[1] / Math.max(im.width, im.height), w = im.width * s, h = im.height * s;
      doc.addPage([w, h]).drawImage(im, { x: 0, y: 0, width: w, height: h });
    } else {
      const [W, H] = land ? [A4[1], A4[0]] : A4, m = 24, s = Math.min((W - 2 * m) / im.width, (H - 2 * m) / im.height), w = im.width * s, h = im.height * s;
      doc.addPage([W, H]).drawImage(im, { x: (W - w) / 2, y: (H - h) / 2, width: w, height: h });
    }
  }
  async function build(files, fit, tick = () => {}) {
    const doc = await PDFDocument.create();
    let signed = false;
    for (const [i, f] of files.entries()) {
      try {
        const b = await bytesOf(f), k = kind(b);
        if (k === 'pdf') {
          signed ||= contains(b, '/ByteRange');
          const src = await openPdf(b);
          for (const p of await doc.copyPages(src, src.getPageIndices())) doc.addPage(p);
        } else if (k === 'other' && !f.type.startsWith('image/')) throw new FileError('Cuma bisa PDF dan gambar. File Word/Excel simpan sebagai PDF dulu.');
        else await addImage(doc, b, f.type, fit);
      } catch (e) {
        throw new FileError(`${f.name}: ${e instanceof FileError ? e.message : 'file ini gagal diproses.'}`);
      }
      tick((i + 1) / files.length * .95);
      await breathe();
    }
    const blob = new Blob([await doc.save()], { type: 'application/pdf' });
    return { blob, size: blob.size, pages: doc.getPageCount(), signed };
  }

  return { compress, build, FileError };
})();
