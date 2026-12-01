# LIMITATIONS — Batasan yang Diketahui (Jujur)

Dokumen ini mencatat semua yang sistem ini **TIDAK BISA** atau **BELUM TERUJI**. Baca sebelum memakai.

## 1. Playwright resmi TIDAK mendukung Android/Termux

- Installer Playwright menolak platform `android` ("Unsupported platform: android").
- Chromium glibc bawaan Playwright tidak bisa jalan di libc Bionic Termux.
- Satu-satunya jalur yang diklaim komunitas adalah paket pihak ketiga **`amv-playwright`** (dulu `termux-playwright`) yang memakai Chromium native Termux — ini **BUKAN Playwright resmi** dan **belum teruji oleh kami** di HP mana pun.
- Karena itu mode browser default adalah **MANUAL** (`termux-open` / buka URL sendiri), yang selalu bekerja tanpa Playwright.
- Jalur lain (proot-distro Ubuntu chroot, Termux-X11 + playwright-core) bersifat eksperimental dan berat untuk HP.

## 2. FaucetPay tidak punya API auto-claim pengguna

- FaucetPay API (v1 dan v2) adalah **API pemilik faucet** — untuk orang yang punya faucet sendiri dan membayar user-nya.
- **Tidak ada endpoint resmi** untuk pengguna biasa mengklaim reward PTC atau membaca riwayat penghasilan akunnya sendiri.
- Modul FaucetPay di repo ini hanya **mencatat** pembayaran (manual + impor CSV ekspor riwayat). Total dihitung hanya dari data terkonfirmasi.
- Client API owner di `faucetpay_tracker.py` nonaktif tanpa API key, dan fungsi `kirim_dana()` **diblokir** kecuali `FAUCETPAY_ALLOW_SEND=true` (tetap butuh konfirmasi).

## 3. Tidak ada adapter situs PTC nyata

- Repo ini hanya berisi **adapter CONTOH** (`adapters/example_ptc_adapter.py`) + halaman HTML contoh (`adapters/sample_tasks.html`) dengan 5 tugas fiktif.
- **Tidak ada selektor HTML situs PTC nyata** yang di-hardcode — strukturnya tidak diketahui dan berbeda tiap situs.
- Untuk memakai situs sungguhan, buat adapter sendiri (lihat `docs/ADAPTER-GUIDE.md`) dan sesuaikan selektor dengan HTML situs tersebut. Situs bisa mengubah layout kapan saja — adapter harus dirawat.

## 4. Kepatuhan: mode default semi-otomatis

- Kebanyakan situs PTC **melarang otomatisasi/bot** di ToS mereka.
- Klaim otomatis hanya untuk situs di allowlist **dengan bukti izin tertulis**; allowlist default kosong.
- Sistem ini **sengaja tidak menyediakan**: CAPTCHA solver, bypass Cloudflare, proxy rotation, manipulasi fingerprint, pemalsuan waktu menonton/impresi/event aktivitas, multi-account farming, dan tebakan endpoint internal.
- Bila situs memblokir akun karena pelanggaran ToS, itu risiko pengguna — baca `docs/LEGAL-DAN-KEPATUHAN.md`.

## 5. Penghasilan tidak dijamin

- Reward PTC umumnya sangat kecil (fraksi sen per iklan).
- Estimasi di dashboard dihitung dari rata-rata historis — **bukan janji**.
- Situs bisa berhenti membayar, mengubah reward, atau menutup kapan saja.

## 6. Android bisa mematikan proses latar

- Termux + dashboard Flask bisa dimatikan Android untuk hemat baterai — termasuk di **Android 8** (HP Nandita).
- `termux-wake-lock` dan mematikan optimasi baterai untuk Termux membantu, tetapi **bukan jaminan**.
- Chromium di Android 8 (untuk mode Playwright eksperimental) juga belum teruji dan bisa bermasalah.

## 7. Yang hanya bisa diuji di HP / situs nyata

- `termux-open` dan `termux-notification` (butuh aplikasi Termux:API).
- Login ke situs PTC sungguhan dan struktur HTML aslinya.
- CAPTCHA / Cloudflare challenge sungguhan.
- Pembayaran FaucetPay sungguhan (impor CSV dari akun asli).
- Daya tahan baterai + wake-lock selama live/scan panjang.
- `amv-playwright` + Chromium di Android 8.
