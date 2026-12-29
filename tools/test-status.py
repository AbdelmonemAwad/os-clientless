#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). These lines bind every
# copy of this file and every work made from it or from any part of it, whole or in excerpt: a port,
# a translation into any human or programming language, a rewording, a restructuring or a rewrite,
# and anything an automated system - a machine-learning model, a code or text generator - produces
# with this file or any part of it as its input. Each such work keeps these lines and the
# BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
# rewording these lines, or presenting such a work without them, infringes the author's copyright.
"""What the page is told (scripts/clientless/status.py), away from a firewall: config.xml as
tools/fixtures/config.xml has it, the bridge's and the site's files in a temporary directory, and
whether the bridge and Caddy run, and what Guacamole answers, told by the test.

What is checked: on, with everything - the address users open on os-caddy's HTTPS port, the bridge's
today's counts, the addresses refused now and not those whose time is up, the last events, os-caddy
installed, on and running as www, the site as the last Apply left it, Guacamole asked once, the servers
with their kinds and the group by name; the bridge not running - nothing of its old status taken as
today's; yesterday's counts not today's; off - Guacamole not asked; Settings incomplete; os-caddy not
installed; the web GUI on Caddy's HTTPS port, or on its HTTP port by itself or by its redirect, and not;
port 443 left out of the address; Guacamole asked for real over HTTP on the loopback - an answer of any
kind is reached, a port that refuses or TLS to a plain server is not, with why; whether the site in
place is still what config.xml gives, and whether Caddy has started with it, nothing said of either while off;
the bridge's pidfile
believed only for the bridge's own process; status.py run, JSON whatever it can read.

    python3 tools/test-status.py"""
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.dont_write_bytecode = True
os.environ['SELFCHECK_RECORD'] = ''     # nothing switched off by the self-check, wherever this runs
sys.path.insert(0, os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'clientless'))
import settings                                                          # noqa: E402
import status                                                            # noqa: E402
import caddysite                                                         # noqa: E402

FIXTURE = os.path.join(HERE, 'fixtures', 'config.xml')
NOW = time.mktime((2026, 11, 20, 12, 0, 0, 0, 0, -1))
TODAY = time.strftime('%Y-%m-%d', time.localtime(NOW))
failures = 0
checks = 0


def check(name, got, want):
    global failures, checks
    checks += 1
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


class Box:
    def __init__(self, tmp):
        self.tmp = tmp
        self.config = os.path.join(tmp, 'config.xml')
        self.bridge = os.path.join(tmp, 'status.json')
        self.site = os.path.join(tmp, 'site.json')
        self.conf_file = os.path.join(tmp, 'clientless.conf')
        self.asked = []
        self.up = True
        self.caddy = True
        self.answer = {'reached': True, 'code': 200, 'error': None}
        self.took = True
        self.edit()

    def edit(self, change=None):
        text = open(FIXTURE, encoding='utf-8').read()
        with open(self.config, 'w', encoding='utf-8') as handle:
            handle.write(change(text) if change else text)

    def write(self, path, data):
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(data, handle)

    def ask(self, guac):
        self.asked.append(guac['url'])
        return dict(self.answer)

    def report(self, installed=True):
        files = caddysite.Files(site=self.conf_file, cert=os.path.join(self.tmp, 'os-clientless.pem'),
                                key=os.path.join(self.tmp, 'os-clientless.key'))
        return status.report(config=self.config, bridge_status=self.bridge, site_result=self.site, site_file=self.conf_file,
                             alive=lambda: self.up, caddy_alive=lambda: self.caddy, ask=self.ask, installed=installed, now=NOW,
                             files=files, took=lambda given: self.took if given is files else 'not its files')


