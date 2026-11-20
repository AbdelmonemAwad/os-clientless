#!/usr/local/bin/python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""The site os-caddy serves for Clientless Access, and the page's Apply of it.

    caddysite.py apply    the site written as Settings has it - or taken away while off - kept only once
                          Caddy has read it, and whether os-caddy is to be reloaded: one JSON object
    caddysite.py show     the site as Apply would write it, nothing written

os-caddy's Caddyfile imports /usr/local/etc/caddy/caddy.d/*.conf, "user specific configuration out of
scope of this template", at its end: the site goes there, as clientless.conf, its one file. Its name is
the one users open; it is served on os-caddy's HTTPS port with a certificate os-caddy's ACME settings get
(by Caddy's own challenges, or by os-caddy's DNS provider) or one from System: Trust. Every request goes
through one route, in its order:

  - from outside the allowed networks, where Settings names any: dropped, as os-caddy's access lists
    drop it (abort);
  - any REMOTE_USER the request brings is taken away;
  - forward_auth asks the bridge on its Unix socket, with the address Caddy says the request came from
    ({client_ip}); on its 200, Caddy copies its REMOTE_USER onto the request; on anything else the
    bridge's answer is the browser's - its sign-in prompt among them;
  - the bare name sends the browser to Guacamole's path;
  - reverse_proxy to Guacamole, the browser's credentials taken away first: Guacamole gets the user's
    name, never the password.

