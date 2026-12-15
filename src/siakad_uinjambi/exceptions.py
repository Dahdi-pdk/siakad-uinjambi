"""Pengecualian untuk library siakad_uinjambi."""


class SiakadError(Exception):
    """Kesalahan umum saat berkomunikasi dengan SIAKAD."""


class AuthenticationError(SiakadError):
    """Login gagal atau sesi tidak lagi valid."""


class KrsError(SiakadError):
    """Server tidak mengembalikan PDF KRS yang valid."""
