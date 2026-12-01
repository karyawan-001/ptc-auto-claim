"""
main.py — CLI PTC Auto Claim Assistant.

Penggunaan:
  python main.py --check                 # periksa konfigurasi + dependensi
  python main.py --dashboard             # jalankan dashboard Flask
  python main.py --scan [--site DOMAIN]  # pindai daftar tugas
  python main.py --run                   # jalankan antrean tugas (semi-otomatis)
  python main.py --timer --task ID       # jalankan timer satu tugas contoh
"""
import argparse
import logging
import os
import sys
import time

# Pastikan root repo ada di sys.path saat dijalankan dari mana saja.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config  # noqa: E402
from modules import db  # noqa: E402
from modules.ad_timer import TimerManager  # noqa: E402
from modules.browser_manager import buka_url  # noqa: E402
from modules.claim_manager import klaim_manual  # noqa: E402
from modules.notification import kirim  # noqa: E402
from modules.priority import saring_tugas_layak  # noqa: E402
from modules.task_scanner import pindai_semua, pindai_situs  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[
        logging.FileHandler(config.LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("ptc.main")


def cmd_check():
    """Periksa konfigurasi, database, dan dependensi. Kembalikan 0 bila OK."""
    print("=== PTC Auto Claim Assistant — Pemeriksaan Sistem ===")
    print(f"Mode            : {config.MODE}")
    print(f"Browser mode    : {config.BROWSER_MODE}")
    print(f"Prioritas       : {config.PRIORITY_MODE}")
    print(f"FaucetPay user  : {config.FAUCETPAY_USERNAME}")
    print(f"API FaucetPay   : {'aktif (owner)' if config.FAUCETPAY_API_KEY else 'nonaktif'}")
    print(f"Allowlist auto  : {config.ALLOWLIST_SITES or '(kosong — klaim manual saja)'}")
    print(f"Dashboard       : http://{config.DASHBOARD_HOST}:{config.DASHBOARD_PORT}")
    print(f"Database        : {config.DB_PATH}")
    error = config.validasi()
    db.init_db()
    print("Database        : OK (tabel dibuat/diperiksa)")
    for paket in ("flask", "requests", "bs4", "dotenv"):
        try:
            __import__(paket)
            print(f"Paket {paket:<12}: OK")
        except ImportError:
            print(f"Paket {paket:<12}: TIDAK TERPASANG (pip install -r requirements.txt)")
    try:
        import playwright  # noqa: F401
        print("Paket playwright : terpasang (cek amv-playwright di Termux)")
    except ImportError:
        print("Paket playwright : tidak terpasang (opsional, mode manual tetap jalan)")
    if error:
        print("\nPERINGATAN KONFIGURASI:")
        for e in error:
            print(f"  - {e}")
        return 1
    print("\nSemua pemeriksaan lolos.")
    return 0


def cmd_scan(site_domain=None):
    """Pindai tugas dari satu situs atau semua situs."""
    db.init_db()
    if site_domain:
        site = db.dapatkan_site(domain=site_domain)
        if not site:
            print(f"Situs tidak terdaftar: {site_domain}")
            return 1
        hasil = [pindai_situs(site)]
    else:
        hasil = pindai_semua()
    for h in hasil:
        if h["error"]:
            print(f"[{h['domain']}] ERROR: {h['error']}")
        else:
            print(f"[{h['domain']}] ditemukan={h['ditemukan']} baru={h['baru']}")
    return 0


def cmd_run():
    """Jalankan antrean tugas mode semi-otomatis.

    Alur per tugas: buka URL (manual/playwright) -> timer nyata -> tandai
    selesai -> tunggu konfirmasi klaim manual dari pengguna di dashboard.
    Tekan Ctrl+C untuk berhenti kapan saja.
    """
    db.init_db()
    tugas_baru = db.daftar_tugas(status="baru", limit=200)
    antrean = saring_tugas_layak(tugas_baru, hanya_allowlist=(config.MODE == "auto"))
    if not antrean:
        print("Tidak ada tugas baru yang layak dikerjakan. Jalankan --scan dulu.")
        return 0
    print(f"Antrean: {len(antrean)} tugas (mode {config.MODE}, prioritas {config.PRIORITY_MODE}).")
    timer_manager = TimerManager()
    try:
        for tugas in antrean:
            print(f"\n--- {tugas['nama_iklan']} | {tugas['reward']} {tugas['mata_uang']} "
                  f"| {tugas['durasi_detik']} detik | {tugas['site_domain']} ---")
            db.ubah_status_tugas(tugas["id"], "dikerjakan")
            hasil = buka_url(tugas["url"] or "", mode=config.BROWSER_MODE,
                             chromium_path=config.PLAYWRIGHT_CHROMIUM_PATH)
            print(hasil["pesan"])
            if config.BROWSER_MODE == "manual":
                input("Tekan Enter setelah iklan terbuka di browser (timer akan jalan)...")
            selesai = {"ya": False}

            def _selesai(_tid):
                selesai["ya"] = True

            timer_manager.mulai(tugas["id"], tugas["durasi_detik"], on_selesai=_selesai)
            while not selesai["ya"]:
                time.sleep(0.5)
            db.ubah_status_tugas(tugas["id"], "selesai", kolom_waktu="selesai_at")
            kirim("tugas_selesai", f"Tugas selesai: {tugas['nama_iklan']}.")
            print("Timer selesai. Klaim manual: buka dashboard dan tekan CLAIM, "
                  "atau lanjut ke tugas berikutnya.")
            if input("Klaim manual sekarang? (y/tidak) [t]: ").strip().lower() == "y":
                tx = input("Transaction ID dari situs (kosong bila tidak ada): ").strip() or None
                ok, pesan, _ = klaim_manual(tugas["id"], transaction_id=tx)
                print(pesan)
    except KeyboardInterrupt:
        print("\nDihentikan pengguna (Ctrl+C). Timer dihentikan dengan aman.")
        timer_manager.stop()
    return 0


def cmd_timer(task_id):
    """Jalankan timer satu tugas (untuk pengujian / pemakaian manual)."""
    db.init_db()
    tugas = db.dapatkan_tugas(task_id)
    if not tugas:
        print(f"Tugas #{task_id} tidak ditemukan.")
        return 1
    print(f"Timer: {tugas['nama_iklan']} — {tugas['durasi_detik']} detik.")
    selesai = {"ya": False}

    def _selesai(_tid):
        selesai["ya"] = True

    tm = TimerManager()
    tm.mulai(task_id, tugas["durasi_detik"], on_selesai=_selesai)
    try:
        while not selesai["ya"]:
            st = tm.status()
            print(f"\rSisa: {st['sisa_detik']} detik", end="", flush=True)
            time.sleep(0.5)
        print("\nTimer selesai.")
        db.ubah_status_tugas(task_id, "selesai", kolom_waktu="selesai_at")
    except KeyboardInterrupt:
        print("\nTimer dihentikan.")
        tm.stop()
    return 0


def main():
    parser = argparse.ArgumentParser(description="PTC Auto Claim Assistant")
    parser.add_argument("--check", action="store_true", help="periksa konfigurasi + dependensi")
    parser.add_argument("--dashboard", action="store_true", help="jalankan dashboard Flask")
    parser.add_argument("--scan", action="store_true", help="pindai daftar tugas")
    parser.add_argument("--site", help="domain situs untuk --scan")
    parser.add_argument("--run", action="store_true", help="jalankan antrean tugas semi-otomatis")
    parser.add_argument("--timer", action="store_true", help="jalankan timer satu tugas")
    parser.add_argument("--task", type=int, help="id tugas untuk --timer")
    args = parser.parse_args()

    if args.check:
        return cmd_check()
    if args.scan:
        return cmd_scan(args.site)
    if args.run:
        return cmd_run()
    if args.timer:
        if not args.task:
            print("--timer butuh --task ID")
            return 1
        return cmd_timer(args.task)
    if args.dashboard:
        from dashboard.app import jalankan
        return jalankan()
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
