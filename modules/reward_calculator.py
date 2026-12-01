"""
reward_calculator.py — Menghitung reward dari data yang BENAR-BENAR ada.

Sumber data: klaim terkonfirmasi + pembayaran terkonfirmasi.
Bila data kosong, hasilnya 0 + pesan "belum ada data" — JANGAN mengarang angka.
Estimasi penghasilan SELALU diberi label "estimasi, bukan jaminan".
"""
from collections import defaultdict

from modules import db


def total_reward_terkonfirmasi():
    """Total reward dari klaim terkonfirmasi, dikelompokkan per mata uang."""
    total = defaultdict(float)
    for klaim in db.daftar_klaim(limit=10_000):
        if klaim["status"] == "terkonfirmasi":
            total[klaim["mata_uang"]] += float(klaim["reward"] or 0)
    return dict(total)


def total_pembayaran_terkonfirmasi():
    """Total pembayaran FaucetPay terkonfirmasi, per mata uang."""
    total = defaultdict(float)
    for p in db.daftar_pembayaran(status="terkonfirmasi"):
        total[p["mata_uang"]] += float(p["jumlah"] or 0)
    return dict(total)


def rata_rata_per_tugas():
    """Rata-rata reward per tugas yang sudah diklaim (terkonfirmasi).

    Mengembalikan dict per mata uang, atau {} bila belum ada data.
    """
    jumlah = defaultdict(float)
    hitung = defaultdict(int)
    for klaim in db.daftar_klaim(limit=10_000):
        if klaim["status"] == "terkonfirmasi":
            jumlah[klaim["mata_uang"]] += float(klaim["reward"] or 0)
            hitung[klaim["mata_uang"]] += 1
    return {m: jumlah[m] / hitung[m] for m in jumlah}


def statistik_harian():
    """Total reward terkonfirmasi per tanggal klaim (berdasarkan klaim_at tugas)."""
    total = defaultdict(float)
    for tugas in db.daftar_tugas(status="diklaim", limit=10_000):
        tanggal = (tugas.get("klaim_at") or "")[:10] or "tanpa-tanggal"
        total[tanggal] += float(tugas["reward"] or 0)
    return dict(sorted(total.items()))


def total_per_situs():
    """Total reward terkonfirmasi per situs."""
    total = defaultdict(float)
    for tugas in db.daftar_tugas(status="diklaim", limit=10_000):
        total[tugas["site_nama"]] += float(tugas["reward"] or 0)
    return dict(sorted(total.items(), key=lambda x: -x[1]))


def estimasi_penghasilan(tugas_tersedia):
    """Estimasi penghasilan dari tugas yang tersedia.

    Rumus: rata-rata reward historis x jumlah tugas tersedia.
    Mengembalikan (estimasi_per_mata_uang, catatan). Bila belum ada data
    historis, estimasi = 0 dengan catatan yang jelas.
    """
    rata = rata_rata_per_tugas()
    if not rata:
        return {}, "Belum ada data historis — estimasi tidak dapat dihitung."
    estimasi = {m: rata[m] * len(tugas_tersedia) for m in rata}
    return estimasi, (
        "Estimasi, bukan jaminan: dihitung dari rata-rata reward historis "
        f"({len(tugas_tersedia)} tugas tersedia). Penghasilan nyata tergantung "
        "situs, ketersediaan tugas, dan apakah klaim disetujui."
    )


def ringkasan():
    """Ringkasan lengkap untuk dashboard."""
    return {
        "total_klaim_terkonfirmasi": total_reward_terkonfirmasi(),
        "total_pembayaran_terkonfirmasi": total_pembayaran_terkonfirmasi(),
        "rata_rata_per_tugas": rata_rata_per_tugas(),
        "total_per_situs": total_per_situs(),
        "statistik_harian": statistik_harian(),
        "tugas_ditemukan": db.hitung_tugas(),
        "tugas_selesai": db.hitung_tugas("selesai") + db.hitung_tugas("diklaim"),
        "tugas_diklaim": db.hitung_tugas("diklaim"),
    }
