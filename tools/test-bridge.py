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
"""The sign-in bridge (scripts/clientless/bridge.py) and the settings it reads (settings.py), away from a
firewall: config.xml as tools/fixtures/config.xml has it, OPNsense's check replaced by a stand-in that
says what it was asked, and the clocks the test's own.

What is checked: Basic credentials read, and every kind that cannot be - not Basic, not base64, not
UTF-8, no colon, a user name OPNsense would not have, a line break in it, a password empty, too long or
with a NUL; an address as a source, an IPv6 one by its /64; a sign-in checked once and remembered, by
its credentials and its address, until it is unused for the idle minutes or older than the lifetime;
forgotten when its user changes in config.xml - a new password, disabled, out of the group, its expiry
date passed - and all of them when who may sign in changes, from the first request after config.xml is
written, with no time passed; config.xml asked by a stat at each request and read only once it changed,
one that cannot be read tried again every CONFIG_EVERY seconds at most; refused credentials answered again for a
minute without a check or a count; an address refused after so many failures in the window - a 429
with its Retry-After, said in the audit log - and counted from nothing once its time is up, a sign-in
clearing its own user's failures and nobody else's; "Basic" however it is written the same credentials,
checked once; a sign-in that ended - unused, too old, its user or who may sign in changed - its
credentials sent again by the browser answered with the prompt and never counted, for a week, a password
alone signing in again, credentials that never signed in counted as before; the same new credentials
asked for at once checked once; one check at a time
from an address and four in all, a busy bridge a 503; a check that fails or says OPNsense's code
failed a 503, never a refusal counted; nothing answered while off; the status: today's counts, a new
day, the addresses refused now, the last events. Over its Unix socket: GET /check answered with
REMOTE_USER and nothing else, a challenge with Basic's realm, a REMOTE_USER and an X-Forwarded-For of
the request's own never read, two Authorization headers refused, 404 elsewhere, 405 for POST, HEAD
without a body, two requests on one connection, the socket and its directory opened to the user
os-caddy runs Caddy as - the group www, 0660 and 0750, with its System User www; root alone, 0600 and
0700, with Caddy as root - and following a change of it with no request; the check's stand-in for PHP given the
credentials on its standard input and never on its command line; the lock, one bridge at a time; the
serving loop's reload and stop.

    python3 tools/test-bridge.py"""
import base64
import hashlib
import http.client
import json
import os
import socket
import stat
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
import bridge                                                            # noqa: E402
import settings                                                          # noqa: E402

FIXTURE = os.path.join(HERE, 'fixtures', 'config.xml')
failures = 0
checks = 0


def check(name, got, want):
    global failures, checks
    checks += 1
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def basic(user, pw):
    return 'Basic ' + base64.b64encode(('%s:%s' % (user, pw)).encode('utf-8')).decode('ascii')


class Clock:
    def __init__(self):
        self.mono = 1000.0
        self.wall = time.mktime((2026, 11, 20, 0, 30, 0, 0, 0, -1))

    def monotonic(self):
        return self.mono

    def time(self):
        return self.wall

    def go(self, seconds):
        self.mono += seconds
        self.wall += seconds


class Checker:
    """OPNsense's check, standing in: an answer by password, each call written down."""

    def __init__(self):
        self.calls = []
        self.answers = {}
        self.block = None
        self.running = 0
        self.most = 0
        self.lock = threading.Lock()

    def __call__(self, user, pw, source):
        with self.lock:
            self.calls.append((user, pw, source))
            self.running += 1
            self.most = max(self.most, self.running)
        try:
            if self.block is not None:
                self.block.wait(10)
            found = self.answers.get(pw, {'ok': False, 'reason': 'password'})
            if isinstance(found, Exception):
                raise found
            return dict(found)
        finally:
            with self.lock:
                self.running -= 1


logged = []
bridge.log = lambda message, error=False, audit=False: logged.append((message, error, audit))


def fixture(tmp, edit=None):
    text = open(FIXTURE, encoding='utf-8').read()
    if edit:
        text = edit(text)
    path = os.path.join(tmp, 'config.xml')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    return path


def rewrite(path, edit):
    """config.xml changed, as OPNsense writes it: its content, and its time."""
    text = edit(open(path, encoding='utf-8').read())
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    st = os.stat(path)
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 5 * 10 ** 9))


def gate(tmp, path=None, checker=None, clock=None):
    clock = clock or Clock()
    checker = checker or Checker()
    made = bridge.Gate(config=path or fixture(tmp), checker=checker, clock=clock.time, monotonic=clock.monotonic,
                       status_path=os.path.join(tmp, 'status.json'))
    return made, checker, clock


def headers(answer):
    return dict(answer.headers)


# --- Basic credentials -----------------------------------------------------------------------------------

check('no credentials: None', [bridge.credentials(v) for v in (None, '', '  ')], [None, None, None])
check('Basic: the user and the password', bridge.credentials(basic('alice', '123456secret')), ('alice', '123456secret'))
check('basic in small letters too, a colon in the password kept', bridge.credentials(basic('alice', 'a:b').replace('Basic', 'basic')),
      ('alice', 'a:b'))
check('an e-mail address as the user, a password in UTF-8', bridge.credentials(basic('alice@example.com', 'päss')),
      ('alice@example.com', 'päss'))
refused = {
    'Bearer': 'Bearer abc', 'Basic alone': 'Basic', 'not base64': 'Basic !!!', 'not UTF-8': 'Basic ' + base64.b64encode(b'al:\xff\xfe').decode(),
    'no colon': 'Basic ' + base64.b64encode(b'alice').decode(), 'no user': basic('', 'pw'), 'no password': basic('alice', ''),
    'a line break in the user': basic('al\r\nREMOTE_USER: root', 'pw'), 'a space in the user': basic('al ice', 'pw'),
    'a NUL in the password': basic('alice', 'p\0w'), 'a password too long': basic('alice', 'x' * 4097),
    'a user too long': basic('a' * 321, 'pw'), 'two values': '-',
}
out = {}
for what, value in refused.items():
    try:
        bridge.credentials(value)
        out[what] = 'read'
    except ValueError:
        out[what] = 'refused'