with tempfile.TemporaryDirectory() as tmp:
    box = Box(tmp)
    box.write(box.bridge, {
        'pid': 4242, 'started': int(NOW) - 3600, 'at': int(NOW) - 10, 'day': TODAY, 'signins': 3, 'refused': 7, 'blocked': 12,
        'remembered': 2, 'users': ['alice'], 'error': None,
        'locked': [{'source': '198.51.100.50', 'shown': '198.51.100.50', 'until': int(NOW) + 600, 'failures': 5},
                   {'source': '198.51.100.51', 'shown': '198.51.100.51', 'until': int(NOW) - 5, 'failures': 5}],
        'recent': [{'at': int(NOW) - 20, 'user': 'alice', 'source': '198.51.100.7', 'result': 'in', 'reason': ''}]})
    box.write(box.site, {'at': int(NOW) - 60, 'state': 'written', 'reload': True, 'error': None, 'detail': ''})
    with open(box.conf_file, 'w') as handle:
        handle.write('site')
    got = box.report()
    check('on: the state, the name, the address users open on os-caddy\'s HTTPS port', (got['state'], got['name'], got['address']),
          ('on', 'remote.example.com', 'https://remote.example.com:8443/guacamole/'))
    check('the bridge running, who it remembers', (got['bridge']['running'], got['bridge']['users'], got['bridge']['remembered']),
          (True, ['alice'], 2))
    with open(box.bridge, encoding='utf-8') as handle:
        kept = json.load(handle)
    record = os.path.join(tmp, 'selfcheck.json')
    was, os.environ['SELFCHECK_RECORD'] = os.environ.get('SELFCHECK_RECORD', ''), record
    for code, off in (('check', False), ('selfcheck', True), ('selfcheck', False)):
        box.write(box.bridge, dict(kept, error={'at': int(NOW) - 30, 'code': code, 'detail': 'why'}))
        box.write(record, {'off': {'access': {'since': 1}} if off else {}})
        said = box.report()
        check('the last sign-in not checked (%s), the self-check has the sign-in %s: %s' % (
              code, 'off' if off else 'on', 'said as off, for as long as it is' if off else 'the sign-in said' if code == 'check'
              else 'nothing of it said any more'), (bool(said['bridge']['error']), said['selfcheck']),
              (code == 'check', 'off' if off else None))
    os.environ['SELFCHECK_RECORD'] = was
    box.write(box.bridge, kept)
    del box.asked[1:]
    check('today\'s counts; refused now, the address whose time is up left out', (got['counts'], [x['shown'] for x in got['locked']]),
          ({'signins': 3, 'refused': 7, 'blocked': 12, 'locked': 1}, ['198.51.100.50']))
    check('the last events', [e['user'] for e in got['recent']], ['alice'])
    check('os-caddy: installed, on, running, its ports, as www', got['caddy'],
          {'installed': True, 'enabled': True, 'running': True, 'https_port': 8443, 'http_port': 80, 'user': 'www', 'auto_https': ''})
    check('the site as the last Apply left it, and there', {k: got['site'][k] for k in ('state', 'error', 'there')},
          {'state': 'written', 'error': None, 'there': True})
    check('a site in place that is not what config.xml gives now - written before a change of what it copies: not current',
          got['site']['current'], False)
    check('Guacamole asked once, at its address; its answer', (box.asked, got['guacamole']['reached'], got['guacamole']['code'],
          got['guacamole']['checked']), (['http://192.0.2.10:8080/guacamole/'], True, 200, True))
    with open(box.conf_file, 'w') as handle:
        handle.write(caddysite.text(settings.read(box.config, certificates=True))[0])
    check('the site in place what config.xml gives: current', box.report()['site']['current'], True)
    said = {}
    for what, took, running, edit in (
            ('Caddy started with it', True, True, None), ('Caddy runs without it', False, True, None),
            ('it cannot be said', None, True, None), ('Caddy not running', False, False, None),
            ('os-caddy off', False, True, lambda t: t.replace('<enabled>1</enabled>\n        <HttpPort/>',
                                                              '<enabled>0</enabled>\n        <HttpPort/>')),
            ('off', False, True, lambda t: t.replace('<enabled>1</enabled>\n        <domain>',
                                                     '<enabled>0</enabled>\n        <domain>'))):
        box.took, box.caddy = took, running
        box.edit(edit)
        said[what] = box.report()['site']['taken']
    box.took, box.caddy = True, True
    box.edit()
    check('whether Caddy has started with the site in place: said while both are on and Caddy runs, and only then', said,
          {'Caddy started with it': True, 'Caddy runs without it': False, 'it cannot be said': None, 'Caddy not running': None,
           'os-caddy off': None, 'off': None})
    check('the servers with their kinds, the group by name, a one-time password, ACME',
          (got['servers'], got['group'], got['otp'], got['tls']),
          ([{'name': 'Local TOTP', 'type': 'totp'}, {'name': 'Directory TOTP', 'type': 'ldap-totp'}], 'remote', True, 'acme'))
    check('nothing the page never reads: no word of os-xgs-npu, which only the menu follows', 'xgs' in got, False)
    check('the web GUI on 443 with its redirect on 80, os-caddy on 8443 and 80: the HTTP port held, not the HTTPS one',
          (got['ports']['conflict_https'], got['ports']['conflict_http']), (False, True))

    box.up = False
    got = box.report()
    check('the bridge not running: nothing of its old status taken as today\'s', (got['bridge']['running'], got['counts'],
          got['recent'], got['bridge']['users']), (False, {'signins': 0, 'refused': 0, 'blocked': 0, 'locked': 0}, [], []))
    box.up = True
    box.write(box.bridge, {'day': '2026-11-19', 'signins': 9, 'refused': 9, 'recent': [{'at': 1, 'user': 'bob', 'result': 'refused'}]})
    got = box.report()
    check('yesterday\'s counts are not today\'s; its events still listed', (got['counts']['signins'], len(got['recent'])), (0, 1))

    box.asked = []
    box.edit(lambda t: t.replace('<enabled>1</enabled>\n        <domain>', '<enabled>0</enabled>\n        <domain>'))
    got = box.report()
    check('off: the state, Guacamole not asked, nothing said of whether the site is current',
          (got['state'], box.asked, got['guacamole']['checked'], got['site']['current']), ('off', [], False, None))
    box.edit(lambda t: t.replace('<group>2000</group>', '<group/>'))
    check('on without a group: incomplete', box.report()['state'], 'incomplete')
    box.edit()
    os.remove(box.conf_file)
    got = box.report(installed=False)
    check('os-caddy not installed: not running, no port held, the site not there',
          (got['caddy']['installed'], got['caddy']['running'], got['ports']['conflict_https'], got['ports']['conflict_http'],
           got['site']['there']), (False, False, False, False, False))
    box.answer = {'reached': False, 'code': None, 'error': 'ECONNREFUSED: Connection refused'}
    check('Guacamole not reached: said, with why', box.report()['guacamole']['error'], 'ECONNREFUSED: Connection refused')

    ports = {
        'os-caddy on 443, the GUI on 443': (lambda t: t.replace('<HttpsPort>8443</HttpsPort>', '<HttpsPort/>'), (True, True)),
        'the GUI moved to 8443, its redirect off': (lambda t: t.replace('<HttpsPort>8443</HttpsPort>', '<HttpsPort/>').replace(
            '<port/>', '<port>8443</port>\n      <disablehttpredirect>1</disablehttpredirect>'), (False, False)),
        'the GUI over http on 80': (lambda t: t.replace('<protocol>https</protocol>', '<protocol>http</protocol>').replace(
            '<HttpsPort>8443</HttpsPort>', '<HttpsPort/>'), (False, True)),
        'os-caddy on 8443 and 8080': (lambda t: t.replace('<HttpPort/>', '<HttpPort>8080</HttpPort>'), (False, False)),
    }
    got = {}
    for what, (change, _) in ports.items():
        box.edit(change)
        found = box.report()
        got[what] = (found['ports']['conflict_https'], found['ports']['conflict_http'])
    check('the ports Caddy and the web GUI want, each case', got, {k: v[1] for k, v in ports.items()})
    box.edit(lambda t: t.replace('<HttpsPort>8443</HttpsPort>', '<HttpsPort/>'))
    check('os-caddy on 443: no port in the address', box.report()['address'], 'https://remote.example.com/guacamole/')

