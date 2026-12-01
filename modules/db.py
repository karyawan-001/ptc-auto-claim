"""
db.py — Lapisan database SQLite (stdlib saja, tanpa ORM).

Tabel:
- sites: situs PTC yang terdaftar + adapter + status allowlist.
- tasks: tugas iklan yang ditemukan (UNIQUE per site + task eksternal).
- claims: klaim reward (UNIQUE transaction_id = pencegah double claim).
- payments: pembayaran yang diterima (manual / impor CSV FaucetPay).
- notifications: riwayat notifikasi.
- settings: pengaturan key-value sederhana.
"""
import os
import sqlite3
from datetime import datetime

from config import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    domain TEXT NOT NULL UNIQUE,
    adapter TEXT NOT NULL DEFAULT 'example',
    allowlist_auto INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'aktif',
    terakhir_dicek TEXT,
    dibuat_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id INTEGER NOT NULL REFERENCES sites(id),
    task_id_eksternal TEXT NOT NULL,
    nama_iklan TEXT NOT NULL,
    reward REAL NOT NULL DEFAULT 0,
    mata_uang TEXT NOT NULL DEFAULT 'USD',
    durasi_detik INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'baru',
    url TEXT,
    ditemukan_at TEXT NOT NULL,
    selesai_at TEXT,
    klaim_at TEXT,
    UNIQUE(site_id, task_id_eksternal)
);

CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES tasks(id),
    transaction_id TEXT UNIQUE,
    cara_klaim TEXT NOT NULL DEFAULT 'manual',
    status TEXT NOT NULL DEFAULT 'menunggu',
    dikonfirmasi_at TEXT,
    catatan TEXT
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sumber TEXT NOT NULL,
    jumlah REAL NOT NULL,
    mata_uang TEXT NOT NULL DEFAULT 'USD',
    tanggal TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    faucetpay_username TEXT,
    catatan TEXT
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jenis TEXT NOT NULL,
    pesan TEXT NOT NULL,
    dibaca INTEGER NOT NULL DEFAULT 0,
    dibuat_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    kunci TEXT PRIMARY KEY,
    nilai TEXT
);
"""

# Status tugas yang diizinkan.
STATUS_TUGAS = ("baru", "dikerjakan", "selesai", "diklaim", "gagal", "captcha")


def _koneksi(path=None):
    """Buka koneksi SQLite (buat folder database bila belum ada)."""
    db_path = path or config.DB_PATH
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None):
    """Buat semua tabel bila belum ada. Aman dipanggil berulang."""
    conn = _koneksi(path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def sekarang():
    """Waktu sekarang dalam format ISO (UTC)."""
    return datetime.utcnow().isoformat(timespec="seconds")


# ---------- Situs ----------

def tambah_site(nama, domain, adapter="example", allowlist_auto=False):
    """Daftarkan situs baru. Kembalikan id situs (atau id lama bila sudah ada)."""
    conn = _koneksi()
    try:
        cur = conn.execute(
            "INSERT OR IGNORE INTO sites (nama, domain, adapter, allowlist_auto, status, dibuat_at)"
            " VALUES (?, ?, ?, ?, 'aktif', ?)",
            (nama, domain.lower(), adapter, 1 if allowlist_auto else 0, sekarang()),
        )
        conn.commit()
        if cur.lastrowid:
            return cur.lastrowid
        row = conn.execute("SELECT id FROM sites WHERE domain = ?", (domain.lower(),)).fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def daftar_sites(status="aktif"):
    """Semua situs terdaftar (opsional filter status)."""
    conn = _koneksi()
    try:
        rows = conn.execute(
            "SELECT * FROM sites WHERE status = ? ORDER BY nama", (status,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def dapatkan_site(site_id=None, domain=None):
    """Ambil satu situs berdasarkan id atau domain."""
    conn = _koneksi()
    try:
        if site_id is not None:
            row = conn.execute("SELECT * FROM sites WHERE id = ?", (site_id,)).fetchone()
        else:
            row = conn.execute("SELECT * FROM sites WHERE domain = ?", (domain.lower(),)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def tandai_site_dicek(site_id):
    """Perbarui waktu terakhir situs dipindai."""
    conn = _koneksi()
    try:
        conn.execute("UPDATE sites SET terakhir_dicek = ? WHERE id = ?", (sekarang(), site_id))
        conn.commit()
    finally:
        conn.close()


# ---------- Tugas ----------

def simpan_tugas(site_id, task_id_eksternal, nama_iklan, reward, mata_uang,
                 durasi_detik, url=None):
    """Simpan tugas baru; bila sudah ada (site+id eksternal), kembalikan id lama.

    Mengembalikan (task_id, baru) — baru=True bila baris benar-benar disisipkan.
    """
    conn = _koneksi()
    try:
        cur = conn.execute(
            "INSERT OR IGNORE INTO tasks"
            " (site_id, task_id_eksternal, nama_iklan, reward, mata_uang,"
            "  durasi_detik, status, url, ditemukan_at)"
            " VALUES (?, ?, ?, ?, ?, ?, 'baru', ?, ?)",
            (site_id, task_id_eksternal, nama_iklan, float(reward), mata_uang,
             int(durasi_detik), url, sekarang()),
        )
        conn.commit()
        if cur.lastrowid:
            return cur.lastrowid, True
        row = conn.execute(
            "SELECT id FROM tasks WHERE site_id = ? AND task_id_eksternal = ?",
            (site_id, task_id_eksternal),
        ).fetchone()
        return (row["id"] if row else None), False
    finally:
        conn.close()


def ubah_status_tugas(task_id, status, kolom_waktu=None):
    """Ubah status tugas. kolom_waktu: 'selesai_at' atau 'klaim_at' (diisi sekarang)."""
    if status not in STATUS_TUGAS:
        raise ValueError(f"Status tugas tidak dikenal: {status}")
    conn = _koneksi()
    try:
        if kolom_waktu in ("selesai_at", "klaim_at"):
            conn.execute(
                f"UPDATE tasks SET status = ?, {kolom_waktu} = ? WHERE id = ?",
                (status, sekarang(), task_id),
            )
        else:
            conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
        conn.commit()
    finally:
        conn.close()


def dapatkan_tugas(task_id):
    """Ambil satu tugas beserta nama situsnya."""
    conn = _koneksi()
    try:
        row = conn.execute(
            "SELECT t.*, s.nama AS site_nama, s.domain AS site_domain"
            " FROM tasks t JOIN sites s ON s.id = t.site_id WHERE t.id = ?",
            (task_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def daftar_tugas(status=None, site_id=None, limit=200):
    """Daftar tugas, opsional filter status/situs, terbaru dulu."""
    conn = _koneksi()
    try:
        sql = ("SELECT t.*, s.nama AS site_nama, s.domain AS site_domain"
               " FROM tasks t JOIN sites s ON s.id = t.site_id WHERE 1=1")
        params = []
        if status:
            sql += " AND t.status = ?"
            params.append(status)
        if site_id:
            sql += " AND t.site_id = ?"
            params.append(site_id)
        sql += " ORDER BY t.ditemukan_at DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def hitung_tugas(status=None):
    """Jumlah tugas, opsional per status."""
    conn = _koneksi()
    try:
        if status:
            row = conn.execute("SELECT COUNT(*) c FROM tasks WHERE status = ?", (status,)).fetchone()
        else:
            row = conn.execute("SELECT COUNT(*) c FROM tasks").fetchone()
        return row["c"]
    finally:
        conn.close()


# ---------- Klaim ----------

def catat_klaim(task_id, transaction_id=None, cara_klaim="manual", status="menunggu",
                catatan=None):
    """Catat klaim. transaction_id UNIQUE — double claim ditolak (kembalikan None).

    Mengembalikan id klaim, atau None bila transaction_id sudah tercatat.
    """
    conn = _koneksi()
    try:
        try:
            cur = conn.execute(
                "INSERT INTO claims (task_id, transaction_id, cara_klaim, status, catatan)"
                " VALUES (?, ?, ?, ?, ?)",
                (task_id, transaction_id, cara_klaim, status, catatan),
            )
            conn.commit()
            return cur.lastrowid
        except sqlite3.IntegrityError:
            # transaction_id sudah ada = klaim ganda, tolak.
            return None
    finally:
        conn.close()


def konfirmasi_klaim(claim_id, status="terkonfirmasi"):
    """Tandai klaim terkonfirmasi (atau gagal) beserta waktunya."""
    conn = _koneksi()
    try:
        conn.execute(
            "UPDATE claims SET status = ?, dikonfirmasi_at = ? WHERE id = ?",
            (status, sekarang(), claim_id),
        )
        conn.commit()
    finally:
        conn.close()


def daftar_klaim(limit=200):
    """Riwayat klaim beserta nama tugasnya."""
    conn = _koneksi()
    try:
        rows = conn.execute(
            "SELECT c.*, t.nama_iklan, t.reward, t.mata_uang"
            " FROM claims c JOIN tasks t ON t.id = c.task_id"
            " ORDER BY c.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ---------- Pembayaran (FaucetPay tracker) ----------

def catat_pembayaran(sumber, jumlah, mata_uang, tanggal, status="pending",
                     faucetpay_username=None, catatan=None):
    """Catat satu pembayaran masuk. Kembalikan id pembayaran."""
    conn = _koneksi()
    try:
        cur = conn.execute(
            "INSERT INTO payments (sumber, jumlah, mata_uang, tanggal, status,"
            " faucetpay_username, catatan) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (sumber, float(jumlah), mata_uang, tanggal, status,
             faucetpay_username, catatan),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def daftar_pembayaran(status=None, limit=200):
    """Daftar pembayaran, opsional filter status."""
    conn = _koneksi()
    try:
        if status:
            rows = conn.execute(
                "SELECT * FROM payments WHERE status = ? ORDER BY tanggal DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM payments ORDER BY tanggal DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def ubah_status_pembayaran(payment_id, status):
    """Ubah status pembayaran (pending -> terkonfirmasi)."""
    if status not in ("pending", "terkonfirmasi", "gagal"):
        raise ValueError(f"Status pembayaran tidak dikenal: {status}")
    conn = _koneksi()
    try:
        conn.execute("UPDATE payments SET status = ? WHERE id = ?", (status, payment_id))
        conn.commit()
    finally:
        conn.close()


# ---------- Notifikasi ----------

def tambah_notifikasi(jenis, pesan):
    """Simpan notifikasi. Kembalikan id notifikasi."""
    conn = _koneksi()
    try:
        cur = conn.execute(
            "INSERT INTO notifications (jenis, pesan, dibuat_at) VALUES (?, ?, ?)",
            (jenis, pesan, sekarang()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def daftar_notifikasi(limit=50, hanya_belum_dibaca=False):
    """Daftar notifikasi, terbaru dulu."""
    conn = _koneksi()
    try:
        sql = "SELECT * FROM notifications"
        if hanya_belum_dibaca:
            sql += " WHERE dibaca = 0"
        sql += " ORDER BY id DESC LIMIT ?"
        rows = conn.execute(sql, (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def tandai_notifikasi_dibaca(notif_id=None):
    """Tandai satu (atau semua) notifikasi sebagai dibaca."""
    conn = _koneksi()
    try:
        if notif_id is None:
            conn.execute("UPDATE notifications SET dibaca = 1")
        else:
            conn.execute("UPDATE notifications SET dibaca = 1 WHERE id = ?", (notif_id,))
        conn.commit()
    finally:
        conn.close()


# ---------- Settings ----------

def set_setting(kunci, nilai):
    """Simpan pengaturan key-value."""
    conn = _koneksi()
    try:
        conn.execute(
            "INSERT INTO settings (kunci, nilai) VALUES (?, ?)"
            " ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai",
            (kunci, str(nilai)),
        )
        conn.commit()
    finally:
        conn.close()


def get_setting(kunci, default=None):
    """Ambil pengaturan key-value."""
    conn = _koneksi()
    try:
        row = conn.execute("SELECT nilai FROM settings WHERE kunci = ?", (kunci,)).fetchone()
        return row["nilai"] if row else default
    finally:
        conn.close()
