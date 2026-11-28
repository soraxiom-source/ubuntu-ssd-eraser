#!/usr/bin/env bash
# Ubuntu Live USB 用。引数なしでは一覧表示のみ。実機での破壊的テストは禁止。
set -Eeuo pipefail
export LC_ALL=C

usage() {
  cat <<'EOF'
使い方:
  bash ubuntu-ssd-zero-wipe.sh
      ドライブ一覧だけを表示（消去しない）
  sudo bash ubuntu-ssd-zero-wipe.sh --execute /dev/nvme0n1
      対象確認 → 確認入力 → 0書き込み → 全領域検証 → ログ保存

Windows・回復領域を含む全データが消えます。バックアップと必要な承認を先に確認してください。
SSD内部の予備領域などの消去を保証する方法ではありません。
EOF
}

for tool in lsblk findmnt swapon blockdev dd cmp sync readlink tee date grep mktemp; do
  command -v "$tool" >/dev/null || { echo "必要なコマンドがありません: $tool" >&2; exit 1; }
done

if [[ $# == 0 ]]; then
  usage
  lsblk -d -e 7 -o NAME,SIZE,MODEL,SERIAL,TRAN
  exit 0
fi
if [[ $# != 2 || $1 != --execute ]]; then usage; exit 1; fi
[[ $EUID == 0 ]] || { echo 'sudo を付けて実行してください。' >&2; exit 1; }
[[ -t 0 ]] || { echo '対話できるターミナルで実行してください。' >&2; exit 1; }
findmnt -rn /cdrom >/dev/null || { echo 'Ubuntu Live USB の /cdrom が確認できないため中止します。' >&2; exit 1; }
target=$(readlink -f -- "$2")
[[ -b $target ]] || { echo '対象がブロックデバイスではありません。' >&2; exit 1; }

check_target() {
  [[ $(lsblk -dnro TYPE "$target") == disk ]] || { echo 'ディスク全体を指定してください。' >&2; exit 1; }
  local transport
  transport=$(lsblk -dnro TRAN "$target")
  [[ $transport == nvme || $transport == sata ]] || { echo '内蔵 NVMe / SATA 以外は対象にできません。' >&2; exit 1; }
  [[ $(lsblk -dnro RO "$target") == 0 && $(lsblk -dnro RM "$target") == 0 ]] || { echo '読み取り専用または取り外し可能なデバイスのため中止します。' >&2; exit 1; }
  # マウント、swap、LVM/暗号化などの使用中の子デバイスがあれば自動解除せず停止。
  if lsblk -nrpo MOUNTPOINTS "$target" | grep -q '[^[:space:]]'; then
    echo '対象にマウントまたはswapがあります。解除後にやり直してください。' >&2; exit 1
  fi
  local node type active
  while read -r node type; do
    [[ $type == disk || $type == part ]] || { echo '対象に使用中のマッピングがあります。' >&2; exit 1; }
    if compgen -G "/sys/class/block/${node##*/}/holders/*" >/dev/null; then
      echo '対象を使用しているデバイスがあります。' >&2; exit 1
    fi
    while read -r active; do
      [[ -z $active ]] && continue
      [[ $(readlink -f -- "$active") != "$node" ]] || { echo '対象に有効なswapがあります。' >&2; exit 1; }
    done < <(swapon --show --noheadings --raw --output NAME)
  done < <(lsblk -nrpo NAME,TYPE "$target")
}

check_target
size=$(blockdev --getsize64 "$target")
serial=$(lsblk -dnro SERIAL "$target")
[[ -n ${serial//[[:space:]]/} && $size -gt 0 ]] || { echo '容量またはシリアルを確認できません。' >&2; exit 1; }
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL,SERIAL,TRAN "$target"
printf '\n対象: %s\n容量: %s bytes\nシリアル: %s\n' "$target" "$size" "$serial"
echo '全データを消去します。バックアップと必要な社内承認を確認してください。'
phrase="ERASE $target $serial"
printf '続行するには、次の文字列をそのまま入力してください:\n%s\n> ' "$phrase"
IFS= read -r answer
[[ $answer == "$phrase" ]] || { echo '入力が一致しないため中止しました。'; exit 1; }

# 確認中に状態が変わっていないか、書き込み直前に再確認。
check_target
[[ $(blockdev --getsize64 "$target") == "$size" && $(lsblk -dnro SERIAL "$target") == "$serial" ]] || { echo '対象が変わったため中止します。' >&2; exit 1; }

log=$(mktemp /tmp/ssd-zero-wipe-XXXXXXXX.log)
exec > >(tee -a "$log") 2>&1
trap 'rc=$?; echo "失敗または中断（終了コード: $rc）。消去完了とは扱わないでください。ログ: $log"; exit "$rc"' ERR
trap 'echo "中断されました。消去完了とは扱わないでください。ログ: $log"; exit 130' INT TERM
printf '開始: %s\n対象: %s\n容量: %s bytes\nシリアル: %s\nログ: %s\n' "$(date -Is)" "$target" "$size" "$serial" "$log"
lsblk -d -o NAME,SIZE,MODEL,SERIAL,TRAN "$target"
echo '0書き込み中。電源を切らないでください。'
# GNU dd: 正確なデバイス容量で止めるため、末尾の容量不足エラーを正常扱いする必要がない。
dd if=/dev/zero of="$target" bs=16M count="$size" iflag=count_bytes oflag=direct conv=fsync status=progress
sync
echo '全領域を検証中。進捗は表示されません。'
cmp -n "$size" "$target" /dev/zero
echo 'cmp 終了コード: 0'
printf '検証成功: 読み取り可能な全論理領域が0です。\n終了: %s\nログ: %s\n' "$(date -Is)" "$log"
echo 'ログを別の保存先へコピーしてから、必要に応じて sudo poweroff で終了してください。'
