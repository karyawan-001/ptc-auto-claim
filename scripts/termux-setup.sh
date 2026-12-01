#!/data/data/com.termux/files/usr/bin/bash
# termux-setup.sh — Instalasi PTC Auto Claim Assistant di Termux (Android).
# Jalankan SETELAH clone repo:  bash scripts/termux-setup.sh
# Skrip ini TIDAK menginstal Playwright resmi (tidak mendukung Android).
set -e

echo "=== 1. Update Termux ==="
pkg update -y && pkg upgrade -y

echo "=== 2. Instal Python, Git, SQLite, termux-api ==="
pkg install -y python git sqlite termux-api

echo "=== 3. Virtual environment (pakai paket sistem Termux) ==="
python -m venv --system-site-packages venv
# shellcheck disable=SC1091
source venv/bin/activate

echo "=== 4. Instal dependensi Python ==="
pip install --upgrade pip
pip install -r requirements.txt

echo "=== 5. Konfigurasi .env ==="
if [ ! -f .env ]; then
  cp .env.example .env
  echo "File .env dibuat dari .env.example."
  echo "EDIT .env sekarang: ganti DASHBOARD_PASSWORD!"
else
  echo "File .env sudah ada — tidak ditimpa."
fi

echo "=== 6. Inisialisasi database + tugas contoh ==="
python main.py --check || true
python scripts/seed_example_tasks.py

echo ""
echo "=== SELESAI ==="
echo "Jalankan dashboard:  source venv/bin/activate && python main.py --dashboard"
echo "Lalu buka di browser HP:  http://127.0.0.1:5000"
echo ""
echo "CATATAN OPSIONAL — Playwright (EKSPERIMENTAL, belum teruji):"
echo "  Playwright resmi TIDAK mendukung Android/Termux."
echo "  Bila ingin mencoba paket komunitas 'amv-playwright' + Chromium Termux,"
echo "  lakukan terpisah dan baca docs/INSTALL-TERMUX.md bagian Playwright."
echo "  Mode MANUAL (default) tidak butuh Playwright sama sekali."
