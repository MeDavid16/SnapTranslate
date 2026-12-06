#!/usr/bin/env python3
"""Builds an unsigned SnapTranslate .msix for Microsoft Store upload (the Store signs it).

Usage:
  python build_msix.py --name "12345DavidWu.SnapTranslate" --publisher "CN=XXXXXXXX-XXXX-..." \
                       --publisher-display-name "David Wu, M.D." [--version 2.3.0.0] [--exe ../SnapTranslate.exe]

The three identity values come from Partner Center > your app > Product management > Product identity.
Needs only the Python standard library. Files are stored uncompressed (valid for MSIX; the exe is
already compressed inside).
"""
import argparse
import base64
import hashlib
import os
import struct
import sys
import time
import zlib
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = 65536
# Interface languages of the app (shown on the Store page as supported languages).
LANGUAGES = ["en-us", "zh-cn", "zh-tw", "es-es", "ko-kr", "ja-jp"]


def dos_time(t):
    lt = time.localtime(t)
    return ((lt.tm_hour << 11) | (lt.tm_min << 5) | (lt.tm_sec // 2),
            ((lt.tm_year - 1980) << 9) | (lt.tm_mon << 5) | lt.tm_mday)


class Zip:
    """Minimal ZIP writer (stored entries, no extra fields) so header sizes are exactly known."""

    def __init__(self, path):
        self.f = open(path, 'wb')
        self.entries = []
        self.t, self.d = dos_time(time.time())

    def add(self, name, data):
        """Adds a file; returns the size of its local file header (needed by the block map)."""
        n = name.encode('ascii')
        crc = zlib.crc32(data) & 0xFFFFFFFF
        off = self.f.tell()
        hdr = struct.pack('<IHHHHHIIIHH', 0x04034B50, 20, 0, 0, self.t, self.d, crc, len(data), len(data), len(n), 0) + n
        self.f.write(hdr)
        self.f.write(data)
        self.entries.append((n, crc, len(data), off))
        return len(hdr)

    def close(self):
        cd_start = self.f.tell()
        for n, crc, size, off in self.entries:
            self.f.write(struct.pack('<IHHHHHHIIIHHHHHII', 0x02014B50, 20, 20, 0, 0, self.t, self.d, crc, size, size,
                                     len(n), 0, 0, 0, 0, 0, off) + n)
        cd_size = self.f.tell() - cd_start
        self.f.write(struct.pack('<IHHHHIIH', 0x06054B50, 0, 0, len(self.entries), len(self.entries), cd_size, cd_start, 0))
        self.f.close()


def block_hashes(data):
    return [base64.b64encode(hashlib.sha256(data[i:i + BLOCK]).digest()).decode() for i in range(0, len(data), BLOCK)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--name', required=True, help='Package/Identity/Name')
    ap.add_argument('--publisher', required=True, help='Package/Identity/Publisher (CN=...)')
    ap.add_argument('--publisher-display-name', required=True, help='Package/Properties/PublisherDisplayName')
    ap.add_argument('--version', default='2.3.0.0', help='a.b.c.0 (Store requires the last number to be 0)')
    ap.add_argument('--exe', default=os.path.join(HERE, '..', 'SnapTranslate.exe'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()

    parts = a.version.split('.')
    if len(parts) != 4 or not all(p.isdigit() for p in parts) or parts[3] != '0':
        sys.exit('Version must look like 2.3.0.0 (four numbers, last one 0).')
    if not a.publisher.startswith('CN='):
        sys.exit('Publisher must start with CN= (copy it exactly from Partner Center).')
    if not os.path.isfile(a.exe):
        sys.exit('SnapTranslate.exe not found: %s (build it first, or pass --exe)' % a.exe)

    with open(os.path.join(HERE, 'AppxManifest.template.xml'), encoding='utf-8') as fh:
        manifest = fh.read()
    langs = '\n'.join('    <Resource Language="%s" />' % l for l in LANGUAGES)
    for key, val in (('IDENTITY_NAME', a.name), ('PUBLISHER', a.publisher),
                     ('PUBLISHER_DISPLAY_NAME', a.publisher_display_name), ('VERSION', a.version)):
        manifest = manifest.replace('{{%s}}' % key, escape(val, {'"': '&quot;'}))
    manifest = manifest.replace('{{LANGUAGES}}', langs)
    assert '{{' not in manifest

    with open(a.exe, 'rb') as fh:
        files = [('SnapTranslate.exe', fh.read())]
    assets = os.path.join(HERE, 'Assets')
    for fn in sorted(os.listdir(assets)):
        with open(os.path.join(assets, fn), 'rb') as fh:
            files.append(('Assets/' + fn, fh.read()))
    files.append(('AppxManifest.xml', manifest.encode('utf-8')))

    out = a.out or os.path.join(HERE, 'out', 'SnapTranslate_%s_x64.msix' % a.version)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    z = Zip(out)
    bm = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
          '<BlockMap xmlns="http://schemas.microsoft.com/appx/2010/blockmap" '
          'HashMethod="http://www.w3.org/2001/04/xmlenc#sha256">']
    for name, data in files:
        lfh = z.add(name, data)
        bm.append('<File Name="%s" Size="%d" LfhSize="%d">' % (escape(name.replace('/', '\\')), len(data), lfh))
        bm += ['<Block Hash="%s"/>' % h for h in block_hashes(data)]
        bm.append('</File>')
    bm.append('</BlockMap>')
    z.add('AppxBlockMap.xml', '\r\n'.join(bm).encode('utf-8'))
    types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="exe" ContentType="application/x-msdownload"/>'
             '<Default Extension="png" ContentType="image/png"/>'
             '<Override PartName="/AppxManifest.xml" ContentType="application/vnd.ms-appx.manifest+xml"/>'
             '<Override PartName="/AppxBlockMap.xml" ContentType="application/vnd.ms-appx.blockmap+xml"/>'
             '</Types>')
    z.add('[Content_Types].xml', types.encode('utf-8'))
    z.close()
    print('Built %s (%s bytes)' % (out, format(os.path.getsize(out), ',')))


if __name__ == '__main__':
    main()
