"""Shared modules for the four liteOdyssey command-line tools."""

import warnings


# Some system Python builds link LibreSSL while urllib3 2.x prefers OpenSSL.
# Requests remains usable for these clients; keep the CLI JSON stream clean.
warnings.filterwarnings(
    "ignore",
    message=r"urllib3 v2 only supports OpenSSL 1\.1\.1\+",
    module=r"urllib3",
)
