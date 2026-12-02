"""Trust an extra root CA for outbound HTTPS when one is mounted.

Antivirus products that inspect TLS (Norton Web/Mail Shield on the
development machine) re-sign every certificate with their own root. The
container does not know that root, so Hugging Face downloads and LLM calls
fail. docker-compose mounts ./certs read-only; if certs/extra-ca.pem is there
and not empty, the standard certifi bundle plus that certificate becomes the
CA bundle of requests, httpx and Hugging Face. Without the file nothing
changes. See certs/README.md.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

EXTRA_CA = Path(os.getenv("EXTRA_CA_PATH", "/certs/extra-ca.pem"))
_ENV_KEYS = ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")


def install() -> str | None:
    """Point the TLS libraries at certifi + EXTRA_CA; returns the bundle path."""
    try:
        if not EXTRA_CA.is_file() or EXTRA_CA.stat().st_size == 0:
            return None
        import certifi

        bundle = Path(tempfile.gettempdir()) / "eakwp-ca-bundle.pem"
        bundle.write_text(
            Path(certifi.where()).read_text(encoding="utf-8") + "\n" + EXTRA_CA.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    except Exception:  # never block start-up because of an optional certificate
        return None
    for key in _ENV_KEYS:
        os.environ.setdefault(key, str(bundle))
    return str(bundle)
