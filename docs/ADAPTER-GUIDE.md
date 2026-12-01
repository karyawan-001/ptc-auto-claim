# Panduan Adapter — Menambah Situs PTC

Setiap situs PTC punya struktur HTML dan aturan berbeda. Karena itu setiap situs punya **adapter sendiri** yang mewarisi `BasePTCAdapter` (lihat `adapters/base_adapter.py`).

## Kontrak adapter

Metode yang wajib diimplementasikan:

| Metode | Keterangan |
|---|---|
| `nama()` | Nama situs, mis. `"Nama Situs"`. |
| `domain()` | Domain situs, mis. `"situs-ptc.test"`. |
| `selektor()` | Dict selektor CSS untuk `task_detector.deteksi_tugas()`. |
| `url_daftar_tugas()` | URL halaman daftar tugas. |

Metode opsional (sudah ada default yang aman):

| Metode | Default |
|---|---|
| `butuh_login()` | `True` |
| `daftar_tugas(html)` | Parsing lewat `task_detector` + selektor adapter. |
| `url_tugas(tugas)` | `tugas["url"]` |
| `deteksi_captcha(html, url)` | `captcha_detector.deteksi_captcha` |
| `klaim_diizinkan()` | **`False`** — JANGAN ubah tanpa bukti izin tertulis. |
| `endpoint_klaim()` | `None` — JANGAN menebak endpoint internal. |

## Selektor CSS

Dict selektor yang dipakai `modules/task_detector.py`:

```python
{
    "baris": "table.ptc-tasks tbody tr.task-row",   # wajib: tiap baris tugas
    "nama": "td.task-name",
    "reward": "td.task-reward",
    "durasi": "td.task-duration",
    "status": "td.task-status",
    "tombol": "td.task-action a.btn-view",
    "url": "td.task-action a.btn-view",
    "teks_selesai": ["done", "claimed", "completed", "selesai", "diklaim"],
    "mata_uang_default": "USD",
}
```

Tugas yang statusnya mengandung kata di `teks_selesai` akan **dilewati** (tidak disimpan).

## Contoh lengkap: adapter baru

```python
# adapters/situs_saya_adapter.py
from adapters.base_adapter import BasePTCAdapter

class SitusSayaAdapter(BasePTCAdapter):
    def nama(self):
        return "Situs Saya"

    def domain(self):
        return "situs-saya.test"

    def selektor(self):
        return {
            "baris": "div.ad-list > div.ad-item",
            "nama": "span.ad-title",
            "reward": "span.ad-reward",
            "durasi": "span.ad-time",
            "status": "span.ad-status",
            "tombol": "a.view-btn",
            "url": "a.view-btn",
            "teks_selesai": ["done", "claimed"],
            "mata_uang_default": "USD",
        }

    def url_daftar_tugas(self):
        return "https://situs-saya.test/view-ads"
```

Lalu daftarkan di `modules/task_scanner.py`:

```python
from adapters.situs_saya_adapter import SitusSayaAdapter

REGISTRY_ADAPTER = {
    "example": ExamplePTCAdapter,
    "situs_saya": SitusSayaAdapter,
}
```

Dan tambahkan situs ke database:

```python
from modules import db
db.init_db()
db.tambah_site("Situs Saya", "situs-saya.test", adapter="situs_saya")
```

## Cara menguji adapter baru

1. Simpan HTML halaman daftar tugas situs ke file (dari browser, "Save page" / "View source").
2. Uji parsing dengan adapter contoh sebagai pola:
   ```bash
   python - <<'PY'
   from adapters.example_ptc_adapter import ExamplePTCAdapter
   html = open("adapters/sample_tasks.html").read()
   print(ExamplePTCAdapter().daftar_tugas(html))
   PY
   ```
   Ganti `ExamplePTCAdapter` dengan adapter baru Anda dan file HTML Anda.
3. Periksa: semua tugas terbaca? Reward dan durasi benar? Tugas selesai terlewati?
4. Baru jalankan `python main.py --scan --site situs-saya.test`.

## Selektor lewat JSON (tanpa ubah kode)

Adapter contoh memuat selektor dari `adapters/example_selectors.json`. Untuk situs dengan struktur mirip contoh, cukup salin JSON itu, ubah selektornya, dan buat adapter tipis yang memuat file JSON tersebut.

## Yang DILARANG dalam adapter

- Menebak endpoint internal / endpoint klaim yang tidak terdokumentasi.
- Mengubah `klaim_diizinkan()` menjadi `True` tanpa bukti izin tertulis dari situs.
- Memalsukan reward, durasi, atau status tugas.
- Mengirim request selain membaca halaman daftar tugas (scanner hanya membaca).
