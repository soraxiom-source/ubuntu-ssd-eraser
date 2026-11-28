#!/usr/bin/env bash
# Run in an isolated Linux builder. No physical disk access required.
set -Eeuo pipefail
cd /work
build=/work/usb-build
iso="$build/ubuntu-24.04.4-desktop-amd64.iso"
output="$build/ubuntu-24.04.4-ssd-eraser-amd64.iso"
expected=3a4c9877b483ab46d7c3fbe165a0db275e1ae3cfe56a5657e5a47c2f99a99d1e
printf '%s  %s\n' "$expected" "$iso" | sha256sum -c -
stage=$(mktemp -d /tmp/ssd-live-XXXXXX)
trap 'rm -rf "$stage"' EXIT
xorriso -osirrox on -indev "$iso" \
  -extract /casper/minimal.standard.live.squashfs "$stage/live.squashfs" \
  -extract /boot/grub/grub.cfg "$stage/grub.cfg" \
  -extract /md5sum.txt "$stage/md5sum.txt" \
  -extract /casper/minimal.standard.live.manifest "$stage/live.manifest"
unsquashfs -processors 4 -d "$stage/root" "$stage/live.squashfs"
root="$stage/root"
install -D -m 644 ubuntu-ssd-eraser/app.py "$root/usr/share/ubuntu-ssd-eraser/app.py"
install -D -m 644 scripts/ubuntu-ssd-zero-wipe.sh "$root/usr/share/ubuntu-ssd-eraser/ubuntu-ssd-zero-wipe.sh"
install -D -m 644 ubuntu-ssd-eraser/使い方.txt "$root/usr/share/doc/ubuntu-ssd-eraser/README.txt"
mkdir -p "$root/usr/share/applications" "$root/etc/xdg/autostart"
cat > "$root/usr/share/applications/ubuntu-ssd-eraser.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=SSD消去と検証
Name[en]=SSD Eraser and Verification
Exec=/usr/bin/python3 /usr/share/ubuntu-ssd-eraser/app.py
Icon=drive-harddisk
Terminal=false
Categories=System;Utility;
EOF
# Open only the selection window at login. Destruction always requires manual confirmation.
cp "$root/usr/share/applications/ubuntu-ssd-eraser.desktop" "$root/etc/xdg/autostart/ubuntu-ssd-eraser.desktop"
mksquashfs "$root" "$stage/custom.squashfs" -noappend -comp xz -processors 4 -no-progress
du -sx --block-size=1 "$root" | cut -f1 > "$stage/live.size"
python3 - "$stage" <<'PY'
from pathlib import Path
import hashlib, sys
p=Path(sys.argv[1])
g=(p/'grub.cfg').read_text()
g=g.replace('Try or Install Ubuntu', 'Ubuntu with SSD Eraser')
(p/'grub.cfg').write_text(g)
updates={'./casper/minimal.standard.live.squashfs':p/'custom.squashfs',
         './casper/minimal.standard.live.size':p/'live.size', './boot/grub/grub.cfg':p/'grub.cfg'}
lines=[]
for line in (p/'md5sum.txt').read_text().splitlines():
    fields=line.split(maxsplit=1)
    if len(fields)==2 and fields[1] in updates:
        h=hashlib.md5()
        with updates[fields[1]].open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
        line=h.hexdigest()+'  '+fields[1]
    lines.append(line)
(p/'md5sum.txt').write_text('\n'.join(lines)+'\n')
PY
[[ ! -e $output ]] || { echo 'Output already exists; refusing overwrite.' >&2; exit 1; }
xorriso -indev "$iso" -outdev "$output" \
  -map "$stage/custom.squashfs" /casper/minimal.standard.live.squashfs \
  -map "$stage/live.size" /casper/minimal.standard.live.size \
  -map "$stage/grub.cfg" /boot/grub/grub.cfg \
  -map "$stage/md5sum.txt" /md5sum.txt \
  -boot_image any replay -commit -end
sha256sum "$output" > "$output.sha256"
xorriso -indev "$output" -report_el_torito plain -report_system_area plain > "$build/boot-report.txt" 2>&1
echo "Created: $output"
