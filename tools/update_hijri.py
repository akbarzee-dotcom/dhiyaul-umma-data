#!/usr/bin/env python3
"""Perbarui hijri.json otomatis dari berita pengumuman awal bulan Hijriyah.

Sumber: Google News RSS (bahasa Indonesia). Judul berita seperti
  "Istikmal, LF PBNU Tetapkan 1 Rajab 1448 H Jatuh pada Jumat 11 Desember"
  "Sidang Isbat: Pemerintah Tetapkan 1 Ramadhan 1448 H Jatuh pada 8 Februari 2027"
dibaca dengan pola teks, lalu diperiksa ketat:
  - acuan jelas (NU: PBNU/LF PBNU/NU Online; Kemenag: Kemenag/Menag/pemerintah/isbat) dan judul tidak menyebut acuan lain;
  - tanggal masuk akal (paling jauh 2 hari dari rata-rata bulan qamariyah);
  - disebut oleh situs resmi (nu.or.id / kemenag.go.id) ATAU minimal 2 penerbit berbeda dengan tanggal sama;
  - tanggal yang sudah ada tidak pernah ditimpa (pengumuman bersifat final).
Hanya pustaka standar Python. Pemakaian:
  python3 tools/update_hijri.py            # periksa bulan berjalan & berikutnya, tulis hijri.json bila ada yang baru
  python3 tools/update_hijri.py --cek 1448-07   # uji: tampilkan temuan untuk bulan tertentu tanpa menulis
"""
import datetime as dt, json, re, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET, html, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'hijri.json')
HMONTHS = {  # nomor bulan: (nama untuk pencarian, pola nama di judul)
    1: ('Muharram', r"muharr?am|suro"), 2: ('Safar', r"s[h]?a[f]ar"), 3: ('Rabiul Awal', r"rabi'?[’']?u?l[ -]?aw(?:w)?al"),
    4: ('Rabiul Akhir', r"rabi'?[’']?u?l[ -]?(?:akhir|ak?hir|tsani|tsany)"),
    5: ('Jumadil Awal', r"jumad[ai]l[ -]?(?:awal|aw(?:w)?al|ula|uula)"), 6: ('Jumadil Akhir', r"jumad[ai]l[ -]?(?:akhir(?:ah)?|tsani(?:yah)?)"),
    7: ('Rajab', r"rajab"), 8: ("Sya'ban", r"sya['’]?ban"), 9: ('Ramadhan', r"ramad[h]?an"), 10: ('Syawal', r"syaw(?:w)?al"),
    11: ("Dzulqa'dah", r"(?:dz|z)ulq[ao]?['’]?[i]?dah|zulkaidah|dzulkaidah"), 12: ('Dzulhijjah', r"(?:dz|z)ulhij(?:j)?ah"),
}
GMONTHS = {m: i + 1 for i, m in enumerate(['januari', 'februari', 'maret', 'april', 'mei', 'juni', 'juli', 'agustus', 'september', 'oktober', 'november', 'desember'])}
ANCHOR = (1447 * 12, dt.date(2025, 6, 27))  # 1 Muharram 1447 (NU), dipakai untuk perkiraan rata-rata
SRC = {
    'nu': {'need': r"\bPBNU\b|\bLF[ -]?PBNU\b|Lembaga Falakiyah|\bNU\b|Nahdlatul", 'avoid': r"Muhammadiyah|Kemenag|Pemerintah|Menag|isbat|KHGT",
           'q': ['PBNU {bulan} {tahun} H', 'LF PBNU awal {bulan} {tahun}'], 'resmi': r"nu\.or\.id"},
    'kemenag': {'need': r"Kemenag|Kementerian Agama|Menag|Pemerintah|isbat", 'avoid': r"Muhammadiyah|PBNU|\bNU\b|KHGT|Lembaga Falakiyah",
                'q': ['Kemenag {bulan} {tahun} H', 'sidang isbat {bulan} {tahun} H'], 'resmi': r"kemenag\.go\.id"},
}

NOT_FINAL = r"\bdigelar\b|\bakan\b|jadwal sidang|prediksi|diprediksi|perkiraan|diperkirakan|kemungkinan|\?|kapan|jadwal puasa|versi"

def approx(y, m):
    return ANCHOR[1] + dt.timedelta(days=round((y * 12 + m - 1 - ANCHOR[0]) * 29.530589))

