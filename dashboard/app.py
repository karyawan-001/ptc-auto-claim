"""
dashboard/app.py — Dashboard Flask PTC Auto Claim Assistant.

Dijalankan di: http://127.0.0.1:5000 (hanya lokal, jangan expose ke internet).
Login sederhana dengan password dari .env (DASHBOARD_PASSWORD).

Halaman: Dashboard, Tasks, History, Rewards, Settings, Login.
Endpoint JSON: /api/status, /api/scan, /api/start, /api/stop, /api/pause,
/api/resume, /api/claim, /api/tasks, /api/history, /api/rewards,
/api/notifications, /api/settings, /api/timer, /api/import-csv.
"""
import functools
import os
import threading

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from config import config
from modules import db
from modules.ad_timer import TimerManager
from modules.browser_manager import buka_url
from modules.claim_manager import klaim_manual
from modules.faucetpay_tracker import impor_csv
from modules.notification import kirim
from modules.priority import saring_tugas_layak
from modules.reward_calculator import estimasi_penghasilan, ringkasan
from modules.task_scanner import pindai_semua

_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(_DIR, "templates"),
            static_folder=os.path.join(_DIR, "static"))
app.secret_key = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # upload CSV maks 5 MB

timer_manager = TimerManager()
_status_otomatisasi = {"berjalan": False, "tugas_aktif": None, "mode": config.MODE}
_kunci_status = threading.Lock()


