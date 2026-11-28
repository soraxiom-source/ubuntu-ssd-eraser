#!/usr/bin/python3
"""Ubuntu Live desktop frontend. Destructive operations stay in the checked backend."""
import json
import os
import pty
import subprocess
import threading
import codecs
from pathlib import Path

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

BACKEND = Path(__file__).resolve().parent / 'ubuntu-ssd-zero-wipe.sh'


class Eraser(Gtk.Window):
    def __init__(self):
        super().__init__(title='SSD消去と検証')
        self.set_default_size(800, 600)
        self.set_border_width(18)
        self.running = False
        self.devices = []
        self.connect('delete-event', self.on_close)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(box)
        intro = Gtk.Label(label='Ubuntu Live USBから、内蔵SSD全体に0を書き込み、全論理領域を検証します。\nWindows・回復領域を含む全データが消えます。')
        intro.set_xalign(0)
        box.pack_start(intro, False, False, 0)
        row = Gtk.Box(spacing=8)
        self.selector = Gtk.ComboBoxText()
        row.pack_start(self.selector, True, True, 0)
        self.refresh_button = Gtk.Button(label='ドライブを再確認')
        self.refresh_button.connect('clicked', self.refresh)
        row.pack_start(self.refresh_button, False, False, 0)
        box.pack_start(row, False, False, 0)
        self.approved = Gtk.CheckButton(label='バックアップと、必要な社内承認を確認しました')
        box.pack_start(self.approved, False, False, 0)
        self.start = Gtk.Button(label='選択したSSDを確認する')
        self.start.connect('clicked', self.confirm)
        box.pack_start(self.start, False, False, 0)
        self.status = Gtk.Label(label='対象を容量・型番・シリアル番号で照合してください。')
        self.status.set_xalign(0)
        self.status.set_line_wrap(True)
        box.pack_start(self.status, False, False, 0)
        scroll = Gtk.ScrolledWindow()
        self.output = Gtk.TextView(editable=False, cursor_visible=False, monospace=True)
        self.buffer = self.output.get_buffer()
        scroll.add(self.output)
        box.pack_start(scroll, True, True, 0)
        foot = Gtk.Label(label='ログは /tmp に保存されます。終了前に別媒体へ保存してください。\n予備領域等までの消去を保証する方法ではありません。USB接続SSDは対象外です。')
        foot.set_xalign(0)
        box.pack_start(foot, False, False, 0)
        self.refresh()

    def append(self, text):
        self.buffer.insert(self.buffer.get_end_iter(), text.replace('\r', '\n'))
        self.output.scroll_to_iter(self.buffer.get_end_iter(), 0, False, 0, 0)
        return False

    def refresh(self, *_):
        self.selector.remove_all()
        self.devices = []
        try:
            data = subprocess.check_output(['lsblk', '-J', '-b', '-d', '-o', 'PATH,SIZE,MODEL,SERIAL,TRAN,TYPE,RO,RM'], text=True)
            for d in json.loads(data)['blockdevices']:
                if d['type'] == 'disk' and d['tran'] in ('nvme', 'sata') and not d['ro'] and not d['rm'] and str(d.get('serial') or '').strip():
                    self.devices.append(d)
                    self.selector.append_text(f"{d['path']} | {int(d['size']) / 1e9:.1f} GB | {d['model']} | S/N: {d['serial']}")
            if self.devices:
                self.selector.set_active(0)
            self.start.set_sensitive(bool(self.devices))
            self.status.set_text('対象を容量・型番・シリアル番号で照合してください。' if self.devices else '対応する内蔵SSDが見つかりません。')
        except Exception as e:
            self.start.set_sensitive(False)
            self.status.set_text(f'一覧取得に失敗しました: {e}')

    def confirm(self, *_):
        if not self.approved.get_active():
            self.status.set_text('先にバックアップと必要な承認を確認してください。')
            return
        index = self.selector.get_active()
        if index < 0:
            return
        d = self.devices[index].copy()
        dialog = Gtk.Dialog(title='全データ消去の最終確認', transient_for=self, modal=True)
        dialog.add_buttons('中止', Gtk.ResponseType.CANCEL, '消去を開始', Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        body = dialog.get_content_area()
        body.set_border_width(16)
        body.set_spacing(12)
        label = Gtk.Label(label=f"対象: {d['path']}\n型番: {d['model']}\n容量: {int(d['size']) / 1e9:.1f} GB\nシリアル: {d['serial']}\n\n取り消しはできません。シリアル番号を入力してください。")
        body.add(label)
        entry = Gtk.Entry()
        body.add(entry)
        ok = dialog.get_widget_for_response(Gtk.ResponseType.OK)
        ok.set_sensitive(False)
        entry.connect('changed', lambda e: ok.set_sensitive(e.get_text() == d['serial']))
        dialog.show_all()
        response = dialog.run()
        confirmed = entry.get_text() == d['serial']
        dialog.destroy()
        if response != Gtk.ResponseType.OK or not confirmed:
            return
        self.running = True
        for widget in (self.start, self.refresh_button, self.selector, self.approved):
            widget.set_sensitive(False)
        self.buffer.set_text('')
        self.status.set_text('実行中：電源を切ったり、このアプリを閉じたりしないでください。')
        threading.Thread(target=self.work, args=(d,), daemon=True).start()

    def work(self, d):
        master = slave = None
        process = None
        code = 1
        try:
            # Live Ubuntu normally grants passwordless sudo. Otherwise use its GUI authentication agent.
            permitted = subprocess.run(['sudo', '-n', 'true'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            prefix = ['sudo', '-n'] if permitted else ['pkexec']
            master, slave = pty.openpty()
            process = subprocess.Popen(prefix + ['bash', str(BACKEND), '--execute', d['path']], stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
            os.close(slave)
            slave = None
            # The GUI already checked this exact serial. If the backend sees a different one, it rejects this phrase.
            os.write(master, f"ERASE {d['path']} {d['serial']}\n".encode())
            decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
            while True:
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                GLib.idle_add(self.append, decoder.decode(chunk))
            GLib.idle_add(self.append, decoder.decode(b'', final=True))
            code = process.wait()
        except Exception as e:
            GLib.idle_add(self.append, f'実行エラー: {e}\n')
            if process is not None:
                code = process.wait()
                code = code or 1
        finally:
            for fd in (master, slave):
                if fd is not None:
                    os.close(fd)
            GLib.idle_add(self.finished, code)

    def finished(self, code):
        self.running = False
        self.status.set_text('検証成功：読み取り可能な全論理領域が0です。ログを保存してください。' if code == 0 else '失敗または中止：消去完了として扱わず、下の表示を確認してください。')
        self.refresh_button.set_sensitive(True)
        self.selector.set_sensitive(True)
        self.approved.set_sensitive(True)
        self.approved.set_active(False)
        self.start.set_sensitive(bool(self.devices))
        return False

    def on_close(self, *_):
        if self.running:
            self.status.set_text('処理中は閉じられません。終了までお待ちください。')
            return True
        Gtk.main_quit()
        return False


if __name__ == '__main__':
    window = Eraser()
    window.show_all()
    Gtk.main()
