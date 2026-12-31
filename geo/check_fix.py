#!/usr/bin/env python3
import os, re, shutil, sys, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
HTML_FILES = ['index.html', 'home.html']
JS_FILES = ['app.js', 'sc_firebase.js', 'chat.js', 'chat_v2.js', 'admin.js', 'admin_v2.js']

def log(msg, kind='INFO'):
    print(f"[{kind}] {msg}")

def backup(f):
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    b = f + '.backup_' + ts
    shutil.copy2(f, b)
    return b

def check_file(f):
    path = os.path.join(ROOT, f)
    if not os.path.exists(path):
        return None
    return open(path, encoding='utf-8', errors='ignore').read()

def main():
    issues = []
    fixes = []

    # 1) HTML checks
    for f in HTML_FILES:
        s = check_file(f)
        if s is None:
            log(f"{f} missing — skip", 'WARN')
            continue

        if 'data-site=' not in s:
            issues.append(f"{f}: data-site missing on <html>")
            # fix: add data-site="geography"
            if '<html' in s:
                new = re.sub(r'<html([^>]*)>', lambda m: '<html' + (m.group(1) if 'data-site' in m.group(1) else m.group(1) + ' data-site="geography"') + '>', s, count=1)
                if new != s:
                    fixes.append((f, new, 'added data-site="geography"'))

        # stub check
        if 'SC_QUEUE_PUSH = function' not in s:
            issues.append(f"{f}: SC_QUEUE_PUSH stub missing")
            marker = '<script src="app.js"></script>'
            if marker in s:
                stub = ('<script>\n'
                        'window.SC_QUEUE_PUSH = function(type, data) {\n'
                        '  window.__scQueue = window.__scQueue || [];\n'
                        '  window.__scQueue.push([type, data]);\n'
                        '};\n'
                        '</script>\n')
                new = s.replace(marker, stub + marker, 1)
                fixes.append((f, new, 'added SC_QUEUE_PUSH stub before app.js'))

        # script order check: sc_firebase.js should load before app.js or stub before app.js
        if 'sc_firebase.js' in s and 'app.js' in s:
            i_fb = s.find('sc_firebase.js')
            i_app = s.find('app.js')
            if i_fb > i_app:
                issues.append(f"{f}: sc_firebase.js loaded AFTER app.js (ordering risk)")

    # 2) JS checks
    for f in JS_FILES:
        s = check_file(f)
        if s is None:
            continue

        # syntax quick check for obviously broken things
        if s.count('{') != s.count('}'):
            issues.append(f"{f}: unbalanced braces {{ vs }} (possible syntax error)")

        # sc_firebase specific
        if f == 'sc_firebase.js':
            if 'window.SC_QUEUE_PUSH' not in s:
                issues.append("sc_firebase.js: window.SC_QUEUE_PUSH wrapper missing")
                append = ('\n// SC_QUEUE_PUSH — app.js ke liye wrapper\n'
                          'window.SC_QUEUE_PUSH = function(type, data) {\n'
                          '  if (!window.SC) return;\n'
                          "  if (type === 'logUser')  return window.SC.logUser(data);\n"
                          "  if (type === 'logTest')  return window.SC.logTest(data);\n"
                          "  if (type === 'logVisit') return window.SC.logVisit(data);\n"
                          '};\n'
                          '\n// Queue flush\n'
                          'if (window.__scQueue && window.__scQueue.length) {\n'
                          '  const q = window.__scQueue.slice();\n'
                          '  window.__scQueue = [];\n'
                          '  q.forEach(([type, data]) => window.SC_QUEUE_PUSH(type, data));\n'
                          '}\n')
                fixes.append((f, s + append, 'appended SC_QUEUE_PUSH wrapper + queue flush'))

            if 'window.SC =' not in s and 'window.SC =' not in s:
                issues.append("sc_firebase.js: window.SC object missing")

            if 'initializeApp' not in s:
                issues.append("sc_firebase.js: initializeApp missing (Firebase not initialized)")

    # 3) Report
    print('\n=== ISSUES FOUND ===')
    if not issues:
        print("  ✅ No obvious issues found")
    else:
        for i in issues:
            print("  ⚠️  " + i)

    print('\n=== FIXES AVAILABLE ===')
    if not fixes:
        print("  ✅ Nothing to auto-fix")
    else:
        for f, _, desc in fixes:
            print(f"  🔧 {f}: {desc}")

    if not fixes:
        return 0

    # 4) Apply fixes with backup
    print('\n=== APPLYING FIXES (backups created) ===')
    for f, new, desc in fixes:
        path = os.path.join(ROOT, f)
        b = backup(path)
        open(path, 'w', encoding='utf-8').write(new)
        print(f"  ✅ {f}: {desc} (backup: {os.path.basename(b)})")

    print('\nDone. Test with: python3 -m http.server 8000')
    return 0

if __name__ == '__main__':
    sys.exit(main())
