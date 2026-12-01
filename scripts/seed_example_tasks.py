"""
seed_example_tasks.py — Mengisi 5 tugas CONTOH ke database.

SEMUA tugas di sini berlabel "CONTOH — bukan tugas nyata" dan hanya dipakai
untuk menguji timer, prioritas, dan dashboard TANPA situs PTC sungguhan.
Reward kecil (0.0001–0.0005), durasi 10–30 detik.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules import db  # noqa: E402

TUGAS_CONTOH = [
    ("contoh-001", "CONTOH — Kunjungi Toko Contoh", 0.0005, "USD", 10),
    ("contoh-002", "CONTOH — Tonton Video Promo", 0.0002, "USD", 30),
    ("contoh-003", "CONTOH — Halaman Faucet Baru", 0.0001, "USD", 15),
    ("contoh-004", "CONTOH — Kunjungi Situs Demo", 0.0004, "USD", 20),
    ("contoh-005", "CONTOH — Lihat Penawaran Khusus", 0.0003, "USD", 25),
]


def main():
    db.init_db()
    site_id = db.tambah_site("Contoh PTC (Demo)", "contoh-ptc.test", adapter="example")
    ditambah = 0
    for task_id, nama, reward, mata_uang, durasi in TUGAS_CONTOH:
        _, baru = db.simpan_tugas(site_id, task_id, nama, reward, mata_uang, durasi,
                                  url=f"https://contoh-ptc.test/view/{task_id}")
        if baru:
            ditambah += 1
    print(f"Selesai: {ditambah} tugas contoh baru ditambahkan (total 5 tugas contoh).")
    print("Semua tugas contoh berlabel CONTOH — bukan tugas nyata.")


if __name__ == "__main__":
    main()
