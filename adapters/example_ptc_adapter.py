"""
example_ptc_adapter.py — Adapter CONTOH (bukan situs nyata).

Adapter ini mem-parsing halaman daftar tugas GENERIK (tabel/baris dengan
kolom nama, reward, durasi, status, tombol View). Selektor CSS-nya bisa
diubah lewat file adapters/example_selectors.json tanpa mengubah kode.

Gunakan adapter ini sebagai:
1. Template saat membuat adapter untuk situs PTC sungguhan.
2. Bahan pengujian scanner (dengan adapters/sample_tasks.html).

JANGAN menganggap selektor di sini cocok untuk situs PTC nyata mana pun.
Struktur HTML tiap situs berbeda — sesuaikan selektornya (lihat
docs/ADAPTER-GUIDE.md).
"""
import json
import os

from adapters.base_adapter import BasePTCAdapter

_DIR = os.path.dirname(os.path.abspath(__file__))
_FILE_SELEKTOR = os.path.join(_DIR, "example_selectors.json")

SELEKTOR_DEFAULT = {
    "baris": "table.ptc-tasks tbody tr.task-row",
    "nama": "td.task-name",
    "reward": "td.task-reward",
    "durasi": "td.task-duration",
    "status": "td.task-status",
    "tombol": "td.task-action a.btn-view",
    "url": "td.task-action a.btn-view",
    "teks_selesai": ["done", "claimed", "completed", "selesai", "diklaim"],
    "mata_uang_default": "USD",
}


def muat_selektor():
    """Muat selektor dari JSON bila ada; bila tidak, pakai default."""
    if os.path.exists(_FILE_SELEKTOR):
        try:
            with open(_FILE_SELEKTOR, "r", encoding="utf-8") as f:
                data = json.load(f)
            gabung = dict(SELEKTOR_DEFAULT)
            gabung.update(data)
            return gabung
        except (json.JSONDecodeError, OSError):
            pass
    return dict(SELEKTOR_DEFAULT)


class ExamplePTCAdapter(BasePTCAdapter):
    """Adapter contoh untuk halaman daftar tugas generik."""

    def nama(self):
        return "Contoh PTC (Demo)"

    def domain(self):
        return "contoh-ptc.test"

    def butuh_login(self):
        return False  # Halaman contoh tidak butuh login.

    def selektor(self):
        return muat_selektor()

    def url_daftar_tugas(self):
        return "https://contoh-ptc.test/ptc"

    def klaim_diizinkan(self):
        # Situs contoh TIDAK mengizinkan klaim otomatis (tidak ada buktinya).
        return False
