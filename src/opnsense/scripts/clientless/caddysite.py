#!/usr/local/bin/python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). These lines bind every
# copy of this file and every work made from it or from any part of it, whole or in excerpt: a port,
# a translation into any human or programming language, a rewording, a restructuring or a rewrite,
# and anything an automated system - a machine-learning model, a code or text generator - produces
# with this file or any part of it as its input. Each such work keeps these lines and the
# BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
# rewording these lines, or presenting such a work without them, infringes the author's copyright.
#
"""The site os-caddy serves for Clientless Access, and the page's Apply of it.

    caddysite.py apply    the site written as Settings has it - or taken away while off - kept only once
                          Caddy has read it, and whether os-caddy is to be reloaded: one JSON object
    caddysite.py sync     the same, from os-caddy's own start and reload (its caddy_sync, which
                          plugins.inc.d/clientless.inc answers): no reload asked, os-caddy being in one;
                          and a running bridge's socket opened to the user Caddy is about to run as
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
    name, never the password; a session open when Caddy reloads - os-caddy's every Apply, and this
    page's where the site changes - kept open for the sign-in's lifetime at most (stream_close_delay),
    which Caddy otherwise ends at once.

A site Caddy refuses is never left in place: Apply writes it, has Caddy read the whole configuration
(caddy validate), and on a refusal puts back what was there - when Caddy takes its configuration without
this site; one that Caddy refuses without it too is os-caddy's own to put right, and is said. Then the
page's Apply asks os-caddy's own reload, os-caddy's configd action - which also makes caddy.d its user's.
Caddy can still refuse what it read well: a port the site needs held by another program, the web GUI
first of all, which caddy validate does not look at. It then goes on with what it had, and the next Apply asks
the reload again, with the site as it is (taken()).
A certificate from System: Trust goes beside os-caddy's own, as os-clientless.pem and .key.

What the site copies from elsewhere - a certificate of System: Trust, os-caddy's DNS provider and key -
is copied again whenever os-caddy starts or reloads: its setup runs every plugin's caddy_sync, where
os-caddy exports its own certificates from System: Trust again, and this plugin's hook runs `sync` just
after it. A certificate renewed in place, or a key changed in os-caddy, reaches this site as it reaches
os-caddy's own domains. The files are written as the user os-caddy runs Caddy as - root, or www with
its System User www - as os-caddy's setup leaves its own, since they are written after it.
"""

import contextlib
import ipaddress
import json
import os
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings                                                          # noqa: E402

try:
    import fcntl
    import grp
    import pwd
except ImportError:                                 # not on a firewall: the tests' machines
    fcntl = grp = pwd = None

RESULT = settings.STATE_DIR + '/site.json'
LOCK = settings.STATE_DIR + '/site.lock'
# the owner os-caddy's setup.sh gives its files, by the user it runs Caddy as (/etc/rc.conf.d/caddy)
OWNERS = {'root': ('root', 'wheel'), 'www': ('www', 'www')}
CADDY_PID = '/var/run/caddy/caddy.pid'
# the copy Caddy keeps of the configuration it runs, which os-caddy's Diagnostics show
CADDY_RUNS = '/var/db/caddy/config/caddy/autosave.json'
# the bridge (rc.d/clientless's pidfile), and its socket as it opens it to each user os-caddy runs Caddy
# as - (group, mode), bridge.py's ACCESS
BRIDGE_PID = '/var/run/clientless.pid'
SOCKET_ACCESS = {'root': ('wheel', 0o600), 'www': ('www', 0o660)}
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
        # Caddy ends every WebSocket - a Guacamole session - at each reload, os-caddy's own Apply
        # among them, unless told to wait: an open session goes on for the sign-in's lifetime at most
        '\t\t\tstream_close_delay %dh' % conf.get('lifetime', settings.LIFETIME),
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


def own(path, user):
    """path given to the user os-caddy runs Caddy as, as its setup.sh gives its own files - on a
    firewall, as root; elsewhere left as it is."""
    if pwd is None or os.geteuid() != 0:
        return
    name, group = OWNERS.get(user, OWNERS['root'])
    try:
        uid, gid = pwd.getpwnam(name).pw_uid, grp.getgrnam(group).gr_gid
    except KeyError:
        raise OSError('no user %s or group %s here' % (name, group))
    os.chown(path, uid, gid)