def butuh_login(f):
    """Decorator: halaman/API butuh login dulu."""
    @functools.wraps(f)
    def bungkus(*args, **kwargs):
        if not session.get("masuk"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Belum login."}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return bungkus


# ---------- Halaman ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == config.DASHBOARD_PASSWORD:
            session["masuk"] = True
            return redirect(url_for("index"))
        return render_template("login.html", error="Password salah.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@butuh_login
def index():
    data = ringkasan()
    tugas_baru = db.daftar_tugas(status="baru", limit=100)
    est, catatan_est = estimasi_penghasilan(tugas_baru)
    ada_captcha = db.hitung_tugas("captcha") > 0
    with open(config.LOG_PATH, encoding="utf-8", errors="ignore") as f:
        try:
            f.seek(0, os.SEEK_END)
            ukuran = f.tell()
            f.seek(max(0, ukuran - 4000))
            log_terakhir = f.read().splitlines()[-15:]
        except OSError:
            log_terakhir = []
    return render_template(
        "index.html", data=data, estimasi=est, catatan_estimasi=catatan_est,
        ada_captcha=ada_captcha, status=_status_otomatisasi,
        log_terakhir=log_terakhir, config=config,
    )


@app.route("/tasks")
@butuh_login
def tasks():
    status = request.args.get("status") or None
    daftar = db.daftar_tugas(status=status, limit=200)
    ada_captcha = db.hitung_tugas("captcha") > 0
    return render_template("tasks.html", daftar=daftar, status_filter=status,
                           ada_captcha=ada_captcha, config=config)


@app.route("/history")
@butuh_login
def history():
    return render_template(
        "history.html",
        klaim=db.daftar_klaim(limit=200),
        tugas=db.daftar_tugas(limit=200),
        notifikasi=db.daftar_notifikasi(limit=50),
    )


@app.route("/rewards")
@butuh_login
def rewards():
    return render_template(
        "rewards.html",
        data=ringkasan(),
        pembayaran=db.daftar_pembayaran(limit=200),
        belum_dibayar=db.daftar_pembayaran(status="pending"),
        username=config.FAUCETPAY_USERNAME,
    )


@app.route("/settings")
@butuh_login
def settings():
    return render_template("settings.html", config=config, sites=db.daftar_sites())


# ---------- API ----------

@app.route("/api/status")
@butuh_login
def api_status():
    with _kunci_status:
        status = dict(_status_otomatisasi)
    status["timer"] = timer_manager.status()
    status["statistik"] = ringkasan()
    status["notifikasi_belum_dibaca"] = len(db.daftar_notifikasi(hanya_belum_dibaca=True))
    return jsonify(status)


@app.route("/api/scan", methods=["POST"])
@butuh_login
def api_scan():
    try:
        hasil = pindai_semua()
        return jsonify({"ok": True, "hasil": hasil})
    except Exception as e:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/start", methods=["POST"])
@butuh_login
def api_start():
    """Mulai tugas berikutnya dari antrean prioritas."""
    with _kunci_status:
        if _status_otomatisasi["berjalan"]:
            return jsonify({"ok": False, "error": "Sudah ada tugas yang berjalan."}), 400
        tugas_baru = db.daftar_tugas(status="baru", limit=200)
        antrean = saring_tugas_layak(tugas_baru, hanya_allowlist=(config.MODE == "auto"))
        if not antrean:
            return jsonify({"ok": False, "error": "Tidak ada tugas baru yang layak."}), 400
        tugas = antrean[0]
        db.ubah_status_tugas(tugas["id"], "dikerjakan")
        hasil = buka_url(tugas["url"] or "", mode=config.BROWSER_MODE,
                         chromium_path=config.PLAYWRIGHT_CHROMIUM_PATH)

        def _selesai(_tid):
            db.ubah_status_tugas(tugas["id"], "selesai", kolom_waktu="selesai_at")
            kirim("tugas_selesai", f"Tugas selesai: {tugas['nama_iklan']}.")
            with _kunci_status:
                _status_otomatisasi["berjalan"] = False
                _status_otomatisasi["tugas_aktif"] = None

        timer_manager.mulai(tugas["id"], tugas["durasi_detik"], on_selesai=_selesai)
        _status_otomatisasi["berjalan"] = True
        _status_otomatisasi["tugas_aktif"] = tugas["id"]
        return jsonify({"ok": True, "tugas": tugas, "browser": hasil})


@app.route("/api/stop", methods=["POST"])
@butuh_login
def api_stop():
    timer_manager.stop()
    with _kunci_status:
        _status_otomatisasi["berjalan"] = False
        _status_otomatisasi["tugas_aktif"] = None
    return jsonify({"ok": True})


@app.route("/api/pause", methods=["POST"])
@butuh_login
def api_pause():
    return jsonify({"ok": timer_manager.pause()})


@app.route("/api/resume", methods=["POST"])
@butuh_login
def api_resume():
    return jsonify({"ok": timer_manager.resume()})


@app.route("/api/timer")
@butuh_login
def api_timer():
    status = timer_manager.status()
    return jsonify(status or {"berjalan": False})


@app.route("/api/claim", methods=["POST"])
@butuh_login
def api_claim():
    data = request.get_json(force=True, silent=True) or {}
    task_id = data.get("task_id")
    if not task_id:
        return jsonify({"ok": False, "error": "task_id wajib diisi."}), 400
    ok, pesan, claim_id = klaim_manual(
        int(task_id), transaction_id=data.get("transaction_id") or None,
        catatan=data.get("catatan"),
    )
    return jsonify({"ok": ok, "pesan": pesan, "claim_id": claim_id})


@app.route("/api/tasks")
@butuh_login
def api_tasks():
    return jsonify(db.daftar_tugas(status=request.args.get("status") or None, limit=200))


@app.route("/api/history")
@butuh_login
def api_history():
    return jsonify({"klaim": db.daftar_klaim(limit=200),
                    "notifikasi": db.daftar_notifikasi(limit=50)})


@app.route("/api/rewards")
@butuh_login
def api_rewards():
    return jsonify(ringkasan())


@app.route("/api/notifications")
@butuh_login
def api_notifications():
    return jsonify(db.daftar_notifikasi(limit=50))


@app.route("/api/notifications/read", methods=["POST"])
@butuh_login
def api_notifikasi_dibaca():
    db.tandai_notifikasi_dibaca()
    return jsonify({"ok": True})


@app.route("/api/import-csv", methods=["POST"])
@butuh_login
def api_import_csv():
    file = request.files.get("file")
    if not file:
        return jsonify({"ok": False, "error": "Tidak ada file CSV."}), 400
    try:
        isi = file.read().decode("utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        return jsonify({"ok": False, "error": f"Gagal membaca file: {e}"}), 400
    diimpor, error = impor_csv(isi)
    return jsonify({"ok": True, "diimpor": diimpor, "error": error})


@app.route("/api/captcha-done", methods=["POST"])
@butuh_login
def api_captcha_done():
    """Tandai CAPTCHA sudah diselesaikan manual oleh pengguna."""
    data = request.get_json(force=True, silent=True) or {}
    task_id = data.get("task_id")
    if not task_id:
        return jsonify({"ok": False, "error": "task_id wajib diisi."}), 400
    db.ubah_status_tugas(int(task_id), "baru")
    kirim("tugas_baru", f"CAPTCHA tugas #{task_id} diselesaikan manual — tugas kembali ke antrean.")
    return jsonify({"ok": True})


@app.route("/api/settings", methods=["GET", "POST"])
@butuh_login
def api_settings():
    if request.method == "GET":
        return jsonify(config.ringkasan())
    return jsonify({"ok": False, "error": "Pengaturan diubah lewat file .env, bukan dashboard."}), 400


def jalankan():
    """Jalankan server dashboard (dipanggil dari main.py --dashboard)."""
    error = config.validasi()
    if error:
        print("PERINGATAN KONFIGURASI:")
        for e in error:
            print(f"  - {e}")
        print("Perbaiki .env dulu (atau jalankan dengan MODE=semi_auto).")
        return 1
    db.init_db()
    print(f"Dashboard PTC berjalan di http://{config.DASHBOARD_HOST}:{config.DASHBOARD_PORT}")
    print("Tekan Ctrl+C untuk berhenti.")
    app.run(host=config.DASHBOARD_HOST, port=config.DASHBOARD_PORT, debug=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(jalankan())
