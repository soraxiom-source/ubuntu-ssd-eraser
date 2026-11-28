"""Non-destructive GUI smoke test: all disk discovery is mocked; no worker runs."""
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('eraser', Path(__file__).with_name('app.py'))
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)
fake = {'blockdevices': [
    {'path': '/dev/nvme0n1', 'size': 512110190592, 'model': 'SAMSUNG (DEMO)', 'serial': 'DEMO123', 'tran': 'nvme', 'type': 'disk', 'ro': False, 'rm': False},
    {'path': '/dev/sda', 'size': 31001149440, 'model': 'TransMemory', 'serial': 'USB123', 'tran': 'usb', 'type': 'disk', 'ro': False, 'rm': True},
]}
with patch.object(app.subprocess, 'check_output', return_value=json.dumps(fake)):
    w = app.Eraser()
assert len(w.devices) == 1
assert w.devices[0]['path'] == '/dev/nvme0n1'
with patch.object(w, 'work', side_effect=AssertionError('worker must never run')):
    w.confirm()
    assert not w.running
    assert '先に' in w.status.get_text()
    w.approved.set_active(True)
    with patch.object(app.Gtk.Dialog, 'run', return_value=app.Gtk.ResponseType.CANCEL):
        w.confirm()
    assert not w.running
w.show_all()


def capture():
    from gi.repository import Gdk
    image = Gdk.pixbuf_get_from_window(w.get_window(), 0, 0, w.get_allocated_width(), w.get_allocated_height())
    image.savev('/work/usb-build/app-preview.png', 'png', [], [])
    app.Gtk.main_quit()
    return False


app.GLib.timeout_add(500, capture)
app.Gtk.main()
print('PASS: GUI startup, USB exclusion, prerequisite gate, cancellation; no disk writes.')
