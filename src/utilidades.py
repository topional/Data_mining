"""Integridad de artefactos locales."""
import hashlib
from pathlib import Path


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as archivo:
        for bloque in iter(lambda: archivo.read(1024*1024), b''):
            digest.update(bloque)
    return digest.hexdigest()
