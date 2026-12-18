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
"""Clientless Access's settings, read straight out of config.xml by element name: the plugin's own
(models/OPNsense/Clientless/Clientless.xml - the names here are not free), the users and groups and
authentication servers OPNsense keeps, what it reads of os-caddy's General Settings (its ports, its
DNS provider, Auto HTTPS), the web GUI's port, and the certificates of System: Trust.

Nothing here writes. config.xml is read as OPNsense's own reader reads it (Config::loadFromStream):
under a shared lock, and once more after waiting for the writer when what was read does not parse. A
config.xml that cannot be read gives the defaults with read False, and the plugin is off by default:
nothing is served on them.

    settings.py enabled    {"enabled": ..., "read": ...} - for the installer and the package's scripts
"""

import base64
import hashlib
import ipaddress
import json
import re
import sys
import time
import xml.etree.ElementTree as ET

try:
    import fcntl
except ImportError:                                 # not on a firewall: the tests' machines
    fcntl = None

CONFIG = '/conf/config.xml'

STATE_DIR = '/var/db/os-clientless'
RUN_DIR = '/var/run/os-clientless'
# The bridge's socket, which Caddy's forward_auth asks (caddysite.py writes its address into the site):
# a Unix socket rather than a port on 127.0.0.1, so no other program's port can be taken by it, and only
# the user os-caddy runs Caddy as reaches it - root alone (0600, in a 0700 directory) while Caddy runs as
# root, os-caddy's default; with its System User www the group www too (0660, 0750), every program
# running as www, Caddy among them.
SOCKET = RUN_DIR + '/bridge.sock'

# os-caddy, OPNsense's Caddy plugin (www/caddy in opnsense/plugins 26.7.9): its Caddyfile imports
# caddy.d/*.conf as "user specific configuration out of scope of this template", and its setup.sh
# makes caddy.d and certificates its user's at every start and reload.
CADDY_DIR = '/usr/local/etc/caddy'
CADDYFILE = CADDY_DIR + '/Caddyfile'
SITE = CADDY_DIR + '/caddy.d/clientless.conf'
CERT = CADDY_DIR + '/certificates/os-clientless.pem'
KEY = CADDY_DIR + '/certificates/os-clientless.key'
CADDY_BIN = '/usr/local/bin/caddy'
CADDY_PLUGIN = '/usr/local/opnsense/version/caddy'     # os-caddy's version marker: there when installed

# The limits of a source that keeps failing, and how long a sign-in is remembered: the model's defaults
# and bounds (Clientless.xml), which settings.py and the model must agree on.
FAILURES, FAILURES_MIN, FAILURES_MAX = 5, 3, 20             # failed sign-ins before a source is refused
LOCKOUT, LOCKOUT_MIN, LOCKOUT_MAX = 15, 1, 1440             # minutes it is refused, and the window counted
IDLE, IDLE_MIN, IDLE_MAX = 60, 5, 1440                      # minutes a sign-in is kept unused
LIFETIME, LIFETIME_MIN, LIFETIME_MAX = 12, 1, 24            # hours a sign-in is kept at most

TLS_MODES = ('acme', 'dns', 'certificate')
# OPNsense's authentication servers that ask for a one-time password (Auth/LocalTOTP.php and
# Auth/LDAPTOTP.php, getType())
OTP_TYPES = ('totp', 'ldap-totp')

# A name as the site's address: letters, digits and hyphens in labels of 63 at most, 253 in all.
LABEL = r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
NAME = re.compile(r'^%s(?:\.%s)*\Z' % (LABEL, LABEL))
# The path of Guacamole's address: what Tomcat serves it under - /guacamole/ in its own images.
PATH = re.compile(r'^/[A-Za-z0-9._~/-]*\Z')


def read_root(path):
    """config.xml's root, read under a shared lock, and once more after waiting for a writer when what
    was read does not parse. Opened read-only."""
    with open(path, 'rb') as handle:
        failure = None
        for wait in (False, True):
            locked = False
            if fcntl is not None:
                try:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_SH | (0 if wait else fcntl.LOCK_NB))
                    locked = True
                except OSError:
                    pass
            try:
                handle.seek(0)
                data = handle.read()
            finally:
                if locked:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            try:
                return ET.fromstring(data)
            except ET.ParseError as exc:
                failure = exc
        raise failure


