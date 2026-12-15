<div align="center">
  <img src="assets/banner.svg" alt="siakad-uinjambi — Library Python untuk login dan mencetak KRS SIAKAD UIN Jambi" width="100%" />

  <br />

  [![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
  [![License](https://img.shields.io/badge/Lisensi-MIT-22c55e?style=for-the-badge)](LICENSE)
  [![Dependencies](https://img.shields.io/badge/Dependensi-0-0ea5e9?style=for-the-badge)](#-instalasi)
  [![Status](https://img.shields.io/badge/Status-Stabil-6366f1?style=for-the-badge)](#-fitur)

  <p>
    <strong>Library Python tanpa dependensi luar untuk login ke SIAKAD UIN Jambi dan mencetak KRS semester tertentu sebagai PDF.</strong>
  </p>

  [Fitur](#-fitur) · [Instalasi](#-instalasi) · [Mulai Cepat](#-mulai-cepat) · [Referensi API](#-referensi-api) · [CLI](#-pemakaian-lewat-cli) · [Keamanan](#-catatan-keamanan)
</div>

---

> [!IMPORTANT]
> Library ini **tidak resmi** dan tidak berafiliasi dengan UIN Jambi. Gunakan hanya untuk akun Anda sendiri, untuk kebutuhan akademik yang sah, dan dengan bijak.

## ✨ Fitur

| | Fitur | Keterangan |
|---|---|---|
| 🔐 | **Login otomatis** | Login memakai NIM dan PIN, lalu sesi cookie dikelola otomatis. |
| 📄 | **Cetak KRS** | Mengunduh KRS semester pilihan sebagai PDF sesuai tahun akademik dan semester. |
| 🍪 | **Sesi tersimpan** | Simpan dan muat cookie sesi ke berkas agar tidak perlu login ulang. |
| 🚪 | **Logout** | Mengakhiri sesi di server dan membersihkan cookie lokal. |
| 💻 | **CLI & API Python** | Bisa dipakai lewat perintah terminal atau kode Python. |
| 📦 | **Tanpa dependensi** | Hanya memakai modul standar Python. |

## 🧭 Cara Kerja

```mermaid
flowchart LR
    A["NIM + PIN"] --> B["POST /open_login"]
    B --> C["Sesi cookie<br/>PHPSESSID + SERVERID"]
    C --> D["POST /mahasiswa/krssemua-lihat.html<br/>h_sel_ta · h_sel_smt · but_cetak"]
    D --> E["Berkas PDF KRS"]
    C -. "cookie_file" .-> F[("cookies.txt")]
    F -. "muat ulang" .-> C
```

Library mengikuti alur yang sama dengan penggunaan manual di situs SIAKAD:

1. Login melalui `POST /open_login` dengan field `logu1` (NIM) dan `logp1` (PIN).
2. Server membentuk sesi cookie dan mengarahkan ke halaman mahasiswa.
3. KRS dicetak melalui `POST /mahasiswa/krssemua-lihat.html` dengan field tersembunyi:
   - `h_sel_ta` — tahun akademik, contoh `2025`
   - `h_sel_smt` — semester: `1` Ganjil, `2` Genap, `3` Pendek
   - `but_cetak` — `Cetak KRS`
4. Server mengembalikan berkas PDF KRS.

## 🚀 Instalasi

**Dari salinan lokal:**

```bash
pip install .
```

**Mode pengembangan (editable):**

```bash
pip install -e .
```

**Langsung dari GitHub** (setelah repositori tersedia):

```bash
pip install "git+https://github.com/Dahdi-pdk/siakad-uinjambi.git"
```

Tidak ada dependensi runtime di luar modul standar Python. Dibutuhkan Python 3.9 atau lebih baru.

## ⚡ Mulai Cepat

```python
from siakad_uinjambi import SiakadClient

client = SiakadClient()
client.login("NIM_ANDA", "PIN_ANDA")

pdf = client.get_krs(2025, 2)          # 2025/2026 Semester Genap
path = pdf.save("KRS_2025-2026_Genap.pdf")
print(path, pdf.size)
```

Atau langsung simpan tanpa membuat objek dokumen:

```python
client.save_krs("KRS_2025-2026_Ganjil.pdf", 2025, 1)
```

### Nilai semester dan tahun akademik

| Semester | Nilai yang diterima |
|---|---|
| Ganjil | `1` atau `"ganjil"` |
| Genap | `2` atau `"genap"` |
| Pendek | `3` atau `"pendek"` |

Tahun akademik dapat ditulis `2025` atau `"2025/2026"`.

## 💻 Pemakaian lewat CLI

```bash
siakad-uinjambi krs --nim NIM_ANDA --tahun 2025 --semester genap \
  -o KRS_2025-2026_Genap.pdf
```

PIN akan ditanyakan lewat prompt tersembunyi. Untuk pemakaian non-interaktif, gunakan variabel lingkungan:

```bash
export SIAKAD_NIM=NIM_ANDA
export SIAKAD_PIN=PIN_ANDA

siakad-uinjambi krs --tahun 2025 --semester 1 -o krs.pdf
```

| Opsi | Keterangan |
|---|---|
| `--nim` | NIM mahasiswa. Bisa juga lewat `SIAKAD_NIM`. |
| `--tahun` | Tahun akademik, contoh `2025` atau `2025/2026`. |
| `--semester` | `1`/`ganjil`, `2`/`genap`, atau `3`/`pendek`. |
| `-o`, `--output` | Berkas PDF tujuan. Default mengikuti nama otomatis. |
| `--cookie-file` | Menyimpan cookie sesi ke berkas yang ditentukan. |

Bisa juga dijalankan dengan:

```bash
python -m siakad_uinjambi krs --tahun 2025 --semester 2 -o krs.pdf
```

## 📚 Referensi API

### `SiakadClient`

```python
SiakadClient(
    base_url="https://akademik.uinjambi.ac.id",
    timeout=30.0,
    cookie_file=None,
    user_agent=None,
)
```

| Parameter | Default | Keterangan |
|---|---|---|
| `base_url` | `https://akademik.uinjambi.ac.id` | Alamat dasar SIAKAD. |
| `timeout` | `30.0` | Batas waktu permintaan dalam detik. |
| `cookie_file` | `None` | Berkas cookie. Jika sudah ada, cookie dimuat otomatis saat objek dibuat. |
| `user_agent` | `siakad-uinjambi/0.1.0` | User-Agent untuk permintaan HTTP. |

### Metode

| Metode | Kembalian | Keterangan |
|---|---|---|
| `login(nim, pin)` | `None` | Login dan menyimpan cookie bila `cookie_file` diatur. |
| `get_krs(tahun_akademik, semester)` | `KrsDocument` | Mengunduh PDF KRS. |
| `save_krs(path, tahun_akademik, semester)` | `Path` | Mengunduh lalu menyimpan PDF KRS. |
| `save_cookies(path=None)` | `Path \| None` | Menyimpan cookie sesi. |
| `load_cookies(path)` | `Path` | Memuat cookie sesi dari berkas. |
| `logout()` | `None` | Logout di server dan membersihkan cookie lokal. |

### `KrsDocument`

| Atribut / Metode | Keterangan |
|---|---|
| `content` | Isi berkas PDF dalam bentuk `bytes`. |
| `size` | Ukuran PDF dalam byte. |
| `filename` | Nama berkas otomatis, misalnya `KRS_<NIM>_2025-2026_Genap.pdf`. |
| `tahun_akademik` | Tahun akademik yang dicetak. |
| `semester` | Semester yang dicetak. |
| `save(path)` | Menyimpan PDF ke berkas atau folder tujuan, lalu mengembalikan `Path`. |

### Mengelola sesi

**Simpan sesi saat login:**

```python
client = SiakadClient(cookie_file="cookies.txt")
client.login("NIM_ANDA", "PIN_ANDA")   # cookie disimpan ke cookies.txt
```

**Muat sesi tanpa login ulang:**

```python
client = SiakadClient(cookie_file="cookies.txt")
pdf = client.get_krs(2025, 2)
```

Jika sesi sudah berakhir, library memberi `AuthenticationError`. Panggil `client.login(...)` lagi untuk membuat sesi baru.

**Logout:**

```python
client.logout()
```

> [!NOTE]
> Berkas cookie lokal diberi izin `0600` di sistem yang mendukung. Jangan bagikan berkas ini kepada siapa pun.

## ⚠️ Penanganan Kesalahan

| Pengecualian | Kapan muncul |
|---|---|
| `AuthenticationError` | Login gagal atau sesi tidak valid/sudah berakhir. |
| `KrsError` | Server tidak mengembalikan PDF KRS yang valid. |
| `SiakadError` | Kesalahan koneksi, HTTP, atau respons server lainnya. |
| `ValueError` | Tahun akademik atau semester tidak valid. |

Semua pengecualian library dapat diimpor dari `siakad_uinjambi`.

## 🔒 Catatan Keamanan

- Kredensial **tidak pernah ditulis ke berkas**. Hanya cookie sesi yang disimpan bila Anda meminta.
- Hindari mengisi PIN langsung di argumen perintah. Gunakan prompt atau variabel lingkungan `SIAKAD_PIN`.
- Jangan unggah berkas cookie, PDF KRS, atau data pribadi ke repositori publik.
- Berkas `.gitignore` sudah mengecualikan cookie, PDF, dan folder `out/`.
- Library hanya melakukan permintaan yang dibutuhkan untuk login dan mencetak KRS.

## 🛠️ Pengembangan

```bash
# Clone repositori
git clone https://github.com/Dahdi-pdk/siakad-uinjambi.git
cd siakad-uinjambi

# Pasang mode editable
pip install -e .

# Cek sintaks
python -m compileall src
```

Struktur proyek:

```text
.
├── assets/
│   └── banner.svg
├── src/
│   └── siakad_uinjambi/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── client.py
│       └── exceptions.py
├── .gitignore
├── LICENSE
├── pyproject.toml
└── README.md
```

## 📄 Lisensi

Dirilis di bawah lisensi [MIT](LICENSE).

---

<div align="center">
  <sub>Dibuat untuk membantu mahasiswa mencetak KRS dengan mudah. Gunakan dengan bijak.</sub>
</div>
