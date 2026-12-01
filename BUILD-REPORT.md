# BUILD REPORT — PTC Auto Claim Assistant

**Tanggal build:** 2 Desember 2026
**Lokasi:** `~/workspace/ptc-auto-claim/`
**Status:** Selesai dibangun & diuji lokal di VM (Tahap 2–9). Repo GitHub BELUM dibuat (tugas parent agent).

## Daftar file (41 file)

| Kelompok | File |
|---|---|
| Root | `main.py`, `config.py`, `requirements.txt`, `README.md`, `LIMITATIONS.md`, `BUILD-REPORT.md`, `.env.example`, `.gitignore` |
| Modul (12) | `modules/__init__.py`, `db.py`, `task_scanner.py`, `task_detector.py`, `browser_manager.py`, `ad_timer.py`, `claim_manager.py`, `captcha_detector.py`, `faucetpay_tracker.py`, `reward_calculator.py`, `notification.py`, `priority.py` |
| Adapter (5) | `adapters/__init__.py`, `base_adapter.py`, `example_ptc_adapter.py`, `example_selectors.json`, `sample_tasks.html` |
| Dashboard (10) | `dashboard/app.py`, `templates/` (base, index, tasks, history, rewards, settings, login), `static/` (style.css, app.js) |
| Script (2) | `scripts/seed_example_tasks.py`, `scripts/termux-setup.sh` |
| Docs (5) | `docs/INSTALL-TERMUX.md`, `docs/ADAPTER-GUIDE.md`, `docs/FAUCETPAY-GUIDE.md`, `docs/LEGAL-DAN-KEPATUHAN.md`, `docs/TROUBLESHOOTING.md` |
| Test (1) | `tests/test_smoke.py` |
| Placeholder (2) | `database/.gitkeep`, `logs/.gitkeep` |

## Arsitektur singkat

- **Mode default: SEMI-OTOMATIS.** Scanner hanya membaca daftar tugas; timer hitung mundur nyata; klaim butuh tombol manual di dashboard. `MODE=auto` ditolak bila `ALLOWLIST_SITES` kosong (divalidasi di `config.py`).
- **Browser berlapis:** MANUAL (default, `termux-open`) → PLAYWRIGHT eksperimental (`amv-playwright`, belum teruji) → SELENIUM opsional. Tanpa stealth/fingerprint spoofing.
- **Anti double claim:** `UNIQUE(site_id, task_id_eksternal)` di tasks dan `UNIQUE(transaction_id)` di claims.
- **FaucetPay:** tracker pencatatan (manual + impor CSV) + client API owner opsional (v1/v2, nonaktif tanpa key). `kirim_dana()` diblokir kecuali `FAUCETPAY_ALLOW_SEND=true`. Username default `bangbung96` (data nyata Nandita).
- **CAPTCHA:** hanya deteksi (reCAPTCHA/hCaptcha/Cloudflare/dll) → berhenti total + notifikasi + lanjut hanya setelah user menandai "selesai manual". Tanpa solver/bypass.

## Hasil pengujian di VM

| Pengujian | Hasil | Bukti |
|---|---|---|
| `py_compile` 20 file .py | ✅ LOLOS | `PY_COMPILE OK` |
| Smoke test `python -m unittest tests.test_smoke` | ✅ **23/23 LOLOS** | `Ran 23 tests in 6.9s — OK` |
| `python main.py --check` | ✅ LOLOS (exit 0) | Mode semi_auto, FaucetPay bangbung96, API nonaktif, allowlist kosong, semua paket OK; Playwright tidak terpasang (opsional) |
| Seed 5 tugas contoh | ✅ | `5 tugas contoh baru ditambahkan` |
| Scan adapter contoh vs `sample_tasks.html` | ✅ | ditemukan=4, baru=4 (1 baris "Done" dilewati); pindai ulang: baru=0 (UNIQUE bekerja) |
| Timer 10 detik tugas ex-001 | ✅ | Berjalan 10,0 detik nyata (tidak dipercepat), status → `selesai` |
| Klaim manual + double claim | ✅ | Klaim tercatat (claim #1, 0.0005 USD); klaim kedua ditolak |
| Klaim manual sebelum timer selesai | ✅ ditolak | Test: tugas status `baru` tidak bisa diklaim |
| Dashboard Flask | ✅ | Login page 200; `/api/status` tanpa login → 401; login POST → 302; `/api/status` setelah login → statistik nyata (9 tugas, 0.0005 USD terkonfirmasi); `/api/tasks` → 9; index → 200 |
| Impor CSV FaucetPay | ✅ | 2 baris diimpor (1 pending + 1 terkonfirmasi); CSV tanpa kolom wajib ditolak |
| Prioritas 4 mode | ✅ | highest_reward / shortest_duration / best_rpm / manual + filter status baru |
| Timer pause/resume | ✅ | Timer dijeda tidak berkurang; resume melanjutkan |
| Deteksi CAPTCHA | ✅ | reCAPTCHA, Cloudflare, dan halaman normal (tidak terdeteksi) |
| MODE=auto tanpa allowlist | ✅ ditolak | `validasi()` mengembalikan error ALLOWLIST_SITES kosong |
| Secret scan | ✅ bersih | Tidak ada API key/password/token di file; tidak ada file `.env` |

## Bug yang ditemukan & diperbaiki saat pengujian

1. **Test `test_highest_reward` salah ekspektasi** — `urutkan_tugas()` tidak memfilter status (itu tugas `saring_tugas_layak()`). Test diperbaiki: urutan mentah (id 4, reward 0.0009) + hasil tersaring (id 1).
2. **pip install ditolak PEP 668** (externally-managed environment) di VM — diatasi dengan `--break-system-packages` untuk pengujian lokal. Di Termux, instalasi memakai venv (`scripts/termux-setup.sh`), jadi masalah ini tidak muncul.

## Jujur belum teruji (hanya bisa di HP Android / situs PTC asli)

- `termux-open` dan `termux-notification` (butuh aplikasi Termux:API di HP).
- Mode Playwright (`amv-playwright` + Chromium Termux) — belum terinstal/diuji di mana pun.
- Login ke situs PTC sungguhan dan struktur HTML aslinya (adapter nyata belum ada — hanya contoh).
- CAPTCHA / Cloudflare challenge sungguhan.
- Pembayaran FaucetPay sungguhan (impor CSV dari akun asli Nandita).
- Daya tahan baterai, wake-lock, dan Termux:Boot di Android 8.
- Dashboard di browser HP Android (baru diuji via curl di VM).

## Masih butuh Nandita

Buat repo GitHub + push; isi `.env` (ganti `DASHBOARD_PASSWORD` dari default!); login situs PTC yang dipakai + struktur HTML situs itu untuk membuat adapter nyata; ekspor CSV riwayat FaucetPay (bila mau impor pembayaran); uji `termux-open` + `amv-playwright` di HP Android 8; putuskan situs mana (bila ada) yang terbukti mengizinkan otomatisasi sebelum mengisi allowlist.
