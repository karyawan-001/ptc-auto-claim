# Troubleshooting

## Dashboard tidak bisa dibuka (http://127.0.0.1:5000)

- Pastikan dashboard sedang jalan: `python main.py --dashboard` (jangan tutup terminal Termux).
- Pastikan tidak ada error `DASHBOARD_PASSWORD masih default` — ganti password di `.env`.
- Coba port lain di `.env`: `DASHBOARD_PORT=5001`, lalu buka `http://127.0.0.1:5001`.
- Buka dari browser di HP yang sama (bukan dari HP/laptop lain — dashboard hanya listen di `127.0.0.1`).

## `python main.py --check` menampilkan peringatan MODE=auto

- `MODE=auto` ditolak bila `ALLOWLIST_SITES` kosong. Itu disengaja.
- Solusi: ubah `.env` menjadi `MODE=semi_auto` (disarankan), atau isi allowlist dengan domain yang terbukti mengizinkan otomatisasi.

## Scanner kosong (0 tugas ditemukan)

- Periksa situs terdaftar: dashboard → Settings → Website Status.
- Periksa adapter situs itu: apakah selektor CSS di adapter masih cocok dengan HTML situs saat ini? Situs sering mengubah layout — sesuaikan selektor (lihat `docs/ADAPTER-GUIDE.md`).
- Periksa koneksi internet HP.
- Periksa log: `logs/ptc.log` dan halaman Dashboard (bagian "Log Terakhir").
- Bila muncul CAPTCHA di log: selesaikan verifikasi manual dulu (lihat bawah).

## termux-open gagal / iklan tidak terbuka otomatis

- Pastikan aplikasi **Termux:API** terpasang dan `pkg install termux-api` sudah dijalankan.
- Fallback: mode manual menampilkan URL di log/dashboard — buka URL itu sendiri di browser HP.
- Di VM/komputer (bukan Android), `termux-open` memang tidak ada — itu normal, sistem menampilkan URL untuk dibuka manual.

## Playwright tidak tersedia

- Normal di Termux. Playwright resmi **tidak mendukung Android**.
- Mode manual tidak butuh Playwright sama sekali — biarkan `BROWSER_MODE=manual`.
- Bila ingin mencoba jalur eksperimental `amv-playwright` + Chromium Termux, baca `docs/INSTALL-TERMUX.md` bagian 11. Belum teruji oleh kami.

## CAPTCHA muncul terus

- Itu tanda situs mencurigai pola akses. **Jangan** mencoba bypass.
- Selesaikan verifikasi manual di browser, lalu tekan "CAPTCHA Selesai" di dashboard.
- Kurangi frekuensi scan: naikkan `SCAN_DELAY_SECONDS` di `.env` (mis. 10).
- Jangan memindai terlalu sering — jeda antar scan beberapa menit.

## Klaim manual ditolak ("Tugas belum selesai ditonton")

- Timer harus selesai dulu sampai status tugas menjadi `selesai`.
- Bila timer ter-pause, tekan RESUME di dashboard.
- Bila browser tertutup di tengah jalan, timer ikut pause — buka lagi iklannya dan resume.

## Klaim otomatis ditolak

- Cek `.env`: `MODE=auto` dan domain situs ada di `ALLOWLIST_SITES`.
- Cek adapter: `klaim_diizinkan()` harus `True` dengan endpoint resmi.
- Bila salah satu tidak terpenuhi, sistem **sengaja** menolak — pakai klaim manual.

## Impor CSV FaucetPay gagal

- Periksa header CSV: wajib ada kolom tanggal, sumber, jumlah (boleh `date`, `source`, `amount`).
- Pastikan file benar-benar CSV (bukan Excel .xlsx) dan ukuran di bawah 5 MB.
- Periksa pesan error di dashboard setelah impor — baris yang gagal disebutkan nomornya.

## Database rusak / ingin mulai dari nol

```bash
rm database/ptc.db
python main.py --check
python scripts/seed_example_tasks.py
```

Semua data tugas, klaim, dan pembayaran lokal akan hilang — ekspor dulu bila perlu.

## Termux mati / dashboard berhenti sendiri

- Android mematikan proses latar untuk hemat baterai (termasuk di Android 8).
- Jalankan `termux-wake-lock` sebelum menjalankan dashboard.
- Matikan optimasi baterai untuk Termux di Pengaturan Android → Aplikasi → Termux → Baterai → "Tidak dioptimalkan" (nama menu berbeda tiap HP).
- Pertimbangkan Termux:Boot untuk auto-start (lihat `docs/INSTALL-TERMUX.md` bagian 10).

## Error `ModuleNotFoundError: No module named 'flask'`

- Pastikan virtual environment aktif: `source venv/bin/activate` (prompt berubah ada `(venv)`).
- Lalu: `pip install -r requirements.txt`.
