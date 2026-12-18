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
and nobody reaches the Guacamole server through the plugin until a check passes.

ITS CHECKS, beside the common one (opnsense-access):
  auth-refuses   a sign-in of a user that does not exist, with a password made up for it, through the bridge's
                 own run_check() - refused, as OPNsense's sign-in must. It is a refused sign-in in the audit
                 log, under its made-up name, at each check while the plugin is on.

Never fails its caller: prints one JSON object and exits 0 (selfcheck_core.main()).
"""
import os
import secrets
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import selfcheck_core as core                                            # noqa: E402
import bridge                                                            # noqa: E402
import settings                                                          # noqa: E402

PREFIX = 'selfcheck-nobody-'


@core.check('auth-refuses', 'access')
def auth_refuses():
    if not in_use().get('access'):
        return ''
    user = PREFIX + secrets.token_hex(6)
    try:
        answer = bridge.run_check(user, secrets.token_urlsafe(18), '127.0.0.1', safe=False)
    except Exception as e:
        return 'OPNsense\'s sign-in could not be asked: %s' % e
    if answer.get('ok') is True:
        return 'OPNsense\'s sign-in let through a user that does not exist'
    if answer.get('reason') not in ('password', 'group'):
        return 'OPNsense\'s sign-in answered a user that does not exist with "%s"' % answer.get('reason')
    return ''


def in_use():
    conf = settings.read()
    return {'access': bool(conf.get('read') and conf.get('enabled'))}


if __name__ == '__main__':
    sys.exit(core.main(sys.argv[1:], sys.modules[__name__]))