A site Caddy refuses is never left in place: Apply writes it, has Caddy read the whole configuration
(caddy validate), and on a refusal puts back what was there - when Caddy takes its configuration without
this site; one that Caddy refuses without it too is os-caddy's own to put right, and is said. Then the
page's Apply asks os-caddy's own reload, os-caddy's configd action - which also makes caddy.d its user's.
A certificate from System: Trust goes beside os-caddy's own, as os-clientless.pem and .key.
"""

import ipaddress
import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings                                                          # noqa: E402

RESULT = settings.STATE_DIR + '/site.json'
CADDY_PID = '/var/run/caddy/caddy.pid'
HEADER = 'REMOTE_USER'
CLIENT = 'X-Clientless-Client'
HEAD = ('# Clientless Access (os-clientless): written by its page\'s Apply, and again at each one - a change\n'
        '# made here is lost. Guacamole behind os-caddy, its users signed in by this firewall\'s own servers.\n')
# what os-caddy writes as "dns <provider> <key>" (its Caddyfile's tls_configuration): one word each,
# nothing a Caddyfile would read as more than that
PROVIDER = re.compile(r'^[a-z0-9_]+$')
TOKEN = re.compile(r'^[^\s{}"\'#\\`]+$')


def text(conf, socket_path=settings.SOCKET):
    """(the site's text, None) - or (None, code) where it cannot be written as Settings has it: off
    (None, None); 'incomplete'; 'ip-acme' (an address as the name, which no ACME authority signs);
    'no-dns-provider' (DNS challenge chosen, none in os-caddy); 'dns-key' (os-caddy's provider or key
    not one word); 'certificate' (none chosen, or not in System: Trust); 'certificate-key' (kept without
    its private key)."""
    if not conf.get('enabled'):
        return None, None
    site, guac = conf.get('site'), conf.get('guacamole')
    if not site or not guac or not conf.get('servers') or not conf.get('group'):
        return None, 'incomplete'
    tls = []
    if conf['tls'] in ('acme', 'dns') and site['ip']:
        return None, 'ip-acme'
    if conf['tls'] == 'dns':
        caddy = conf['caddy']
        if not caddy.get('dns_provider'):
            return None, 'no-dns-provider'
        if not PROVIDER.match(caddy['dns_provider']) or not TOKEN.match(caddy.get('dns_key') or ''):
            return None, 'dns-key'
        tls = ['\ttls {', '\t\tissuer acme {', '\t\t\tdns %s %s' % (caddy['dns_provider'], caddy['dns_key'])]
        resolvers = []
        for entry in (caddy.get('dns_resolvers') or '').split(','):
            try:
                resolvers.append(ipaddress.ip_address(entry.strip()).compressed)
            except ValueError:
                continue
        if resolvers:
            tls.append('\t\t\tresolvers %s' % ' '.join(resolvers))
        if caddy.get('dns_timeout_off'):
            tls.append('\t\t\tpropagation_timeout -1')
        elif str(caddy.get('dns_timeout') or '').isdigit():
            tls.append('\t\t\tpropagation_timeout %ds' % int(caddy['dns_timeout']))
        if str(caddy.get('dns_delay') or '').isdigit():
            tls.append('\t\t\tpropagation_delay %ds' % int(caddy['dns_delay']))
        tls += ['\t\t}', '\t}']
    elif conf['tls'] == 'certificate':
        cert = conf.get('cert')
        if not conf.get('certificate') or not cert:
            return None, 'certificate'
        if not cert.get('key'):
            return None, 'certificate-key'
        tls = ['\ttls %s %s' % (settings.CERT, settings.KEY)]
    path = guac['path']
    lines = [HEAD, '%s {' % site['address']]
    if conf.get('networks'):
        lines.append('\t@outside not client_ip %s' % ' '.join(conf['networks']))
    if path != '/':
        lines.append('\t@bare path /')
    lines += tls
    lines.append('\troute {')
    if conf.get('networks'):
        lines.append('\t\tabort @outside')
    lines += [
        '\t\trequest_header -%s' % HEADER,
        '\t\tforward_auth unix/%s {' % socket_path,
        '\t\t\turi /check',
        '\t\t\theader_up %s {client_ip}' % CLIENT,
        '\t\t\tcopy_headers %s' % HEADER,
        '\t\t}',
    ]
    if path != '/':
        lines.append('\t\tredir @bare %s 302' % path)
    lines += [
        '\t\treverse_proxy %s {' % guac['upstream'],
        '\t\t\theader_up -Authorization',
        '\t\t}',
        '\t}',
        '}',
    ]
    return '\n'.join(lines) + '\n', None


def read_file(path):
    try:
        with open(path, encoding='utf-8') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def put(path, content, mode):
    """Written whole or not at all; None removes the file."""
    if content is None:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        return
    os.makedirs(os.path.dirname(path), mode=0o755, exist_ok=True)
    temporary = '%s.%d.new' % (path, os.getpid())
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, 'w', encoding='utf-8') as handle:
        handle.write(content)
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def pid_alive(path, word):
    """Whether the pid in a pidfile is alive and its command line has word in it."""
    try:
        with open(path, encoding='ascii') as handle:
            pid = int(handle.read().split()[0])
    except (OSError, ValueError, IndexError):
        return False
    if pid <= 1:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:
        args = subprocess.run(['/bin/ps', '-ww', '-o', 'args=', '-p', str(pid)], capture_output=True, text=True,
                              timeout=5, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return word in args


def caddy_running(pidfile=CADDY_PID):
    return pid_alive(pidfile, 'caddy')


def validate(binary=settings.CADDY_BIN, caddyfile=settings.CADDYFILE, run=subprocess.run):
    """(True, '') when Caddy takes the whole configuration - os-caddy's Caddyfile with what it imports -
    (False, Caddy's own words) when it does not, (None, why) when it cannot be asked. Caddy keeps what it
    makes while checking in a directory of its own, removed after."""
    if not os.path.exists(binary):
        return None, 'no caddy'
    if not os.path.exists(caddyfile):
        return None, 'no Caddyfile'
    with tempfile.TemporaryDirectory(prefix='os-clientless-') as scratch:
        env = dict(os.environ, HOME=scratch, XDG_DATA_HOME=scratch, XDG_CONFIG_HOME=scratch)
        try:
            done = run([binary, 'validate', '--config', caddyfile, '--adapter', 'caddyfile'],
                       capture_output=True, text=True, timeout=60, env=env, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, exc.__class__.__name__
    if done.returncode == 0:
        return True, ''
    said = [line.strip() for line in (done.stderr + '\n' + done.stdout).splitlines() if line.strip()]
    errors = [line for line in said if line.startswith('Error:') or '"error"' in line]
    return False, ((errors or said or ['caddy validate ended %d' % done.returncode])[-1])[:300]


class Files:
    """The site and its certificate's two files, as they are and as they are to be."""

    NAMES = ('site', 'cert', 'key')

    def __init__(self, site=settings.SITE, cert=settings.CERT, key=settings.KEY):
        self.paths = {'site': site, 'cert': cert, 'key': key}
        self.modes = {'site': 0o640, 'cert': 0o644, 'key': 0o600}

    def now(self):
        return {name: read_file(self.paths[name]) for name in self.NAMES}

    def put(self, contents):
        # written: the certificate first, then the site that names it; taken away: the site first
        for name in ('cert', 'key', 'site') if contents.get('site') is not None else ('site', 'cert', 'key'):
            put(self.paths[name], contents.get(name), self.modes[name])


def apply(conf=None, files=None, check=validate, running=caddy_running, installed=None, now=time.time):
    """The site put in place as Settings has it: {'at', 'state', 'reload', 'error', 'detail'} - state
    one of written, unchanged, removed, none (off and none there), refused (nothing changed: error says
    why), unchecked (written, Caddy not asked or refusing its own configuration too), no-caddy (os-caddy
    not installed: nothing written, a site left by an earlier one taken away). reload: whether the page
    is to ask os-caddy's reload - a file changed, os-caddy on and running."""
    conf = conf if conf is not None else settings.read(certificates=True)
    files = files or Files()
    installed = os.path.exists(settings.CADDY_PLUGIN) if installed is None else installed
    out = {'at': int(now()), 'state': 'none', 'reload': False, 'error': None, 'detail': ''}
    before = files.now()
    want = {'site': None, 'cert': None, 'key': None}
    if not installed:
        if any(v is not None for v in before.values()):
            files.put(want)
        out['state'] = 'no-caddy'
        return out
    body, code = text(conf)
    if code is not None:
        out.update(state='refused', error=code)
        return out
    if body is not None:
        want['site'] = body
        if conf['tls'] == 'certificate':
            want['cert'], want['key'] = conf['cert']['pem'], conf['cert']['key']
    if want == before:
        out['state'] = 'unchanged' if body is not None else 'none'
        return out
    try:
        files.put(want)
    except OSError as exc:
        try:
            files.put(before)
        except OSError:
            pass
        out.update(state='refused', error='write', detail='%s: %s' % (exc.__class__.__name__, exc.strerror or ''))
        return out
    on = conf['caddy'].get('enabled') and running()
    if body is None:
        out.update(state='removed', reload=bool(on))
        return out
    taken, said = check()
    if taken is None:
        out.update(state='unchecked', reload=bool(on), detail=said)
        return out
    if taken:
        out.update(state='written', reload=bool(on))
        return out
    # refused: is it this site, or os-caddy's own configuration?
    files.put(before)
    alone, _ = check()
    if alone is False:
        # Caddy refuses its configuration without this site as well: the site stays, and nothing is reloaded
        files.put(want)
        out.update(state='unchecked', error='caddy-invalid', detail=said)
        return out
    out.update(state='refused', error='invalid', detail=said)
    return out


def keep(result, path=RESULT):
    try:
        os.makedirs(os.path.dirname(path), mode=0o750, exist_ok=True)
        put(path, json.dumps(result, sort_keys=True) + '\n', 0o640)
    except OSError:
        pass


def main(argv):
    command = argv[1] if len(argv) > 1 else ''
    if command == 'show':
        body, code = text(settings.read(certificates=True))
        print(body if body is not None else '# nothing to write: %s' % (code or 'off'), end='' if body else '\n')
        return 0
    if command == 'apply':
        try:
            result = apply()
        except Exception as exc:         # the page says it, never a crash
            result = {'at': int(time.time()), 'state': 'refused', 'reload': False, 'error': 'failed',
                      'detail': exc.__class__.__name__}
        keep(result)
        print(json.dumps(result, sort_keys=True))
        return 0
    print('usage: caddysite.py apply | show', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
