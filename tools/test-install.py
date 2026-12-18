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
"""The installer, the removal, the package's four scripts, place-menu.sh and the rc script, run in a
temporary root.

As os-sflow's test: the scripts are run with sh from a copy of the repository in which their absolute
paths are moved into the temporary root - /usr/local (os-caddy's caddy.d among it), /var/db/os-clientless,
/var/run/os-clientless and the pidfiles, PHP's /var/lib/php/tmp and /var/lib/php/cache, the caches in
/tmp, /conf/config.xml, /bin/pkill, /usr/sbin/daemon, /etc/rc.subr - and stand-ins answer for what only
a firewall has: service, configctl (its answer to the site's Apply as the test sets it), pkg (os-caddy
installed or not, installable or not), pkill, daemon and rc.subr, each writing down how it was called
(pkill kills nothing here). What FreeBSD does otherwise is bridged in the copy: BSD's `cp -R dir/` copies
what dir holds, written `dir/.` for GNU's cp; BSD's `mktemp -t prefix` takes a prefix, which a stand-in
gives GNU's mktemp; and install's -o root -g wheel or www, which a test run by anyone cannot take, is
left out by a stand-in.

What is checked is what the scripts do: which files are laid down with which modes, where the menu goes, that
nothing is copied when a file has a syntax error, os-caddy installed where its version marker is not -
os-caddy-devel's counts - and marked so - or said when it cannot be - the site's Apply and os-caddy's own
reload only where the site changed, the bridge stopped while off and started again on the code just copied
while on, configd told, the page as PHP compiled it thrown away and no other page's, the bridge started and
stopped by the rc script and a pidfile believed only when its process is the bridge's, the bridge stopped and
the files gone and then the site taken away - os-caddy reloaded once the hook that would write it again is gone -
nothing of the plugin left by the removal and by the package's, os-caddy never removed and each removal saying when install.sh installed it -
that record kept while os-caddy stays, through a removal and an install over it and through the package's removal, and gone
where os-caddy is, neither removal then saying os-caddy stays - the package
refused without os-caddy, nothing done by the old package in an upgrade, and every configd action the scripts
ask for in the plugin's actions file or os-caddy's.

    python3 tools/test-install.py"""
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = ['install/install.sh', 'install/uninstall.sh', 'pkg/pre-install.sh', 'pkg/post-install.sh', 'pkg/pre-deinstall.sh',
           'pkg/post-deinstall.sh', 'src/opnsense/scripts/clientless/place-menu.sh', 'src/opnsense/scripts/clientless/settings.py',
           'src/etc/rc.d/clientless']
LOCAL = '/usr/local'
MENU = '/usr/local/opnsense/mvc/app/models/OPNsense/Clientless/Menu/Menu.xml'
XGS = '/usr/local/opnsense/mvc/app/models/OPNsense/XGS/Menu/Menu.xml'
HOOK = '/usr/local/etc/inc/plugins.inc.d/clientless.inc'
RC = '/usr/local/etc/rc.d/clientless'
STATE = '/var/db/os-clientless'
RUN = '/var/run/os-clientless'
SHARE = '/usr/local/share/os-clientless'
SITE = '/usr/local/etc/caddy/caddy.d/clientless.conf'
CERTS = ['/usr/local/etc/caddy/certificates/os-clientless.pem', '/usr/local/etc/caddy/certificates/os-clientless.key']
CADDY = '/usr/local/opnsense/version/caddy'
CADDY_ACTIONS = '/usr/local/opnsense/service/conf/actions.d/actions_caddy.conf'
AUTH = '/usr/local/opnsense/mvc/app/library/OPNsense/Auth/Services/Clientless.php'
# rc.subr as far as rc.d/clientless asks it
RC_SUBR = ('load_rc_config() { :; }\nwarn() { echo "${name}: WARNING: $*" >&2; }\n'
           'run_rc_command() {\n\tcase "$1" in\n\t*start) ${start_cmd} ;;\n\t*stop) ${stop_cmd} ;;\n'
           '\t*status) ${status_cmd} ;;\n\t*reload) ${reload_cmd} ;;\n\tesac\n}\n')
CACHES = ['/var/lib/php/tmp/opnsense_menu_cache.xml', '/var/lib/php/tmp/opnsense_acl_cache.json',
          '/tmp/opnsense_menu_cache.xml', '/tmp/opnsense_acl_cache.json']
COMPILED = ['/var/lib/php/cache/_usr_local_opnsense_mvc_app_views_OPNsense_Clientless_index.volt.php',
            '/var/lib/php/cache/_usr_local_opnsense_mvc_app_views_opnsense_clientless_credit.volt.php']
