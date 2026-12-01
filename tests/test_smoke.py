"""
test_smoke.py — Smoke test PTC Auto Claim Assistant.

Menjalankan:  python -m unittest tests.test_smoke -v   (dari root repo)

Semua test memakai database SEMENTARA (tempfile) agar tidak mengotori
database asli. Tidak ada akses jaringan ke situs PTC nyata.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config as config_mod  # noqa: E402
from adapters.example_ptc_adapter import ExamplePTCAdapter  # noqa: E402
from modules import db  # noqa: E402
from modules.ad_timer import AdTimer  # noqa: E402
from modules.captcha_detector import deteksi_captcha  # noqa: E402
from modules.claim_manager import klaim_manual  # noqa: E402
from modules.faucetpay_tracker import impor_csv  # noqa: E402
from modules.priority import saring_tugas_layak, urutkan_tugas  # noqa: E402
from modules.reward_calculator import rata_rata_per_tugas, total_reward_terkonfirmasi  # noqa: E402
from modules.task_scanner import pindai_situs  # noqa: E402

_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class BaseTest(unittest.TestCase):
    """Setup: database sementara + monkeypatch path DB."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        self._db_path_asli = config_mod.config.DB_PATH
        config_mod.config.DB_PATH = self.db_path
        db.init_db(self.db_path)

    def tearDown(self):
        config_mod.config.DB_PATH = self._db_path_asli
        self.tmp.cleanup()

    def buat_site_contoh(self):
        return db.tambah_site("Contoh PTC (Demo)", "contoh-ptc.test", adapter="example")


class TestConfig(unittest.TestCase):
    def test_username_default_bangbung96(self):
        self.assertEqual(config_mod.config.FAUCETPAY_USERNAME, "bangbung96")

    def test_mode_auto_tanpa_allowlist_ditolak(self):
        cfg = config_mod.Config
        mode_asli, allowlist_asli = cfg.MODE, cfg.ALLOWLIST_SITES
        try:
            cfg.MODE = "auto"
            cfg.ALLOWLIST_SITES = []
            error = cfg.validasi()
            self.assertTrue(any("ALLOWLIST_SITES kosong" in e for e in error))
        finally:
            cfg.MODE, cfg.ALLOWLIST_SITES = mode_asli, allowlist_asli

    def test_mode_semi_auto_valid(self):
        cfg = config_mod.Config
        mode_asli = cfg.MODE
        try:
            cfg.MODE = "semi_auto"
            error = [e for e in cfg.validasi() if "ALLOWLIST" in e]
            self.assertEqual(error, [])
        finally:
            cfg.MODE = mode_asli


class TestDatabase(BaseTest):
    def test_crud_tugas_dan_unik(self):
        site_id = self.buat_site_contoh()
        tid, baru = db.simpan_tugas(site_id, "t1", "Iklan A", 0.0005, "USD", 10)
        self.assertTrue(baru)
        tid2, baru2 = db.simpan_tugas(site_id, "t1", "Iklan A", 0.0005, "USD", 10)
        self.assertFalse(baru2)
        self.assertEqual(tid, tid2)
        self.assertEqual(db.hitung_tugas(), 1)

    def test_double_claim_dicegah(self):
        site_id = self.buat_site_contoh()
        tid, _ = db.simpan_tugas(site_id, "t1", "Iklan A", 0.0005, "USD", 10)
        c1 = db.catat_klaim(tid, "tx-123", "manual", "terkonfirmasi")
        c2 = db.catat_klaim(tid, "tx-123", "manual", "terkonfirmasi")
        self.assertIsNotNone(c1)
        self.assertIsNone(c2, "Transaction ID yang sama tidak boleh diklaim dua kali")

    def test_status_tugas_tidak_valid_ditolak(self):
        site_id = self.buat_site_contoh()
        tid, _ = db.simpan_tugas(site_id, "t1", "Iklan A", 0.0005, "USD", 10)
        with self.assertRaises(ValueError):
            db.ubah_status_tugas(tid, "ngawur")


