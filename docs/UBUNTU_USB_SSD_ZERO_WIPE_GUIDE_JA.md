# Ubuntu Live USBからWindows 11 PCのSSDを0書き込みする手順

## 次回用の一括実行スクリプト

`scripts/ubuntu-ssd-zero-wipe.sh` に、対象確認・0書き込み・全論理領域検証・ログ保存をまとめた。
Ubuntu Live USBで起動し、このファイルをUbuntuのホームフォルダーへコピーした場合：

```bash
bash ~/ubuntu-ssd-zero-wipe.sh
```

まず一覧だけ表示される。容量・型番・シリアル番号を照合し、対象が `/dev/nvme0n1` と確認できた場合だけ：

```bash
sudo bash ~/ubuntu-ssd-zero-wipe.sh --execute /dev/nvme0n1
```

表示された `ERASE デバイス名 シリアル番号` をそのまま入力すると開始する。確認入力後は書き込みと検証まで自動で進む。
毎回対象を照合すること。会社所有PCは承認とバックアップを先に確認する。
マウント・swap・使用中のマッピングがある場合は停止し、自動解除しない。
Ubuntu Live USBの `/cdrom` があり、内蔵NVMe/SATAのディスク全体であることを確認する。
USB接続の外付けM.2 SSDはこのスクリプトでは対象外。

手動手順と異なり、書き込みは取得した容量で正確に止めるため、`dd` のエラーはすべて失敗として停止する。
検証成功は「読み取り可能な全論理領域が0」という意味で、SSD内部の予備領域等の消去保証ではない。
ログはUbuntuの `/tmp/ssd-zero-wipe-XXXXXXXX.log` に作成される。電源を切る前に別の保存先へコピーする。
自動で電源は切らない。エラーや中断時は消去完了として扱わない。
スクリプトは実機SSDへの書き込み試験をしていないため、初回は結果を必ず確認する。

## 重要事項

- 会社所有PCでは、必ず社内IT部門または資産管理担当者の許可を得てから実施する。
- この操作はWindows 11、回復領域、BitLocker情報、会社の管理設定を含む対象SSDの全データを消去する。
- 消去後の取り消しや復元はできない。
- 対象SSDを特定するまでは、`dd`コマンドを実行しない。
- 0書き込みはSSDの論理アドレス全域を消去する方法である。SSD内部の予備領域や再配置済みセルまで確実に消去する必要がある場合は、会社指定のNVMe Sanitize／メーカー消去ツールを使う。

## 1. 事前準備

1. 必要な会社データがバックアップ済みであることを確認する。
2. PCから、今回作成したKIOXIA Ubuntu USB以外のUSBメモリ、USB HDD、USB SSDを外す。
3. PCを有線電源につなぐ。
4. BitLocker回復キーやWindows再セットアップ手段が必要な場合は、社内IT部門が保管していることを確認する。

## 2. USBからUbuntuを起動する

1. PCの電源を完全に切る。
2. KIOXIA Ubuntu USBを挿す。
3. 電源を入れ、直後からブートメニューのキーを数回押す。

代表例：

- Dell: `F12`
- HP: `F9` または `Esc`
- Lenovo: `F12`
- ASUS: `F8` または `Esc`
- MSI: `F11`

4. `UEFI: KIOXIA`、`UEFI: TransMemory`など、USBに該当する項目を選ぶ。
5. Ubuntuの画面では、インストールではなく「Try Ubuntu／Ubuntuを試す」を選ぶ。

USBが表示されない場合や内蔵SSDがUbuntuから見えない場合は、BIOSの設定を勝手に変更せず社内IT部門へ確認する。Intel RST/VMD設定を変更すると、既存Windowsが起動しなくなる場合がある。

## 3. 対象SSDを特定する

Ubuntuが起動したら、アプリ一覧から「Terminal」を開く。

まず、物理ドライブを表示する。

```bash
lsblk -d -e 7 -o NAME,SIZE,MODEL,SERIAL,TRAN
```

続いて、パーティションを含む構成を表示する。

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL,SERIAL,TRAN
```

よくある例：

- Ubuntu USB: `/dev/sda`または`/dev/sdb`、`TRAN`が`usb`
- 内蔵NVMe SSD: `/dev/nvme0n1`、`TRAN`が`nvme`
- 内蔵SATA SSD: `/dev/sda`など、`TRAN`が`sata`

デバイス名はPCごとに異なる。必ず容量、型番、シリアル番号、接続方式をすべて照合する。

複数の内蔵ドライブが表示された場合は、ここで止めて対象を確認する。

## 4. マウントとスワップを解除する

以下では、対象SSDが`/dev/nvme0n1`だった場合を例にする。実機で確認したデバイス名に置き換える。

マウント中のパーティションを確認する。

```bash
lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS /dev/nvme0n1
```

`MOUNTPOINTS`にパスが表示されているパーティションだけを、一つずつ解除する。

```bash
sudo umount /dev/nvme0n1p1
```

`p2`、`p3`などもマウントされていれば同様に解除する。何も表示されていなければ`umount`は不要。

スワップも確認する。

```bash
swapon --show
```

対象SSD上のスワップが表示された場合だけ解除する。

```bash
sudo swapoff /dev/nvme0n1p4
```

## 5. 最終確認

対象ディスクをもう一度確認する。

```bash
sudo fdisk -l /dev/nvme0n1
```

次のすべてが一致していることを確認する。

- 消去対象のWindows 11 SSDである
- 容量が想定どおりである
- 型番が想定どおりである
- KIOXIA Ubuntu USBではない
- パーティションではなくディスク全体（例：`/dev/nvme0n1`）を指定している

## 6. SSD全体を1回0書き込みする

対象が`/dev/nvme0n1`であることを確認できた場合：

```bash
sudo dd if=/dev/zero of=/dev/nvme0n1 bs=16M oflag=direct conv=fsync status=progress
```

SATA SSDが`/dev/sda`だった場合は、最後だけ実機に合わせる。

```bash
sudo dd if=/dev/zero of=/dev/sda bs=16M oflag=direct conv=fsync status=progress
```

注意：`/dev/sda1`や`/dev/nvme0n1p1`のようなパーティションではなく、ディスク全体を指定する。

処理中はPCの電源を切らない。最後に`No space left on device`と表示されることがあるが、デバイス末尾まで書き切った場合は正常。完了後に同期する。

```bash
sync
```

## 7. 全論理領域が0か検証する

対象が`/dev/nvme0n1`の場合、次のコマンドはディスク全体を読み直すため時間がかかる。

```bash
sudo cmp -n "$(sudo blockdev --getsize64 /dev/nvme0n1)" /dev/nvme0n1 /dev/zero
```

何も表示されず終了コードが0なら、読み取り可能な論理領域はすべて0。

```bash
echo $?
```

`0`なら一致。差異またはI/Oエラーが表示された場合は、消去完了として扱わず社内IT部門へ報告する。

## 8. 終了

```bash
sudo poweroff
```

PCの電源が完全に切れてからUbuntu USBを抜く。

## 作業記録として残す項目

- PCの資産番号
- SSDの型番とシリアル番号
- 容量
- 実施日時
- 実施者
- 使用した方法（Ubuntu Live USB、1回0書き込み）
- `dd`の完了結果
- `cmp`の終了コード
- 社内承認者または作業チケット番号
