"""Access to the figures of Balasubramanian, Davydova and Lin, arXiv:2605.10943v1.

The programs read the vector figures directly from the authors' arXiv source archive of version 1
(https://arxiv.org/src/2605.10943v1), which the user downloads separately.  The archive is identified by
its SHA-256 digest; nothing else is read from it.  Standard library only.
"""
import hashlib
import os
import tarfile

ARCHIVE_SHA256 = '6142872fd5b9025df813dcc740effea1b547e8496333a4ba9810dba35bb6419d'
_ARCHIVE = None
_CACHE = {}


def set_archive(path):
    """Fix the path of the source archive after verifying its digest."""
    global _ARCHIVE
    path = os.path.abspath(path)
    with open(path, 'rb') as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != ARCHIVE_SHA256:
        raise SystemExit('source archive %s has SHA-256 %s, expected %s' % (path, digest, ARCHIVE_SHA256))
    _ARCHIVE = path
    _CACHE.clear()


def figure_bytes(name):
    """Bytes of figure/<name> inside the archive (for example 'quantum_refinement_T_junction.pdf')."""
    if _ARCHIVE is None:
        raise SystemExit('call source.set_archive(path) first')
    if name not in _CACHE:
        with tarfile.open(_ARCHIVE, 'r:*') as tar:
            member = tar.getmember('figure/' + name)
            _CACHE[name] = tar.extractfile(member).read()
    return _CACHE[name]
