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
"""What the page shows, as one JSON object: whether Clientless Access is on and its bridge running; what
os-caddy is doing - installed, on, running - and whether the site is in place as the last Apply left it,
still what config.xml gives (a certificate renewed in System: Trust changes what it gives), and read by
Caddy since it was written;
whether Guacamole answers this firewall; today's sign-ins and refusals, the addresses refused now and the
last events; the address users open; and whether the web GUI holds a port Caddy needs.

    status.py        the cards, the lines under them and the sign-ins

Read only, through configd as root (the bridge's status and pidfile are root's); it prints JSON and exits
0 whatever it could not read. Guacamole is asked one GET of its address, three seconds at most, while
the plugin is on: an answer of any kind - 200, a redirect, 404 - is Guacamole's host reached.
"""

import http.client
import json
import os
import ssl
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bridge                                                            # noqa: E402
import safemode                                                          # noqa: E402
import settings                                                          # noqa: E402
import caddysite                                                         # noqa: E402

# daemon(8)'s pidfile of the bridge itself, as rc.d/clientless starts it (-p)
PIDFILE = '/var/run/clientless.pid'
SCRIPT = '/usr/local/opnsense/scripts/clientless/bridge.py'
PROBE_TIMEOUT = 3


def running(pidfile=PIDFILE, script=SCRIPT):
    """Whether the bridge runs: the pid in its pidfile alive, and its command line the bridge's - a pid
    left behind may be another program's by now."""
    return caddysite.pid_alive(pidfile, script + ' run')


def load(path):
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def probe(guac, timeout=PROBE_TIMEOUT):
    """Guacamole's address asked once, as Caddy would reach it: {'reached', 'code', 'error'}."""
    host = guac['host'].strip('[]')
    try:
        if guac['scheme'] == 'https':
            connection = http.client.HTTPSConnection(host, guac['port'], timeout=timeout,
                                                     context=ssl.create_default_context())
        else:
            connection = http.client.HTTPConnection(host, guac['port'], timeout=timeout)
        try:
            connection.request('GET', guac['path'], headers={'Host': guac['host'] if guac['port'] in (80, 443)
                                                             else '%s:%d' % (guac['host'], guac['port']),
                                                             'User-Agent': 'os-clientless'})
            code = connection.getresponse().status
        finally:
            connection.close()
    except ssl.SSLError as exc:
        return {'reached': False, 'code': None, 'error': 'TLS: %s' % (exc.reason or exc.__class__.__name__)}
    except OSError as exc:
        return {'reached': False, 'code': None, 'error': bridge.error_text(exc)}
    except http.client.HTTPException as exc:
        return {'reached': False, 'code': None, 'error': exc.__class__.__name__}
    return {'reached': True, 'code': code, 'error': None}


def switched(part):
    """What the page says of a part of the plugin (safemode.py): 'off' while the self-check has it switched off, 'late'
    while switching it, off or on again, is not done yet; None while it is on."""
    return 'late' if safemode.late(part) else 'off' if safemode.off(part) else None


def unchecked(last):
    """The last sign-in that could not be checked, as the bridge kept it: not one refused while the self-check had
    the sign-in switched off, which the page says above its tabs for as long as it is."""
    error = last.get('error')
    return None if isinstance(error, dict) and error.get('code') == 'selfcheck' else error


