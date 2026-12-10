# Data Dhiyaul Umma

Repo ini hanya berisi **data tanggal awal bulan Hijriyah** untuk aplikasi Dhiyaul Umma (tanpa kode aplikasi).
Aplikasi mengunduh `hijri.json` setiap kali dibuka, jadi perubahan di sini langsung sampai ke semua pengguna (kedua edisi) tanpa perlu membuat APK baru.

## Pembaruan otomatis
Robot GitHub Actions (`.github/workflows/perbarui-hijri.yml`) berjalan **tiap 3 jam**: membaca berita pengumuman awal bulan dari LF-PBNU (NU) dan Kemenag/sidang isbat lewat Google News, memeriksa tanggalnya, lalu menambahkannya sendiri ke `hijri.json`. Tidak perlu mengedit manual.

Tanggal hanya ditulis bila: acuannya jelas, bukan berita prediksi, tanggalnya masuk akal, dan disebut situs resmi (nu.or.id / kemenag.go.id) atau minimal dua media berbeda. Tanggal yang sudah ada tidak pernah ditimpa. Riwayat kerja robot terlihat di tab **Actions**.

## Cara menambah atau membetulkan tanggal secara manual (bila perlu)
1. Buka file `hijri.json`, tekan ikon pensil (Edit).
2. Tambahkan satu baris di bagian `"nu"` (pengumuman LF-PBNU) dan/atau `"kemenag"` (Kalender Hijriah Indonesia / sidang isbat).
   Contoh 1 Sya'ban 1448 jatuh 9 Januari 2027:
   ```
   "1448-08": "2027-01-09"
   ```
   - Bulan: 01 Muharram, 02 Shafar, 03 Rabiul Awal, 04 Rabiul Akhir, 05 Jumadal Ula, 06 Jumadal Akhirah, 07 Rajab, 08 Sya'ban, 09 Ramadhan, 10 Syawal, 11 Dzulqa'dah, 12 Dzulhijjah.
   - Setiap baris diakhiri koma, **kecuali baris terakhir** di dalam kurung kurawal `{ }`.
3. Tekan **Commit changes**.

Aplikasi menolak tanggal yang salah format atau tidak masuk akal (misalnya meleset lebih dari 3 hari), sehingga salah ketik tidak merusak kalender.

**Repo ini harus Public** agar aplikasi bisa membacanya. Jangan simpan data pribadi di sini.
