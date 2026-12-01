"""
claim_manager.py — Mengelola klaim reward dengan kepatuhan sebagai default.

Dua mode:
1. MANUAL (default SEMUA situs): setelah timer selesai, pengguna menekan
   tombol CLAIM di dashboard setelah menonton iklan. Sistem mencatat klaim
   dan meminta transaction_id bila situs menampilkannya.
2. OTOMATIS: HANYA bila domain situs ada di ALLOWLIST_SITES DAN adapter
   menyatakan klaim_diizinkan() True dengan endpoint resmi. Respons server
   harus sukses + berisi transaction_id, baru reward dicatat.

DILARANG: menebak endpoint internal, memalsukan request klaim, double claim.
"""
import logging

import requests

from config import config
from modules import db

log = logging.getLogger("ptc.claim")


def situs_boleh_auto_claim(domain):
    """Cek apakah domain ada di allowlist klaim otomatis."""
    return domain.lower() in config.ALLOWLIST_SITES


def klaim_manual(task_id, transaction_id=None, catatan=None):
    """Klaim manual: catat klaim setelah pengguna menekan tombol CLAIM.

    Mengembalikan (berhasil, pesan, claim_id).
    """
    tugas = db.dapatkan_tugas(task_id)
    if not tugas:
        return False, f"Tugas #{task_id} tidak ditemukan.", None
    if tugas["status"] == "diklaim":
        return False, "Tugas sudah diklaim sebelumnya.", None
    if tugas["status"] not in ("selesai", "dikerjakan"):
        return False, (
            f"Tugas belum selesai ditonton (status: {tugas['status']}). "
            "Selesaikan timer dulu."
        ), None

    claim_id = db.catat_klaim(task_id, transaction_id, cara_klaim="manual",
                              status="terkonfirmasi" if transaction_id else "menunggu",
                              catatan=catatan)
    if claim_id is None and transaction_id:
        return False, "Transaction ID sudah pernah diklaim (double claim dicegah).", None
    db.ubah_status_tugas(task_id, "diklaim", kolom_waktu="klaim_at")
    db.tambah_notifikasi(
        "reward", f"Reward diklaim (manual): {tugas['nama_iklan']} "
                  f"({tugas['reward']} {tugas['mata_uang']})."
    )
    log.info("Klaim manual tugas %s dicatat (claim #%s).", task_id, claim_id)
    return True, "Klaim manual tercatat.", claim_id


def klaim_otomatis(task_id, adapter):
    """Klaim otomatis via endpoint resmi — HANYA untuk situs allowlist.

    Mengembalikan (berhasil, pesan, claim_id).
    """
    tugas = db.dapatkan_tugas(task_id)
    if not tugas:
        return False, f"Tugas #{task_id} tidak ditemukan.", None
    domain = tugas["site_domain"].lower()

    if not situs_boleh_auto_claim(domain):
        return False, (
            f"Klaim otomatis ditolak: {domain} tidak ada di ALLOWLIST_SITES. "
            "Pakai klaim manual."
        ), None
    if not adapter.klaim_diizinkan():
        return False, (
            f"Klaim otomatis ditolak: adapter {domain} tidak menyatakan "
            "klaim otomatis diizinkan secara tertulis."
        ), None
    endpoint = adapter.endpoint_klaim()
    if not endpoint:
        return False, "Klaim otomatis ditolak: tidak ada endpoint resmi yang terdokumentasi.", None
    if tugas["status"] == "diklaim":
        return False, "Tugas sudah diklaim sebelumnya.", None

    try:
        resp = requests.post(endpoint, json={"task_id": tugas["task_id_eksternal"]}, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:  # noqa: BLE001 - error jaringan/API bervariasi
        log.error("Klaim otomatis tugas %s gagal: %s", task_id, e)
        return False, f"Klaim otomatis gagal (error jaringan/API): {e}", None

    if not data.get("success"):
        return False, f"Server menolak klaim: {data.get('message', 'tanpa pesan')}", None
    transaction_id = data.get("transaction_id")
    if not transaction_id:
        # Respons ambigu (sukses tapi tanpa ID transaksi) — JANGAN catat reward.
        log.warning("Klaim tugas %s: respons sukses tanpa transaction_id.", task_id)
        return False, "Respons server ambigu (tanpa transaction_id). Reward TIDAK dicatat.", None

    claim_id = db.catat_klaim(task_id, transaction_id, cara_klaim="api",
                              status="terkonfirmasi")
    if claim_id is None:
        return False, "Transaction ID sudah pernah diklaim (double claim dicegah).", None
    db.ubah_status_tugas(task_id, "diklaim", kolom_waktu="klaim_at")
    db.tambah_notifikasi(
        "reward", f"Reward diklaim (API resmi): {tugas['nama_iklan']} "
                  f"({tugas['reward']} {tugas['mata_uang']})."
    )
    return True, "Klaim otomatis berhasil dan terverifikasi.", claim_id
