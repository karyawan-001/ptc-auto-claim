# PTC Auto Claim Assistant

Aplikasi pembantu tugas **Paid To Click (PTC)** untuk Android via **Termux** — dengan dashboard Flask lokal, scanner tugas, timer iklan nyata, klaim manual, dan pencatat reward FaucetPay.

> **Baca dulu: `docs/LEGAL-DAN-KEPATUHAN.md`.** Kebanyakan situs PTC melarang otomatisasi di ToS mereka. Sistem ini default ke **mode semi-otomatis** (scanner baca saja + timer + klaim manual) dan **TIDAK** menyediakan CAPTCHA solver, bypass Cloudflare, proxy rotation, atau pemalsuan aktivitas apa pun.

## Fitur

- **Task Scanner** — membaca daftar tugas PTC dari situs terdaftar (satu adapter per situs).
- **Task Detector** — parsing nama, reward, durasi, status, dan tombol View/Visit dari HTML (selektor per adapter).
- **Auto Timer** — hitung mundur nyata sesuai durasi wajib iklan (pause/resume, tanpa percepatan).
- **Claim Manager** — klaim manual (default) + klaim otomatis **hanya** untuk situs di allowlist dengan bukti izin tertulis.
- **CAPTCHA Detector** — deteksi CAPTCHA/Cloudflare → hentikan otomatisasi + tampilkan CAPTCHA ALERT.
- **FaucetPay Tracker** — catat pembayaran (manual + impor CSV), total hanya dari data terkonfirmasi. Username default: `bangbung96`.
- **Reward Calculator** — total, rata-rata per tugas, estimasi (selalu berlabel "estimasi, bukan jaminan").
- **Prioritas Reward** — 4 mode: Highest Reward, Shortest Duration, Best Reward Per Minute (default), Manual.
- **Dashboard Flask** — http://127.0.0.1:5000 (login password, 10 menu/tombol sesuai spesifikasi).
- **Notifikasi** — termux-notification (bila termux-api tersedia) + tersimpan di dashboard.

## Instalasi cepat (Termux)

```bash
pkg update -y && pkg upgrade -y
pkg install -y python git sqlite termux-api
git clone https://github.com/karyawan-001/ptc-auto-claim
cd ptc-auto-claim
bash scripts/termux-setup.sh
# Edit .env — WAJIB ganti DASHBOARD_PASSWORD!
python main.py --check
python main.py --dashboard
```

Buka di browser HP: **http://127.0.0.1:5000**

Panduan lengkap: [`docs/INSTALL-TERMUX.md`](docs/INSTALL-TERMUX.md)

## Penggunaan CLI

```bash
python main.py --check                # periksa konfigurasi + dependensi
python main.py --scan                 # pindai semua situs
python main.py --scan --site contoh-ptc.test
python main.py --run                  # jalankan antrean semi-otomatis
python main.py --timer --task 1       # timer satu tugas
python main.py --dashboard            # jalankan dashboard
```

## Struktur

```
ptc-auto-claim/
├── main.py                 # CLI
├── config.py               # baca .env + validasi (MODE=auto butuh allowlist)
├── modules/                # db, task_scanner, task_detector, browser_manager,
│                           # ad_timer, claim_manager, captcha_detector,
│                           # faucetpay_tracker, reward_calculator, notification, priority
├── adapters/               # base_adapter + example_ptc_adapter (CONTOH)
├── dashboard/              # app.py Flask + templates + static
├── docs/                   # INSTALL-TERMUX, ADAPTER-GUIDE, FAUCETPAY-GUIDE,
│                           # LEGAL-DAN-KEPATUHAN, TROUBLESHOOTING
├── scripts/                # seed_example_tasks.py, termux-setup.sh
└── tests/                  # test_smoke.py
```

## Mode browser

| Mode | Status |
|---|---|
| `manual` (default) | Buka URL lewat `termux-open` / manual. Selalu bekerja. |
| `playwright` | **Eksperimental.** Playwright resmi TIDAK mendukung Android/Termux. Butuh paket komunitas `amv-playwright` + Chromium Termux (belum teruji). |
| `selenium` | Opsional, butuh selenium + chromedriver. |

## FaucetPay — penting

FaucetPay API adalah **API pemilik faucet**, bukan API auto-claim pengguna. Tidak ada endpoint resmi untuk mengklaim reward PTC. Modul FaucetPay di sini hanya **mencatat** pembayaran yang diterima (manual + impor CSV). Jangan pernah menyimpan password FaucetPay. Detail: [`docs/FAUCETPAY-GUIDE.md`](docs/FAUCETPAY-GUIDE.md)

## Batasan (jujur)

Lihat [`LIMITATIONS.md`](LIMITATIONS.md) — Playwright resmi tidak jalan di Termux, tidak ada adapter situs PTC nyata (hanya contoh), penghasilan tidak dijamin, Android bisa mematikan proses latar.

## Pengujian

```bash
python -m unittest tests.test_smoke -v
```

Hasil pengujian lokal ada di [`BUILD-REPORT.md`](BUILD-REPORT.md).