def report(config=None, bridge_status=bridge.STATUS, site_result=caddysite.RESULT, site_file=settings.SITE,
           alive=running, caddy_alive=caddysite.caddy_running, ask=probe, installed=None, now=None, files=None,
           took=caddysite.taken):
    now = time.time() if now is None else now
    # with the certificate chosen, to say whether the site in place is still what config.xml gives
    conf = settings.read(config, certificates=True)
    installed = os.path.exists(settings.CADDY_PLUGIN) if installed is None else installed
    up = bool(alive())
    last = load(bridge_status) if up else {}
    today = time.strftime('%Y-%m-%d', time.localtime(now))
    counted = last.get('day') == today
    applied = load(site_result)
    if not conf['enabled']:
        state = 'off'
    elif not (conf['site'] and conf['guacamole'] and conf['servers'] and conf['group']):
        state = 'incomplete'
    else:
        state = 'on'
    caddy = conf['caddy']
    caddy_up = bool(installed and caddy_alive())
    https, http = caddy['https_port'], caddy['http_port']
    gui = conf['webgui']
    address = None
    if conf['site'] and conf['guacamole']:
        address = 'https://%s%s%s' % (conf['site']['address'], '' if https == 443 else ':%d' % https,
                                      conf['guacamole']['path'])
    guac = {'set': bool(conf['guacamole']), 'checked': False, 'reached': None, 'code': None, 'error': None,
            'url': conf['guacamole']['url'] if conf['guacamole'] else conf['guacamole_text']}
    if conf['enabled'] and conf['guacamole']:
        guac.update(ask(conf['guacamole']), checked=True)
    locked = [x for x in (last.get('locked') or []) if isinstance(x, dict) and (x.get('until') or 0) > now]
    servers = conf['known_servers']
    return {
        'state': state, 'enabled': conf['enabled'], 'read': conf['read'],
        'selfcheck': switched('access') if conf['enabled'] else None,
        'name': conf['site']['name'] if conf['site'] else conf['domain'], 'address': address,
        'bridge': {
            'running': up, 'started': last.get('started'), 'remembered': int(last.get('remembered') or 0),
            'users': last.get('users') or [], 'error': unchecked(last), 'at': last.get('at'),
        },
        'caddy': {
            'installed': bool(installed), 'enabled': bool(caddy['enabled']), 'running': caddy_up,
            'https_port': https, 'http_port': http, 'user': caddy['user'], 'auto_https': caddy['auto_https'],
        },
        'site': {
            'state': applied.get('state'), 'error': applied.get('error'), 'detail': applied.get('detail') or '',
            'at': applied.get('at'), 'there': os.path.exists(site_file),
            # False once what the site copies changed after it was written - a certificate renewed in
            # System: Trust, os-caddy's DNS key - and os-caddy has not started or reloaded since
            'current': caddysite.current(conf, files) if installed and conf['enabled'] else None,
            # False while Caddy runs without it: the reload it was written for refused, or still to come
            'taken': took(files) if caddy_up and caddy['enabled'] and conf['enabled'] else None,
        },
        'guacamole': guac,
        'counts': {
            'signins': int(last.get('signins') or 0) if counted else 0,
            'refused': int(last.get('refused') or 0) if counted else 0,
            'blocked': int(last.get('blocked') or 0) if counted else 0,
            'locked': len(locked),
        },
        'recent': [x for x in (last.get('recent') or []) if isinstance(x, dict)],
        'locked': locked,
        'ports': {
            'gui': gui['port'], 'gui_protocol': gui['protocol'], 'redirect': gui['redirect'],
            'https': https, 'http': http,
            # the web GUI on Caddy's HTTPS port, or on its HTTP port - its own, or its redirect to HTTPS on 80
            'conflict_https': bool(installed) and gui['port'] == https,
            'conflict_http': bool(installed) and (gui['port'] == http or (gui['redirect'] and http == 80)),
        },
        'otp': conf['otp'], 'tls': conf['tls'],
        'servers': [{'name': s, 'type': servers.get(s, {}).get('type', '')} for s in conf['servers']],
        'group': conf['group_name'] or conf['group'],
        'networks': conf['networks'],
    }


def main(argv):
    try:
        print(json.dumps(report(), sort_keys=True))
    except Exception as error:          # the page says it could not be read, never a crash
        print(json.dumps({'state': 'unreadable', 'error': {'at': int(time.time()), 'message': error.__class__.__name__}}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
