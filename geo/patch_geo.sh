#!/bin/bash

python3 - << 'PYEOF'
import os

files = ['index.html', 'home.html']

stub = '''<script>
window.SC_QUEUE_PUSH = function(type, data) {
  window.__scQueue = window.__scQueue || [];
  window.__scQueue.push([type, data]);
};
</script>
'''

for file in files:
    if not os.path.exists(file):
        print('SKIP:', file)
        continue
    s = open(file).read()
    if 'SC_QUEUE_PUSH = function' in s:
        print('STUB already:', file)
        continue
    marker = '<script src="app.js"></script>'
    if marker not in s:
        print('MARKER not found:', file)
        continue
    s = s.replace(marker, stub + marker, 1)
    open(file, 'w').write(s)
    print('STUB added:', file)
PYEOF
