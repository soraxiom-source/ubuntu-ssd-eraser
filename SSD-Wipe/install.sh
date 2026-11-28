#!/usr/bin/env bash
set -euo pipefail
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
destination="$HOME/SSD-Wipe"
mkdir -p -- "$destination"
if [[ $source_dir != "$destination" ]]; then
  cp -- "$source_dir/start.sh" "$source_dir/ubuntu-ssd-zero-wipe.sh" "$source_dir/SSD-Wipe.desktop" "$source_dir/使い方.txt" "$destination/"
fi
desktop_dir=$(xdg-user-dir DESKTOP)
[[ -n $desktop_dir && $desktop_dir != "$HOME" ]] || { echo 'デスクトップの保存先が確認できません。'; exit 1; }
mkdir -p -- "$desktop_dir"
cp -- "$destination/SSD-Wipe.desktop" "$desktop_dir/SSD-Wipe.desktop"
chmod u+x "$desktop_dir/SSD-Wipe.desktop" "$destination/start.sh"
if command -v gio >/dev/null; then
  gio set "$desktop_dir/SSD-Wipe.desktop" metadata::trusted true 2>/dev/null || true
fi
echo '設置しました。デスクトップの「SSD消去と検証」をダブルクリックしてください。'
echo '開けない場合は、アイコンを右クリックして「起動を許可する / Allow Launching」を選んでください。'
echo 'この設置ではSSDの消去は実行していません。'
