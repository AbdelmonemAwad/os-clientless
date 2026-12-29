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
"""The site os-caddy imports (scripts/clientless/caddysite.py), away from a firewall: the settings as
tools/fixtures/config.xml has them, the site's three files in a temporary directory, and Caddy's
validate a stand-in that answers as told.

What is checked: the names and Guacamole addresses taken and refused, the same table as
tools/test-model.php (tools/fixtures/addresses.json); the site's text in full - its name, the allowed
networks dropped otherwise, the route in its order (abort, REMOTE_USER taken away, forward_auth to the
bridge's socket with the request's address, the bare name sent to Guacamole's path, reverse_proxy with
the credentials taken away) - for each kind of certificate: ACME as os-caddy has it, os-caddy's DNS
provider with its resolvers and delay, a certificate from System: Trust with its chain; an IPv6
Guacamole; no path; nothing written where it cannot be - off, Settings incomplete, an address with ACME,
no DNS provider, a provider or key that is not one word, no certificate, one without its key; text
that would break out of the site refused, never written; Apply: os-caddy not installed, off, written
and validated, unchanged, reloaded only while os-caddy is on and running, asked again unchanged where
Caddy has not started with it since it was written - told by the copy Caddy keeps of what it runs - ,
refused by Caddy and put back,
os-caddy's own configuration refused and the site kept, Caddy not there to ask, taken away when off, the
certificate's files and their modes, a write that fails; os-caddy's start and reload (sync): a
certificate renewed in place in System: Trust and os-caddy's DNS key changed written again, no reload
asked, nothing done when nothing changed, a site left behind taken away while off; whether the site in
place is what config.xml gives; the files written as the user os-caddy runs Caddy as, as its setup.sh
gives its own; Caddy's validate as it is run - its words on a
refusal, its scratch directory, no caddy, no Caddyfile; and the model's XML and the form in step with
settings.py - the mount, the defaults and bounds, the kinds of certificate, every field on the form;
and what the help and README say of what the code does and cannot change - ACME's challenges to ports
80 and 443, a session already open going on, the servers' order, a refusal's time, Login Protection.

    python3 tools/test-site.py"""
import json
import os
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'clientless'))
import caddysite                                                         # noqa: E402
import settings                                                          # noqa: E402

FIXTURE = os.path.join(HERE, 'fixtures', 'config.xml')
TABLE = json.load(open(os.path.join(HERE, 'fixtures', 'addresses.json'), encoding='utf-8'))
failures = 0
checks = 0


def check(name, got, want):
    global failures, checks
    checks += 1
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def conf_of(tmp, edit=None, certificates=True):
    text = open(FIXTURE, encoding='utf-8').read()
    if edit:
        text = edit(text)
    path = os.path.join(tmp, 'config.xml')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    return settings.read(path, certificates=certificates)


# --- the table ---------------------------------------------------------------------------------------

got = {k: (lambda f: None if f is None else {'name': f['name'], 'ip': f['ip']})(settings.site_name(k)) for k in TABLE['names']}
check('names: each taken or refused as the table says', got, TABLE['names'])
got = {k: (lambda f: None if f is None else {x: f[x] for x in ('scheme', 'host', 'port', 'path')})(settings.guacamole(k))
       for k in TABLE['guacamole']}
check('Guacamole\'s addresses: each taken or refused as the table says', got, TABLE['guacamole'])
check('an IPv6 name in brackets for the site\'s address', settings.site_name('2001:db8::1')['address'], '[2001:db8::1]')
check('Guacamole\'s upstream: scheme, host and port, the port given where the scheme has its own',
      [settings.guacamole(u)['upstream'] for u in ('https://guac.example.com/', 'http://[2001:db8::10]:8080/guacamole/')],
      ['https://guac.example.com:443', 'http://[2001:db8::10]:8080'])

# --- the site's text ---------------------------------------------------------------------------------

