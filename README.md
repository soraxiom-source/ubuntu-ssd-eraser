# Ubuntu SSD Eraser

> **警告: このツールはディスクの内容を完全に消去します。** 対象を取り違えると元に戻せません。必ず内容を理解し、バックアップを取ったうえで、自分が消去してよい機器にだけ使ってください。無保証です（[LICENSE](LICENSE)）。

PC を手放す前などに、内蔵 SSD 全体を 0 で書き込み、全論理領域が 0 になったことを読み戻して検証するためのツールです。対象の取り違えを防ぐため、容量・型番・シリアル番号の確認と、`ERASE <デバイス> <シリアル>` の手入力を必須にしています。

## 中身

| パス | 内容 |
|---|---|
| `scripts/ubuntu-ssd-zero-wipe.sh` | 本体（対象確認 → 0書き込み → 全領域の読み戻し検証 → ログ保存）。引数なしで一覧表示のみ |
| `ubuntu-ssd-eraser/app.py` | GTK の GUI（対象選択・確認入力・進捗表示）。USB 接続・読み取り専用・リムーバブルのディスクは候補に出しません |
| `ubuntu-ssd-eraser/build.py` | `.deb` パッケージを Python 標準ライブラリだけで作成 |
| `ubuntu-ssd-eraser/build-live.sh` | Ubuntu 24.04.4 公式 ISO（SHA-256 照合）にアプリを組み込んだ Live ISO を作成。隔離した Linux 環境で、このリポジトリを `/work` に置いて実行 |
| `ubuntu-ssd-eraser/test-gui.py` | 模擬ドライブで GUI を確認するテスト |
| `ubuntu-ssd-eraser/capture-boot.py` | 仮想 PC（QEMU）での起動画面の取得 |
| `SSD-Wipe/` | GUI なしで使う端末版の一式（デスクトップにアイコンを置く `install.sh`） |
| `docs/UBUNTU_USB_SSD_ZERO_WIPE_GUIDE_JA.md` | 手動手順と注意点 |

## 使い方（端末版）

Ubuntu Live USB で起動し、`scripts/ubuntu-ssd-zero-wipe.sh` をホームフォルダーにコピーしてから:

```bash
bash ~/ubuntu-ssd-zero-wipe.sh
```

一覧で対象を確認し、たとえば `/dev/nvme0n1` で間違いない場合だけ:

```bash
sudo bash ~/ubuntu-ssd-zero-wipe.sh --execute /dev/nvme0n1
```

## 検証の状況

- 確認済み: 公式 ISO の SHA-256 照合、作成 ISO の BIOS/UEFI 起動構成、仮想 PC での起動メニューと GUI 表示、模擬ドライブでの USB 除外と中止操作、一時ファイルを使った 0 書き込みと全体検証。
- **未確認: 実機 PC での起動、実 SSD への消去。** 初回は結果を必ず確認してください。
- 検証の成功は「読み取れる全論理領域が 0」という意味です。SSD 内部の予備領域などの消去は保証しません。

## 関連記事（SORAXIOM HACK）

- [SSD消去アプリを組み込んだUbuntuのLive USBを作った](https://hack.soraxiom.com/ubuntu-live-usb-ssd-eraser/)
- [SSDの0書き込みで消えるもの・消えないもの](https://hack.soraxiom.com/ssd-zero-fill-what-gets-erased/)

## ライセンス

MIT License（[LICENSE](LICENSE)）。Ubuntu は Canonical Ltd. の商標です。このリポジトリには Ubuntu の ISO やその一部は含みません。