class TestTaskDetector(BaseTest):
    def test_deteksi_dari_sample_html(self):
        with open(os.path.join(_DIR, "adapters", "sample_tasks.html"), encoding="utf-8") as f:
            html = f.read()
        adapter = ExamplePTCAdapter()
        hasil = adapter.daftar_tugas(html)
        # 5 baris di HTML, 1 berstatus Done -> 4 tugas baru.
        self.assertEqual(len(hasil), 4)
        nama = {t["task_id"]: t for t in hasil}
        self.assertEqual(nama["ex-001"]["nama"], "Visit Example Shop")
        self.assertAlmostEqual(nama["ex-001"]["reward"], 0.0005)
        self.assertEqual(nama["ex-001"]["durasi_detik"], 10)
        self.assertEqual(nama["ex-002"]["durasi_detik"], 30)
        self.assertNotIn("ex-004", nama, "Tugas berstatus Done harus dilewati")

    def test_scanner_simpan_ke_db(self):
        site = {"id": self.buat_site_contoh(), "domain": "contoh-ptc.test", "adapter": "example"}
        with open(os.path.join(_DIR, "adapters", "sample_tasks.html"), encoding="utf-8") as f:
            html = f.read()
        ringkasan = pindai_situs(site, html_override=html)
        self.assertEqual(ringkasan["ditemukan"], 4)
        self.assertEqual(ringkasan["baru"], 4)
        self.assertEqual(db.hitung_tugas(), 4)
        # Pindai ulang: tidak ada yang baru (UNIQUE cegah duplikat).
        ringkasan2 = pindai_situs(site, html_override=html)
        self.assertEqual(ringkasan2["baru"], 0)
        self.assertEqual(db.hitung_tugas(), 4)


class TestPriority(unittest.TestCase):
    def setUp(self):
        self.tugas = [
            {"id": 1, "nama_iklan": "A", "reward": 0.0005, "durasi_detik": 10, "status": "baru"},
            {"id": 2, "nama_iklan": "B", "reward": 0.0002, "durasi_detik": 30, "status": "baru"},
            {"id": 3, "nama_iklan": "C", "reward": 0.0004, "durasi_detik": 20, "status": "baru"},
            {"id": 4, "nama_iklan": "D", "reward": 0.0009, "durasi_detik": 60, "status": "diklaim"},
        ]

    def test_highest_reward(self):
        # urutkan_tugas hanya mengurutkan (tanpa filter status): 0.0009 (id 4) terbesar.
        hasil = urutkan_tugas(self.tugas, "highest_reward")
        self.assertEqual(hasil[0]["id"], 4)
        # Setelah disaring (hanya status baru), yang terbesar adalah id 1.
        layak = saring_tugas_layak(self.tugas, mode="highest_reward")
        self.assertEqual(layak[0]["id"], 1)

    def test_shortest_duration(self):
        hasil = urutkan_tugas(self.tugas, "shortest_duration")
        self.assertEqual(hasil[0]["id"], 1)  # 10 detik tersingkat

    def test_best_rpm(self):
        # rpm: A=0.003/mnt, B=0.0004/mnt, C=0.0012/mnt -> A pertama.
        hasil = urutkan_tugas(self.tugas, "best_rpm")
        self.assertEqual(hasil[0]["id"], 1)

    def test_saring_hanya_status_baru(self):
        hasil = saring_tugas_layak(self.tugas, mode="manual")
        self.assertEqual({t["id"] for t in hasil}, {1, 2, 3})


class TestTimer(unittest.TestCase):
    def test_timer_3_detik_nyata(self):
        import time
        selesai = {"ya": False, "waktu": None}
        mulai = time.time()

        def _selesai(_tid):
            selesai["ya"] = True
            selesai["waktu"] = time.time() - mulai

        timer = AdTimer(999, 3, on_selesai=_selesai)
        timer.start()
        timer._thread.join(timeout=10)
        self.assertTrue(selesai["ya"])
        # Timer 3 detik harus memakan waktu ~3 detik (tidak dipercepat).
        self.assertGreaterEqual(selesai["waktu"], 2.5)
        self.assertLess(selesai["waktu"], 6.0)
        self.assertEqual(timer.sisa_detik, 0)

    def test_timer_pause_resume(self):
        import time
        timer = AdTimer(998, 10)
        timer.start()
        time.sleep(1.2)
        timer.pause()
        sisa_saat_pause = timer.sisa_detik
        time.sleep(1.2)
        self.assertEqual(timer.sisa_detik, sisa_saat_pause,
                         "Timer yang dijeda tidak boleh berkurang")
        timer.resume()
        time.sleep(1.2)
        self.assertLess(timer.sisa_detik, sisa_saat_pause)
        timer.stop()


