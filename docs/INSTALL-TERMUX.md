# Instalasi Termux — PTC Auto Claim Assistant

Panduan copy-paste dari nol. Semua perintah dijalankan di aplikasi **Termux** (Android).

## 1. Instal Termux

1. Instal aplikasi **Termux** dari F-Droid (disarankan) atau Google Play.
2. Buka Termux, izinkan akses penyimpanan bila diminta:
   ```bash
   termux-setup-storage
   ```

## 2. Update & instal paket dasar

```bash
pkg update -y && pkg upgrade -y
pkg install -y python git sqlite termux-api
```

`termux-api` dibutuhkan untuk notifikasi Android (`termux-notification`) dan membuka URL (`termux-open`). Instal juga aplikasi **Termux:API** dari F-Droid.

## 3. Clone repository

```bash
git clone https://github.com/karyawan-001/ptc-auto-claim
cd ptc-auto-claim
```

## 4. Virtual environment + dependensi

```bash
python -m venv --system-site-packages venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

> Kenapa `--system-site-packages`? Beberapa paket Termux (mis. lxml) lebih stabil dari paket sistem daripada dari pip.

Atau jalankan semuanya otomatis:

```bash
bash scripts/termux-setup.sh
```

## 5. Konfigurasi .env

```bash
cp .env.example .env
nano .env
```

Yang **wajib** diubah:

- `DASHBOARD_PASSWORD` — ganti dari `ganti-password-ini`.
- `SECRET_KEY` — ganti dengan string acak apa saja.

Yang sebaiknya dicek:

- `FAUCETPAY_USERNAME` — sudah terisi `bangbung96`.
- `MODE` — biarkan `semi_auto` (aman).
- `BROWSER_MODE` — biarkan `manual` (selalu bekerja).
- `ALLOWLIST_SITES` — biarkan kosong (klaim manual saja).

## 6. Periksa sistem

```bash
python main.py --check
```

Perintah ini memeriksa konfigurasi, membuat database, dan memeriksa paket Python. Perbaiki peringatan yang muncul sebelum lanjut.

## 7. Isi tugas contoh (opsional, untuk latihan)

```bash
python scripts/seed_example_tasks.py
```

Lima tugas CONTOH akan muncul di dashboard — bukan tugas nyata, hanya untuk menguji timer dan klaim manual.

## 8. Jalankan dashboard

```bash
python main.py --dashboard
```

Buka di browser HP: **http://127.0.0.1:5000** — lalu login dengan `DASHBOARD_PASSWORD` dari `.env`.

## 9. Alur kerja harian (mode semi-otomatis)

1. Di dashboard, tekan **TASK SCANNER** — daftar tugas dari situs terdaftar akan muncul.
2. Tekan **START AUTO TASK** — tugas terbaik (sesuai prioritas) dibuka di browser HP lewat `termux-open`, timer berjalan.
3. Tonton iklan sampai timer selesai.
4. Tekan **MANUAL CLAIM** pada tugas yang selesai, isi Transaction ID bila situs menampilkannya.
5. Cek **Rewards** untuk total reward terkonfirmasi dan impor CSV FaucetPay.

Atau dari CLI:

```bash
python main.py --scan        # pindai semua situs
python main.py --run         # jalankan antrean semi-otomatis
python main.py --timer --task 1   # timer satu tugas
```

## 10. Agar Termux tetap jalan (wake-lock + auto-start)

```bash
termux-wake-lock
```

Untuk auto-start saat HP menyala, instal **Termux:Boot** dan buat script `~/.termux/boot/start-ptc.sh`:

```bash
#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock
cd ~/ptc-auto-claim
source venv/bin/activate
python main.py --dashboard
```

> Peringatan jujur: Android (termasuk Android 8) bisa mematikan proses latar Termux kapan saja untuk hemat baterai. Wake-lock membantu, tetapi bukan jaminan. Periksa dashboard secara berkala.

## 11. Playwright (EKSPERIMENTAL — baca dulu)

Playwright **resmi TIDAK mendukung Android/Termux** — installernya menolak platform `android` dan Chromium glibc-nya tidak jalan di libc Bionic Termux.

Satu-satunya jalur yang diklaim komunitas adalah paket pihak ketiga **`amv-playwright`** (dulu `termux-playwright`) yang memakai Chromium native Termux:

```bash
pkg install chromium
pip install amv-playwright
```

Kemudian di `.env`:

```
BROWSER_MODE=playwright
PLAYWRIGHT_CHROMIUM_PATH=/data/data/com.termux/files/usr/bin/chromium-browser
```

**Status: belum teruji oleh kami, di HP mana pun.** Coba dengan satu tugas contoh dulu. Bila gagal, kembali ke `BROWSER_MODE=manual` — mode manual selalu bekerja dan tidak butuh Playwright sama sekali.

Jalur lain (lebih berat, tidak disarankan di HP): proot-distro Ubuntu chroot, atau Termux-X11 + `playwright-core` dengan `executable_path` ke chromium Termux.

## 12. Menambah situs PTC

Lihat **docs/ADAPTER-GUIDE.md**. Ringkasnya: buat adapter baru untuk situs itu, daftarkan di `modules/task_scanner.py` (REGISTRY_ADAPTER), lalu tambahkan situs ke database.