SOCK = '/var/run/os-clientless/bridge.sock'
ACME = caddysite.HEAD + '''
remote.example.com {
\t@outside not client_ip 198.51.100.0/24 2001:db8:1::/48 203.0.113.7/32
\t@bare path /
\troute {
\t\tabort @outside
\t\trequest_header -REMOTE_USER
\t\tforward_auth unix/%s {
\t\t\turi /check
\t\t\theader_up X-Clientless-Client {client_ip}
\t\t\tcopy_headers REMOTE_USER
\t\t}
\t\tredir @bare /guacamole/ 302
\t\treverse_proxy http://192.0.2.10:8080 {
\t\t\theader_up -Authorization
\t\t\tstream_close_delay 12h
\t\t}
\t}
}
''' % SOCK

with tempfile.TemporaryDirectory() as tmp:
    conf = conf_of(tmp)
    body, code = caddysite.text(conf)
    check('ACME as os-caddy has it: the whole site, in its order', (body, code), (ACME, None))
    lines = body.splitlines()
    order = [next(i for i, x in enumerate(lines) if x.strip().startswith(w)) for w in
             ('abort', 'request_header -REMOTE_USER', 'forward_auth', 'redir', 'reverse_proxy')]
    check('the route: dropped, REMOTE_USER taken away, asked, sent to the path, proxied - in that order', order, sorted(order))
    check('the credentials never go on to Guacamole', lines[lines.index('\t\treverse_proxy http://192.0.2.10:8080 {') + 1],
          '\t\t\theader_up -Authorization')
    check('a session open at a reload of Caddy kept for the sign-in\'s lifetime at most',
          lines[lines.index('\t\treverse_proxy http://192.0.2.10:8080 {') + 2], '\t\t\tstream_close_delay 12h')
    body, _ = caddysite.text(conf_of(tmp, lambda t: t.replace('<lifetime>12</lifetime>', '<lifetime>3</lifetime>')))
    check('and that lifetime as Settings has it', '\t\t\tstream_close_delay 3h\n' in body, True)

    body, _ = caddysite.text(conf_of(tmp, lambda t: t.replace('<networks>198.51.100.0/24,2001:db8:1::/48,203.0.113.7</networks>',
                                                              '<networks/>')))
    check('no allowed networks: nothing dropped', ('@outside' in body, 'abort' in body), (False, False))
    body, _ = caddysite.text(conf_of(tmp, lambda t: t.replace('http://192.0.2.10:8080/guacamole/', 'https://[2001:db8::10]:8443')))
    check('Guacamole at the root, over https on IPv6: no redirect, the upstream in brackets',
          ('@bare' in body, 'redir' in body, '\t\treverse_proxy https://[2001:db8::10]:8443 {' in body), (False, False, True))

    body, code = caddysite.text(conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>dns</tls>')))
    check('ACME with os-caddy\'s DNS provider: its issuer, resolvers and delay, as os-caddy writes its own',
          (code, body.split('\troute {')[0].split('@bare path /\n')[1]),
          (None, '\ttls {\n\t\tissuer acme {\n\t\t\tdns cloudflare fixture-token-0123\n\t\t\tresolvers 192.0.2.53\n'
                 '\t\t\tpropagation_delay 30s\n\t\t}\n\t}\n'))
    body, code = caddysite.text(conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>dns</tls>').replace(
        '<TlsDnsPropagationDelay>30</TlsDnsPropagationDelay>', '<TlsDnsPropagationTimeout>1</TlsDnsPropagationTimeout>')))
    check('os-caddy\'s propagation timeout off: -1', 'propagation_timeout -1' in body, True)

    cert = conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>').replace('<certificate/>', '<certificate>cert-one</certificate>'))
    body, code = caddysite.text(cert)
    check('a certificate from System: Trust: tls with its two files', (code, '\ttls %s %s' % (settings.CERT, settings.KEY) in body),
          (None, True))
    check('the certificate read with the chain above it, and its key', (cert['cert']['pem'], cert['cert']['key']),
          ('FIXTURE CERTIFICATE ONE\nFIXTURE AUTHORITY\nFIXTURE ROOT AUTHORITY\n', 'FIXTURE KEY ONE\n'))
    body, code = caddysite.text(conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>').replace(
        '<certificate/>', '<certificate>cert-one</certificate>').replace('Remote.Example.com', '2001:db8::1')))
    check('an IPv6 address as the name, with a certificate: in brackets', (code, body.split('\n')[3]), (None, '[2001:db8::1] {'))

    refusals = {
        'off': (lambda t: t.replace('<enabled>1</enabled>\n        <domain>', '<enabled>0</enabled>\n        <domain>'), None),
        'no name': (lambda t: t.replace('<domain>Remote.Example.com</domain>', '<domain/>'), 'incomplete'),
        'a name that would break out': (lambda t: t.replace('Remote.Example.com', 'evil.example.com {\n\timport /etc/*'), 'incomplete'),
        'Guacamole that would break out': (lambda t: t.replace('http://192.0.2.10:8080/guacamole/', 'http://192.0.2.10/}'), 'incomplete'),
        'no server': (lambda t: t.replace('<servers>Local TOTP,Directory TOTP</servers>', '<servers/>'), 'incomplete'),
        'no group': (lambda t: t.replace('<group>2000</group>', '<group/>'), 'incomplete'),
        'an address with ACME': (lambda t: t.replace('Remote.Example.com', '192.0.2.1'), 'ip-acme'),
        'DNS with no provider': (lambda t: t.replace('<tls>acme</tls>', '<tls>dns</tls>').replace('<TlsDnsProvider>cloudflare</TlsDnsProvider>', ''),
                                 'no-dns-provider'),
        'a key with a space and a brace': (lambda t: t.replace('<tls>acme</tls>', '<tls>dns</tls>').replace('fixture-token-0123', 'a }\nimport x'),
                                           'dns-key'),
        'a provider not one word': (lambda t: t.replace('<tls>acme</tls>', '<tls>dns</tls>').replace('>cloudflare<', '>cloud flare<'), 'dns-key'),
        'no certificate': (lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>'), 'certificate'),
        'a certificate not there': (lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>').replace('<certificate/>', '<certificate>gone</certificate>'),
                                    'certificate'),
        'a certificate without its key': (lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>').replace('<certificate/>', '<certificate>cert-two</certificate>'),
                                          'certificate-key'),
    }
    got = {k: caddysite.text(conf_of(tmp, edit)) for k, (edit, _) in refusals.items()}
    check('nothing written where it cannot be, each said by its code', got, {k: (None, c) for k, (_, c) in refusals.items()})

# --- Apply -------------------------------------------------------------------------------------------


class Caddy:
    """caddy validate, standing in: True, False or None as told, in turn."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        found = self.answers.pop(0) if self.answers else True
        return found, '' if found else ('Error: adapting config using caddyfile: ambiguous site definition' if found is False else 'no caddy')


def files(tmp):
    return caddysite.Files(site=os.path.join(tmp, 'caddy.d', 'clientless.conf'), cert=os.path.join(tmp, 'certificates', 'os-clientless.pem'),
                           key=os.path.join(tmp, 'certificates', 'os-clientless.key'))


def run(conf, made, caddy=None, up=True, installed=True):
    caddy = caddy or Caddy()
    return caddysite.apply(conf=conf, files=made, check=caddy, running=lambda: up, installed=installed, now=lambda: 1795000000), caddy


def short(result):
    return (result['state'], result['reload'], result['error'])


with tempfile.TemporaryDirectory() as tmp:
    conf = conf_of(tmp)
    made = files(tmp)
    off = conf_of(tmp, lambda t: t.replace('<enabled>1</enabled>\n        <domain>', '<enabled>0</enabled>\n        <domain>'))
    result, caddy = run(off, made)
    check('off, nothing there: none, nothing asked, no reload', (short(result), caddy.calls), (('none', False, None), 0))
    result, caddy = run(conf, made)
    check('on: written, Caddy asked once, os-caddy to be reloaded', (short(result), caddy.calls, made.now()['site'] == ACME),
          (('written', True, None), 1, True))
    check('the site\'s file: 0640', stat.S_IMODE(os.stat(made.paths['site']).st_mode), 0o640)
    result, caddy = run(conf, made)
    check('the same again: unchanged, Caddy not asked, no reload', (short(result), caddy.calls), (('unchanged', False, None), 0))
    caddy_off = conf_of(tmp, lambda t: t.replace('<enabled>1</enabled>\n        <HttpPort/>', '<enabled>0</enabled>\n        <HttpPort/>'))
    got = {}
    for what, given, up, has in (
            ('Caddy refused the reload it was written for', conf, True, False), ('Caddy started with it', conf, True, True),
            ('it cannot be said', conf, True, None), ('Caddy not running', conf, False, False),
            ('os-caddy off', caddy_off, True, False)):
        got[what] = short(caddysite.apply(conf=given, files=made, check=Caddy(), running=lambda: up, installed=True,
                                          took=lambda files: has))
    check('the same again, Caddy without it since it was written: os-caddy\'s reload asked again - only while it is on and '
          'running, and only where that is known', got,
          {'Caddy refused the reload it was written for': ('unchanged', True, None), 'Caddy started with it': ('unchanged', False, None),
           'it cannot be said': ('unchanged', False, None), 'Caddy not running': ('unchanged', False, None),
           'os-caddy off': ('unchanged', False, None)})
    other = conf_of(tmp, lambda t: t.replace('<networks>198.51.100.0/24,2001:db8:1::/48,203.0.113.7</networks>', '<networks/>'))
    result, caddy = run(other, made, up=False)
    check('changed while Caddy is not running: written, no reload - Caddy reads it when it starts', short(result), ('written', False, None))
    off_caddy = conf_of(tmp, lambda t: t.replace('<networks>198.51.100.0/24,2001:db8:1::/48,203.0.113.7</networks>', '<networks/>')
                        .replace('<enabled>1</enabled>\n        <HttpPort/>', '<enabled>0</enabled>\n        <HttpPort/>'))
    result, caddy = run(conf_of(tmp, lambda t: t.replace('<enabled>1</enabled>\n        <HttpPort/>', '<enabled>0</enabled>\n        <HttpPort/>')),
                        made)
    check('changed while os-caddy is off: written, no reload', short(result), ('written', False, None))
    before = made.now()['site']
    result, caddy = run(other, made, Caddy(False, True))
    check('Caddy refusing the site, taking its configuration without it: refused, put back, Caddy\'s words kept',
          (short(result), result['detail'], made.now()['site'] == before, caddy.calls),
          (('refused', False, 'invalid'), 'Error: adapting config using caddyfile: ambiguous site definition', True, 2))
    result, caddy = run(other, made, Caddy(False, False))
    check('Caddy refusing its own configuration as well: the site kept, nothing reloaded, said',
          (short(result), made.now()['site'] == caddysite.text(other)[0]), (('unchecked', False, 'caddy-invalid'), True))
    result, caddy = run(conf, made, Caddy(None))
    check('Caddy not there to ask: written, unchecked, reloaded as it runs', (short(result), result['detail']),
          (('unchecked', True, None), 'no caddy'))
    result, caddy = run(off, made)
    check('off again: the site taken away, os-caddy to be reloaded', (short(result), made.now()), (('removed', True, None),
          {'site': None, 'cert': None, 'key': None}))
    incomplete = conf_of(tmp, lambda t: t.replace('<group>2000</group>', '<group/>'))
    run(conf, made)
    result, caddy = run(incomplete, made)
    check('Settings that cannot be written: refused, the site left as it was', (short(result), made.now()['site'] == ACME),
          (('refused', False, 'incomplete'), True))
    result, caddy = run(conf, made, installed=False)
    check('os-caddy not installed: nothing written, a site left behind taken away', (short(result), made.now()),
          (('no-caddy', False, None), {'site': None, 'cert': None, 'key': None}))

with tempfile.TemporaryDirectory() as tmp:
    made = files(tmp)
    runs, pid = os.path.join(tmp, 'autosave.json'), os.path.join(tmp, 'caddy.pid')

    def at(path, seconds):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a'):
            pass
        os.utime(path, (seconds, seconds))

    def has():
        return caddysite.taken(made, runs=runs, pidfile=pid, now=lambda: 5000)

    got = [has()]
    at(made.paths['site'], 2000)
    at(pid, 1000)
    got.append(has())
    at(runs, 1500)
    got.append(has())
    at(runs, 2000)
    got.append(has())
    at(runs, 2500)
    got.append(has())
    at(made.paths['key'], 3000)
    got.append(has())
    at(runs, 3001)
    got.append(has())
    check('whether Caddy started with the site - by the time of the copy it keeps of what it runs: no site and no copy, '
          'not said; an older copy, no; as old or newer, yes; a key written since, no; started again, yes', got,
          [None, None, False, True, True, False, True])
    at(pid, 4000)
    got = [has()]
    os.unlink(pid)
    got.append(has())
    at(pid, 1000)
    at(made.paths['site'], 6000)
    at(runs, 4500)
    got.append(has())
    check('a copy from before this Caddy started - it is told to keep none -, no Caddy, a site from a time still to come: not said',
          got, [None, None, None])

with tempfile.TemporaryDirectory() as tmp:
    made = files(tmp)
    cert = conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>').replace('<certificate/>', '<certificate>cert-one</certificate>'))
    result, caddy = run(cert, made)
    now = made.now()
    check('a certificate from System: Trust: its two files beside os-caddy\'s, the key 0600, then the site',
          (short(result), now['cert'], now['key'], stat.S_IMODE(os.stat(made.paths['key']).st_mode),
           stat.S_IMODE(os.stat(made.paths['cert']).st_mode)),
          (('written', True, None), 'FIXTURE CERTIFICATE ONE\nFIXTURE AUTHORITY\nFIXTURE ROOT AUTHORITY\n', 'FIXTURE KEY ONE\n', 0o600, 0o644))
    result, caddy = run(conf_of(tmp), made)
    check('back to ACME: the certificate\'s files taken away', (short(result), made.now()['cert'], made.now()['key']),
          (('written', True, None), None, None))
    os.makedirs(made.paths['site'] + '.%d.new' % os.getpid())
    result, caddy = run(cert, made)
    check('a write that fails: refused, said, nothing half written', (short(result)[0], result['error'], made.now()['cert']),
          ('refused', 'write', None))
    os.rmdir(made.paths['site'] + '.%d.new' % os.getpid())

# --- os-caddy's start and reload: what the site copies, written again ----------------------------------

RENEWED = 'RklYVFVSRSBDRVJUSUZJQ0FURSBPTkUgUkVORVdFRA=='       # FIXTURE CERTIFICATE ONE RENEWED


def sync(conf, made, caddy=None, up=True):
    caddy = caddy or Caddy()
    return caddysite.sync(conf=conf, files=made, check=caddy, running=lambda: up, installed=True, now=lambda: 1795000000), caddy


with tempfile.TemporaryDirectory() as tmp:
    made = files(tmp)
    owners = []
    kept_own = caddysite.own
    caddysite.own = lambda where, user: owners.append((os.path.basename(where).split('.%d.' % os.getpid())[0], user))
    as_cert = (lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>').replace('<certificate/>', '<certificate>cert-one</certificate>'))
    cert = conf_of(tmp, as_cert)
    run(cert, made)
    check('the files written as the user os-caddy runs Caddy as - www with its System User www - the certificate first',
          owners, [('os-clientless.pem', 'www'), ('os-clientless.key', 'www'), ('clientless.conf', 'www')])
    check('in place: what config.xml gives now', caddysite.current(cert, made), True)
    renewed = conf_of(tmp, lambda t: as_cert(t).replace('RklYVFVSRSBDRVJUSUZJQ0FURSBPTkU=', RENEWED))
    check('the certificate renewed in place in System: Trust, os-caddy not reloaded yet: the site no longer what it gives',
          caddysite.current(renewed, made), False)
    del owners[:]
    result, caddy = sync(renewed, made)
    check('os-caddy\'s start or reload: the renewed certificate written, its chain kept, Caddy asked, no reload asked',
          (short(result), result['by'], made.now()['cert'], caddy.calls, caddysite.current(renewed, made)),
          (('written', False, None), 'os-caddy', 'FIXTURE CERTIFICATE ONE RENEWED\nFIXTURE AUTHORITY\nFIXTURE ROOT AUTHORITY\n', 1, True))
    check('and as Caddy\'s user', [u for _, u in owners], ['www', 'www', 'www'])
    result, caddy = sync(renewed, made)
    check('the next start or reload, nothing changed: unchanged, Caddy not asked', (short(result), caddy.calls),
          (('unchanged', False, None), 0))
    result = caddysite.sync(follows=lambda user: None, conf=renewed, files=made, check=Caddy(), running=lambda: True,
                            installed=True, took=lambda files: False)
    check('and with Caddy still without it: no reload asked from inside os-caddy\'s own', short(result), ('unchanged', False, None))
    dns = conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>dns</tls>').replace('<DisableSuperuser>1</DisableSuperuser>', ''))
    sync(dns, made)
    rotated = conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>dns</tls>').replace('<DisableSuperuser>1</DisableSuperuser>', '')
                      .replace('fixture-token-0123', 'fixture-token-4567'))
    check('os-caddy\'s DNS key changed there: the site no longer what config.xml gives', caddysite.current(rotated, made), False)
    del owners[:]
    result, caddy = sync(rotated, made)
    check('os-caddy\'s reload after it: the site holds the new key, written as root\'s with Caddy as root',
          ('dns cloudflare fixture-token-4567' in made.now()['site'], short(result), owners),
          (True, ('written', False, None), [('clientless.conf', 'root')]))
    off = conf_of(tmp, lambda t: t.replace('<enabled>1</enabled>\n        <domain>', '<enabled>0</enabled>\n        <domain>'))
    result, caddy = sync(off, made)
    check('os-caddy\'s start or reload while this plugin is off: a site left behind taken away, no reload asked',
          (short(result), made.now()), (('removed', False, None), {'site': None, 'cert': None, 'key': None}))
    check('Settings that cannot be written: whether the site is current not said',
          caddysite.current(conf_of(tmp, lambda t: t.replace('<group>2000</group>', '<group/>')), made), None)
    caddysite.own = kept_own
    check('the owner os-caddy\'s setup.sh gives its own files, by its user', caddysite.OWNERS,
          {'root': ('root', 'wheel'), 'www': ('www', 'www')})

# --- caddy validate, as it is run --------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    binary = os.path.join(tmp, 'caddy')
    caddyfile = os.path.join(tmp, 'Caddyfile')
    seen = os.path.join(tmp, 'seen')
    with open(caddyfile, 'w') as handle:
        handle.write('{\n}\n')
    with open(binary, 'w') as handle:
        handle.write('#!/bin/sh\necho "$@" > %s.args\necho "$XDG_DATA_HOME" > %s.data\n[ -d "$XDG_DATA_HOME" ] && echo yes > %s.there\n'
                     'exit 0\n' % (seen, seen, seen))
    os.chmod(binary, 0o755)
    got = caddysite.validate(binary, caddyfile)
    scratch = open(seen + '.data').read().strip()
    check('caddy validate: the whole configuration, os-caddy\'s Caddyfile, taken', (got, open(seen + '.args').read().strip()),
          ((True, ''), 'validate --config %s --adapter caddyfile' % caddyfile))
    check('its scratch directory there while it runs, gone after', (open(seen + '.there').read().strip(), os.path.exists(scratch)),
          ('yes', False))
    with open(binary, 'w') as handle:
        handle.write('#!/bin/sh\necho "2026/11/20 10:00:00.000 INFO using config from file" >&2\n'
                     'echo "Error: adapting config using caddyfile: ambiguous site definition: remote.example.com" >&2\nexit 1\n')
    check('a refusal: Caddy\'s own Error line', caddysite.validate(binary, caddyfile),
          (False, 'Error: adapting config using caddyfile: ambiguous site definition: remote.example.com'))
    check('no caddy, no Caddyfile: not asked', [caddysite.validate(os.path.join(tmp, 'none'), caddyfile),
                                               caddysite.validate(binary, os.path.join(tmp, 'none'))],
          [(None, 'no caddy'), (None, 'no Caddyfile')])

# --- the model's XML and the form, in step with settings.py -------------------------------------------

MVC = os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app')
model = ET.parse(os.path.join(MVC, 'models', 'OPNsense', 'Clientless', 'Clientless.xml')).getroot()
general = model.find('items/general')
check('the model\'s mount: where settings.py reads it', model.findtext('mount'), '//OPNsense/Clientless')
bounds = {name: (int(general.find(name).findtext('Default')), int(general.find(name).findtext('MinimumValue')),
                 int(general.find(name).findtext('MaximumValue'))) for name in ('failures', 'lockout', 'idle', 'lifetime')}
check('the model\'s defaults and bounds: settings.py\'s', bounds,
      {'failures': (settings.FAILURES, settings.FAILURES_MIN, settings.FAILURES_MAX),
       'lockout': (settings.LOCKOUT, settings.LOCKOUT_MIN, settings.LOCKOUT_MAX),
       'idle': (settings.IDLE, settings.IDLE_MIN, settings.IDLE_MAX),
       'lifetime': (settings.LIFETIME, settings.LIFETIME_MIN, settings.LIFETIME_MAX)})
check('off by default, a one-time password required by default, ACME by default',
      (general.find('enabled').findtext('Default'), general.find('otp').findtext('Default'), general.find('tls').findtext('Default')),
      ('0', '1', 'acme'))
check('the kinds of certificate: settings.py\'s', tuple(x.tag for x in general.find('tls/OptionValues')), settings.TLS_MODES)
form = ET.parse(os.path.join(MVC, 'controllers', 'OPNsense', 'Clientless', 'forms', 'general.xml')).getroot()
check('the form: every field of the model, in its order, and nothing else',
      [f.findtext('id') for f in form.iter('field')], ['clientless.general.%s' % x.tag for x in general])

# --- os-caddy's start: the bridge's socket opened to Caddy's user before Caddy runs ------------------------


class Socket:
    """the socket's (group, mode) as the bridge leaves it, opened to www after the n-th look past the HUP"""

    def __init__(self, now, after=None, looks=3):
        self.now, self.after, self.looks, self.hups, self.slept = now, after, looks, [], 0

    def access(self):
        if self.hups and self.after is not None:
            self.looks -= 1
            if self.looks <= 0:
                self.now = self.after
        return self.now

    def signal(self, pid, number):
        self.hups.append((pid, number))

    def sleep(self, seconds):
        self.slept += 1


def follows(sock, user, pid=4242):
    return caddysite.follow(user, access=sock.access, pid=lambda: pid, signal_to=sock.signal, sleep=sock.sleep, wait=1.0)


sock = Socket(('wheel', 0o600), ('www', 0o660))
check('Caddy about to start as www, the socket root\'s alone: the bridge asked to read config.xml again and waited for',
      (follows(sock, 'www'), len(sock.hups), sock.hups[0][0], sock.slept), ('followed', 1, 4242, 3))
sock = Socket(('www', 0o660))
check('the socket already open to www: nothing asked', (follows(sock, 'www'), sock.hups), ('open', []))
sock = Socket(('www', 0o660), ('wheel', 0o600), looks=1)
check('back to root: the socket narrowed again before Caddy starts as root', (follows(sock, 'root'), len(sock.hups)), ('followed', 1))
sock = Socket(('wheel', 0o600))
check('a bridge that does not follow: waited for a while at most, and said', (follows(sock, 'www'), sock.slept), ('late', 10))
sock = Socket(None)
check('no socket - the plugin off, no bridge: nothing asked', (follows(sock, 'www'), sock.hups), (None, []))
sock = Socket(('wheel', 0o600))
check('a socket left with no bridge behind it: nothing asked', (follows(sock, 'www', pid=None), sock.hups), (None, []))
seen = []
with tempfile.TemporaryDirectory() as tmp:
    made = files(tmp)
    kept_own = caddysite.own
    caddysite.own = lambda where, user: None
    www = conf_of(tmp, lambda t: t.replace('<tls>acme</tls>', '<tls>certificate</tls>').replace('<certificate/>', '<certificate>cert-one</certificate>'))
    result = caddysite.sync(follows=lambda user: seen.append(user) or 'followed', conf=www, files=made, check=Caddy(),
                            running=lambda: True, installed=True, now=lambda: 1795000000)
    caddysite.own = kept_own
check('os-caddy\'s start or reload: the bridge followed for the user os-caddy runs Caddy as, and said in the result',
      (seen, result['bridge'], result['by']), (['www'], 'followed', 'os-caddy'))
pidfile = os.path.join(tempfile.gettempdir(), 'clientless-test-%d.pid' % os.getpid())
with open(pidfile, 'w') as handle:
    handle.write('%d\n' % os.getpid())
check('a pidfile whose process is not the bridge: no bridge', caddysite.bridge_pid(pidfile), None)
os.unlink(pidfile)
check('no pidfile: no bridge', caddysite.bridge_pid(pidfile), None)

# --- what the help and README say of what the code cannot change ------------------------------------------

helps = {f.findtext('id').split('.')[-1]: f.findtext('help') for f in form.iter('field')}
check('the help: ACME\'s challenges to ports 80 and 443; a session already open goes on, Guacamole ends it; the servers '
      'in the list\'s order; Guacamole over https trusted by the firewall',
      ['ports 80 and 443 of the name' in helps['tls'], 'A session already open in Guacamole goes on' in helps['lifetime'],
       'Active Sessions' in helps['lifetime'], 'in the order this list shows them' in helps['servers'],
       'trust store' in helps['guacamole']], [True] * 5)
readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
said = ' '.join(readme.split())
check('README: every refusal as long; challenges to 80 and 443; what forgetting stops; Login Protection never on '
      'os-caddy\'s port; a sign-in that ended not counted; the socket by os-caddy\'s user',
      ['at least two seconds for each server tried' in said, 'sends to ports 80 and 443 of the name' in said,
       'goes on until it ends, and Guacamole\'s own Active Sessions ends one at once' in said,
       'never os-caddy\'s' in said, 'never counted against the address' in said,
       'root alone (0600) with Caddy as root' in said], [True] * 6)
check('README: nothing of who decides a measurement; ACME\'s challenges no longer said to come to os-caddy\'s ports',
      ['owner\'s word' in said, 'on os-caddy\'s HTTP and HTTPS ports, which the authority must reach' in said], [False, False])

with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, 'db', 'site.json')
    caddysite.keep({'state': 'written'}, path)
    check('the result kept for the page, 0640', (json.load(open(path)), stat.S_IMODE(os.stat(path).st_mode)), ({'state': 'written'}, 0o640))
check('caddysite.py with nothing to do: its usage, 2', caddysite.main(['caddysite.py']), 2)

print('%d of %d checks failed' % (failures, checks) if failures else '%d checks passed' % checks)
sys.exit(1 if failures else 0)
