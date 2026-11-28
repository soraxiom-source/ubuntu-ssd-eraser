#!/usr/bin/env python3
"""Build a Debian package using only the Python standard library."""
import io
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def archive(files):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w:gz') as tar:
        for name, data, mode in files:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = mode
            info.mtime = 0
            tar.addfile(info, io.BytesIO(data))
    return output.getvalue()


control = b'''Package: ubuntu-ssd-eraser
Version: 1.0.0
Architecture: all
Maintainer: Local Tools <local@localhost>
Section: utils
Priority: optional
Depends: python3, python3-gi, gir1.2-gtk-3.0, sudo, pkexec, coreutils, util-linux, bash, grep
Description: SSD zero-write and verification for Ubuntu Live USB
 Graphical disk selection, explicit confirmation, zero-writing and verification.
'''
desktop = '''[Desktop Entry]
Version=1.0
Type=Application
Name=SSD消去と検証
Comment=Ubuntu Live USBで内蔵SSDを0書き込みし検証します
Exec=/usr/bin/python3 /usr/share/ubuntu-ssd-eraser/app.py
Icon=drive-harddisk
Terminal=false
Categories=System;Utility;
'''.encode()
data = archive([
    ('usr/share/ubuntu-ssd-eraser/app.py', (ROOT / 'app.py').read_bytes(), 0o644),
    ('usr/share/ubuntu-ssd-eraser/ubuntu-ssd-zero-wipe.sh', (ROOT.parent / 'scripts/ubuntu-ssd-zero-wipe.sh').read_bytes(), 0o644),
    ('usr/share/applications/ubuntu-ssd-eraser.desktop', desktop, 0o644),
    ('usr/share/doc/ubuntu-ssd-eraser/README.txt', (ROOT / '使い方.txt').read_bytes(), 0o644),
])
package = ROOT.parent / 'ubuntu-ssd-eraser_1.0.0_all.deb'
with package.open('wb') as out:
    out.write(b'!<arch>\n')
    for name, payload in [('debian-binary', b'2.0\n'), ('control.tar.gz', archive([('control', control, 0o644)])), ('data.tar.gz', data)]:
        header = f'{name + "/":<16}{0:<12}{0:<6}{0:<6}{"100644":<8}{len(payload):<10}`\n'
        assert len(header) == 60
        out.write(header.encode('ascii'))
        out.write(payload)
        if len(payload) % 2:
            out.write(b'\n')
print(package)