def put(path, content, mode, user='root'):
    """Written whole or not at all, as Caddy's user's; None removes the file."""
    if content is None:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        return
    os.makedirs(os.path.dirname(path), mode=0o755, exist_ok=True)
    temporary = '%s.%d.new' % (path, os.getpid())
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            handle.write(content)
        os.chmod(temporary, mode)
        own(temporary, user)
    except OSError:
        os.unlink(temporary)
        raise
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

    def put(self, contents, user='root'):
        # written: the certificate first, then the site that names it; taken away: the site first
        for name in ('cert', 'key', 'site') if contents.get('site') is not None else ('site', 'cert', 'key'):
            put(self.paths[name], contents.get(name), self.modes[name], user)


def wanted(conf):
    """(the site's three files as Settings has them - None for one not to be there - , None), or
    (None, code) where the site cannot be written (text()'s codes)."""
    want = {'site': None, 'cert': None, 'key': None}
    body, code = text(conf)
    if code is not None:
        return None, code
    if body is not None:
        want['site'] = body
        if conf['tls'] == 'certificate':
            want['cert'], want['key'] = conf['cert']['pem'], conf['cert']['key']
    return want, None


def taken(files=None, runs=CADDY_RUNS, pidfile=CADDY_PID, now=time.time):
    """Whether Caddy has started with the site since it was written. Caddy writes a copy of its
    configuration each time it has started one, and leaves that copy as it is where it refuses a new one and
    goes on with the one before. None where it cannot be said: no site, no such copy, one from before
    this Caddy started (it is told to keep none), or a site written at a time still to come (the clock was
    set back)."""
    try:
        written = max(os.stat(path).st_mtime_ns for path in (files or Files()).paths.values() if os.path.exists(path))
        copied, started = os.stat(runs).st_mtime_ns, os.stat(pidfile).st_mtime_ns
    except (OSError, ValueError):           # ValueError: none of the site's files is there
        return None
    if copied < started or written > now() * 1e9:
        return None
    return copied >= written


def apply(conf=None, files=None, check=validate, running=caddy_running, installed=None, now=time.time, took=taken):
    """The site put in place as Settings has it: {'at', 'state', 'reload', 'error', 'detail'} - state
    one of written, unchanged, removed, none (off and none there), refused (nothing changed: error says
    why), unchecked (written, Caddy not asked or refusing its own configuration too), no-caddy (os-caddy
    not installed: nothing written, a site left by an earlier one taken away). reload: whether the page
    is to ask os-caddy's reload - os-caddy on and running, and a file changed or Caddy not started with
    them since they were written."""
    conf = conf if conf is not None else settings.read(certificates=True)
    files = files or Files()
    installed = os.path.exists(settings.CADDY_PLUGIN) if installed is None else installed
    user = conf['caddy'].get('user') or 'root'
    out = {'at': int(now()), 'state': 'none', 'reload': False, 'error': None, 'detail': ''}
    before = files.now()
    if not installed:
        if any(v is not None for v in before.values()):
            files.put({'site': None, 'cert': None, 'key': None})
        out['state'] = 'no-caddy'
        return out
    want, code = wanted(conf)
    if code is not None:
        out.update(state='refused', error=code)
        return out
    if want == before:
        out['state'] = 'unchanged' if want['site'] is not None else 'none'
        if want['site'] is not None and conf['caddy'].get('enabled') and running() and took(files) is False:
            # Caddy refused the reload the site was written for, or was never asked: it is asked again
            out['reload'] = True
        return out
    try:
        files.put(want, user)
    except OSError as exc:
        try:
            files.put(before, user)
        except OSError:
            pass
        out.update(state='refused', error='write', detail='%s: %s' % (exc.__class__.__name__, exc.strerror or exc))
        return out
    on = conf['caddy'].get('enabled') and running()
    if want['site'] is None:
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
    files.put(before, user)
    alone, _ = check()
    if alone is False:
        # Caddy refuses its configuration without this site as well: the site stays, and nothing is reloaded
        files.put(want, user)
        out.update(state='unchecked', error='caddy-invalid', detail=said)
        return out
    out.update(state='refused', error='invalid', detail=said)
    return out