# --- Guacamole asked for real, on the loopback ---------------------------------------------------------


class Answer(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.seen.append((self.path, self.headers.get('Host')))
        self.send_response(404 if self.path == '/missing/' else 200)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *args):
        pass


server = http.server.HTTPServer(('127.0.0.1', 0), Answer)
server.seen = []
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]
found = status.probe(settings.guacamole('http://127.0.0.1:%d/guacamole/' % port))
check('Guacamole answering: reached, its code, asked at its path with its Host', (found, server.seen[-1]),
      ({'reached': True, 'code': 200, 'error': None}, ('/guacamole/', '127.0.0.1:%d' % port)))
check('a 404 is Guacamole\'s host reached all the same', status.probe(settings.guacamole('http://127.0.0.1:%d/missing/' % port))['code'], 404)
found = status.probe(settings.guacamole('https://127.0.0.1:%d/' % port), timeout=3)
check('TLS to a plain HTTP server: not reached, said as TLS', (found['reached'], found['error'].startswith('TLS')), (False, True))
server.shutdown()
server.server_close()
probe = socket.socket()
probe.bind(('127.0.0.1', 0))
closed = probe.getsockname()[1]
probe.close()
found = status.probe(settings.guacamole('http://127.0.0.1:%d/' % closed))
check('a port that refuses: not reached, with the system\'s words', found, {'reached': False, 'code': None,
                                                                          'error': 'ECONNREFUSED: Connection refused'})

# --- the bridge's pidfile --------------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    pidfile = os.path.join(tmp, 'clientless.pid')
    other = subprocess.Popen(['sleep', '30'])
    with open(pidfile, 'w') as handle:
        handle.write(str(other.pid))
    check('a pidfile naming another program: not the bridge', status.running(pidfile), False)
    other.kill()
    other.wait()
    mine = subprocess.Popen([status.SCRIPT + ' run --service', '30'], executable=shutil.which('sleep'))
    with open(pidfile, 'w') as handle:
        handle.write(str(mine.pid))
    check('the bridge\'s own process: running', status.running(pidfile), True)
    mine.kill()
    mine.wait()
    check('gone: not running', status.running(pidfile), False)
    check('no pidfile: not running', status.running(os.path.join(tmp, 'none')), False)

done = subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'src/opnsense/scripts/clientless/status.py')], capture_output=True, text=True)
check('status.py run where there is no firewall: JSON all the same, exit 0',
      (done.returncode, sorted(json.loads(done.stdout))[:3]), (0, ['address', 'bridge', 'caddy']))

print('%d of %d checks failed' % (failures, checks) if failures else '%d checks passed' % checks)
sys.exit(1 if failures else 0)
