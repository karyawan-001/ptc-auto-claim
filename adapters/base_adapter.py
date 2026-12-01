"""
base_adapter.py — Kontrak adapter situs PTC.

Setiap situs PTC punya struktur HTML dan aturan yang berbeda, jadi setiap
situs WAJIB punya adapter sendiri yang mewarisi BasePTCAdapter. Adapter TIDAK
boleh menebak endpoint internal situs dan TIDAK boleh memalsukan apa pun.
"""
from abc import ABC, abstractmethod


class BasePTCAdapter(ABC):
    """Kelas dasar semua adapter situs PTC."""

    @abstractmethod
    def nama(self):
        """Nama situs, mis. 'Contoh PTC'."""
        raise NotImplementedError

    @abstractmethod
    def domain(self):
        """Domain situs, mis. 'contoh-ptc.test'."""
        raise NotImplementedError

    def butuh_login(self):
        """Apakah situs ini butuh login sebelum melihat daftar tugas?"""
        return True

    @abstractmethod
    def selektor(self):
        """Dict selektor CSS untuk task_detector.deteksi_tugas().

        Kunci yang dipakai: baris, nama, reward, durasi, status, tombol, url,
        teks_selesai, mata_uang_default. Lihat adapters/example_ptc_adapter.py.
        """
        raise NotImplementedError

    def url_daftar_tugas(self):
        """URL halaman daftar tugas (bisa di-override per situs)."""
        return f"https://{self.domain()}/ptc"

    def daftar_tugas(self, html):
        """Parsing HTML daftar tugas menjadi list dict tugas.

        Default memakai modules.task_detector.deteksi_tugas dengan selektor
        adapter ini. Override hanya bila struktur situs benar-benar tidak
        bisa ditangani selektor CSS.
        """
        from modules.task_detector import deteksi_tugas
        return deteksi_tugas(html, self.selektor())

    def url_tugas(self, tugas):
        """URL untuk membuka satu tugas (dari dict tugas hasil daftar_tugas)."""
        return tugas.get("url")

    def deteksi_captcha(self, html, url=""):
        """Deteksi CAPTCHA/challenge pada halaman (default: captcha_detector)."""
        from modules.captcha_detector import deteksi_captcha
        return deteksi_captcha(html, url)

    def klaim_diizinkan(self):
        """Apakah situs ini SECARA TERTULIS mengizinkan klaim otomatis?

        Default False. Override menjadi True HANYA bila ada bukti izin
        tertulis dari situs (ToS / halaman bantuan / email resmi) DAN
        endpoint resmi klaim sudah didokumentasikan di adapter.
        """
        return False

    def endpoint_klaim(self):
        """Endpoint/API resmi untuk klaim (bila klaim_diizinkan() True).

        Kembalikan None bila tidak ada. JANGAN menebak endpoint internal.
        """
        return None
