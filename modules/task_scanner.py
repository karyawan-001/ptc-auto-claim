"""
task_scanner.py — Orkestrasi pemindaian daftar tugas dari semua situs terdaftar.

Scanner HANYA MEMBACA daftar tugas. Ia tidak membuka iklan, tidak mengklaim,
dan tidak mengirim event apa pun ke situs. Ada jeda sopan antar request
(default 5 detik) agar tidak membebani server situs.
"""
import logging
import time

import requests

from adapters.example_ptc_adapter import ExamplePTCAdapter
from config import config
from modules import db
from modules.captcha_detector import deteksi_captcha

log = logging.getLogger("ptc.scanner")

# Registry adapter: nama adapter (kolom sites.adapter) -> kelas adapter.
# Tambahkan adapter baru di sini saat membuat adapter situs sungguhan.
REGISTRY_ADAPTER = {
    "example": ExamplePTCAdapter,
}


def dapatkan_adapter(nama_adapter):
    """Kembalikan instance adapter berdasarkan nama. None bila tidak dikenal."""
    kelas = REGISTRY_ADAPTER.get(nama_adapter)
    return kelas() if kelas else None


def ambil_html(url, timeout=20):
    """Ambil halaman dengan requests (User-Agent browser biasa, tanpa spoofing).

    Mengembalikan (html, error). error=None bila berhasil.
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 8.0; Mobile) "
            "PTC-Auto-Claim-Assistant/1.0 (semi-otomatis; scanner baca saja)"
        ),
        "Accept": "text/html,application/xhtml+xml",
    }
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        return resp.text, None
    except requests.RequestException as e:
        return None, str(e)


def pindai_situs(site, html_override=None):
    """Pindai satu situs. Kembalikan dict ringkasan.

    html_override: HTML yang sudah diambil (dipakai untuk pengujian dengan
    sample_tasks.html, agar scanner tidak perlu akses jaringan).
    """
    adapter = dapatkan_adapter(site["adapter"])
    ringkasan = {
        "site_id": site["id"],
        "domain": site["domain"],
        "ditemukan": 0,
        "baru": 0,
        "captcha": False,
        "error": None,
    }
    if adapter is None:
        ringkasan["error"] = f"Adapter tidak dikenal: {site['adapter']}"
        log.error(ringkasan["error"])
        return ringkasan

    html = html_override
    if html is None:
        html, error = ambil_html(adapter.url_daftar_tugas())
        if error:
            ringkasan["error"] = error
            log.error("Gagal memindai %s: %s", site["domain"], error)
            return ringkasan

    terdeteksi, jenis, bukti = deteksi_captcha(html, adapter.url_daftar_tugas())
    if terdeteksi:
        ringkasan["captcha"] = True
        ringkasan["error"] = f"CAPTCHA terdeteksi ({jenis}). Pemindaian dihentikan."
        log.warning("CAPTCHA di %s: %s", site["domain"], jenis)
        db.tambah_notifikasi("captcha", f"CAPTCHA terdeteksi di {site['domain']} ({jenis}). Selesaikan manual.")
        return ringkasan

    try:
        daftar = adapter.daftar_tugas(html)
    except Exception as e:  # noqa: BLE001 - struktur HTML tak terduga
        ringkasan["error"] = f"Gagal parsing daftar tugas: {e}"
        log.error(ringkasan["error"])
        return ringkasan

    ringkasan["ditemukan"] = len(daftar)
    for tugas in daftar:
        _, baru = db.simpan_tugas(
            site["id"], tugas["task_id"], tugas["nama"], tugas["reward"],
            tugas["mata_uang"], tugas["durasi_detik"], tugas.get("url"),
        )
        if baru:
            ringkasan["baru"] += 1
    db.tandai_site_dicek(site["id"])
    log.info("Pindai %s: %d ditemukan, %d baru", site["domain"], ringkasan["ditemukan"], ringkasan["baru"])
    return ringkasan


def pindai_semua(html_per_domain=None):
    """Pindai semua situs aktif. html_per_domain: {domain: html} untuk pengujian.

    Mengembalikan list ringkasan per situs. Ada jeda antar situs.
    """
    html_per_domain = html_per_domain or {}
    hasil = []
    for site in db.daftar_sites():
        hasil.append(pindai_situs(site, html_override=html_per_domain.get(site["domain"])))
        time.sleep(config.SCAN_DELAY_SECONDS)
    total_baru = sum(h["baru"] for h in hasil)
    if total_baru:
        db.tambah_notifikasi("tugas_baru", f"{total_baru} tugas PTC baru ditemukan dari {len(hasil)} situs.")
    return hasil
