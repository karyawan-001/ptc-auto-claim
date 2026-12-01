"""
config.py — Membaca konfigurasi dari file .env.

Semua rahasia (API key, password dashboard) HANYA dibaca dari .env.
File ini tidak pernah menyimpan nilai rahasia apa pun.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv belum terpasang; pakai environment variable sistem saja.
    pass


def _get(nama, default=None):
    """Ambil nilai environment variable, kosong dianggap tidak ada."""
    nilai = os.environ.get(nama, default)
    if nilai is None:
        return default
    nilai = str(nilai).strip()
    return nilai if nilai else default


def _get_int(nama, default):
    try:
        return int(_get(nama, default))
    except (TypeError, ValueError):
        return default


def _get_float(nama, default):
    try:
        return float(_get(nama, default))
    except (TypeError, ValueError):
        return default


def _get_bool(nama, default=False):
    nilai = _get(nama, None)
    if nilai is None:
        return default
    return nilai.lower() in ("1", "true", "ya", "yes", "on")


class Config:
    """Satu tempat untuk semua pengaturan aplikasi."""

    # --- Identitas FaucetPay (username publik, BUKAN password) ---
    FAUCETPAY_USERNAME = _get("FAUCETPAY_USERNAME", "bangbung96")

    # API pemilik faucet (owner-only). Kosong = fitur API nonaktif.
    # Ini BUKAN API auto-claim pengguna — lihat docs/FAUCETPAY-GUIDE.md.
    FAUCETPAY_API_KEY = _get("FAUCETPAY_API_KEY", "")
    FAUCETPAY_API_VERSION = _get("FAUCETPAY_API_VERSION", "v1")
    # Pengiriman dana via API DIBLOKIR kecuali flag ini true DAN konfirmasi manual.
    FAUCETPAY_ALLOW_SEND = _get_bool("FAUCETPAY_ALLOW_SEND", False)

    # --- Dashboard Flask ---
    DASHBOARD_HOST = _get("DASHBOARD_HOST", "127.0.0.1")
    DASHBOARD_PORT = _get_int("DASHBOARD_PORT", 5000)
    DASHBOARD_PASSWORD = _get("DASHBOARD_PASSWORD", "ganti-password-ini")
    SECRET_KEY = _get("SECRET_KEY", "ganti-secret-key-ini")

    # --- Mode operasi ---
    # semi_auto = scanner + timer + klaim manual (DEFAULT, aman).
    # auto = klaim otomatis HANYA untuk situs di ALLOWLIST_SITES.
    MODE = _get("MODE", "semi_auto").lower()
    # manual = buka iklan lewat termux-open/browser HP (DEFAULT).
    # playwright = eksperimental, butuh amv-playwright + chromium Termux.
    # selenium = opsional, butuh selenium + chromedriver.
    BROWSER_MODE = _get("BROWSER_MODE", "manual").lower()
    PLAYWRIGHT_CHROMIUM_PATH = _get(
        "PLAYWRIGHT_CHROMIUM_PATH",
        "/data/data/com.termux/files/usr/bin/chromium-browser",
    )

    # --- Batas dan prioritas ---
    TASK_LIMIT_PER_DAY = _get_int("TASK_LIMIT_PER_DAY", 50)
    PRIORITY_MODE = _get("PRIORITY_MODE", "best_rpm").lower()
    SCAN_DELAY_SECONDS = _get_float("SCAN_DELAY_SECONDS", 5.0)

    # --- Allowlist klaim otomatis: KOSONG secara default ---
    # Isi hanya dengan domain situs yang SECARA TERTULIS mengizinkan otomatisasi.
    _allowlist_raw = _get("ALLOWLIST_SITES", "")
    ALLOWLIST_SITES = [d.strip().lower() for d in _allowlist_raw.split(",") if d.strip()]

    # --- Path data ---
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DB_PATH = _get("DB_PATH", os.path.join(BASE_DIR, "database", "ptc.db"))
    LOG_PATH = _get("LOG_PATH", os.path.join(BASE_DIR, "logs", "ptc.log"))

    @classmethod
    def validasi(cls):
        """Periksa konfigurasi. Kembalikan list pesan error (kosong = valid)."""
        error = []
        if cls.MODE not in ("semi_auto", "auto", "manual"):
            error.append(f"MODE tidak dikenal: {cls.MODE} (pakai semi_auto / auto)")
        if cls.MODE == "auto" and not cls.ALLOWLIST_SITES:
            error.append(
                "MODE=auto ditolak: ALLOWLIST_SITES kosong. "
                "Klaim otomatis hanya boleh untuk situs yang secara tertulis "
                "mengizinkan otomatisasi. Isi ALLOWLIST_SITES atau pakai MODE=semi_auto."
            )
        if cls.BROWSER_MODE not in ("manual", "playwright", "selenium"):
            error.append(f"BROWSER_MODE tidak dikenal: {cls.BROWSER_MODE}")
        if cls.PRIORITY_MODE not in ("highest_reward", "shortest_duration", "best_rpm", "manual"):
            error.append(f"PRIORITY_MODE tidak dikenal: {cls.PRIORITY_MODE}")
        if cls.DASHBOARD_PASSWORD in ("ganti-password-ini", ""):
            error.append(
                "DASHBOARD_PASSWORD masih default/kosong. "
                "Ganti di file .env sebelum menjalankan dashboard."
            )
        if cls.FAUCETPAY_API_KEY and cls.FAUCETPAY_API_VERSION not in ("v1", "v2"):
            error.append("FAUCETPAY_API_VERSION harus v1 atau v2.")
        return error

    @classmethod
    def ringkasan(cls):
        """Ringkasan aman untuk ditampilkan (tanpa nilai rahasia)."""
        return {
            "faucetpay_username": cls.FAUCETPAY_USERNAME,
            "faucetpay_api_aktif": bool(cls.FAUCETPAY_API_KEY),
            "faucetpay_api_version": cls.FAUCETPAY_API_VERSION,
            "mode": cls.MODE,
            "browser_mode": cls.BROWSER_MODE,
            "priority_mode": cls.PRIORITY_MODE,
            "task_limit_per_day": cls.TASK_LIMIT_PER_DAY,
            "allowlist_sites": cls.ALLOWLIST_SITES,
            "dashboard": f"http://{cls.DASHBOARD_HOST}:{cls.DASHBOARD_PORT}",
            "db_path": cls.DB_PATH,
        }


config = Config()