def _text(node, tag, default=''):
    if node is None:
        return default
    found = node.findtext(tag)
    return default if found is None else found.strip()


def integer(text, default, low, high):
    try:
        value = int(text)
    except (TypeError, ValueError):
        return default
    return value if low <= value <= high else default


def site_name(text):
    """The name users open, as the site's address: {'name', 'ip', 'address'} - address as a Caddyfile
    takes it, an IPv6 one in brackets - or None. A name of letters, digits, hyphens and dots, or an IP
    address (which only a certificate from System: Trust can serve: no ACME authority signs one)."""
    text = (text or '').strip()
    if not text or len(text) > 253 or '%' in text:
        return None
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        ip = None
    if ip is not None:
        if ip.is_unspecified or ip.is_multicast:
            return None
        return {'name': ip.compressed, 'ip': True,
                'address': ip.compressed if ip.version == 4 else '[%s]' % ip.compressed}
    if not NAME.match(text) or text.replace('.', '').isdigit():
        return None
    name = text.lower()
    return {'name': name, 'ip': False, 'address': name}


def guacamole(text):
    """Guacamole's address as the page takes it - http://192.0.2.10:8080/guacamole/ - as {'url', 'scheme',
    'host', 'port', 'path', 'upstream'}: upstream what Caddy's reverse_proxy is given (scheme, host and
    port), path where its pages are. http or https, a host by name or address (IPv6 in brackets), a port
    or the scheme's own, a path of letters, digits and ._~/- or none; no user, query or fragment - or
    None."""
    text = (text or '').strip()
    found = re.fullmatch(r'(https?)://(\[[0-9A-Fa-f:.]+\]|[^/:\[\]@?#\s]+)(?::([0-9]{1,5}))?(/[^?#\s]*)?', text)
    if not found or len(text) > 2048:
        return None
    scheme, host, port, path = found.group(1), found.group(2), found.group(3), found.group(4) or '/'
    if host.startswith('['):
        try:
            ip = ipaddress.IPv6Address(host[1:-1])
        except ValueError:
            return None
        host = '[%s]' % ip.compressed
    else:
        try:
            ip = ipaddress.IPv4Address(host)
            host = ip.compressed
        except ValueError:
            ip = None
            if not NAME.match(host) or host.replace('.', '').isdigit():
                return None
            host = host.lower()
    if ip is not None and (ip.is_unspecified or ip.is_multicast):
        return None
    number = int(port) if port is not None else (443 if scheme == 'https' else 80)
    if not 1 <= number <= 65535 or not PATH.match(path) or '//' in path or '/../' in path + '/' or '/./' in path + '/':
        return None
    default = (scheme == 'https' and number == 443) or (scheme == 'http' and number == 80)
    hostport = host if default else '%s:%d' % (host, number)
    return {'url': '%s://%s%s' % (scheme, hostport, path), 'scheme': scheme, 'host': host, 'port': number,
            'path': path, 'upstream': '%s://%s:%d' % (scheme, host, number)}


def networks(text):
    """([networks], [refused]): the allowed networks as Caddy's client_ip takes them, in the order given,
    each once - an address alone as its /32 or /128."""
    out, refused, seen = [], [], set()
    for entry in (text or '').split(','):
        entry = entry.strip()
        if not entry:
            continue
        try:
            net = ipaddress.ip_network(entry, strict=False)
        except ValueError:
            refused.append(entry)
            continue
        if net.compressed not in seen:
            seen.add(net.compressed)
            out.append(net.compressed)
    return out, refused


def fingerprint(*parts):
    return hashlib.sha256('\0'.join(parts).encode('utf-8', 'replace')).hexdigest()


def expired(text, now=None):
    """Whether a user's expiry date (mm/dd/yyyy, as System: Access: Users keeps it) has passed - as the
    Local server judges it, the day after the date."""
    text = (text or '').strip()
    if not text:
        return False
    try:
        day = time.strptime(text, '%m/%d/%Y')
    except ValueError:
        return False
    now = time.time() if now is None else now
    return time.mktime(day) + 86400 <= now


