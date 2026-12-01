"""
ad_timer.py — Timer hitung mundur NYATA untuk durasi menonton iklan.

Aturan keras:
- Timer hanya berjalan saat tugas aktif; pause ikut bila browser ditutup.
- TIDAK ADA percepatan, TIDAK ADA "selesaikan instan", TIDAK ADA pemalsuan
  waktu menonton. Satu detik timer = satu detik nyata.
"""
import logging
import threading
import time

log = logging.getLogger("ptc.timer")


class AdTimer:
    """Timer hitung mundur berbasis thread, dengan pause/resume."""

    def __init__(self, task_id, durasi_detik, on_selesai=None, on_tick=None):
        self.task_id = task_id
        self.durasi_detik = int(durasi_detik)
        self.sisa_detik = int(durasi_detik)
        self.on_selesai = on_selesai
        self.on_tick = on_tick
        self._berjalan = False
        self._pause = False
        self._thread = None
        self._stop = threading.Event()

    def start(self):
        """Mulai timer. Kembalikan False bila sudah berjalan."""
        if self._berjalan:
            return False
        self._berjalan = True
        self._pause = False
        self._stop.clear()
        self._thread = threading.Thread(target=self._jalan, daemon=True)
        self._thread.start()
        log.info("Timer tugas %s dimulai: %d detik", self.task_id, self.durasi_detik)
        return True

    def _jalan(self):
        terakhir_log = time.time()
        while self.sisa_detik > 0 and not self._stop.is_set():
            if self._pause:
                time.sleep(0.2)
                continue
            time.sleep(1)
            if self._pause or self._stop.is_set():
                continue
            self.sisa_detik -= 1
            if self.on_tick:
                self.on_tick(self.sisa_detik)
            if time.time() - terakhir_log >= 10:
                log.info("Timer tugas %s: sisa %d detik", self.task_id, self.sisa_detik)
                terakhir_log = time.time()
        self._berjalan = False
        if self.sisa_detik <= 0 and not self._stop.is_set():
            log.info("Timer tugas %s selesai.", self.task_id)
            if self.on_selesai:
                self.on_selesai(self.task_id)

    def pause(self):
        """Jeda timer (waktu tidak berkurang selama pause)."""
        if not self._berjalan:
            return False
        self._pause = True
        log.info("Timer tugas %s dijeda (sisa %d detik).", self.task_id, self.sisa_detik)
        return True

    def resume(self):
        """Lanjutkan timer yang dijeda."""
        if not self._berjalan:
            return False
        self._pause = False
        log.info("Timer tugas %s dilanjutkan.", self.task_id)
        return True

    def stop(self):
        """Hentikan timer sepenuhnya."""
        self._stop.set()
        self._berjalan = False
        log.info("Timer tugas %s dihentikan (sisa %d detik).", self.task_id, self.sisa_detik)

    @property
    def berjalan(self):
        return self._berjalan

    @property
    def dijeda(self):
        return self._pause

    def status(self):
        """Status timer untuk dashboard/API."""
        return {
            "task_id": self.task_id,
            "durasi_detik": self.durasi_detik,
            "sisa_detik": self.sisa_detik,
            "berjalan": self._berjalan,
            "dijeda": self._pause,
        }


class TimerManager:
    """Mengelola satu timer aktif dalam satu waktu (satu tugas per sesi)."""

    def __init__(self):
        self.aktif = None

    def mulai(self, task_id, durasi_detik, on_selesai=None, on_tick=None):
        """Mulai timer baru; hentikan timer lama bila ada."""
        if self.aktif is not None:
            self.aktif.stop()
        timer = AdTimer(task_id, durasi_detik, on_selesai, on_tick)
        timer.start()
        self.aktif = timer
        return timer

    def pause(self):
        return self.aktif.pause() if self.aktif else False

    def resume(self):
        return self.aktif.resume() if self.aktif else False

    def stop(self):
        if self.aktif:
            self.aktif.stop()
            self.aktif = None
            return True
        return False

    def status(self):
        return self.aktif.status() if self.aktif else None
