# Legal & Kepatuhan — WAJIB DIBACA

## 1. Kebanyakan situs PTC melarang otomatisasi

Hampir semua situs Paid-To-Click menulis di Terms of Service (ToS) mereka bahwa **bot, auto-clicker, dan otomatisasi dilarang**. Pelanggaran bisa berakibat:

- Akun diblokir / dibanned.
- Reward yang sudah dikumpulkan **hangus / tidak dibayar**.
- Alamat / IP masuk daftar blokir.

Karena itu sistem ini **default ke mode semi-otomatis**:

- Scanner hanya **membaca** daftar tugas (tidak mengklik, tidak mengklaim).
- Timer hanya **menghitung mundur** waktu menonton yang sebenarnya.
- Klaim butuh **tombol konfirmasi manual** di dashboard.

## 2. Klaim otomatis hanya dengan bukti izin

Klaim otomatis (`MODE=auto`) hanya aktif bila:

1. Domain situs ada di `ALLOWLIST_SITES` di `.env`, **DAN**
2. Adapter situs menyatakan `klaim_diizinkan() == True` dengan endpoint resmi yang terdokumentasi.

Allowlist default **KOSONG**. Jangan mengisinya berdasarkan asumsi — isi hanya bila kamu punya **bukti izin tertulis** dari situs (pasal ToS, halaman bantuan, atau email resmi dari pengelola situs).

## 3. Yang DILARANG KERAS di sistem ini

Sistem ini **sengaja tidak menyediakan** dan **tidak akan pernah** menyediakan:

- CAPTCHA solver atau layanan penyelesaian CAPTCHA pihak ketiga.
- Bypass Cloudflare / challenge keamanan apa pun.
- Proxy rotation atau VPN untuk menghindari pembatasan.
- Manipulasi fingerprint browser / spoofing user-agent.
- Pemalsuan waktu menonton, impresi, atau event aktivitas.
- Multi-account farming (satu orang banyak akun).
- Menebak endpoint internal situs untuk klaim.
- Membagikan cookie / sesi login browser ke pihak lain.

Bila kamu menemukan kode atau saran yang mengarah ke sana, itu bukan bagian dari proyek ini — laporkan.

## 4. CAPTCHA & verifikasi manusia

Bila CAPTCHA / Cloudflare challenge muncul:

1. Otomatisasi **berhenti total**.
2. Dashboard menampilkan **CAPTCHA ALERT**.
3. Kamu menyelesaikan verifikasi **sendiri secara manual** di browser.
4. Tekan **"CAPTCHA Selesai"** di dashboard untuk melanjutkan antrean.

Jangan pernah mencoba menyelesaikan CAPTCHA dengan alat otomatis.

## 5. Penghasilan tidak dijamin

- Reward PTC umumnya **sangat kecil** (fraksi sen per iklan).
- Estimasi di dashboard adalah **perkiraan dari data historis**, bukan janji.
- Situs bisa berhenti membayar, mengubah reward, atau menutup kapan saja.
- Jangan pernah membayar untuk "upgrade" / "membership" situs PTC demi penghasilan lebih besar tanpa riset — banyak yang berujung penipuan.

## 6. Tanggung jawab pengguna

- Baca ToS tiap situs PTC sebelum menggunakannya dengan alat ini.
- Gunakan **satu akun per situs** sesuai aturan situs.
- Jangan membagikan kredensial login situs PTC ke siapa pun, termasuk ke dalam repo ini.
- Bila situs melarang alat bantu apa pun, **ikuti aturan situs** — matikan mode otomatis untuk situs itu.

## 7. Ringkasan aturan main

| Hal | Aturan |
|---|---|
| Scanner | Boleh — hanya membaca daftar tugas |
| Timer | Boleh — hitung mundur nyata |
| Klaim manual | Boleh — kamu menekan tombol setelah menonton |
| Klaim otomatis | Hanya situs allowlist + bukti izin tertulis |
| CAPTCHA solver / bypass | DILARANG |
| Proxy / fingerprint spoofing | DILARANG |
| Multi-account | DILARANG |
| Password FaucetPay di repo | DILARANG (jangan pernah) |
