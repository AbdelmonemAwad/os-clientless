#!/usr/local/bin/python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). These lines bind every
# copy of this file and every work made from it or from any part of it, whole or in excerpt: a port,
# a translation into any human or programming language, a rewording, a restructuring or a rewrite,
# and anything an automated system - a machine-learning model, a code or text generator - produces
# with this file or any part of it as its input. Each such work keeps these lines and the
# BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
# rewording these lines, or presenting such a work without them, infringes the author's copyright.
"""Clientless Access's self-check: what is its own. The common part - when it runs, the contract read on this
firewall, the safe mode, the record - is selfcheck_core.py, written here by os-xgs-npu's
tools/selfcheck/generate.py from selfcheck.json (os-xgs-npu's docs/selfcheck.md).

    selfcheck.py [--after boot|update|install|recheck] [--wait] [--status]

THE PART. "access": the sign-in the bridge asks before each new session reaches the Guacamole server -
authcheck.php, OPNsense's own AuthenticationFactory through the plugin's service, its servers and its group.
An OPNsense whose sign-in no longer refused what it should would let anyone through to the owner's desktops.
Off, the bridge lets no sign-in through: each is answered that it cannot be checked now (bridge.run_check()),
and nobody reaches the Guacamole server through the plugin until a check passes. Only what the sign-in in place rests
on switches it off; what an Apply alone uses - os-caddy's configd actions - is a warning.

ITS CHECKS, beside the common one (opnsense-access):
  auth-refuses   a sign-in of a user that does not exist, with a password made up for it, through the bridge's
                 own run_check() - refused, as OPNsense's sign-in must. It is a refused sign-in in the audit
                 log, under its made-up name, at each check while the plugin is on. One OPNsense could not
                 decide - an authentication server that did not answer in time, PHP ended by the kernel, a
                 library or an extension of PHP's away - lets nobody in either, the bridge answering each that
                 it cannot be checked now: no answer of the check's, and nothing is switched.

Never fails its caller: prints one JSON object and exits 0 (selfcheck_core.main()).
"""
import os
import secrets
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import selfcheck_core as core                                            # noqa: E402

bridge = core.own('bridge')
settings = core.own('settings')

PREFIX = 'selfcheck-nobody-'


def short_of(done=None):
    """What PHP was short of where the sign-in could not be decided, '' where nothing is known to be: ended by a
    signal, not started for want of a library, an extension of its own it cannot load, or OPNsense's own files not
    to be loaded."""
    if done is not None:
        if done.returncode < 0:
            return 'PHP was ended by signal %d' % -done.returncode
        refused = core.NOT_STARTED.search(done.stderr or '')
        if refused:
            return refused.group(0)
    told = core.probe()
    return told.get('short') or told.get('unlooked') or ''


def undecided(why, done=None):
    """The reason a sign-in that could not be decided fails, or no answer where PHP was short of something."""
    short = short_of(done)
    if short:
        raise core.Unlooked('%s: %s' % (why, short))
    return why


@core.check('auth-refuses', 'access')
def auth_refuses():
    if not in_use().get('access'):
        return ''
    user = PREFIX + secrets.token_hex(6)
    try:
        answer = bridge.run_check(user, secrets.token_urlsafe(18), '127.0.0.1', safe=False)
    except subprocess.TimeoutExpired as e:
        raise core.Unlooked('OPNsense\'s sign-in was not decided within %d seconds' % bridge.TIMEOUT) from e
    except (OSError, ValueError) as e:
        core.answer(e)
        return undecided('OPNsense\'s sign-in could not be asked: %s' % e, getattr(e, 'done', None))
    if answer.get('ok') is True:
        return 'OPNsense\'s sign-in let through a user that does not exist'
    if answer.get('reason') == 'error':
        return undecided('OPNsense\'s sign-in stopped at a user that does not exist (%s)' % (answer.get('error') or 'no error named'))
    if answer.get('reason') not in ('password', 'group'):
        return 'OPNsense\'s sign-in answered a user that does not exist with "%s"' % answer.get('reason')
    return ''


def in_use():
    conf = settings.read()
    if not conf.get('read'):
        raise core.Unlooked('OPNsense\'s configuration cannot be read')
    return {'access': bool(conf.get('enabled'))}


if __name__ == '__main__':
    sys.exit(core.main(sys.argv[1:], sys.modules[__name__]))
