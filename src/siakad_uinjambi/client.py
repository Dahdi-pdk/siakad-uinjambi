"""Klien SIAKAD UIN Jambi untuk login dan mencetak KRS."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from http.cookiejar import CookieJar, MozillaCookieJar
from pathlib import Path
from typing import Optional, Union
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener

from .exceptions import AuthenticationError, KrsError, SiakadError

BASE_URL = "https://akademik.uinjambi.ac.id"
LOGIN_PATH = "/open_login"
KRS_PATH = "/mahasiswa/krssemua-lihat.html"
LOGOUT_PATH = "/logout"

SEMESTER_MAP = {
    "ganjil": 1,
    "genap": 2,
    "pendek": 3,
    "1": 1,
    "2": 2,
    "3": 3,
}
SEMESTER_LABELS = {1: "Ganjil", 2: "Genap", 3: "Pendek"}

_TA_RE = re.compile(r"^(\d{4})(?:/(\d{4}))?$")


def normalize_tahun_akademik(value: Union[int, str]) -> int:
    """Ubah tahun akademik menjadi angka 4 digit.

    Menerima ``2025`` atau ``"2025/2026"``.
    """
    if isinstance(value, bool):
        raise ValueError("Tahun akademik tidak valid.")
    text = str(value).strip()
    match = _TA_RE.match(text)
    if not match:
        raise ValueError(
            "Tahun akademik harus berupa 4 digit, misalnya 2025 atau '2025/2026'."
        )
    tahun = int(match.group(1))
    if not 1900 <= tahun <= 2100:
        raise ValueError("Tahun akademik di luar rentang yang masuk akal.")
    return tahun


def normalize_semester(value: Union[int, str]) -> int:
    """Ubah semester menjadi 1 (Ganjil), 2 (Genap), atau 3 (Pendek)."""
    if isinstance(value, bool):
        raise ValueError("Semester tidak valid.")
    key = str(value).strip().lower()
    if key not in SEMESTER_MAP:
        raise ValueError(
            "Semester harus 1/ganjil, 2/genap, atau 3/pendek."
        )
    return SEMESTER_MAP[key]


@dataclass(frozen=True)
class KrsDocument:
    """Dokumen PDF KRS yang sudah diunduh."""

    content: bytes
    tahun_akademik: int
    semester: int
    filename: str

    @property
    def size(self) -> int:
        return len(self.content)

    def save(self, path: Union[str, os.PathLike[str]]) -> Path:
        """Simpan PDF ke path yang ditentukan dan kembalikan path-nya."""
        target = Path(path)
        if target.is_dir():
            target = target / self.filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(self.content)
        return target


class SiakadClient:
    """Sesi terautentikasi ke SIAKAD UIN Jambi.

    Contoh::

        client = SiakadClient()
        client.login("NIM", "PIN")
        pdf = client.get_krs(2025, 2)
        pdf.save("KRS_2025-2026_Genap.pdf")
    """

    def __init__(
        self,
        base_url: str = BASE_URL,
        timeout: float = 30.0,
        cookie_file: Optional[Union[str, os.PathLike[str]]] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.cookie_file = Path(cookie_file).expanduser() if cookie_file else None
        self._nim: Optional[str] = None

        if self.cookie_file is not None:
            self._jar: CookieJar = MozillaCookieJar(str(self.cookie_file))
            if self.cookie_file.exists():
                try:
                    self._jar.load(ignore_discard=True, ignore_expires=True)
                except (OSError, ValueError) as exc:
                    raise SiakadError(
                        f"Gagal membaca berkas cookie: {self.cookie_file}"
                    ) from exc
        else:
            self._jar = CookieJar()

        self._opener = build_opener(HTTPCookieProcessor(self._jar))
        self.user_agent = user_agent or "siakad-uinjambi/0.1.0"

    # ------------------------------------------------------------------
    # Sesi
    # ------------------------------------------------------------------
    def _headers(self, extra: Optional[dict[str, str]] = None) -> dict[str, str]:
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
        }
        if extra:
            headers.update(extra)
        return headers

    def _fetch(self, request: Request) -> tuple[bytes, str, dict[str, str]]:
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                body = response.read()
                return body, response.geturl(), dict(response.headers.items())
        except HTTPError as exc:
            raise SiakadError(
                f"Server mengembalikan kode HTTP {exc.code} untuk {request.full_url}"
            ) from exc
        except URLError as exc:
            raise SiakadError(f"Tidak dapat terhubung ke server: {exc.reason}") from exc
        except TimeoutError as exc:
            raise SiakadError("Permintaan ke server melewati batas waktu.") from exc

    def _open(self, request: Request) -> bytes:
        return self._fetch(request)[0]

    def login(self, nim: str, pin: str) -> None:
        """Login dengan NIM dan PIN, lalu simpan cookie bila ada cookie_file.

        Cookie lama dibuang sebelum login.
        """
        nim = str(nim).strip()
        pin = str(pin)
        if not nim or not pin:
            raise ValueError("NIM dan PIN wajib diisi.")

        self._jar.clear()
        data = urlencode({"logu1": nim, "logp1": pin}).encode("utf-8")
        request = Request(
            self.base_url + LOGIN_PATH,
            data=data,
            method="POST",
            headers=self._headers(
                {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Referer": self.base_url + "/",
                    "Origin": self.base_url,
                }
            ),
        )
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                body = response.read()
                refresh = response.headers.get("Refresh", "")
        except HTTPError as exc:
            raise AuthenticationError(
                f"Login gagal: server mengembalikan kode HTTP {exc.code}."
            ) from exc
        except URLError as exc:
            raise SiakadError(f"Tidak dapat terhubung ke server: {exc.reason}") from exc
        except TimeoutError as exc:
            raise SiakadError("Permintaan login melewati batas waktu.") from exc

        target = self._parse_refresh_target(refresh)
        if target is not None:
            # Browser mengikuti header refresh. Lakukan hal yang sama agar
            # status sesi di server sama seperti saat login manual.
            try:
                with self._opener.open(
                    Request(target, headers=self._headers({"Referer": self.base_url + "/"})),
                    timeout=self.timeout,
                ) as response:
                    verification_body = response.read()
                    final_url = response.geturl()
            except (HTTPError, URLError, TimeoutError):
                verification_body = b""
                final_url = target
        else:
            verification_body = body
            final_url = self.base_url + "/"

        html = verification_body.decode("utf-8", "ignore")
        if self._looks_like_login_page(html):
            raise AuthenticationError("Login gagal. Periksa NIM dan PIN.")
        if target is None and b"refresh" not in body.lower() and not self._has_session_cookie():
            raise AuthenticationError("Login gagal. Sesi tidak terbentuk.")
        if "/mahasiswa" not in final_url and self._looks_like_login_page(html):
            raise AuthenticationError("Login gagal. Periksa NIM dan PIN.")

        self._nim = nim
        self.save_cookies()

    def _parse_refresh_target(self, refresh: str) -> Optional[str]:
        if not refresh:
            return None
        match = re.search(r"url\s*=\s*(\S+)", refresh, re.IGNORECASE)
        if not match:
            return None
        target = match.group(1).strip().strip("'\"")
        if target.startswith(("http://", "https://")):
            return target
        return urljoin(self.base_url + "/", target)

    @staticmethod
    def _looks_like_login_page(html: str) -> bool:
        return bool(
            re.search(r'name=["\']logu1["\']', html, re.IGNORECASE)
            and re.search(r'name=["\']logp1["\']', html, re.IGNORECASE)
        )

    def _has_session_cookie(self) -> bool:
        return any(cookie.name == "PHPSESSID" for cookie in self._jar)

    def save_cookies(self, path: Optional[Union[str, os.PathLike[str]]] = None) -> Optional[Path]:
        """Simpan cookie sesi ke berkas (default: cookie_file)."""
        target = Path(path).expanduser() if path else self.cookie_file
        if target is None:
            return None
        if not isinstance(self._jar, MozillaCookieJar):
            self._jar = MozillaCookieJar(str(target))
            self._opener = build_opener(HTTPCookieProcessor(self._jar))
        else:
            self._jar.filename = str(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        self._jar.save(ignore_discard=True, ignore_expires=True)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
        return target

    def load_cookies(self, path: Union[str, os.PathLike[str]]) -> Path:
        """Muat cookie sesi dari berkas (format Netscape/Mozilla)."""
        target = Path(path).expanduser()
        if not target.exists():
            raise SiakadError(f"Berkas cookie tidak ditemukan: {target}")
        jar = MozillaCookieJar(str(target))
        try:
            jar.load(ignore_discard=True, ignore_expires=True)
        except (OSError, ValueError) as exc:
            raise SiakadError(f"Gagal membaca berkas cookie: {target}") from exc
        self._jar = jar
        self.cookie_file = target
        self._opener = build_opener(HTTPCookieProcessor(self._jar))
        return target

    def logout(self) -> None:
        """Akhiri sesi di server dan bersihkan cookie lokal."""
        request = Request(
            self.base_url + LOGOUT_PATH,
            headers=self._headers({"Referer": self.base_url + "/mahasiswa"}),
        )
        try:
            self._open(request)
        finally:
            self._jar.clear()
            self._nim = None
            self.save_cookies()

    # ------------------------------------------------------------------
    # KRS
    # ------------------------------------------------------------------
    def get_krs(
        self, tahun_akademik: Union[int, str], semester: Union[int, str]
    ) -> KrsDocument:
        """Cetak KRS untuk tahun akademik dan semester yang ditentukan.

        ``tahun_akademik`` menerima ``2025`` atau ``"2025/2026"``.
        ``semester`` menerima ``1``/``"ganjil"``, ``2``/``"genap"``,
        atau ``3``/``"pendek"``.
        """
        ta = normalize_tahun_akademik(tahun_akademik)
        smt = normalize_semester(semester)

        data = urlencode(
            {
                "h_sel_ta": str(ta),
                "h_sel_smt": str(smt),
                "but_cetak": "Cetak KRS",
            }
        ).encode("utf-8")
        request = Request(
            self.base_url + KRS_PATH,
            data=data,
            method="POST",
            headers=self._headers(
                {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/pdf,application/octet-stream,*/*",
                    "Referer": self.base_url + KRS_PATH,
                    "Origin": self.base_url,
                }
            ),
        )
        body, final_url, _ = self._fetch(request)

        if body.startswith(b"%PDF"):
            filename = self._build_filename(ta, smt)
            return KrsDocument(
                content=body,
                tahun_akademik=ta,
                semester=smt,
                filename=filename,
            )

        html = body.decode("utf-8", "ignore")
        if (
            self._looks_like_login_page(html)
            or "/logout" in final_url
            or "/login" in final_url
        ):
            raise AuthenticationError(
                "Sesi tidak valid atau sudah berakhir. Silakan login ulang."
            )
        raise KrsError(
            "Server tidak mengembalikan berkas PDF KRS. "
            "Pastikan sesi login aktif dan data semester tersedia."
        )

    def save_krs(
        self,
        path: Union[str, os.PathLike[str]],
        tahun_akademik: Union[int, str],
        semester: Union[int, str],
    ) -> Path:
        """Cetak KRS lalu simpan langsung ke path yang ditentukan."""
        return self.get_krs(tahun_akademik, semester).save(path)

    def _build_filename(self, ta: int, smt: int) -> str:
        prefix = f"KRS_{self._nim}_" if self._nim else "KRS_"
        return f"{prefix}{ta}-{ta + 1}_{SEMESTER_LABELS[smt]}.pdf"