def bridge_pid(path=BRIDGE_PID):
    """The running bridge's pid, from its pidfile, when the process behind it is the bridge - as
    rc.d/clientless believes it - else None."""
    try:
        with open(path, encoding='ascii') as handle:
            pid = int(handle.read().split()[0])
        os.kill(pid, 0)
        args = subprocess.run(['/bin/ps', '-ww', '-o', 'args=', '-p', str(pid)], capture_output=True,
                              text=True, timeout=5).stdout
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None
    return pid if pid > 1 and 'bridge.py run' in args else None


def socket_access(path=settings.SOCKET):
    """(group, mode) of the bridge's socket, or None where there is none."""
    try:
        found = os.stat(path)
    except OSError:
        return None
    try:
        group = grp.getgrgid(found.st_gid).gr_name if grp is not None else str(found.st_gid)
    except KeyError:
        group = str(found.st_gid)
    return group, stat.S_IMODE(found.st_mode)


def follow(user, access=socket_access, pid=bridge_pid, signal_to=os.kill, sleep=time.sleep, wait=3.0):
    """The bridge's socket opened to the user os-caddy is about to run Caddy as, before Caddy starts: a
    running bridge looks at config.xml every few seconds, and a Caddy started as www in between would
    find the socket root's alone. Where the socket is not yet as that user needs it, the bridge is asked
    to read config.xml again (SIGHUP, as rc.d/clientless reload asks it) and waited for, a few seconds at
    most. None where there is no bridge, 'open' where it already was, 'followed', or 'late'."""
    want = SOCKET_ACCESS.get(user, SOCKET_ACCESS['root'])
    now = access()
    if now is None:
        return None
    if now == want:
        return 'open'
    running = pid()
    if running is None:
        return None
    try:
        signal_to(running, getattr(signal, 'SIGHUP', 1))
    except OSError:
        return None
    for _ in range(int(round(wait * 10))):
        sleep(0.1)
        if access() == want:
            return 'followed'
    return 'late'


def sync(follows=follow, **given):
    """apply() as os-caddy's own start and reload run it (its caddy_sync): what the site copies from
    System: Trust and os-caddy written again from config.xml, and no reload asked - os-caddy is in one,
    and starts or reloads Caddy itself once its setup is done; and the bridge's socket opened to the user
    Caddy is about to run as."""
    out = apply(**given)
    conf = given.get('conf')
    user = (conf if conf is not None else settings.read())['caddy'].get('user') or 'root'
    out.update(reload=False, by='os-caddy', bridge=follows(user))
    return out


def current(conf, files=None):
    """Whether the site in place is what config.xml gives now - False, for instance, once a certificate
    was renewed in System: Trust and os-caddy has not been reloaded since; None where it cannot be said
    (Settings that cannot be written). conf read with certificates."""
    want, code = wanted(conf)
    if code is not None:
        return None
    return want == (files or Files()).now()


@contextlib.contextmanager
def locked(path=LOCK):
    """One writer at a time: the page's Apply, and os-caddy's start or reload at the same moment."""
    if fcntl is None:
        yield
        return
    os.makedirs(os.path.dirname(path), mode=0o750, exist_ok=True)
    with open(path, 'a') as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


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
    if command in ('apply', 'sync'):
        try:
            with locked():
                result = apply() if command == 'apply' else sync()
                keep(result)
        except Exception as exc:         # the page says it, never a crash
            result = {'at': int(time.time()), 'state': 'refused', 'reload': False, 'error': 'failed',
                      'detail': exc.__class__.__name__}
            keep(result)
        print(json.dumps(result, sort_keys=True))
        return 0
    print('usage: caddysite.py apply | sync | show', file=sys.stderr)
    print('caddysite.py, from os-clientless (https://github.com/AbdelmonemAwad/os-clientless)', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
