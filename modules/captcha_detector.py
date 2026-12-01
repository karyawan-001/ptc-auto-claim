"""
captcha_detector.py — Mendeteksi CAPTCHA / Cloudflare challenge / verifikasi manusia.

ATURAN KERAS: modul ini HANYA mendeteksi. TIDAK ADA solver, bypass, atau
teknik menghindari pemeriksaan keamanan. Bila terdeteksi, otomatisasi HARUS
berhenti dan pengguna menyelesaikan verifikasi secara manual.
"""
import re

# Pola (regex, case-insensitive) yang menandakan pemeriksaan keamanan.
POLA_CAPTCHA = [
    (r"recaptcha", "reCAPTCHA"),
    (r"hcaptcha", "hCaptcha"),
    (r"captcha", "CAPTCHA"),
    (r"verify you are human", "Verifikasi manusia"),
    (r"i'?m not a robot", "Checkbox 'I am not a robot'"),
    (r"are you a robot", "Verifikasi robot"),
    (r"checking your browser", "Cloudflare: Checking your browser"),
    (r"attention required", "Cloudflare: Attention Required"),
    (r"cloudflare", "Cloudflare challenge"),
    (r"cf-challenge", "Cloudflare challenge"),
    (r"ddos protection", "Perlindungan DDoS"),
    (r"prove you are human", "Verifikasi manusia"),
    (r"human verification", "Verifikasi manusia"),
    (r"security check", "Security check"),
    (r"complete the challenge", "Challenge keamanan"),
    (r"turnstile", "Cloudflare Turnstile"),
]

POLA_URL_CHALLENGE = [
    r"/cdn-cgi/challenge",
    r"challenge-platform",
    r"captcha",
    r"verify",
]


def deteksi_captcha(html, url=""):
    """Periksa HTML + URL apakah ada pemeriksaan keamanan.

    Mengembalikan (terdeteksi: bool, jenis: str|None, bukti: str|None).
    """
    teks = (html or "")[:200_000]  # batasi agar tidak boros RAM di HP.
    for pola, jenis in POLA_CAPTCHA:
        cocok = re.search(pola, teks, re.I)
        if cocok:
            awal = max(0, cocok.start() - 40)
            bukti = teks[awal:cocok.end() + 40].replace("\n", " ").strip()
            return True, jenis, bukti
    url_rendah = (url or "").lower()
    for pola in POLA_URL_CHALLENGE:
        if re.search(pola, url_rendah):
            return True, "URL challenge", url
    return False, None, None


def deteksi_dari_judul(judul):
    """Deteksi cepat dari judul halaman saja."""
    return deteksi_captcha(judul or "")
