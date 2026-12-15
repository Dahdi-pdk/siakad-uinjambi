"""Command line interface untuk siakad-uinjambi."""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from typing import Optional, Sequence

from .client import SiakadClient, normalize_semester, normalize_tahun_akademik
from .exceptions import SiakadError


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="siakad-uinjambi",
        description="Login ke SIAKAD UIN Jambi dan cetak KRS semester tertentu.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    krs = subparsers.add_parser("krs", help="Cetak KRS ke berkas PDF.")
    krs.add_argument(
        "--nim",
        default=os.environ.get("SIAKAD_NIM"),
        help="NIM mahasiswa (atau set variabel lingkungan SIAKAD_NIM).",
    )
    krs.add_argument(
        "--tahun",
        required=True,
        help="Tahun akademik, misalnya 2025 atau 2025/2026.",
    )
    krs.add_argument(
        "--semester",
        required=True,
        help="Semester: 1/ganjil, 2/genap, atau 3/pendek.",
    )
    krs.add_argument(
        "-o",
        "--output",
        help="Berkas PDF tujuan (default: KRS_<tahun>-<tahun+1>_<Semester>.pdf).",
    )
    krs.add_argument(
        "--cookie-file",
        help="Simpan sesi login ke berkas ini agar bisa dipakai ulang.",
    )
    return parser


def _run_krs(args: argparse.Namespace) -> int:
    nim = (args.nim or "").strip()
    if not nim:
        print(
            "NIM belum diberikan. Gunakan --nim atau variabel lingkungan SIAKAD_NIM.",
            file=sys.stderr,
        )
        return 2

    try:
        normalize_tahun_akademik(args.tahun)
        normalize_semester(args.semester)
    except ValueError as exc:
        print(f"Kesalahan: {exc}", file=sys.stderr)
        return 2

    pin = os.environ.get("SIAKAD_PIN")
    if not pin:
        pin = getpass.getpass("PIN / Password SIAKAD: ")
    if not pin:
        print("PIN tidak boleh kosong.", file=sys.stderr)
        return 2

    client = SiakadClient(cookie_file=args.cookie_file)
    try:
        client.login(nim, pin)
        document = client.get_krs(args.tahun, args.semester)
        target = document.save(args.output or document.filename)
    except SiakadError as exc:
        print(f"Gagal: {exc}", file=sys.stderr)
        return 1

    print(f"KRS tersimpan: {target} ({document.size} byte)")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "krs":
        return _run_krs(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
