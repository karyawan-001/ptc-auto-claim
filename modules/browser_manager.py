"""
browser_manager.py — Membuka halaman iklan dalam tiga mode.

1. MANUAL (default, selalu bekerja): buka URL lewat `termux-open` di Android,
   atau cetak URL agar dibuka manual. Timer jalan di dashboard.
2. PLAYWRIGHT (EKSPERIMENTAL): butuh paket komunitas `amv-playwright` +
   Chromium Termux. Playwright RESMI tidak mendukung Android/Termux.
   Bila tidak tersedia, kembalikan error yang jelas — JANGAN diam-diam gagal.
3. SELENIUM (opsional): butuh selenium + chromedriver terpasang.

ATURAN di semua mode: tidak ada stealth, tidak ada spoofing user-agent,
tidak ada event aktivitas palsu, tidak ada pemalsuan waktu menonton.
"""
import logging
import shutil
import subprocess

log = logging.getLogger("ptc.browser")


class BrowserError(Exception):
    """Error saat membuka/mengelola browser."""


def buka_manual(url):
    """Mode MANUAL: buka URL lewat termux-open (Android) atau cetak URL.

    Mengembalikan dict {mode, url, dibuka: bool, pesan}.
    """
    termux_open = shutil.which("termux-open")
    if termux_open:
        try:
            subprocess.run([termux_open, url], check=True, timeout=15)
            return {"mode": "manual", "url": url, "dibuka": True,
                    "pesan": "URL dibuka di browser Android (termux-open)."}
        except (subprocess.SubprocessError, OSError) as e:
            log.warning("termux-open gagal: %s", e)
    # Fallback: pengguna membuka sendiri.
    return {"mode": "manual", "url": url, "dibuka": False,
            "pesan": f"termux-open tidak tersedia. Buka manual di browser: {url}"}


def buka_playwright(url, chromium_path, durasi_detik=0):
    """Mode PLAYWRIGHT (eksperimental).

    Membuka halaman headless dan membiarkannya terbuka selama durasi wajib.
    Deteksi CAPTCHA dilakukan pemanggil lewat captcha_detector.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise BrowserError(
            "Playwright tidak tersedia di Termux ini. Playwright resmi TIDAK "
            "mendukung Android. Coba instal paket komunitas 'amv-playwright' "
            "(eksperimental, belum teruji) atau pakai mode manual. "
            "Lihat docs/INSTALL-TERMUX.md."
        ) from e

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=chromium_path,
                headless=True,
                args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
            )
            page = browser.new_page()
            page.goto(url, timeout=30_000)
            html = page.content()
            if durasi_detik > 0:
                page.wait_for_timeout(durasi_detik * 1000)
            browser.close()
            return {"mode": "playwright", "url": url, "dibuka": True, "html": html}
    except Exception as e:  # noqa: BLE001 - error browser bervariasi
        raise BrowserError(f"Playwright gagal membuka {url}: {e}") from e


def buka_selenium(url, durasi_detik=0):
    """Mode SELENIUM (opsional). Butuh selenium + chromedriver terpasang."""
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
    except ImportError as e:
        raise BrowserError(
            "Selenium tidak tersedia. Instal dengan: pip install selenium "
            "dan sediakan chromedriver, atau pakai mode manual."
        ) from e
    opsi = Options()
    opsi.add_argument("--headless")
    opsi.add_argument("--no-sandbox")
    opsi.add_argument("--disable-gpu")
    opsi.add_argument("--disable-dev-shm-usage")
    try:
        driver = webdriver.Chrome(options=opsi)
        driver.get(url)
        html = driver.page_source
        if durasi_detik > 0:
            import time
            time.sleep(durasi_detik)
        driver.quit()
        return {"mode": "selenium", "url": url, "dibuka": True, "html": html}
    except Exception as e:  # noqa: BLE001
        raise BrowserError(f"Selenium gagal membuka {url}: {e}") from e


def buka_url(url, mode="manual", chromium_path=None, durasi_detik=0):
    """Dispatcher: buka URL sesuai mode yang dipilih."""
    if mode == "manual":
        return buka_manual(url)
    if mode == "playwright":
        return buka_playwright(url, chromium_path, durasi_detik)
    if mode == "selenium":
        return buka_selenium(url, durasi_detik)
    raise BrowserError(f"Mode browser tidak dikenal: {mode}")