OTHER = '/var/lib/php/cache/_usr_local_opnsense_mvc_app_views_OPNsense_XGS_status.volt.php'
COMMIT = '0123456789abcdef0123456789abcdef01234567'
ON = '<opnsense><OPNsense><Clientless><general><enabled>1</enabled></general></Clientless></OPNsense></opnsense>'
OFF = '<opnsense><system/></opnsense>'
WRITTEN = '{"state": "written", "reload": true, "error": null}'
UNCHANGED = '{"state": "unchanged", "reload": false, "error": null}'

failures = 0
checks = 0


def check(name, got, want):
    global failures, checks
    checks += 1
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


class Box:
    """A temporary root, a copy of the repository whose scripts work in it, and the stand-ins."""

    def __init__(self, tmp):
        self.fake = os.path.join(tmp, 'root')
        self.repo = os.path.join(tmp, 'repo')
        self.bin = os.path.join(tmp, 'bin')
        self.calls = os.path.join(tmp, 'calls')
        self.apply = os.path.join(tmp, 'apply.json')
        self.pkg = os.path.join(tmp, 'pkg')
        os.makedirs(self.fake)
        os.makedirs(self.bin)
        os.makedirs(self.pkg)
        shutil.copytree(ROOT, self.repo, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
        # every file as a checkout has it, not runnable: the scripts set what must be
        for base, _, files in os.walk(self.repo):
            for name in files:
                os.chmod(os.path.join(base, name), 0o644)
        for script in SCRIPTS:
            path = os.path.join(self.repo, script)
            text = open(path, encoding='utf-8').read()
            # a path where one starts, not one inside another (/var/lib/php/tmp/ holds /tmp/ too)
            text = re.sub(r'(?<![\w/.-])(/usr/local/|/var/lib/php/tmp/|/var/lib/php/cache|/tmp/opnsense_|/var/db/os-clientless|'
                          r'/var/run/(?:os-)?clientless|/conf/config\.xml|/bin/pkill|/usr/sbin/daemon\b|/etc/rc\.subr)',
                          lambda m: self.fake + m.group(1), text)
            text = text.replace('cp -R "${HERE}/src/" ', 'cp -R "${HERE}/src/." ')
            with open(path, 'w', encoding='utf-8', newline='\n') as handle:
                handle.write(text)
        hook = self.fake + HOOK
        log = self.calls
        self.stub('configctl', 'echo "configctl $* hook=$([ -f %s ] && echo yes || echo no)" >> %s\n'
                               'if [ "$*" = "clientless apply" ]; then cat %s; else echo OK; fi' % (hook, log, self.apply))
        self.stub('service', 'echo "service $*" >> %s' % log)
        # pkg: os-caddy installed while %s/os-caddy is there; installable while %s/repo is - and once
        # installed, its version marker laid down, as os-caddy's package lays it down
        self.stub('pkg', 'echo "pkg $*" >> %s\ncase "$*" in\n"info -e os-caddy") [ -f %s/os-caddy ] ;;\n'
                         '"install -y os-caddy") [ -f %s/repo ] && touch %s/os-caddy && mkdir -p %s && touch %s ;;\n'
                         '*) exit 1 ;;\nesac'
                  % (log, self.pkg, self.pkg, self.pkg, os.path.dirname(self.fake + CADDY), self.fake + CADDY))
        self.stub('mktemp', 'if [ "$1" = -d ] && [ "$2" = -t ]; then exec /usr/bin/env mktemp -d '
                            '"${TMPDIR:-/tmp}/$3.XXXXXX"; fi\nexec /usr/bin/env mktemp "$@"', real='mktemp')
        self.stub('install', 'a=""\nwhile [ $# -gt 0 ]; do case "$1" in -o|-g) shift 2 ;; *) a="$a \'$1\'"; shift ;; '
                             'esac; done\neval exec /usr/bin/env install $a', real='install')
        os.makedirs(self.fake + '/bin')
        self.write(self.fake + '/bin/pkill', '#!/bin/sh\necho "pkill $*" >> %s\nexit 1\n' % log, 0o755)
        self.write(self.fake + '/usr/sbin/daemon', '#!/bin/sh\necho "daemon $*" >> %s\n' % log, 0o755)
        self.write(self.fake + '/etc/rc.subr', RC_SUBR)
        os.makedirs(self.fake + '/conf')
        os.makedirs(self.fake + '/var/run')
        self.config(OFF)
        self.applied(UNCHANGED)
        self.caddy(True)

    def config(self, text):
        self.write(self.fake + '/conf/config.xml', text)

    def applied(self, text):
        self.write(self.apply, text + '\n')

    def caddy(self, installed, installable=True, devel=False):
        """os-caddy installed or not, installable or not; or os-caddy-devel installed - pkg knows no
        os-caddy then, and the version marker is there all the same."""
        for name, on in (('os-caddy', installed), ('repo', installable)):
            path = os.path.join(self.pkg, name)
            if on:
                open(path, 'w').close()
            elif os.path.exists(path):
                os.remove(path)
        if installed or devel:
            self.write(self.fake + CADDY, '{}')
        elif os.path.exists(self.fake + CADDY):
            os.remove(self.fake + CADDY)

    def stub(self, name, body, real=None):
        path = os.path.join(self.bin, name)
        if real:
            # the stand-in must not find itself: the real one is looked for past this directory
            body = body.replace('/usr/bin/env %s' % real, shutil.which(real, path=os.defpath) or '/usr/bin/' + real)
        self.write(path, '#!/bin/sh\n' + body + '\n', 0o755)

    @staticmethod
    def write(path, text, mode=0o644):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
        os.chmod(path, mode)

    def run(self, script, *args, env=None):
        return self.sh(os.path.join(self.repo, script), *args, env=env)

    def sh(self, path, *args, env=None):
        environ = dict(os.environ, PATH=self.bin + os.pathsep + os.environ.get('PATH', ''),
                       TMPDIR=os.path.dirname(self.fake), PYTHONDONTWRITEBYTECODE='1')
        environ.update(env or {})
        done = subprocess.run(['sh', path] + list(args), env=environ, capture_output=True, text=True, timeout=300)
        return done.returncode, done.stdout + done.stderr

    def called(self, prefix=''):
        try:
            return [c for c in open(self.calls, encoding='utf-8').read().splitlines() if c.startswith(prefix)]
        except OSError:
            return []

    def forget(self):
        if os.path.exists(self.calls):
            os.remove(self.calls)

    def plugin_files(self):
        """Every file and directory under the root that the plugin has a hand in."""
        out = []
        for base, dirs, files in os.walk(self.fake):
            for name in files + dirs:
                path = os.path.join(base, name)[len(self.fake):]
                if 'clientless' in path.lower():
                    out.append(path)
        return sorted(out)

    def mode(self, path):
        return stat.S_IMODE(os.stat(self.fake + path).st_mode)

    def read(self, path):
        try:
            return open(self.fake + path, encoding='utf-8').read()
        except OSError:
            return None

    def there(self, paths):
        return [p for p in paths if os.path.exists(self.fake + p)]

    def python3(self):
        """/usr/local/bin/python3 of the root: the test's own python3."""
        self.write(self.fake + '/usr/local/bin/python3', '#!/bin/sh\nexec %s "$@"\n' % sys.executable, 0o755)


def source_files():
    out = []
    for base, _, files in os.walk(os.path.join(ROOT, 'src')):
        for name in files:
            if name.endswith('.pyc') or '__pycache__' in base:
                continue
            out.append(LOCAL + os.path.join(base, name)[len(os.path.join(ROOT, 'src')):].replace(os.sep, '/'))
    return sorted(out)


with tempfile.TemporaryDirectory() as tmp:
    box = Box(tmp)
    menu_own = open(os.path.join(ROOT, 'src/opnsense/scripts/clientless/menu/own.xml'), encoding='utf-8').read()
    menu_xgs = open(os.path.join(ROOT, 'src/opnsense/scripts/clientless/menu/xgs.xml'), encoding='utf-8').read()
    place = 'src/opnsense/scripts/clientless/place-menu.sh'

    # place-menu.sh: XGS where os-xgs-npu's menu is, VPN where it is not
    for cache in CACHES:
        box.write(box.fake + cache, 'cached')
    rc, out = box.run(place)
    check('place-menu.sh without os-xgs-npu: own, the VPN menu file', (rc, out.strip(), box.read(MENU), '<VPN>' in menu_own),
          (0, 'own', menu_own, True))
    check('place-menu.sh: the menu caches cleared', box.there(CACHES[::2]), [])
    box.write(box.fake + XGS, '<menu/>')
    rc, out = box.run(place)
    check('place-menu.sh with os-xgs-npu: xgs, the XGS menu file, order 72', (rc, out.strip(), box.read(MENU),
          'order="72"' in menu_xgs), (0, 'xgs', menu_xgs, True))
    os.remove(box.fake + XGS)
    shutil.rmtree(box.fake + LOCAL)
    box.caddy(True)

    # install.sh: nothing copied when a file of the tree has a syntax error
    for broken, bad in (('src/opnsense/mvc/app/library/OPNsense/Auth/Services/Clientless.php',
                         lambda t: t.replace('class Clientless implements', 'class Clientless { implements', 1)),
                        ('src/opnsense/scripts/clientless/bridge.py', lambda t: t + '\ndef broken(:\n')):
        path = os.path.join(box.repo, broken)
        kept = open(path, encoding='utf-8').read()
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(bad(kept))
        rc, out = box.run('install/install.sh')
        check('install.sh, %s with a syntax error: stopped, nothing copied, nothing asked' % os.path.basename(broken),
              (rc != 0, box.plugin_files(), box.called()), (True, [], []))
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(kept)

    # install.sh, a fresh install, os-caddy there: off by default
    for path in CACHES + COMPILED + [OTHER]:
        box.write(box.fake + path, 'cached')
    box.write(os.path.join(box.repo, '.source-commit'), COMMIT + ' 2026-11-20T00:00:00+00:00\n')
    box.forget()
    rc, out = box.run('install/install.sh')
    check('install.sh: done, where the page is, and that it is off', (rc, out.strip().splitlines()[-1:]),
          (0, ['Clientless Access installed: VPN > Clientless Access (off until it is turned on in Settings)']))
    laid = [f for f in box.plugin_files() if f.startswith(LOCAL) and not f.startswith(SHARE) and f != MENU
            and os.path.isfile(box.fake + f)]
    check('install.sh: every file of src/ laid down, and nothing else', laid, source_files())
    check('install.sh: the menu file placed, the caches cleared', (box.read(MENU), box.there(CACHES)), (menu_own, []))
    check('install.sh: the page as PHP compiled it thrown away, no other page\'s', box.there(COMPILED + [OTHER]), [OTHER])
    check('install.sh, os-caddy there - its version marker - pkg not asked', box.called('pkg'), [])
    check('install.sh, off: configd restarted, the site\'s Apply, no reload of os-caddy as nothing changed, the bridge stopped',
          box.called('service') + box.called('configctl'),
          ['service configd restart', 'configctl clientless apply hook=yes', 'configctl clientless stop hook=yes'])
    check('install.sh: the modes', [box.mode(p) for p in (
        '/usr/local/opnsense/scripts/clientless/bridge.py', '/usr/local/opnsense/scripts/clientless/caddysite.py',
        '/usr/local/opnsense/scripts/clientless/settings.py', '/usr/local/opnsense/scripts/clientless/status.py',
        '/usr/local/opnsense/scripts/clientless/self-update.py', '/usr/local/opnsense/scripts/clientless/authcheck.php',
        '/usr/local/opnsense/scripts/clientless/place-menu.sh', RC, HOOK, AUTH,
        '/usr/local/opnsense/service/conf/actions.d/actions_clientless.conf',
        '/usr/local/opnsense/scripts/clientless/i18n/ui/source.json', '/usr/local/opnsense/scripts/clientless/menu/own.xml',
        '/usr/local/opnsense/scripts/clientless/release-keys/xgs-release-key-13ed7f86.pub')],
        [0o755] * 8 + [0o644] * 6)
    check('install.sh: the state directory, 0750; the socket\'s left to the rc script', (box.mode(STATE), box.there([RUN])),
          (0o750, []))
    check('install.sh: the commit recorded for the self-update',
          '"commit": "%s"' % COMMIT in (box.read(SHARE + '/installed.json') or ''), True)

    # install.sh again: on, the site changed, os-xgs-npu there
    box.config(ON)
    box.applied(WRITTEN)
    box.write(box.fake + XGS, '<menu/>')
    box.forget()
    rc, out = box.run('install/install.sh')
    check('install.sh, on: XGS > Clientless Access, on', (rc, out.strip().splitlines()[-1:], box.read(MENU)),
          (0, ['Clientless Access installed: XGS > Clientless Access (on)'], menu_xgs))
    check('install.sh, on, the site changed: the site, os-caddy\'s own reload, the bridge started again on the code just copied',
          box.called('configctl'), ['configctl clientless apply hook=yes', 'configctl caddy reload hook=yes',
                                    'configctl clientless restart hook=yes'])

    # install.sh without os-caddy: installed from OPNsense's repository and marked; or said when it cannot be
    box.caddy(False)
    box.forget()
    rc, out = box.run('install/install.sh')
    check('install.sh, os-caddy not there: installed by pkg, marked, said', (rc, box.called('pkg'),
          box.read(SHARE + '/caddy-installed'), 'os-caddy installed from OPNsense\'s repository' in out),
          (0, ['pkg install -y os-caddy'], 'installed by install/install.sh\n', True))
    os.remove(box.fake + SHARE + '/caddy-installed')
    box.caddy(False, devel=True)
    box.forget()
    rc, out = box.run('install/install.sh')
    check('install.sh, os-caddy-devel there - pkg knows no os-caddy, its version marker is there: os-caddy not installed over it',
          (rc, box.called('pkg'), box.there([SHARE + '/caddy-installed'])), (0, [], []))
    box.caddy(False, installable=False)
    rc, out = box.run('install/install.sh')
    check('install.sh, os-caddy not installable: said, the plugin installed all the same, nothing marked',
          (rc, 'could not be installed (pkg install os-caddy)' in out, box.there([SHARE + '/caddy-installed'])), (0, True, []))
    box.write(box.fake + SHARE + '/caddy-installed', 'installed by install/install.sh\n')
    rc, out = box.run('install/install.sh')
    check('install.sh, a mark left where os-caddy has gone since, os-caddy not installable: the mark taken away',
          (rc, box.there([SHARE + '/caddy-installed'])), (0, []))
    box.caddy(True)
    box.write(box.fake + SHARE + '/caddy-installed', 'installed by install/install.sh\n')
    box.forget()
    rc, out = box.run('install/install.sh')
    check('install.sh, os-caddy there and marked from before: the mark kept as it was, pkg not asked',
          (rc, box.called('pkg'), box.read(SHARE + '/caddy-installed')), (0, [], 'installed by install/install.sh\n'))
    os.remove(box.fake + SHARE + '/caddy-installed')

    # the rc script, as installed
    run_dir = box.fake + '/var/run'
    box.forget()
    rc, out = box.sh(box.fake + RC, 'onestart')
    check('rc.d/clientless onestart: the bridge under daemon(8), started again 10 s after it ends, as the service',
          (rc, box.called()), (0, ['daemon -f -R 10 -t clientless -P %s/clientless.daemon.pid -p %s/clientless.pid '
                                   '%s/usr/local/opnsense/scripts/clientless/bridge.py run --service' % (run_dir, run_dir, box.fake)]))
    check('rc.d/clientless onestart: its state directory made, 0750, and the socket\'s, 0700 - root\'s alone until the bridge '
          'opens it to the user os-caddy runs Caddy as', (box.mode(STATE), box.mode(RUN)), (0o750, 0o700))
    rc, out = box.sh(box.fake + RC, 'onestop')
    check('rc.d/clientless onestop, nothing running: said', (rc, out.strip()), (0, 'clientless is not running.'))
    # daemon(8) supervising the bridge, as ps shows it
    daemon = subprocess.Popen(['daemon: clientless[1]', '60'], executable=shutil.which('sleep'))
    threading.Thread(target=daemon.wait, daemon=True).start()
    box.write(run_dir + '/clientless.daemon.pid', str(daemon.pid))
    box.forget()
    rc, out = box.sh(box.fake + RC, 'onestart')
    check('rc.d/clientless onestart, the bridge running: said, and no second one started', (rc, out.strip(), box.called()),
          (0, 'clientless is already running as pid %d.' % daemon.pid, []))
    box.write(box.fake + RUN + '/bridge.sock', '')
    rc, out = box.sh(box.fake + RC, 'onestop')
    check('rc.d/clientless onestop, the bridge running: stopped, its pidfiles and socket taken away',
          (rc, out.strip(), daemon.poll() is not None, os.path.exists(run_dir + '/clientless.daemon.pid'),
           box.there([RUN + '/bridge.sock'])), (0, 'Stopping clientless.', True, False, []))
    # Settings' Apply: nothing running - the bridge started; the bridge running - a SIGHUP to it, no other
    box.forget()
    rc, out = box.sh(box.fake + RC, 'onereload')
    check('rc.d/clientless onereload, nothing running: the bridge started under daemon(8)',
          (rc, box.called()), (0, ['daemon -f -R 10 -t clientless -P %s/clientless.daemon.pid -p %s/clientless.pid '
                                   '%s/usr/local/opnsense/scripts/clientless/bridge.py run --service' % (run_dir, run_dir, box.fake)]))
    bridge_args = ['%s/usr/local/opnsense/scripts/clientless/bridge.py run --service' % box.fake, '60']
    running = subprocess.Popen(bridge_args, executable=shutil.which('sleep'))
    box.write(run_dir + '/clientless.pid', str(running.pid))
    box.forget()
    rc, out = box.sh(box.fake + RC, 'onereload')
    try:
        ended = running.wait(timeout=10)
    except subprocess.TimeoutExpired:
        running.kill()
        ended = None
    check('rc.d/clientless onereload, the bridge running: a SIGHUP to the bridge itself, nothing started',
          (rc, out.strip(), ended, box.called()), (0, 'Reloading clientless.', -signal.SIGHUP, []))
    os.remove(run_dir + '/clientless.pid')
    box.write(run_dir + '/clientless.pid', '1')
    rc, out = box.sh(box.fake + RC, 'onestatus')
    check('rc.d/clientless status: a pidfile naming a process that is not the bridge is not believed',
          (rc, out.strip()), (1, 'clientless is not running.'))
    rc_text = open(os.path.join(ROOT, 'src/etc/rc.d/clientless'), encoding='utf-8').read()
    hook_text = open(os.path.join(ROOT, 'src/etc/inc/plugins.inc.d/clientless.inc'), encoding='utf-8').read()
    status_text = open(os.path.join(ROOT, 'src/opnsense/scripts/clientless/status.py'), encoding='utf-8').read()
    settings_text = open(os.path.join(ROOT, 'src/opnsense/scripts/clientless/settings.py'), encoding='utf-8').read()
    check('the bridge\'s pidfile one name in the rc script, the service list and the page\'s status',
          [('/var/run/clientless.pid' in t) for t in (rc_text, hook_text, status_text)], [True, True, True])
    check('the socket\'s directory one name in the rc script and settings.py',
          ['/var/run/os-clientless' in t for t in (rc_text, settings_text)], [True, True])

    # uninstall.sh: the bridge stopped first, then the site and os-caddy's reload, then the files
    os.remove(box.fake + XGS)
    box.write(box.fake + RC, '#!/bin/sh\necho "rc.d clientless $* hook=$([ -f %s ] && echo yes || echo no)" >> %s\n'
              % (box.fake + HOOK, box.calls), 0o755)
    for path in COMPILED + [OTHER]:
        box.write(box.fake + path, 'cached')
    box.write(box.fake + STATE + '/status.json', '{}')
    box.write(box.fake + RUN + '/bridge.sock', '')
    box.write(run_dir + '/clientless.pid', '12345')
    box.write(run_dir + '/clientless.daemon.pid', '12344')
    for path in [SITE] + CERTS:
        box.write(box.fake + path, 'site')
    box.write(box.fake + '/usr/local/etc/caddy/caddy.d/other.conf', 'the owner\'s own')
    box.write(box.fake + CADDY_ACTIONS, '[reload]\n')
    box.write(box.fake + CADDY, '{}')
    os.makedirs(box.fake + '/usr/local/opnsense/scripts/clientless/__pycache__', exist_ok=True)
    box.forget()
    rc, out = box.run('install/uninstall.sh')
    calls = box.called()
    check('uninstall.sh: a self-check still running stopped (the self-check kit\'s block)',
          [c for c in calls if '/selfcheck' in c], ['pkill -f %s/usr/local/opnsense/scripts/[c]lientless/selfcheck' % box.fake])
    calls = [c for c in calls if '/selfcheck' not in c]
    check('uninstall.sh: the bridge stopped first, while the hook is there, then what the rc script did not find',
          calls[:3], ['rc.d clientless onestop hook=yes', 'pkill -f daemon: [c]lientless\\[',
                      'pkill -f %s/usr/local/opnsense/scripts/[c]lientless/' % box.fake])
    check('uninstall.sh: then the site taken away and os-caddy\'s own reload, once the hook that would write it again is gone',
          calls[3:4], ['configctl caddy reload hook=no'])
    check('uninstall.sh: nothing of the plugin left - files, the authentication service, menu, state, socket, pidfiles, '
          'the site and its certificate, compiled page', box.plugin_files(), [])
    check('uninstall.sh: os-caddy, its other sites and another page as PHP compiled it left',
          box.there([CADDY, CADDY_ACTIONS, '/usr/local/etc/caddy/caddy.d/other.conf', OTHER]),
          [CADDY, CADDY_ACTIONS, '/usr/local/etc/caddy/caddy.d/other.conf', OTHER])
    check('uninstall.sh: then configd, without the hook', calls[4:], ['service configd restart'])
    check('uninstall.sh: said', (rc, out.strip().splitlines()[-1]),
          (0, 'Clientless Access removed; its settings stay in config.xml, and os-caddy stays installed'))
    box.forget()
    rc, out = box.run('install/uninstall.sh')
    check('uninstall.sh again, nothing there: ends 0, os-caddy not reloaded', (rc, box.called('configctl')), (0, []))
    said_caddy = ('Clientless Access removed; its settings stay in config.xml, and os-caddy stays installed (install/install.sh '
                  'installed it: System: Firmware: Plugins removes it where nothing else needs it)')
    box.write(box.fake + SHARE + '/caddy-installed', 'installed by install/install.sh\n')
    for name in ('installed.json', 'update.json', 'update.log', 'releases-from', 'clientless-update.x/tree/README.md'):
        box.write(box.fake + SHARE + '/' + name, 'x')
    rc, out = box.run('install/uninstall.sh')
    check('uninstall.sh where install.sh installed os-caddy and it stays: said in its last line, its record alone kept',
          (rc, out.strip().splitlines()[-1], box.plugin_files(), box.read(SHARE + '/caddy-installed')),
          (0, said_caddy, [SHARE, SHARE + '/caddy-installed'], 'installed by install/install.sh\n'))
    box.forget()
    rc, out = box.run('install/install.sh')
    check('install.sh over that os-caddy: the record found and kept, pkg not asked',
          (rc, box.called('pkg'), box.read(SHARE + '/caddy-installed')), (0, [], 'installed by install/install.sh\n'))
    rc, out = box.run('install/uninstall.sh')
    check('uninstall.sh after it: said again, the record kept',
          (rc, out.strip().splitlines()[-1], box.plugin_files()), (0, said_caddy, [SHARE, SHARE + '/caddy-installed']))
    box.caddy(False)
    rc, out = box.run('install/uninstall.sh')
    check('uninstall.sh with os-caddy gone since: the record gone with the rest, os-caddy not said to stay',
          (rc, out.strip().splitlines()[-1], box.plugin_files()),
          (0, 'Clientless Access removed; its settings stay in config.xml', []))
    box.caddy(True)

    # the package: refused without os-caddy; pkg lays down the files of src/; post-install does the Apply;
    # the old package's scripts do nothing in an upgrade; a removal: the bridge stopped and the site taken
    # away, then post-deinstall leaves nothing
    os.remove(box.fake + CADDY)
    rc, out = box.run('pkg/pre-install.sh')
    check('pre-install.sh without os-caddy: refused, said', (rc, out.strip()),
          (1, 'os-clientless needs os-caddy: install os-caddy in System: Firmware: Plugins first.'))
    box.write(box.fake + CADDY, '{}')
    rc, out = box.run('pkg/pre-install.sh')
    check('pre-install.sh with os-caddy: on', (rc, out), (0, ''))
    shutil.copytree(os.path.join(box.repo, 'src'), box.fake + LOCAL, dirs_exist_ok=True)
    for path in source_files():
        os.chmod(box.fake + path, 0o755 if open(box.fake + path, 'rb').read(2) == b'#!' else 0o644)
    box.write(box.fake + '/usr/local/sbin/configctl', '#!/bin/sh\nexec configctl "$@"\n', 0o755)
    box.write(box.fake + '/usr/local/etc/rc.d/configd', '#!/bin/sh\nservice configd "$@"\n', 0o755)
    box.python3()
    box.config(OFF)
    box.applied(UNCHANGED)
    for path in COMPILED:
        box.write(box.fake + path, 'cached')
    box.forget()
    rc, out = box.run('pkg/post-install.sh')
    check('post-install.sh: the menu placed, said, off', (rc, box.read(MENU) == menu_own, out.strip().splitlines()[-1]),
          (0, True, 'Clientless Access installed: the page is at VPN > Clientless Access (off until it is turned on in Settings)'))
    check('post-install.sh, off: configd, then the site\'s Apply and the bridge stopped; the compiled page thrown away; '
          'the state directory, the socket\'s left to the rc script',
          (box.called('service') + box.called('configctl'), box.there(COMPILED), box.mode(STATE), box.there([RUN])),
          (['service configd restart', 'configctl clientless apply hook=yes', 'configctl clientless stop hook=yes'], [], 0o750, []))
    box.config(ON)
    box.applied(WRITTEN)
    box.forget()
    rc, out = box.run('pkg/post-install.sh')
    check('post-install.sh, on (an upgrade): the site, os-caddy reloaded, the bridge started again on the new code',
          box.called('configctl'), ['configctl clientless apply hook=yes', 'configctl caddy reload hook=yes',
                                    'configctl clientless restart hook=yes'])
    box.write(box.fake + RC, '#!/bin/sh\necho "rc.d clientless $*" >> %s\n' % box.calls, 0o755)
    for path in [SITE] + CERTS:
        box.write(box.fake + path, 'site')
    box.forget()
    rc, out = box.run('pkg/pre-deinstall.sh', env={'PKG_UPGRADE': 'true'})
    check('pre-deinstall.sh in an upgrade: nothing done, the site kept', (rc, box.called(), box.there([SITE])), (0, [], [SITE]))
    rc, out = box.run('pkg/pre-deinstall.sh', env={'PKG_UPGRADE': ''})
    check('pre-deinstall.sh in a removal: the bridge stopped, and what the rc script did not find; the site taken away, '
          'os-caddy\'s reload left to post-deinstall, the hook being still there',
          (box.called(), box.there([SITE] + CERTS), box.there([STATE + '/caddy-reload'])),
          (['rc.d clientless onestop', 'pkill -f daemon: [c]lientless\\[',
            'pkill -f %s/usr/local/opnsense/scripts/[c]lientless/' % box.fake], [], [STATE + '/caddy-reload']))
    box.write(box.fake + STATE + '/status.json', '{}')
    box.forget()
    rc, out = box.run('pkg/post-deinstall.sh', env={'PKG_UPGRADE': 'true'})
    check('post-deinstall.sh in an upgrade: nothing done', (rc, box.called(), box.there([MENU, STATE + '/status.json'])),
          (0, [], [MENU, STATE + '/status.json']))
    os.makedirs(box.fake + '/usr/local/opnsense/scripts/clientless/__pycache__', exist_ok=True)
    box.write(box.fake + '/usr/local/opnsense/scripts/clientless/__pycache__/bridge.cpython-313.pyc', 'x')
    box.write(box.fake + SHARE + '/update.json', '{}')
    box.write(box.fake + RUN + '/bridge.sock', '')
    box.write(run_dir + '/clientless.pid', '12345')
    for path in COMPILED:
        box.write(box.fake + path, 'cached')
    for path in source_files():
        os.remove(box.fake + path)
    box.forget()
    rc, out = box.run('pkg/post-deinstall.sh', env={'PKG_UPGRADE': ''})
    # pkg removes the directories of the files it laid down after post-deinstall, each once empty: one the
    # script removed first is a "pkg: unlinkat(...): No such file or directory" line in pkg's output
    owned = sorted({os.path.dirname(path) for path in source_files()}, key=len, reverse=True)
    check('post-deinstall.sh: every directory of the package\'s files left for pkg to remove',
          [d for d in owned if not os.path.isdir(box.fake + d)], [])
    for d in owned:
        while d.startswith(LOCAL + '/') and os.path.isdir(box.fake + d) and not os.listdir(box.fake + d):
            os.rmdir(box.fake + d)
            d = os.path.dirname(d)
    check('post-deinstall.sh, then pkg\'s directories: nothing of the plugin left - the menu file, Python\'s caches, '
          'the state, the socket, the self-update\'s files, the pidfile, the compiled page', box.plugin_files(), [])
    check('post-deinstall.sh: configd told, os-caddy reloaded with the hook gone, said, os-caddy kept',
          (box.called(), out.strip().splitlines()[-1], box.there([CADDY])),
          (['service configd restart', 'configctl caddy reload hook=no'],
           'Clientless Access removed; its settings stay in config.xml, and os-caddy stays installed', [CADDY]))
    box.forget()
    rc, out = box.run('pkg/post-deinstall.sh', env={'PKG_UPGRADE': ''})
    check('post-deinstall.sh with no site taken away: os-caddy not reloaded', box.called(), ['service configd restart'])
    # the record of an install from a checkout before the package, which installed os-caddy
    box.write(box.fake + SHARE + '/caddy-installed', 'installed by install/install.sh\n')
    for name in ('installed.json', 'update.json', 'update.log', 'releases-from', 'clientless-update.x/tree/README.md'):
        box.write(box.fake + SHARE + '/' + name, 'x')
    rc, out = box.run('pkg/post-deinstall.sh', env={'PKG_UPGRADE': ''})
    check('post-deinstall.sh where install.sh installed os-caddy and it stays: said in its last line, its record alone kept',
          (rc, out.strip().splitlines()[-1], box.plugin_files(), box.read(SHARE + '/caddy-installed')),
          (0, said_caddy, [SHARE, SHARE + '/caddy-installed'], 'installed by install/install.sh\n'))
    box.write(box.fake + SHARE + '/update.json', '{}')
    box.caddy(False)
    rc, out = box.run('pkg/post-deinstall.sh', env={'PKG_UPGRADE': ''})
    check('post-deinstall.sh with os-caddy gone since: the record gone with the rest, os-caddy not said to stay',
          (rc, out.strip().splitlines()[-1], box.plugin_files()),
          (0, 'Clientless Access removed; its settings stay in config.xml', []))
    box.caddy(True)

    # every configd action the scripts and the page's API ask for is in the plugin's actions file, or os-caddy's
    actions = open(os.path.join(ROOT, 'src/opnsense/service/conf/actions.d/actions_clientless.conf'), encoding='utf-8').read()
    asked = set()
    for name in ('install/install.sh', 'install/uninstall.sh', 'pkg/post-install.sh', 'pkg/pre-deinstall.sh',
                 'pkg/post-deinstall.sh', 'src/etc/inc/plugins.inc.d/clientless.inc',
                 'src/opnsense/mvc/app/controllers/OPNsense/Clientless/Api/ServiceController.php'):
        text = open(os.path.join(ROOT, name), encoding='utf-8').read()
        asked |= set(re.findall(r"(?:configctl|configd_run\(|configdRun\()\s*'?clientless (\w+)", text))
        asked |= set(re.findall(r"'clientless (\w+)'", text))
        # the page's API asks through its json(), which puts 'clientless ' before the action
        asked |= set(re.findall(r"\$this->json\('(\w+)'\)", text))
    check('every configd action asked for is there', sorted(a for a in asked if '[%s]' % a not in actions), [])
    check('and the ones asked for', sorted(asked), ['apply', 'reload', 'restart', 'start', 'status', 'stop'])

print('%d of %d checks failed' % (failures, checks) if failures else '%d checks passed' % checks)
sys.exit(1 if failures else 0)
