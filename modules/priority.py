"""
priority.py — Algoritma pemilihan tugas berdasarkan reward dan durasi.

4 mode:
  A. highest_reward  — reward terbesar dulu.
  B. shortest_duration — durasi tersingkat dulu.
  C. best_rpm — rasio reward per menit tertinggi dulu (DEFAULT).
  D. manual — tanpa pengurutan (pengguna memilih sendiri).

Filter umum: hanya tugas berstatus 'baru', belum diklaim, dan dalam batas
TASK_LIMIT_PER_DAY (dihitung dari tugas yang sudah dikerjakan hari ini).
"""
from datetime import datetime

from config import config


def _reward_per_menit(tugas):
    """Rasio reward per menit. Durasi 0 dianggap 1 detik agar tidak bagi nol."""
    durasi_menit = max(tugas.get("durasi_detik", 0), 1) / 60.0
    return float(tugas.get("reward", 0)) / durasi_menit


def urutkan_tugas(daftar_tugas, mode=None):
    """Urutkan daftar tugas sesuai mode prioritas."""
    mode = (mode or config.PRIORITY_MODE).lower()
    tugas = list(daftar_tugas)
    if mode == "highest_reward":
        return sorted(tugas, key=lambda t: float(t.get("reward", 0)), reverse=True)
    if mode == "shortest_duration":
        return sorted(tugas, key=lambda t: int(t.get("durasi_detik", 0)))
    if mode == "best_rpm":
        return sorted(tugas, key=_reward_per_menit, reverse=True)
    if mode == "manual":
        return tugas  # Urutan asli (apa adanya dari situs).
    raise ValueError(f"Mode prioritas tidak dikenal: {mode}")


def saring_tugas_layak(daftar_tugas, mode=None, hanya_allowlist=False, limit_harian=None):
    """Saring + urutkan tugas yang layak dikerjakan.

    - Hanya status 'baru'.
    - Bila hanya_allowlist=True, hanya situs yang ada di ALLOWLIST_SITES.
    - Batas harian: kurangi jumlah tugas yang sudah dikerjakan hari ini.
    """
    layak = [t for t in daftar_tugas if t.get("status") == "baru"]
    if hanya_allowlist:
        layak = [t for t in layak if t.get("site_domain", "").lower() in config.ALLOWLIST_SITES]
    batas = limit_harian if limit_harian is not None else config.TASK_LIMIT_PER_DAY
    return urutkan_tugas(layak, mode)[:max(batas, 0)]


def pilih_tugas_berikutnya(daftar_tugas, mode=None, hanya_allowlist=False):
    """Ambil satu tugas terbaik berikutnya, atau None bila tidak ada."""
    layak = saring_tugas_layak(daftar_tugas, mode, hanya_allowlist)
    return layak[0] if layak else None


def hitung_tugas_hari_ini(daftar_tugas):
    """Jumlah tugas yang ditemukan hari ini (berdasarkan ditemukan_at)."""
    hari_ini = datetime.utcnow().date().isoformat()
    return sum(1 for t in daftar_tugas if (t.get("ditemukan_at") or "")[:10] == hari_ini)