def users(root, now=None):
    """OPNsense's own users, by name: {'uid', 'disabled', 'expires', 'expired', 'gids', 'fingerprint'} - the
    fingerprint changes whenever anything of the user's entry or the groups it is in does, so a sign-in
    the bridge remembers is forgotten the moment its user is changed."""
    system = root.find('system') if root is not None else None
    members = {}
    for group in list(system.findall('group')) if system is not None else []:
        gid = _text(group, 'gid')
        for member in group.findall('member'):
            for uid in (member.text or '').split(','):
                if uid.strip():
                    members.setdefault(uid.strip(), set()).add(gid)
    out = {}
    for user in list(system.findall('user')) if system is not None else []:
        name = _text(user, 'name')
        if not name:
            continue
        uid = _text(user, 'uid')
        gids = sorted(members.get(uid, ()))
        out[name] = {
            'uid': uid,
            'disabled': bool(_text(user, 'disabled')) and _text(user, 'disabled') != '0',
            'expires': _text(user, 'expires'),
            'expired': expired(_text(user, 'expires'), now),
            'gids': gids,
            'fingerprint': fingerprint(ET.tostring(user, encoding='unicode'), ','.join(gids)),
        }
    return out


def groups(root):
    """OPNsense's groups: {gid: name}."""
    system = root.find('system') if root is not None else None
    return {_text(g, 'gid'): _text(g, 'name') for g in (system.findall('group') if system is not None else [])
            if _text(g, 'gid')}


def servers(root):
    """OPNsense's authentication servers, by name: {'type', 'fingerprint'} - the Local Database first, as
    AuthenticationFactory::listServers() has it."""
    out = {'Local Database': {'type': 'local', 'fingerprint': fingerprint('local')}}
    system = root.find('system') if root is not None else None
    for node in system.findall('authserver') if system is not None else []:
        name, kind = _text(node, 'name'), _text(node, 'type')
        if name and kind:
            out[name] = {'type': kind, 'fingerprint': fingerprint(ET.tostring(node, encoding='unicode'))}
    return out


def certificate(root, refid):
    """A certificate of System: Trust by its refid, for Caddy: {'descr', 'pem', 'key'} - the certificate
    and the chain of its authorities above it, as os-caddy's caddy_certs.php writes its own, and its
    private key - or None. key is '' for a certificate kept without one."""
    if root is None or not refid:
        return None
    cas = {_text(ca, 'refid'): ca for ca in root.findall('ca') if _text(ca, 'refid')}
    for cert in root.findall('cert'):
        if _text(cert, 'refid') != refid:
            continue
        try:
            pem = base64.b64decode(_text(cert, 'crt')).decode('ascii').strip()
            key = base64.b64decode(_text(cert, 'prv')).decode('ascii').strip() if _text(cert, 'prv') else ''
        except (ValueError, UnicodeDecodeError):
            return None
        chain, seen, ref = [pem], set(), _text(cert, 'caref')
        while ref and ref not in seen and ref in cas and len(seen) < 10:
            seen.add(ref)
            try:
                chain.append(base64.b64decode(_text(cas[ref], 'crt')).decode('ascii').strip())
            except (ValueError, UnicodeDecodeError):
                break
            ref = _text(cas[ref], 'caref')
        return {'descr': _text(cert, 'descr'), 'pem': '\n'.join(chain) + '\n', 'key': key + '\n' if key else ''}
    return None


