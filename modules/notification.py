"""
notification.py — Notifikasi peristiwa penting.

Saluran:
1. termux-notification (paket termux-api) bila tersedia di Android —
   gagal diam-diam bila tidak ada (bukan error).
2. SELALU disimpan ke tabel notifications + tampilkan di dashboard.
3. Log file.

JANGAN kirim notifikasi ke layanan luar (email/Telegram/dll) tanpa izin user.
"""
import logging
import shutil
import subprocess

from modules import db

log = logging.getLogger("ptc.notif")

JENIS_VALID = (
    "tugas_baru", "tugas_selesai", "reward", "captcha",
    "situs_gangguan", "error_koneksi", "pembayaran",
)


def kirim(jenis, pesan, termux=True):
    """Kirim notifikasi: simpan ke DB + log + (opsional) termux-notification."""
    if jenis not in JENIS_VALID:
        jenis = "tugas_baru"
    notif_id = db.tambah_notifikasi(jenis, pesan)
    log.info("[%s] %s", jenis, pesan)
    if termux:
        _termux_notify(jenis, pesan)
    return notif_id


def _termux_notify(jenis, pesan):
    """Notifikasi Android via termux-notification. Gagal diam-diam bila tak ada."""
    cmd = shutil.which("termux-notification")
    if not cmd:
        return False
    judul = {
        "tugas_baru": "PTC: Tugas baru",
        "tugas_selesai": "PTC: Tugas selesai",
        "reward": "PTC: Reward dikonfirmasi",
        "captcha": "PTC: CAPTCHA terdeteksi!",
        "situs_gangguan": "PTC: Situs gangguan",
        "error_koneksi": "PTC: Error koneksi",
        "pembayaran": "PTC: Pembayaran masuk",
    }.get(jenis, "PTC Assistant")
    try:
        subprocess.run(
            [cmd, "--title", judul, "--content", pesan[:500], "--id", f"ptc-{jenis}"],
            check=False, timeout=10,
        )
        return True
    except (subprocess.SubprocessError, OSError):
        return False


# --- Shortcut per peristiwa ---

def tugas_baru(jumlah):
    return kirim("tugas_baru", f"{jumlah} tugas PTC baru ditemukan.")


def tugas_selesai(nama_iklan):
    return kirim("tugas_selesai", f"Tugas selesai: {nama_iklan}.")


def reward_terkonfirmasi(nama_iklan, reward, mata_uang):
    return kirim("reward", f"Reward terkonfirmasi: {nama_iklan} — {reward} {mata_uang}.")


def captcha_terdeteksi(domain, jenis):
    return kirim("captcha", f"CAPTCHA terdeteksi di {domain} ({jenis}). "
                            "Otomatisasi dihentikan — selesaikan verifikasi secara manual.")


def situs_gangguan(domain, alasan):
    return kirim("situs_gangguan", f"Situs {domain} mengalami gangguan: {alasan}")


def error_koneksi(pesan):
    return kirim("error_koneksi", f"Error koneksi: {pesan}")


def pembayaran_masuk(sumber, jumlah, mata_uang):
    return kirim("pembayaran", f"Pembayaran terverifikasi dari {sumber}: {jumlah} {mata_uang}.")
