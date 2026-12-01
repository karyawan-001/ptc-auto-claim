# Panduan FaucetPay

## 1. Bedakan dompet vs API pemilik faucet

Ini bagian yang paling sering salah paham — baca dengan teliti.

### Dompet FaucetPay (pengguna biasa — INI KAMU)

- **FaucetPay adalah dompet** tempat situs PTC membayarkan reward kamu.
- Username kamu: **`bangbung96`**.
- Situs PTC membayar ke username/alamat kamu; kamu melihatnya di riwayat akun FaucetPay.
- **TIDAK ADA API resmi** untuk pengguna biasa yang bisa dipakai untuk mengklaim reward PTC secara otomatis atau membaca riwayat penghasilan akun sendiri.
- Modul `faucetpay_tracker.py` bagian pencatatan (manual + impor CSV) adalah untuk dompet ini.

### API FaucetPay (pemilik faucet — BUKAN KAMU, kecuali kamu punya faucet)

- API ini untuk orang yang **memiliki faucet sendiri** dan membayar user dari faucet-nya.
- v1: `api_key` per faucet, POST form-encoded ke `https://faucetpay.io/api/v1`.
- v2: scoped key (read/send/manage/admin), Bearer, ke `https://faucetpay.io/api/v2`.
- Endpoint: `/send` (bayar user), `/checkaddress`, `/getbalance`, `/payouts`, `/currencies`. Limit ~60 request/menit.
- Client API di `faucetpay_tracker.py` (`api_v1_panggil`, `api_v2_panggil`, `cek_saldo_faucet`, `cek_alamat`) **nonaktif** bila `FAUCETPAY_API_KEY` kosong — dan memang seharusnya kosong bila kamu bukan pemilik faucet.
- **Jangan** menganggap API ini sebagai "API auto-claim PTC". Bukan.

## 2. Cara mencatat pembayaran yang diterima

### Cara A — Catat manual

Di dashboard (halaman Rewards) belum ada form manual; catat lewat Python:

```bash
python - <<'PY'
from modules import db
from modules.faucetpay_tracker import catat_pembayaran_manual
db.init_db()
catat_pembayaran_manual("NamaSitusPTC", 0.0015, "USD", "2026-12-02", "Pembayaran ke bangbung96")
print("Tercatat (status pending — konfirmasi setelah muncul di FaucetPay).")
PY
```

### Cara B — Impor CSV dari ekspor riwayat FaucetPay (disarankan)

1. Login ke **faucetpay.io** di browser.
2. Buka riwayat transaksi / history, ekspor sebagai **CSV**.
3. Pastikan CSV punya kolom: `tanggal`, `sumber`, `jumlah` (header boleh juga `date`, `source`, `amount`; mata uang opsional `mata_uang`/`currency`; status opsional).
4. Di dashboard → **Rewards** → unggah file CSV (maks 5 MB).
5. Pembayaran yang diimpor berstatus `pending` — ubah ke `terkonfirmasi` setelah kamu melihatnya di akun FaucetPay:

```bash
python - <<'PY'
from modules import db
db.ubah_status_pembayaran(1, "terkonfirmasi")  # ganti 1 dengan id pembayaran
PY
```

## 3. Melihat total & pembayaran belum dibayar

- Dashboard → **Rewards**: total klaim terkonfirmasi, total pembayaran terkonfirmasi, per situs, dan daftar pembayaran pending.
- Total dihitung **HANYA dari data terkonfirmasi** — angka yang belum terkonfirmasi tidak masuk total.

## 4. Keamanan

- **JANGAN PERNAH menyimpan password FaucetPay** di `.env`, di database, atau di mana pun dalam repo ini.
- **JANGAN mengaktifkan `FAUCETPAY_ALLOW_SEND=true`** kecuali kamu pemilik faucet dan paham risikonya. Fungsi `kirim_dana()` diblokir secara default.
- API key pemilik faucet (bila ada) hanya di `.env`, tidak pernah di-commit.
- Deposit/Merchant API FaucetPay butuh persetujuan admin FaucetPay — tidak dibahas di sini karena di luar kebutuhan pengguna biasa.