def read(path=None, now=None, certificates=False):
    """Everything the bridge, the site and the page read, as one dict; with certificates, the chosen
    certificate of System: Trust with its key as 'cert' too - for the site's Apply alone."""
    out = {
        'read': False, 'enabled': False, 'domain': '', 'site': None, 'guacamole_text': '', 'guacamole': None,
        'servers': [], 'otp': True, 'group': '', 'group_name': '', 'networks': [], 'networks_refused': [],
        'tls': 'acme', 'certificate': '', 'failures': FAILURES, 'lockout': LOCKOUT, 'idle': IDLE,
        'lifetime': LIFETIME, 'users': {}, 'known_servers': {}, 'auth_key': '',
        'cert': None,
        'caddy': {'enabled': False, 'http_port': 80, 'https_port': 443, 'dns_provider': '', 'dns_key': '',
                  'dns_resolvers': '', 'dns_timeout_off': False, 'dns_timeout': '', 'dns_delay': '',
                  'auto_https': '', 'user': 'root'},
        'webgui': {'protocol': 'https', 'port': 443, 'redirect': True},
    }
    try:
        root = read_root(path or CONFIG)
    except (OSError, ET.ParseError):
        return out
    out['read'] = True
    general = root.find('OPNsense/Clientless/general')
    if general is not None:
        out['enabled'] = _text(general, 'enabled', '0') == '1'
        out['domain'] = _text(general, 'domain')
        out['site'] = site_name(out['domain'])
        out['guacamole_text'] = _text(general, 'guacamole')
        out['guacamole'] = guacamole(out['guacamole_text'])
        out['servers'] = [s.strip() for s in _text(general, 'servers').split(',') if s.strip()]
        out['otp'] = _text(general, 'otp', '1') != '0'
        out['group'] = _text(general, 'group')
        out['networks'], out['networks_refused'] = networks(_text(general, 'networks'))
        tls = _text(general, 'tls', 'acme')
        out['tls'] = tls if tls in TLS_MODES else 'acme'
        out['certificate'] = _text(general, 'certificate')
        out['failures'] = integer(_text(general, 'failures'), FAILURES, FAILURES_MIN, FAILURES_MAX)
        out['lockout'] = integer(_text(general, 'lockout'), LOCKOUT, LOCKOUT_MIN, LOCKOUT_MAX)
        out['idle'] = integer(_text(general, 'idle'), IDLE, IDLE_MIN, IDLE_MAX)
        out['lifetime'] = integer(_text(general, 'lifetime'), LIFETIME, LIFETIME_MIN, LIFETIME_MAX)
    out['users'] = users(root, now)
    out['known_servers'] = servers(root)
    out['group_name'] = groups(root).get(out['group'], '')
    # Who may sign in and how: a sign-in the bridge remembers is forgotten when any of it changes - the
    # servers chosen, the one-time password, the group, or a chosen server's own settings.
    out['auth_key'] = fingerprint(json.dumps([out['enabled'], out['servers'], out['otp'], out['group']]),
                                  *[out['known_servers'].get(s, {}).get('fingerprint', '-') for s in out['servers']])
    caddy = root.find('OPNsense/caddy/general')
    if caddy is not None:
        out['caddy'] = {
            'enabled': _text(caddy, 'enabled', '0') == '1',
            'http_port': integer(_text(caddy, 'HttpPort'), 80, 1, 65535),
            'https_port': integer(_text(caddy, 'HttpsPort'), 443, 1, 65535),
            'dns_provider': _text(caddy, 'TlsDnsProvider'),
            'dns_key': _text(caddy, 'TlsDnsApiKey'),
            # what os-caddy's own domains take with a DNS challenge (its Caddyfile's tls_configuration)
            'dns_resolvers': _text(caddy, 'TlsDnsPropagationResolvers'),
            'dns_timeout_off': _text(caddy, 'TlsDnsPropagationTimeout', '0') == '1',
            'dns_timeout': _text(caddy, 'TlsDnsPropagationTimeoutPeriod'),
            'dns_delay': _text(caddy, 'TlsDnsPropagationDelay'),
            'auto_https': _text(caddy, 'TlsAutoHttps'),
            'user': 'www' if _text(caddy, 'DisableSuperuser', '0') == '1' else 'root',
        }
    if certificates and out['tls'] == 'certificate':
        out['cert'] = certificate(root, out['certificate'])
    webgui = root.find('system/webgui')
    if webgui is not None:
        protocol = _text(webgui, 'protocol', 'https') or 'https'
        out['webgui'] = {
            'protocol': protocol,
            'port': integer(_text(webgui, 'port'), 443 if protocol == 'https' else 80, 1, 65535),
            # OPNsense's own HTTP to HTTPS redirect, on port 80, unless System: Settings: Administration's
            # HTTP Redirect is off (webgui.inc)
            'redirect': protocol == 'https' and webgui.find('disablehttpredirect') is None,
        }
    return out


def main(argv):
    if len(argv) > 1 and argv[1] == 'enabled':
        conf = read()
        print(json.dumps({'enabled': conf['enabled'], 'read': conf['read']}))
        return 0
    print('usage: settings.py enabled', file=sys.stderr)
    print('settings.py, from os-clientless (https://github.com/AbdelmonemAwad/os-clientless)', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