check('credentials that cannot be read: each refused', out, {k: 'refused' for k in refused})

# --- the source of a request -----------------------------------------------------------------------------

check('an IPv4 address: itself', bridge.source_of('198.51.100.7'), ('198.51.100.7', '198.51.100.7'))
check('an IPv6 address: by its /64, shown whole', bridge.source_of('2001:db8:1:2:aaaa::7'),
      ('2001:db8:1:2::/64', '2001:db8:1:2:aaaa::7'))
check('IPv4-mapped: as its IPv4 address; a zone dropped', [bridge.source_of('::ffff:198.51.100.7'), bridge.source_of('fe80::1%em0')[1]],
      [('198.51.100.7', '198.51.100.7'), 'fe80::1'])
check('no address, or not one: one source, -', [bridge.source_of(None), bridge.source_of('caddy'), bridge.source_of('')],
      [('-', '-')] * 3)

# --- the settings ----------------------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    conf = settings.read(fixture(tmp))
    check('settings: read, on, the name in small letters, Guacamole read', (conf['read'], conf['enabled'], conf['site'],
          conf['guacamole']['upstream'], conf['guacamole']['path']),
          (True, True, {'name': 'remote.example.com', 'ip': False, 'address': 'remote.example.com'}, 'http://192.0.2.10:8080',
           '/guacamole/'))
    check('settings: servers in their order, a one-time password, the group by gid and its name',
          (conf['servers'], conf['otp'], conf['group'], conf['group_name']),
          (['Local TOTP', 'Directory TOTP'], True, '2000', 'remote'))
    check('settings: the allowed networks, an address as its /32', conf['networks'],
          ['198.51.100.0/24', '2001:db8:1::/48', '203.0.113.7/32'])
    check('settings: the limits and the times', (conf['failures'], conf['lockout'], conf['idle'], conf['lifetime']),
          (5, 15, 60, 12))
    check('settings: the users, each with its groups', {k: (v['uid'], v['gids'], v['disabled'], v['expired'])
                                                         for k, v in conf['users'].items()},
          {'root': ('0', ['1999'], False, False), 'alice': ('2000', ['2000'], False, False), 'bob': ('2001', [], False, False),
           'carol': ('2003', ['2000'], True, False), 'dave': ('2004', ['2000'], False, True)})
    check('settings: the servers OPNsense has, the Local Database first', list(conf['known_servers']),
          ['Local Database', 'Local TOTP', 'Directory TOTP', 'Directory', 'RADIUS'])
    check('settings: os-caddy - on, its ports, its DNS provider, Caddy as www',
          {k: conf['caddy'][k] for k in ('enabled', 'http_port', 'https_port', 'dns_provider', 'user', 'dns_resolvers', 'dns_delay')},
          {'enabled': True, 'http_port': 80, 'https_port': 8443, 'dns_provider': 'cloudflare', 'user': 'www',
           'dns_resolvers': '192.0.2.53', 'dns_delay': '30'})
    check('settings: the web GUI on 443 by default, with its redirect on 80', conf['webgui'],
          {'protocol': 'https', 'port': 443, 'redirect': True})
    check('settings: no certificate read without being asked', conf['cert'], None)
    bad = settings.read(fixture(tmp, lambda t: t.replace('<failures>5</failures>', '<failures>99</failures>')
                                .replace('<idle>60</idle>', '<idle>x</idle>').replace('<tls>acme</tls>', '<tls>other</tls>')
                                .replace('<otp>1</otp>', '<otp>0</otp>')))
    check('settings: a value out of its bounds or not a number its default; a TLS mode unknown, acme; otp off read',
          (bad['failures'], bad['idle'], bad['tls'], bad['otp']), (5, 60, 'acme', False))
    gone = settings.read(os.path.join(tmp, 'nothing.xml'))
    check('settings: no config.xml - not read, off', (gone['read'], gone['enabled']), (False, False))
    half = settings.read(fixture(tmp, lambda t: t[:len(t) // 2]))
    check('settings: a config.xml that does not parse - not read, off', (half['read'], half['enabled']), (False, False))
    check('settings.py enabled: what the installer reads', __import__('subprocess').run(
        [sys.executable, os.path.join(ROOT, 'src/opnsense/scripts/clientless/settings.py')], capture_output=True,
        text=True).returncode, 2)

# --- a sign-in, checked once and remembered ----------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.answers['123456good'] = {'ok': True, 'user': 'alice'}
    a = g.handle(None, '198.51.100.7')
    check('no credentials: 401 with Basic\'s challenge and its realm, nothing checked',
          (a.status, headers(a).get('WWW-Authenticate'), ch.calls),
          (401, 'Basic realm="Clientless Access", charset="UTF-8"', []))
    a = g.handle(basic('alice', '123456good'), '198.51.100.7')
    check('the right credentials: 200 with REMOTE_USER alone, checked once, as given', (a.status, a.headers, ch.calls),
          (200, [('REMOTE_USER', 'alice')], [('alice', '123456good', '198.51.100.7')]))
    a = g.handle(basic('alice', '123456good'), '198.51.100.7')
    check('the same again: remembered, not checked again', (a.status, len(ch.calls)), (200, 1))
    a = g.handle(basic('alice', '123456good'), '198.51.100.8')
    check('the same credentials from another address: checked again', (a.status, len(ch.calls)), (200, 2))
    ch.answers['654321good'] = {'ok': True, 'user': 'alice'}
    g.handle(basic('alice', '654321good'), '2001:db8:1:2::10')
    a = g.handle(basic('alice', '654321good'), '2001:db8:1:2:ffff::99')
    check('IPv6: another address of the same /64 is the same source', (a.status, len(ch.calls)), (200, 3))
    clock.go(60 * 60 - 1)
    a = g.handle(basic('alice', '123456good'), '198.51.100.7')
    check('unused for just under the idle minutes: still remembered', (a.status, len(ch.calls)), (200, 3))
    clock.go(60 * 60 + 1)
    g.handle(basic('alice', '123456good'), '198.51.100.7')
    check('unused for longer than the idle minutes: checked again', len(ch.calls), 4)
    for _ in range(24):
        clock.go(30 * 60)
        g.handle(basic('alice', '123456good'), '198.51.100.7')
    check('used every half hour for 12 hours: still remembered', len(ch.calls), 4)
    clock.go(30 * 60)
    g.handle(basic('alice', '123456good'), '198.51.100.7')
    check('once older than the lifetime, 12 hours: checked again', len(ch.calls), 5)
    st = g.status()
    check('the status: today\'s sign-ins, who is remembered', (st['signins'], st['refused'], st['users'], st['remembered']),
          (5, 0, ['alice'], 1))
    check('the status: the last event first, a sign-in, its user and address',
          {k: st['recent'][0][k] for k in ('result', 'user', 'source')}, {'result': 'in', 'user': 'alice', 'source': '198.51.100.7'})
    # the password never reaches the status
    check('the status: no password in it', '123456good' in json.dumps(st), False)
    # nor the file it is written to, nor the keys the sign-ins are remembered by
    g.keep(force=True)
    with open(os.path.join(tmp, 'status.json'), encoding='utf-8') as handle:
        written = handle.read()
    check('the status file: no password in it, and none of the keys the sign-ins are remembered by',
          (len(g.remembered) > 0, '123456good' in written, any(k in written for k in g.remembered)), (True, False, False))

# --- forgotten when config.xml changes ---------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    path = fixture(tmp)
    g, ch, clock = gate(tmp, path)
    ch.answers['111111pw'] = {'ok': True, 'user': 'alice'}
    ch.answers['222222pw'] = {'ok': True, 'user': 'root'}
    g.handle(basic('alice', '111111pw'), '198.51.100.7')
    g.handle(basic('root', '222222pw'), '198.51.100.9')
    rewrite(path, lambda t: t.replace('fixture.bob.fixture.bob', 'fixture.bob.changed.bob'))
    clock.go(3)
    g.handle(basic('alice', '111111pw'), '198.51.100.7')
    check('another user changed: alice still remembered', len(ch.calls), 2)
    reads = []
    real_reader = g.reader
    g.reader = lambda where: (reads.append(where), real_reader(where))[1]
    for _ in range(50):
        g.handle(basic('alice', '111111pw'), '198.51.100.7')
    check('config.xml unchanged: 50 remembered requests, not read again - asked by a stat alone', (len(ch.calls), reads),
          (2, []))
    rewrite(path, lambda t: t.replace('fixture.alice.fixture.alice', 'fixture.alice.changed.alice'))
    g.handle(basic('alice', '111111pw'), '198.51.100.7')
    g.handle(basic('root', '222222pw'), '198.51.100.9')
    check('alice\'s password changed: at the first request after config.xml was written, no time passed, her sign-in '
          'forgotten and checked again; config.xml read once; root\'s kept', (len(ch.calls), len(reads)), (3, 1))
    rewrite(path, lambda t: t.replace('<member>2000,2003</member>', '<member>2003</member>'))
    clock.go(3)
    g.handle(basic('alice', '111111pw'), '198.51.100.7')
    check('alice out of the group: forgotten, checked again', len(ch.calls), 4)
    ch.answers['111111pw'] = {'ok': False, 'reason': 'disabled'}
    a = g.handle(basic('alice', '111111pw'), '198.51.100.7')
    check('alice remembered, her check now one that would refuse her', (a.status, len(ch.calls)), (200, 4))
    rewrite(path, lambda t: t.replace('<uid>2000</uid>\n      <password>', '<uid>2000</uid>\n      <disabled>1</disabled>\n      <password>'))
    a = g.handle(basic('alice', '111111pw'), '198.51.100.7')
    check('alice disabled, her next request at once - no time passed, no SIGHUP: forgotten, checked again, the prompt',
          (a.status, len(ch.calls), g.status()['users']), (401, 5, ['root']))
    ch.answers['111111pw'] = {'ok': True, 'user': 'alice'}
    rewrite(path, lambda t: t.replace('<servers>Local TOTP,Directory TOTP</servers>', '<servers>Local TOTP</servers>'))
    clock.go(3)
    g.handle(basic('root', '222222pw'), '198.51.100.9')
    check('the servers of Settings changed: every sign-in forgotten', (len(ch.calls), g.status()['remembered']), (6, 1))
    rewrite(path, lambda t: t.replace('<type>totp</type>\n      <name>Local TOTP</name>\n      <otpLength>6</otpLength>',
                                      '<type>totp</type>\n      <name>Local TOTP</name>\n      <otpLength>8</otpLength>'))
    clock.go(3)
    g.handle(basic('root', '222222pw'), '198.51.100.9')
    check('a chosen server\'s own settings changed: forgotten', len(ch.calls), 7)
    os.remove(path)
    clock.go(3)
    del reads[:]
    a = g.handle(basic('root', '222222pw'), '198.51.100.9')
    check('config.xml gone for a moment: the last reading stands', (a.status, len(ch.calls), len(reads)), (200, 7, 1))
    for _ in range(20):
        g.handle(basic('root', '222222pw'), '198.51.100.9')
    clock.go(bridge.CONFIG_EVERY - 0.5)
    g.handle(basic('root', '222222pw'), '198.51.100.9')
    check('config.xml still gone: not tried again within CONFIG_EVERY seconds, however many requests', len(reads), 1)
    clock.go(0.5)
    a = g.handle(basic('root', '222222pw'), '198.51.100.9')
    check('CONFIG_EVERY seconds after: tried again, the last reading standing still', (a.status, len(reads)), (200, 2))
    fixture(tmp)
    g.handle(basic('root', '222222pw'), '198.51.100.9')
    check('config.xml there again: read at the next request', len(reads), 3)

with tempfile.TemporaryDirectory() as tmp:
    path = fixture(tmp)
    g, ch, clock = gate(tmp, path)

    def made(user, pw, source):
        """an LDAP server's automatic user creation: the user written into config.xml during the check"""
        rewrite(path, lambda t: t.replace('<member>2004</member>', '<member>2004,2010</member>').replace(
            '  </system>', '    <user>\n      <name>erin</name>\n      <uid>2010</uid>\n    </user>\n  </system>'))
        ch.calls.append((user, pw, source))
        return {'ok': True, 'user': 'erin'}
    g.checker = made
    g.handle(basic('erin', '151515pw'), '198.51.100.7')
    a = g.handle(basic('erin', '151515pw'), '198.51.100.7')
    check('a user OPNsense made during the check itself: config.xml read again, her sign-in remembered',
          (a.status, len(ch.calls), g.status()['users']), (200, 1, ['erin']))

    def synced(user, pw, source):
        """LDAP's group sync: an existing user's groups written into config.xml during the check"""
        rewrite(path, lambda t: t.replace('<member>0</member>', '<member>0,2000</member>'))
        ch.calls.append((user, pw, source))
        return {'ok': True, 'user': 'alice'}
    g.checker = synced
    g.handle(basic('alice', '191919pw'), '198.51.100.7')
    clock.go(3)
    a = g.handle(basic('alice', '191919pw'), '198.51.100.7')
    check('a user whose groups OPNsense changed during the check: config.xml read again, her sign-in kept after it',
          (a.status, len(ch.calls)), (200, 2))

with tempfile.TemporaryDirectory() as tmp:
    path = fixture(tmp, lambda t: t.replace('<expires>01/01/2026</expires>', '<expires>11/20/2026</expires>'))
    g, ch, clock = gate(tmp, path)
    ch.answers['333333pw'] = {'ok': True, 'user': 'dave'}
    g.handle(basic('dave', '333333pw'), '198.51.100.7')
    clock.go(3600)
    g.handle(basic('dave', '333333pw'), '198.51.100.7')
    check('a user whose expiry date is today: remembered', len(ch.calls), 1)
    clock.go(86400)
    g.handle(basic('dave', '333333pw'), '198.51.100.7')
    check('the day after it passed: forgotten, checked again', len(ch.calls), 2)

# --- refusals, and the addresses refused ---------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    del logged[:]
    a = g.handle(basic('alice', 'wrong0'), '198.51.100.50')
    check('wrong credentials: 401 with the challenge, counted, why kept', (a.status, 'WWW-Authenticate' in headers(a),
          g.status()['refused'], g.status()['recent'][0]['reason']), (401, True, 1, 'password'))
    a = g.handle(basic('alice', 'wrong0'), '198.51.100.50')
    check('the same wrong credentials within a minute: 401, not checked, not counted', (a.status, len(ch.calls),
          g.status()['refused']), (401, 1, 1))
    clock.go(61)
    g.handle(basic('alice', 'wrong0'), '198.51.100.50')
    check('after a minute: checked and counted again', (len(ch.calls), g.status()['refused']), (2, 2))
    for n in range(1, 4):
        a = g.handle(basic('alice', 'wrong%d' % n), '198.51.100.50')
    check('the fifth failure in the window: still a 401 itself', a.status, 401)
    a = g.handle(basic('alice', 'anything'), '198.51.100.50')
    check('then the address refused: 429, Retry-After the 15 minutes, nothing checked',
          (a.status, headers(a).get('Retry-After'), len(ch.calls)), (429, '900', 5))
    check('said once in the audit log, with the address and the numbers', [m for m in logged if m[2]],
          [('Clientless Access: 198.51.100.50 refused for 15 minutes after 5 failed sign-ins', True, True)])
    st = g.status()
    check('the status: refused now, until when, blocked counted; the event', (len(st['locked']), st['locked'][0]['shown'],
          st['locked'][0]['until'] - int(clock.wall), st['blocked'], st['recent'][0]['result']),
          (1, '198.51.100.50', 900, 1, 'locked'))
    ch.answers['444444pw'] = {'ok': True, 'user': 'alice'}
    a = g.handle(basic('alice', '444444pw'), '198.51.100.50')
    check('the right credentials from a refused address: 429 all the same', a.status, 429)
    a = g.handle(basic('alice', '444444pw'), '198.51.100.51')
    check('from another address: signed in', a.status, 200)
    clock.go(15 * 60 + 1)
    a = g.handle(basic('alice', '444444pw'), '198.51.100.50')
    check('its time up: the address counted from nothing, signed in', (a.status, g.status()['locked']), (200, []))
    for n in range(5):
        g.handle(basic('mallory', 'guess%d' % n), '198.51.100.50')
    a = g.handle(basic('alice', '444444pw'), '198.51.100.50')
    b = g.handle(basic('carol', 'new0'), '198.51.100.50')
    c = g.handle(None, '198.51.100.50')
    check('the address refused again while alice is signed in from it (a shared one): her sign-in goes on; new '
          'credentials, and none, are refused', (a.status, b.status, c.status), (200, 429, 429))

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.answers['555555pw'] = {'ok': True, 'user': 'alice'}
    for n in range(4):
        g.handle(basic('alice', 'bad%d' % n), '198.51.100.60')
    g.handle(basic('alice', '555555pw'), '198.51.100.60')
    for n in range(4):
        g.handle(basic('alice', 'worse%d' % n), '198.51.100.60')
    check('a sign-in clears its address\'s failures: four more are not yet five', g.status()['locked'], [])
    clock.go(15 * 60 + 1)
    for n in range(4):
        g.handle(basic('alice', 'later%d' % n), '198.51.100.60')
    check('failures older than the window not counted', g.status()['locked'], [])
    del logged[:]
    a = g.handle('Basic !!!', '198.51.100.61')
    check('credentials that cannot be read: a 401, counted, said in the audit log',
          (a.status, g.status()['recent'][0]['reason'], [m[0].split(':')[0] for m in logged if m[2]]),
          (401, 'malformed', ["Clientless Access authentication error for '-' from 198.51.100.61"]))
    check('and no check run for them', [c for c in ch.calls if c[2] == '198.51.100.61'], [])
    ch.answers['wrongone'] = {'ok': False, 'reason': 'group'}
    g.handle(basic('bob', 'wrongone'), '198.51.100.62')
    check('a user outside the group: refused, its reason kept', g.status()['recent'][0]['reason'], 'group')

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.answers['161616bob'] = {'ok': True, 'user': 'bob'}
    for n in range(4):
        g.handle(basic('alice', 'guess%d' % n), '198.51.100.40')
    spellings = ['Basic', 'basic', 'BASIC', 'bAsIc', 'BaSiC', 'basiC']
    got = [g.handle(basic('bob', '161616bob').replace('Basic', s, 1), '198.51.100.40').status for s in spellings]
    check('a member\'s own credentials with "Basic" written six ways: the same credentials, checked once, signed in each time',
          (got, len([c for c in ch.calls if c[0] == 'bob'])), ([200] * 6, 1))
    a = g.handle(basic('alice', 'guess4'), '198.51.100.40')
    b = g.handle(basic('alice', 'guess5'), '198.51.100.40')
    check('his sign-in clears none of the failures counted against alice: her fifth refuses the address',
          (a.status, b.status, len(g.status()['locked'])), (401, 429, 1))
    check('the credentials\' key: the user name, the password and the source as read, not the header\'s text',
          bridge.credentials_key('bob', '161616bob', '198.51.100.40') == bridge.credentials_key('bob', '161616bob', '198.51.100.41'),
          False)
    check('the credentials\' key: another password, another key',
          bridge.credentials_key('bob', '161616bob', '198.51.100.40') == bridge.credentials_key('bob', '161617bob', '198.51.100.40'),
          False)

# --- the credentials' key: under a random key new at each start, never a plain hash of the password ----------

probe = ("import sys; sys.dont_write_bytecode = True; sys.path.insert(0, %r); import bridge; "
         "print(bridge.credentials_key('alice', '123456good', '198.51.100.7'))"
         % os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'clientless'))
starts = [subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True, timeout=60, check=False).stdout.strip()
          for _ in range(2)]
plain = hashlib.sha256('alice\0123456good\0198.51.100.7'.encode('utf-8')).hexdigest()
check('the credentials\' key: two starts of the bridge, two keys for the same sign-in, neither a plain SHA-256 of it',
      (all(len(k) == 64 for k in starts), starts[0] != starts[1], plain in starts), (True, True, False))

# --- a sign-in that ended: the browser's credentials sent again by itself -----------------------------------

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.answers['171717pw'] = {'ok': True, 'user': 'alice'}
    g.handle(basic('alice', '171717pw'), '198.51.100.30')
    del ch.answers['171717pw']             # the one-time password in them has moved on: refused now
    clock.go(13 * 3600)
    got = []
    for _ in range(6):
        got.append(g.handle(basic('alice', '171717pw'), '198.51.100.30').status)
        clock.go(60)
    st = g.status()
    check('a sign-in ended 13 h ago, its credentials sent again by the browser once a minute: the prompt each time, '
          'checked again once a minute, never counted, the address never refused',
          (got, len(ch.calls), st['refused'], st['locked']), ([401] * 6, 7, 0, []))
    ch.answers['181818pw'] = {'ok': True, 'user': 'alice'}
    check('then the code she types: signed in', g.handle(basic('alice', '181818pw'), '198.51.100.30').status, 200)
    a = g.handle(basic('alice', 'neverright'), '198.51.100.30')
    check('credentials that never signed in: counted as before', (a.status, g.status()['refused']), (401, 1))

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    for n in range(5):
        ch.answers['20000%dpw' % n] = {'ok': True, 'user': 'alice'}
        g.handle(basic('alice', '20000%dpw' % n), '198.51.100.31')
        del ch.answers['20000%dpw' % n]
    clock.go(20 * 3600)
    g.status()                             # the status written meanwhile: the sign-ins found ended there
    clock.go(4 * 3600)
    got = [g.handle(basic('alice', '20000%dpw' % n), '198.51.100.31').status for n in range(5)]
    ch.answers['210000pw'] = {'ok': True, 'user': 'alice'}
    a = g.handle(basic('alice', '210000pw'), '198.51.100.31')
    check('five browsers behind one address, signed in the day before, touched before anyone types: the prompt each, '
          'the address not refused, then a new code signs in', (got, g.status()['locked'], a.status), ([401] * 5, [], 200))
    clock.go(bridge.LAPSED_KEEP + 60)
    g.handle(basic('alice', '200000pw'), '198.51.100.31')
    check('a sign-in that ended more than a week ago: its credentials counted as any', g.status()['refused'], 1)

with tempfile.TemporaryDirectory() as tmp:
    path = fixture(tmp, lambda t: t.replace('<otp>1</otp>', '<otp>0</otp>'))
    g, ch, clock = gate(tmp, path)
    ch.answers['plainpass'] = {'ok': True, 'user': 'alice'}
    g.handle(basic('alice', 'plainpass'), '198.51.100.32')
    clock.go(61 * 60)
    a = g.handle(basic('alice', 'plainpass'), '198.51.100.32')
    b = g.handle(basic('alice', 'plainpass'), '198.51.100.32')
    check('a password alone, unused past the idle minutes: checked again, signed in again, remembered again',
          (a.status, b.status, len(ch.calls)), (200, 200, 2))
    del ch.answers['plainpass']
    rewrite(path, lambda t: t.replace('fixture.alice.fixture.alice', 'fixture.alice.changed.alice'))
    clock.go(3)
    a = g.handle(basic('alice', 'plainpass'), '198.51.100.32')
    check('her password changed in config.xml: her browser\'s old one refused with the prompt, not counted',
          (a.status, g.status()['refused'], g.status()['remembered']), (401, 0, 0))

with tempfile.TemporaryDirectory() as tmp:
    path = fixture(tmp)
    g, ch, clock = gate(tmp, path)
    ch.answers['222333pw'] = {'ok': True, 'user': 'alice'}
    g.handle(basic('alice', '222333pw'), '198.51.100.33')
    del ch.answers['222333pw']
    rewrite(path, lambda t: t.replace('<group>2000</group>', '<group>1999</group>'))
    clock.go(3)
    a = g.handle(basic('alice', '222333pw'), '198.51.100.33')
    check('who may sign in changed: every sign-in forgotten, and the browser\'s credentials sent again not counted',
          (a.status, g.status()['refused']), (401, 0))

# --- off, and checks that cannot be made -----------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp, fixture(tmp, lambda t: t.replace('<enabled>1</enabled>\n        <domain>', '<enabled>0</enabled>\n        <domain>')))
    a = g.handle(basic('alice', '123456good'), '198.51.100.7')
    check('off: 503, nothing checked, nothing counted', (a.status, ch.calls, g.status()['refused']), (503, [], 0))

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    del logged[:]
    for what, error in (('a timeout', __import__('subprocess').TimeoutExpired(['php'], 30)),
                        ('PHP not there', FileNotFoundError(2, 'No such file or directory')),
                        ('no answer', ValueError('no answer from authcheck.php (exit 255)'))):
        ch.answers['666666pw'] = error
        a = g.handle(basic('alice', '666666pw'), '198.51.100.7')
        check('the check failing - %s: 503 with Retry-After, not a refusal' % what,
              (a.status, headers(a).get('Retry-After'), g.status()['refused']), (503, '5', 0))
    check('the error kept for the page, said in the system log', (g.status()['error']['code'], g.status()['error']['detail'],
          len([m for m in logged if not m[2]])), ('check', 'no answer from authcheck.php (exit 255)', 3))
    ch.answers['666666pw'] = {'ok': False, 'reason': 'error', 'error': 'Error'}
    a = g.handle(basic('alice', '666666pw'), '198.51.100.7')
    check('OPNsense\'s code failing on its way (reason error): 503, not counted', (a.status, g.status()['refused']), (503, 0))
    ch.answers['555555pw'] = {'ok': False, 'reason': 'password'}
    a = g.handle(basic('alice', '555555pw'), '198.51.100.7')
    check('the next one checked, though refused, clears the error: the last sign-in was checked',
          (a.status, g.status()['error'], g.status()['refused']), (401, None, 1))
    ch.answers['444444pw'] = bridge.SwitchedOff('the sign-in is switched off by the self-check')
    a = g.handle(basic('alice', '444444pw'), '198.51.100.7')
    check('switched off by the self-check: 503, and kept as that', (a.status, g.status()['error']['code'],
          g.status()['error']['detail']), (503, 'selfcheck', 'the sign-in is switched off by the self-check'))
    clock.go(120)
    del logged[:]
    statuses = set()
    for n in range(300):
        ch.answers['%06dno' % n] = bridge.SwitchedOff('the sign-in is switched off by the self-check')
        statuses.add(g.handle(basic('user%d' % n, '%06dno' % n), '198.51.100.%d' % (n % 250)).status)
        clock.go(0.1)
    check('300 new credentials within 30 s while no sign-in can be checked: each a 503, none counted, one line in the system log',
          (statuses, g.status()['refused'], [m[0] for m in logged]),
          ({503}, 1, ['the sign-in of user0 from 198.51.100.0 could not be checked: the sign-in is switched off by the self-check']))
    ch.answers['000001no'] = ValueError('no answer from authcheck.php (exit 255)')
    g.handle(basic('bob', '000001no'), '198.51.100.7')
    check('another reason meanwhile: said at once', [m[0] for m in logged[1:]],
          ['the sign-in of bob from 198.51.100.7 could not be checked: no answer from authcheck.php (exit 255)'])
    clock.go(31)
    g.handle(basic('carol', '000002no'), '198.51.100.8')
    check('a minute after the first line: said again, with how many were not', [m[0] for m in logged[2:]],
          ['the sign-in of carol from 198.51.100.8 could not be checked: the sign-in is switched off by the self-check '
           '(and 299 more since the last such line)'])
    for n in range(100):
        ch.answers['%06dno' % n] = ValueError('reason %d' % n)
        g.handle(basic('dave', '%06dno' % n), '198.51.100.9')
    check('reasons without end: not kept without end', len(g.unchecked) <= bridge.RECENT, True)
    ch.answers['777777pw'] = {'ok': True, 'user': 'alice\r\nX: y'}
    a = g.handle(basic('alice', '777777pw'), '198.51.100.7')
    check('a user name that could end a header line is never answered with', a.status, 401)
    ch.answers['888888pw'] = {'ok': True, 'user': 'alice'}
    a = g.handle(basic('alice', '888888pw'), '198.51.100.7')
    check('the next sign-in clears the error', (a.status, g.status()['error']), (200, None))

# --- at once: the same credentials, one address, four checks ---------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.answers['999999pw'] = {'ok': True, 'user': 'alice'}
    ch.block = threading.Event()
    results = []
    threads = [threading.Thread(target=lambda: results.append(g.handle(basic('alice', '999999pw'), '198.51.100.7').status))
               for _ in range(6)]
    for t in threads:
        t.start()
    time.sleep(0.5)
    ch.block.set()
    for t in threads:
        t.join(10)
    check('the same new credentials six times at once: checked once, every one signed in', (len(ch.calls), sorted(results)),
          (1, [200] * 6))

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.block = threading.Event()
    threads = [threading.Thread(target=g.handle, args=(basic('alice', 'try%d' % n), '198.51.100.70')) for n in range(3)]
    for t in threads:
        t.start()
    time.sleep(0.5)
    ch.block.set()
    for t in threads:
        t.join(10)
    check('three credentials from one address at once: checked one after another', (len(ch.calls), ch.most), (3, 1))

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.block = threading.Event()
    kept = bridge.WAIT
    bridge.WAIT = 0.5
    results = []
    threads = [threading.Thread(target=lambda n=n: results.append(g.handle(basic('alice', 'p%d' % n), '198.51.100.%d' % (80 + n)).status))
               for n in range(5)]
    for t in threads:
        t.start()
    time.sleep(1.5)
    ch.block.set()
    for t in threads:
        t.join(10)
    bridge.WAIT = kept
    check('five addresses at once: four checks run together, the fifth waits for one and is told to try again',
          (ch.most, sorted(results)), (4, [401, 401, 401, 401, 503]))

# --- the status ----------------------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.answers['121212pw'] = {'ok': True, 'user': 'alice'}
    g.handle(basic('alice', '121212pw'), '198.51.100.7')
    g.handle(basic('bob', 'nope'), '198.51.100.8')
    g.keep()
    path = os.path.join(tmp, 'status.json')
    st = json.load(open(path))
    check('status.json: written, 0640, today\'s counts and the day', (stat.S_IMODE(os.stat(path).st_mode), st['signins'],
          st['refused'], st['day']), (0o640, 1, 1, time.strftime('%Y-%m-%d', time.localtime(clock.wall))))
    mtime = os.stat(path).st_mtime_ns
    g.handle(basic('alice', '121212pw'), '198.51.100.7')
    g.keep()
    check('a request remembered changes nothing: not written again', os.stat(path).st_mtime_ns, mtime)
    clock.go(31)
    g.keep()
    check('written again after 30 s all the same', json.load(open(path))['at'], int(clock.wall))
    for n in range(4):
        g.handle(basic('bob', 'flood%d' % n), '198.51.100.90')
    g.keep()
    check('events within a second of the last write: not written yet', json.load(open(path))['refused'], 1)
    clock.go(1)
    g.keep()
    check('a second later: written, every event in it', json.load(open(path))['refused'], 5)
    clock.go(86400)
    check('a new day: the counts from nothing, the events kept', (g.status()['signins'], g.status()['refused'],
          len(g.status()['recent'])), (0, 0, 6))
    kept = bridge.KEEP
    bridge.KEEP = 3
    for n in range(5):
        ch.answers['1%05d' % n] = {'ok': True, 'user': 'alice'}
        g.handle(basic('alice', '1%05d' % n), '198.51.100.%d' % (100 + n))
    bridge.KEEP = kept
    check('at most KEEP sign-ins remembered', g.status()['remembered'], 3)

# --- over the socket -------------------------------------------------------------------------------------


class UnixConnection(http.client.HTTPConnection):
    def __init__(self, path):
        http.client.HTTPConnection.__init__(self, 'localhost', timeout=10)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(10)
        self.sock.connect(self.path)


def ask(path, method='GET', url='/check', head=None):
    connection = UnixConnection(path)
    connection.putrequest(method, url, skip_accept_encoding=True)
    for name, value in (head or []):
        connection.putheader(name, value)
    connection.endheaders()
    response = connection.getresponse()
    body = response.read()
    found = [(k, v) for k, v in response.getheaders() if k not in ('Date', 'Server')]
    connection.close()
    return response.status, found, body


with tempfile.TemporaryDirectory() as tmp:
    g, ch, clock = gate(tmp)
    ch.answers['131313pw'] = {'ok': True, 'user': 'alice'}
    sock = os.path.join(tmp, 'run', 'bridge.sock')
    folder = os.path.dirname(sock)
    owned = []
    kept_own = bridge.own
    bridge.own = lambda where, group: owned.append((where, group))
    stop, again = [], []
    loaded = []
    real_load = g.load
    g.load = lambda changed=False: (loaded.append(changed), real_load(changed))[1]
    serving = threading.Thread(target=bridge.serve, args=(g, sock, stop, again), kwargs={'sleep': lambda s: time.sleep(0.05)})
    serving.start()
    for _ in range(100):
        if os.path.exists(sock):
            break
        time.sleep(0.05)
    check('the socket: there, 0660 in a directory 0750, both given the group www - os-caddy runs Caddy as www',
          (stat.S_IMODE(os.stat(sock).st_mode), stat.S_IMODE(os.stat(folder).st_mode), owned),
          (0o660, 0o750, [(sock, 'www'), (folder, 'www')]))
    status, found, body = ask(sock, head=[('Authorization', basic('alice', '131313pw')), ('X-Clientless-Client', '198.51.100.7'),
                                          ('REMOTE_USER', 'root'), ('X-Forwarded-For', '203.0.113.99')])
    check('GET /check, right credentials, a REMOTE_USER of the request\'s own: 200, REMOTE_USER the user signed in, no body',
          (status, found, body), (200, [('REMOTE_USER', 'alice'), ('Cache-Control', 'no-store'), ('Content-Length', '0')], b''))
    check('the source taken from X-Clientless-Client, never X-Forwarded-For', ch.calls[-1][2], '198.51.100.7')
    status, found, body = ask(sock, head=[('REMOTE_USER', 'root'), ('X-Clientless-Client', '198.51.100.7')])
    check('a REMOTE_USER and no credentials: the challenge, never signed in', (status, dict(found).get('WWW-Authenticate'),
          'REMOTE_USER' in dict(found)), (401, 'Basic realm="Clientless Access", charset="UTF-8"', False))
    status, found, body = ask(sock, head=[('Authorization', basic('alice', '131313pw')), ('Authorization', basic('root', 'x')),
                                          ('X-Clientless-Client', '198.51.100.9')])
    check('two Authorization headers: read as credentials that cannot be read', (status, g.status()['recent'][0]['reason']),
          (401, 'malformed'))
    check('anywhere but /check: 404; POST: 405 with Allow', [ask(sock, url='/')[0], ask(sock, 'POST')[0],
                                                             dict(ask(sock, 'POST')[1]).get('Allow')], [404, 405, 'GET, HEAD'])
    status, found, body = ask(sock, 'HEAD', head=[('X-Clientless-Client', '198.51.100.7')])
    check('HEAD: the answer without its body', (status, body), (401, b''))
    connection = UnixConnection(sock)
    statuses = []
    for _ in range(2):
        connection.request('GET', '/check', headers={'Authorization': basic('alice', '131313pw'), 'X-Clientless-Client': '198.51.100.7'})
        response = connection.getresponse()
        response.read()
        statuses.append(response.status)
    connection.close()
    check('two requests on one connection, as Caddy keeps it', statuses, [200, 200])
    again.append(1)
    time.sleep(0.5)
    check('a SIGHUP\'s mark: config.xml read again, though it did not change', False in loaded, True)
    del owned[:]
    rewrite(g.config, lambda t: t.replace('<DisableSuperuser>1</DisableSuperuser>', '<DisableSuperuser>0</DisableSuperuser>'))
    clock.go(3)
    time.sleep(0.5)
    check('os-caddy back to running Caddy as root, no request made: the socket 0600 in a directory 0700, the group '
          'wheel - root alone', (stat.S_IMODE(os.stat(sock).st_mode), stat.S_IMODE(os.stat(folder).st_mode), owned),
          (0o600, 0o700, [(sock, 'wheel'), (folder, 'wheel')]))
    status, found, body = ask(sock, head=[('Authorization', basic('alice', '131313pw')), ('X-Clientless-Client', '198.51.100.7')])
    check('and answering still, the sign-in remembered', (status, len(ch.calls)), (200, 1))
    stop.append(1)
    serving.join(10)
    bridge.own = kept_own
    check('stopped: the socket gone, the status written', (os.path.exists(sock), os.path.exists(os.path.join(tmp, 'status.json'))),
          (False, True))

# --- authcheck.php, as the bridge runs it --------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    php = os.path.join(tmp, 'php')
    seen = os.path.join(tmp, 'seen')
    with open(php, 'w') as handle:
        handle.write('#!/bin/sh\necho "$@" > %s.args\ncat > %s.stdin\necho \'a notice PHP printed first\'\n'
                     'echo \'{"ok": true, "user": "alice"}\'\n' % (seen, seen))
    os.chmod(php, 0o755)
    kept = (bridge.PHP, bridge.CHECK)
    bridge.PHP, bridge.CHECK = php, '/usr/local/opnsense/scripts/clientless/authcheck.php'
    got = bridge.run_check('alice', '141414pw', '198.51.100.7')
    check('run_check: the answer read from the last JSON line', got, {'ok': True, 'user': 'alice'})
    check('the credentials on its standard input, never on its command line',
          (json.load(open(seen + '.stdin')), open(seen + '.args').read().strip()),
          ({'user': 'alice', 'password': '141414pw', 'source': '198.51.100.7'}, '/usr/local/opnsense/scripts/clientless/authcheck.php'))
    with open(php, 'w') as handle:
        handle.write('#!/bin/sh\necho "PHP Fatal error"\nexit 255\n')
    try:
        bridge.run_check('alice', 'pw', '198.51.100.7')
        got = 'answered'
    except ValueError as exc:
        got = str(exc)
    check('no JSON from it: ValueError, with its exit', got, 'no answer from authcheck.php (exit 255)')
    bridge.PHP, bridge.CHECK = kept

# --- the lock ----------------------------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    lock = os.path.join(tmp, 'bridge.lock')
    held = bridge.hold(lock)
    check('the lock: taken, its holder\'s pid in it', (held is not None, bridge.holder(lock)), (True, os.getpid()))
    if bridge.fcntl is not None:
        del logged[:]
        check('a second bridge started by hand: ends at once, said', (bridge.take_lock(lock, False, lambda: False),
              [m[0] for m in logged]), (None, ['another bridge is running (pid %d): this one ends' % os.getpid()]))
        waits = []
        check('the service\'s waits, until it is asked to stop', bridge.take_lock(lock, True, lambda: len(waits) >= 3,
                                                                                  sleep=lambda s: waits.append(s)), None)
        check('waiting a second at a time', waits, [1.0, 1.0, 1.0])
    held.close()
    check('the lock taken again once the first ended', bridge.hold(lock) is not None, True)

check('bridge.py without run: its usage, 2', bridge.main(['bridge.py']), 2)
print('%d of %d checks failed' % (failures, checks) if failures else '%d checks passed' % checks)
sys.exit(1 if failures else 0)