def parse_title(title, y, m):
    """Cari 'awal/1 <bulan> <tahun> H ... <tgl> <BulanMasehi> [tahun]' di judul. Kembalikan date atau None."""
    t = html.unescape(title)
    pat = r"(?:\b1\b|awal|permulaan)\s+(?:bulan\s+)?(?:" + HMONTHS[m][1] + r")\s+" + str(y) + r"\s*(?:H|Hijriah|Hijriyah)?\b(.{0,80}?)\b(\d{1,2})\s+(" + "|".join(GMONTHS) + r")\b(?:\s+(\d{4}))?"
    mt = re.search(pat, t, re.I)
    if not mt:
        return None
    d, mon, yr = int(mt.group(2)), GMONTHS[mt.group(3).lower()], mt.group(4)
    ap = approx(y, m)
    for cand_y in ([int(yr)] if yr else [ap.year - 1, ap.year, ap.year + 1]):
        try:
            date = dt.date(cand_y, mon, d)
        except ValueError:
            continue
        if abs((date - ap).days) <= 2:
            return date
    return None

def fetch_news(q):
    url = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q, 'hl': 'id', 'gl': 'ID', 'ceid': 'ID:id'})
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (pembaru-data-kalender)'})
    for attempt in range(4):   # Google News kadang menolak sementara (429/503): coba ulang dengan jeda
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                root = ET.fromstring(r.read())
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(20 * (attempt + 1))
    out = []
    for it in root.iter('item'):
        title = it.findtext('title') or ''
        src = it.find('source')
        out.append({'title': title, 'site': (src.get('url') if src is not None else '') or '', 'publisher': (src.text if src is not None else '') or ''})
    return out

def find(source, y, m, verbose=False):
    cfg, found = SRC[source], {}
    seen = set()
    for q in cfg['q']:
        try:
            items = fetch_news(q.format(bulan=HMONTHS[m][0], tahun=y))
        except Exception as e:
            print(f'  ! gagal mengambil berita ({q}): {e}')
            continue
        for it in items:
            key = it['title']
            if key in seen:
                continue
            seen.add(key)
            title = re.sub(r"\s+-\s+[^-]+$", '', it['title'])  # buang " - NamaPenerbit" di akhir judul
            if not re.search(cfg['need'], title + ' ' + it['site'], re.I) or re.search(cfg['avoid'], title, re.I):
                continue
            if re.search(NOT_FINAL, title, re.I):   # prediksi/pertanyaan, bukan pengumuman
                continue
            date = parse_title(title, y, m)
            if not date:
                continue
            resmi = bool(re.search(cfg['resmi'], it['site'], re.I))
            f = found.setdefault(date, {'publishers': set(), 'resmi': False, 'titles': []})
            f['publishers'].add(it['publisher'] or it['site']); f['resmi'] |= resmi; f['titles'].append(f"{title} [{it['publisher']}]")
    if verbose:
        for date, f in found.items():
            print(f'  {source} {y}-{m:02d} -> {date}  resmi={f["resmi"]}  penerbit={len(f["publishers"])}')
            for t in f['titles'][:4]:
                print('     ·', t)
    ok = [d for d, f in found.items() if f['resmi'] or len(f['publishers']) >= 2]
    if len(ok) == 1:
        return ok[0]
    if len(ok) > 1:
        print(f'  ! {source} {y}-{m:02d}: tanggal berbeda-beda {ok}, tidak ditulis')
    return None

def hijri_now(today):
    idx = ANCHOR[0] + int((today - ANCHOR[1]).days // 29.530589)
    return idx // 12, idx % 12 + 1

def main():
    data = json.load(open(PATH, encoding='utf-8'))
    if '--cek' in sys.argv:
        y, m = map(int, sys.argv[sys.argv.index('--cek') + 1].split('-'))
        for s in SRC:
            r = find(s, y, m, verbose=True)
            print(f'HASIL {s} {y}-{m:02d}: {r}  (di data: {data.get(s, {}).get(f"{y}-{m:02d}")})')
        return
    y, m = hijri_now(dt.date.today())
    targets = [(y, m)]
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    targets.append((ny, nm))
    changed = []
    for s in SRC:
        for (ty, tm) in targets:
            k = f'{ty}-{tm:02d}'
            if k in data.get(s, {}):
                continue
            r = find(s, ty, tm, verbose=True)
            if r:
                data.setdefault(s, {})[k] = r.isoformat()
                changed.append(f'{s} {k} = {r.isoformat()}')
    if changed:
        for s in SRC:
            data[s] = dict(sorted(data.get(s, {}).items()))
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2); f.write('\n')
        print('DITAMBAHKAN:', '; '.join(changed))
        if os.environ.get('GITHUB_OUTPUT'):
            open(os.environ['GITHUB_OUTPUT'], 'a').write('changed=' + '; '.join(changed) + '\n')
    else:
        print('Tidak ada tanggal baru.')

if __name__ == '__main__':
    main()
