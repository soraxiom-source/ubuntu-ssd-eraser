"""Capture the isolated QEMU guest. This never attaches or accesses a host disk."""
import json
import socket
import gi
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf

sock = socket.socket(socket.AF_UNIX)
sock.connect('/tmp/ssd-qmp.sock')
stream = sock.makefile('rwb', buffering=0)
json.loads(stream.readline())


def command(name, arguments=None):
    request = {'execute': name}
    if arguments:
        request['arguments'] = arguments
    stream.write(json.dumps(request).encode() + b'\n')
    while True:
        response = json.loads(stream.readline())
        if 'return' in response:
            return response['return']
        if 'error' in response:
            raise RuntimeError(response)


command('qmp_capabilities')
print(command('query-status'))
command('screendump', {'filename': '/tmp/ssd-boot.ppm'})
GdkPixbuf.Pixbuf.new_from_file('/tmp/ssd-boot.ppm').savev('/work/usb-build/boot-preview.png', 'png', [], [])
