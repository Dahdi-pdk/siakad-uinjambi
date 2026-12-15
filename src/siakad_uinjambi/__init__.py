"""Library Python untuk login dan mencetak KRS SIAKAD UIN Jambi."""

from .client import (
    BASE_URL,
    KrsDocument,
    SiakadClient,
    normalize_semester,
    normalize_tahun_akademik,
)
from .exceptions import AuthenticationError, KrsError, SiakadError

__all__ = [
    "AuthenticationError",
    "BASE_URL",
    "KrsDocument",
    "KrsError",
    "SiakadClient",
    "SiakadError",
    "normalize_semester",
    "normalize_tahun_akademik",
]
__version__ = "0.1.0"
