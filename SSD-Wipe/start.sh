#!/usr/bin/env bash
set -u
cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || exit 1
finish() {
  printf '\nEnter を押すとこの画面を閉じます。'
  read -r _
}
trap finish EXIT
echo 'SSDの0書き込みと検証'
echo '一覧で容量・型番・シリアル番号を確認してください。'
bash ./ubuntu-ssd-zero-wipe.sh || exit 1
printf '\n消去するディスク全体の名前を入力してください（例: /dev/nvme0n1）。\n何も入力せずEnterで中止します。\n> '
IFS= read -r target
[[ -n $target ]] || exit 0
sudo bash ./ubuntu-ssd-zero-wipe.sh --execute "$target"
result=$?
if [[ $result != 0 ]]; then
  echo '処理は正常完了していません。上のメッセージを確認してください。'
fi
exit "$result"
