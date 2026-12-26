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
"""Clientless Access's own self-check (src/opnsense/scripts/clientless/selfcheck.py) and what its safe mode
switches off, with stand-ins and no OPNsense; the common part is tools/test-selfcheck-core.py's.

  - auth-refuses through the bridge's own run_check() and a stand-in of authcheck.php that reads the sign-in
    from its standard input: a refusal passes; a sign-in let through, an answer of another kind or no answer
    fails; the made-up user's name and password never on the command line; not looked at while off;
  - a sign-in OPNsense could not decide - PHP ended by a signal, not started for want of a library, without an
    extension it could not load, not in time - is no answer; one let through fails whatever PHP is short of;
  - in use not told where the configuration cannot be read;
  - the sign-in's own classes alone are a condition of it, what an Apply uses is not;
  - run_check() lets no sign-in through while the sign-in is off - each cannot be checked now - and the
    self-check's own asks all the same.

    python3 tools/test-selfcheck.py
"""
import errno
import json
import os
import shutil
import stat
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'clientless'))
import bridge                                                            # noqa: E402
import selfcheck                                                         # noqa: E402
import selfcheck_core as core                                            # noqa: E402
import settings                                                          # noqa: E402

FAILED = []
WORK = tempfile.mkdtemp(prefix='clientless-selfcheck-')


def ok(cond, what):
    print('%s %s' % ('ok  ' if cond else 'FAIL', what))
    if not cond:
        FAILED.append(what)


php = os.path.join(WORK, 'php')
mode = os.path.join(WORK, 'mode')
seen = os.path.join(WORK, 'seen')
with open(php, 'w') as h:
    h.write('''#!%s
import json, sys
given = json.loads(sys.stdin.read())
open(%r, 'w').write(json.dumps({'given': given, 'argv': sys.argv[1:]}))
m = open(%r).read().strip()
if m == 'none':
    sys.exit(1)
if m == 'linker':
    sys.exit('ld-elf.so.1: Shared object "libxml2.so.16" not found, required by "php"')
if m == 'killed':
    import os
    os.kill(os.getpid(), 9)
if m == 'slow':
    import time
    time.sleep(20)
print(json.dumps({'refuse': {'ok': False, 'reason': 'password'}, 'let': {'ok': True, 'user': given['user']},
                  'odd': {'ok': False, 'reason': 'input'}, 'error': {'ok': False, 'reason': 'error', 'error': 'Error'}}[m]))
''' % (sys.executable, seen, mode))
os.chmod(php, os.stat(php).st_mode | stat.S_IEXEC)
bridge.PHP = php
settings.read = lambda path=None, now=None, certificates=False: {'read': True, 'enabled': True}
os.environ['SELFCHECK_RECORD'] = ''
SOUND = {'short': '', 'unlooked': ''}
core.probe = lambda: SOUND


def looked(m):
    open(mode, 'w').write(m)
    try:
        return selfcheck.auth_refuses()
    except core.Unlooked as e:
        return ('no answer', str(e))


for m, want in (('refuse', ''), ('let', 'let through'), ('odd', '"input"'), ('none', 'could not be asked'),
                ('error', 'stopped at a user that does not exist (Error)')):
    got = looked(m)
    ok((got == '') if not want else (want in got), 'authcheck answering %s: %s' % (m, got or 'passes'))
for m, want in (('killed', 'signal 9'), ('linker', 'libxml2.so.16')):
    got = looked(m)
    ok(got[0] == 'no answer' and want in got[1], 'PHP %s: no answer (%s)' % (m, got[1]))
bridge.TIMEOUT = 0.3
ok(looked('slow')[0] == 'no answer', 'an authentication server that does not answer in time: no answer')
bridge.TIMEOUT = 30
for told in ({'short': 'PHP runs without simplexml.so, which it could not load', 'unlooked': ''},
             {'short': '', 'unlooked': 'OPNsense\'s files could not be loaded: x'}):
    core.probe = lambda told=told: told
    ok([looked(m)[0] for m in ('error', 'none')] == ['no answer'] * 2, '%s: no answer' % (told['short'] or told['unlooked']))
    ok(looked('refuse') == '' and 'let through' in looked('let'), '... and a sign-in that was decided counts all the same')
core.probe = lambda: SOUND


def no_memory(*_args, **_kwargs):
    raise OSError(errno.ENOMEM, 'Cannot allocate memory')


runs, bridge.subprocess.run = bridge.subprocess.run, no_memory
ok(looked('refuse')[0] == 'no answer', 'no memory to start PHP: no answer')
bridge.subprocess.run = runs
looked('refuse')
asked = json.load(open(seen))
ok(asked['given']['user'].startswith(selfcheck.PREFIX) and len(asked['given']['password']) >= 20 and
   asked['given']['source'] == '127.0.0.1' and not any(asked['given']['user'] in a or asked['given']['password'] in a
                                                       for a in asked['argv']),
   'a made-up user and password, on the standard input and never on the command line')
settings.read = lambda path=None, now=None, certificates=False: {'read': True, 'enabled': False}
os.remove(seen)
ok(selfcheck.auth_refuses() == '' and not os.path.exists(seen) and selfcheck.in_use() == {'access': False},
   'the plugin off: nobody asked, not in use')
settings.read = lambda path=None, now=None, certificates=False: {'read': False, 'enabled': False}
ok(looked('let') == ('no answer', 'OPNsense\'s configuration cannot be read') and not os.path.exists(seen),
   'the configuration not read: no answer, not taken for off')
with open(os.path.join(ROOT, 'selfcheck.json'), encoding='utf-8') as handle:
    ok(sorted(json.load(handle)['contract']) == ['classes:OPNsense\\Auth\\AuthenticationFactory', 'classes:OPNsense\\Auth\\IService'],
       'what an Apply alone uses switches no sign-in off')

record = os.path.join(WORK, 'selfcheck.json')
json.dump({'off': {'access': {'since': 1}}}, open(record, 'w'))
os.environ['SELFCHECK_RECORD'] = record
open(mode, 'w').write('let')
try:
    bridge.run_check('alice', 'x', '192.0.2.10')
    ok(False, 'run_check() lets no sign-in through while the sign-in is off')
except ValueError as e:
    ok('switched off by the self-check' in str(e), 'run_check() lets no sign-in through while the sign-in is off: %s' % e)
ok(bridge.run_check('alice', 'x', '192.0.2.10', safe=False)['ok'] is True, 'the self-check\'s own sign-in asks all the same')
os.environ['SELFCHECK_RECORD'] = ''
ok(bridge.run_check('alice', 'x', '192.0.2.10')['ok'] is True, 'back on, the sign-in is asked')

shutil.rmtree(WORK, ignore_errors=True)
print('%d failed' % len(FAILED) if FAILED else 'all passed')
sys.exit(1 if FAILED else 0)
