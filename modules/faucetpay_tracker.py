"""
faucetpay_tracker.py — Pencatat pembayaran FaucetPay + client API pemilik faucet.

PENTING — BEDAKAN DUA HAL INI:
1. DOMPET FaucetPay pengguna (username bangbung96): tempat reward PTC
   dibayarkan. Modul ini MENCATAT pembayaran yang diterima (manual + impor
   CSV dari ekspor riwayat FaucetPay). Total dihitung HANYA dari data
   terkonfirmasi.
2. API FaucetPay PEMILIK FAUCET: untuk orang yang MEMPUNYAI faucet sendiri
   (membayar user dari faucet-nya). BUKAN API auto-claim untuk pengguna
   biasa — TIDAK ADA endpoint resmi untuk mengklaim reward PTC.

Aturan keamanan:
- JANGAN PERNAH menyimpan password FaucetPay.
- JANGAN memanggil /send tanpa konfirmasi eksplisit (default DIBLOKIR).
"""
import csv
import io
import logging

import requests

from config import config
from modules import db

log = logging.getLogger("ptc.faucetpay")

API_V1 = "https://faucetpay.io/api/v1"
API_V2 = "https://faucetpay.io/api/v2"


# ---------- Pencatatan pembayaran ----------

def catat_pembayaran_manual(sumber, jumlah, mata_uang, tanggal, catatan=None):
    """Catat satu pembayaran masuk secara manual (status pending dulu)."""
    return db.catat_pembayaran(
        sumber, jumlah, mata_uang, tanggal, status="pending",
        faucetpay_username=config.FAUCETPAY_USERNAME, catatan=catatan,
    )


def impor_csv(isi_csv):
    """Impor riwayat pembayaran dari CSV ekspor FaucetPay.

    Format kolom yang diharapkan (header fleksibel, case-insensitive):
      tanggal/date, sumber/source, jumlah/amount, mata_uang/currency,
      status (opsional), catatan/note (opsional)

    Mengembalikan (jumlah_diimpor, list_error).
    """
    pembaca = csv.DictReader(io.StringIO(isi_csv))
    if not pembaca.fieldnames:
        return 0, ["File CSV kosong atau tanpa header."]
    header = {h.strip().lower(): h for h in pembaca.fieldnames if h}
    kolom = {
        "tanggal": header.get("tanggal") or header.get("date"),
        "sumber": header.get("sumber") or header.get("source"),
        "jumlah": header.get("jumlah") or header.get("amount"),
        "mata_uang": header.get("mata_uang") or header.get("currency"),
        "status": header.get("status"),
        "catatan": header.get("catatan") or header.get("note"),
    }
    if not kolom["tanggal"] or not kolom["sumber"] or not kolom["jumlah"]:
        return 0, ["Kolom wajib tidak ditemukan: butuh tanggal, sumber, jumlah."]
    diimpor, error = 0, []
    for i, baris in enumerate(pembaca, start=2):
        try:
            jumlah = float(str(baris[kolom["jumlah"]]).replace(",", "."))
            db.catat_pembayaran(
                sumber=baris[kolom["sumber"]],
                jumlah=jumlah,
                mata_uang=(baris[kolom["mata_uang"]] if kolom["mata_uang"] else "USD") or "USD",
                tanggal=baris[kolom["tanggal"]],
                status=(baris[kolom["status"]] if kolom["status"] else "pending") or "pending",
                faucetpay_username=config.FAUCETPAY_USERNAME,
                catatan=baris[kolom["catatan"]] if kolom["catatan"] else None,
            )
            diimpor += 1
        except (ValueError, TypeError, KeyError) as e:
            error.append(f"Baris {i}: {e}")
    log.info("Impor CSV FaucetPay: %d pembayaran diimpor, %d error.", diimpor, len(error))
    return diimpor, error


def pembayaran_belum_dibayar():
    """Daftar pembayaran berstatus pending (belum terkonfirmasi)."""
    return db.daftar_pembayaran(status="pending")


def total_terkonfirmasi(mata_uang=None):
    """Total pembayaran terkonfirmasi, opsional per mata uang."""
    semua = db.daftar_pembayaran(status="terkonfirmasi")
    total = {}
    for p in semua:
        total[p["mata_uang"]] = total.get(p["mata_uang"], 0.0) + p["jumlah"]
    if mata_uang:
        return total.get(mata_uang.upper(), 0.0)
    return total


# ---------- Client API pemilik faucet (opsional, nonaktif tanpa API key) ----------

def _api_key_ada():
    return bool(config.FAUCETPAY_API_KEY)


def api_v1_panggil(aksi, params=None):
    """Panggil FaucetPay API v1 (form-encoded, api_key per faucet).

    Aksi yang didukung (read-only): getbalance, checkaddress, payouts, currencies.
    Mengembalikan dict respons atau {'error': ...}.
    """
    if not _api_key_ada():
        return {"error": "FAUCETPAY_API_KEY kosong — API pemilik faucet nonaktif."}
    data = {"api_key": config.FAUCETPAY_API_KEY, "action": aksi}
    if params:
        data.update(params)
    try:
        resp = requests.post(API_V1, data=data, timeout=20)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:  # noqa: BLE001
        return {"error": f"API v1 gagal: {e}"}


def api_v2_panggil(path, params=None):
    """Panggil FaucetPay API v2 (Bearer, scoped key). Read-only bila key read-only."""
    if not _api_key_ada():
        return {"error": "FAUCETPAY_API_KEY kosong — API pemilik faucet nonaktif."}
    headers = {"Authorization": f"Bearer {config.FAUCETPAY_API_KEY}"}
    try:
        resp = requests.get(f"{API_V2}{path}", headers=headers, params=params or {}, timeout=20)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:  # noqa: BLE001
        return {"error": f"API v2 gagal: {e}"}


def cek_saldo_faucet():
    """Cek saldo faucet (HANYA bila user punya faucet sendiri + API key)."""
    if config.FAUCETPAY_API_VERSION == "v2":
        return api_v2_panggil("/balance")
    return api_v1_panggil("getbalance")


def cek_alamat(alamat, mata_uang="BTC"):
    """Cek apakah alamat terdaftar di FaucetPay (API owner)."""
    if config.FAUCETPAY_API_VERSION == "v2":
        return api_v2_panggil("/checkaddress", {"address": alamat, "currency": mata_uang})
    return api_v1_panggil("checkaddress", {"address": alamat, "currency": mata_uang})


def kirim_dana(alamat, jumlah, mata_uang="BTC"):
    """Kirim dana dari faucet ke user — DIBLOKIR secara default.

    Fungsi ini sengaja mengembalikan error kecuali FAUCETPAY_ALLOW_SEND=true
    di .env DAN pengguna mengonfirmasi di dashboard. JANGAN dipakai untuk
    auto-claim; ini hanya untuk pemilik faucet yang membayar user-nya.
    """
    if not config.FAUCETPAY_ALLOW_SEND:
        return {"error": "Pengiriman dana DIBLOKIR (FAUCETPAY_ALLOW_SEND=false). "
                         "Aktifkan hanya bila Anda pemilik faucet dan sudah konfirmasi."}
    if config.FAUCETPAY_API_VERSION == "v2":
        return {"error": "Pengiriman via API v2 belum diimplementasikan — pakai dashboard FaucetPay."}
    return api_v1_panggil("send", {"to": alamat, "amount": jumlah, "currency": mata_uang})