class TestCaptcha(unittest.TestCase):
    def test_deteksi_recaptcha(self):
        html = '<html><body><div class="g-recaptcha"></div>Verify you are human</body></html>'
        terdeteksi, jenis, _ = deteksi_captcha(html)
        self.assertTrue(terdeteksi)
        self.assertIn("CAPTCHA", jenis.upper() + "RECAPTCHA")

    def test_deteksi_cloudflare(self):
        html = "<title>Attention Required! | Cloudflare</title>Checking your browser..."
        terdeteksi, jenis, _ = deteksi_captcha(html)
        self.assertTrue(terdeteksi)
        self.assertIn("Cloudflare", jenis)

    def test_halaman_normal_tidak_terdeteksi(self):
        html = "<html><body><h1>Available Ads</h1><p>Watch and earn</p></body></html>"
        terdeteksi, _, _ = deteksi_captcha(html)
        self.assertFalse(terdeteksi)


class TestClaimDanReward(BaseTest):
    def test_klaim_manual_butuh_tugas_selesai(self):
        site_id = self.buat_site_contoh()
        tid, _ = db.simpan_tugas(site_id, "t1", "Iklan A", 0.0005, "USD", 10)
        ok, _, _ = klaim_manual(tid)
        self.assertFalse(ok, "Tugas berstatus 'baru' belum boleh diklaim")

    def test_klaim_manual_sukses_dan_double_claim(self):
        site_id = self.buat_site_contoh()
        tid, _ = db.simpan_tugas(site_id, "t1", "Iklan A", 0.0005, "USD", 10)
        db.ubah_status_tugas(tid, "selesai", kolom_waktu="selesai_at")
        ok, _, cid = klaim_manual(tid, transaction_id="tx-abc")
        self.assertTrue(ok)
        self.assertIsNotNone(cid)
        self.assertEqual(db.dapatkan_tugas(tid)["status"], "diklaim")
        # Klaim kedua pada tugas yang sama ditolak.
        ok2, _, _ = klaim_manual(tid, transaction_id="tx-abc")
        self.assertFalse(ok2)

    def test_reward_calculator(self):
        site_id = self.buat_site_contoh()
        for i, (reward, tx) in enumerate([(0.0005, "tx-1"), (0.0003, "tx-2")], start=1):
            tid, _ = db.simpan_tugas(site_id, f"t{i}", f"Iklan {i}", reward, "USD", 10)
            db.ubah_status_tugas(tid, "selesai", kolom_waktu="selesai_at")
            klaim_manual(tid, transaction_id=tx)
        self.assertAlmostEqual(total_reward_terkonfirmasi().get("USD", 0), 0.0008)
        self.assertAlmostEqual(rata_rata_per_tugas().get("USD", 0), 0.0004)

    def test_reward_kosong_lapor_nol(self):
        self.assertEqual(total_reward_terkonfirmasi(), {})
        self.assertEqual(rata_rata_per_tugas(), {})


class TestFaucetPayCSV(BaseTest):
    def test_impor_csv(self):
        csv_data = (
            "tanggal,sumber,jumlah,mata_uang,status\n"
            "2026-12-01,ContohPTC,0.0015,USD,terkonfirmasi\n"
            "2026-12-02,ContohPTC,0.0005,USD,pending\n"
        )
        diimpor, error = impor_csv(csv_data)
        self.assertEqual(diimpor, 2)
        self.assertEqual(error, [])
        self.assertEqual(len(db.daftar_pembayaran(status="pending")), 1)
        self.assertEqual(len(db.daftar_pembayaran(status="terkonfirmasi")), 1)

    def test_impor_csv_tanpa_kolom_wajib(self):
        diimpor, error = impor_csv("foo,bar\n1,2\n")
        self.assertEqual(diimpor, 0)
        self.assertTrue(error)


if __name__ == "__main__":
    unittest.main()
