"""
task_detector.py — Mendeteksi tugas PTC dari HTML halaman daftar tugas.

PENTING: modul ini TIDAK mengasumsikan satu struktur HTML untuk semua situs.
Semua selektor CSS datang dari adapter situs yang bersangkutan (lihat
adapters/base_adapter.py). Bila situs tidak dikenal, detektor menolak bekerja
daripada menebak-nebak struktur halaman.
"""
import re

from bs4 import BeautifulSoup


def _angka(teks):
    """Ambil angka pertama dari teks (mendukung koma desimal). Kembalikan float/None."""
    if teks is None:
        return None
    cocok = re.search(r"(\d+(?:[.,]\d+)?)", str(teks).replace(" ", ""))
    if not cocok:
        return None
    try:
        return float(cocok.group(1).replace(",", "."))
    except ValueError:
        return None


def _durasi_ke_detik(teks):
    """Ubah teks durasi ('30', '30s', '1:30', '2 min') menjadi detik."""
    if teks is None:
        return 0
    teks = str(teks).strip().lower()
    # Format menit:detik, mis. 1:30
    m = re.match(r"^(\d+):(\d{1,2})$", teks)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    angka = _angka(teks)
    if angka is None:
        return 0
    if "min" in teks or "menit" in teks:
        return int(angka * 60)
    return int(angka)


def deteksi_tugas(html, selektor):
    """Parsing HTML daftar tugas memakai selektor dari adapter.

    selektor (dict) berisi kunci:
      baris: selektor CSS tiap baris tugas (wajib)
      nama, reward, durasi, status, tombol, url: selektor di dalam tiap baris
      teks_selesai: daftar kata yang menandakan tugas sudah selesai/diklaim
      mata_uang_default: mis. 'USD'

    Mengembalikan list dict tugas:
      {task_id, nama, reward, mata_uang, durasi_detik, status, url}
    Tugas berstatus selesai/diklaim DILEWATI (tidak dikembalikan).
    """
    if not selektor or not selektor.get("baris"):
        raise ValueError("Selektor 'baris' wajib diisi oleh adapter.")
    soup = BeautifulSoup(html, "html.parser")
    kata_selesai = [k.lower() for k in selektor.get("teks_selesai", ["done", "claimed", "completed", "selesai", "diklaim"])]
    hasil = []

    for i, baris in enumerate(soup.select(selektor["baris"])):
        def ambil(kunci):
            sel = selektor.get(kunci)
            if not sel:
                return None
            el = baris.select_one(sel)
            return el.get_text(strip=True) if el else None

        def ambil_url():
            sel = selektor.get("url") or selektor.get("tombol")
            if not sel:
                return None
            el = baris.select_one(sel)
            if el is None:
                return None
            if el.name == "a":
                return el.get("href")
            tautan = el.select_one("a")
            return tautan.get("href") if tautan else None

        nama = ambil("nama") or f"Tugas {i + 1}"
        status_teks = (ambil("status") or "").lower()
        if any(kata in status_teks for kata in kata_selesai):
            continue  # Tugas sudah selesai/diklaim — lewati.

        reward = _angka(ambil("reward")) or 0.0
        mata_uang = selektor.get("mata_uang_default", "USD")
        # Coba kenali mata uang dari teks reward (USD, USDT, BTC, dsb).
        teks_reward = ambil("reward") or ""
        m_uang = re.search(r"\b(USD|USDT|BTC|ETH|LTC|DOGE|TRX|XRP|SAT|Satoshi)\b", teks_reward, re.I)
        if m_uang:
            mata_uang = m_uang.group(1).upper()

        durasi = _durasi_ke_detik(ambil("durasi"))
        task_id = baris.get("data-task-id") or baris.get("data-id") or ambil("task_id")
        if not task_id:
            # Fallback deterministik: hash dari nama + url.
            task_id = f"auto-{abs(hash((nama, ambil_url() or ''))) % 10**8}"

        hasil.append({
            "task_id": str(task_id),
            "nama": nama,
            "reward": reward,
            "mata_uang": mata_uang,
            "durasi_detik": durasi,
            "status": "baru",
            "url": ambil_url(),
        })
    return hasil


def hitung_tugas_baru(daftar_tugas, id_sudah_dikerjakan):
    """Saring daftar tugas: buang yang id-nya sudah pernah dikerjakan."""
    sudah = set(id_sudah_dikerjakan)
    return [t for t in daftar_tugas if t["task_id"] not in sudah]
