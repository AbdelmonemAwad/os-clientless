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
"""The sign-in bridge: what os-caddy's forward_auth asks before each request to Guacamole goes on.

    bridge.py run [--service]    the bridge, on /var/run/os-clientless/bridge.sock until SIGTERM;
                                 --service as rc.d/clientless starts it under daemon(8). SIGHUP (the
                                 page's Apply, rc.d/clientless reload): config.xml read again

Caddy hands it each request's Basic credentials (the browser's Authorization header) and the address
the request came from (X-Clientless-Client, which the site sets from Caddy's {client_ip}). It answers
200 with REMOTE_USER - the user name, which Caddy copies onto the request for Guacamole's header
authentication - or 401 with a Basic challenge, or 429 while the address is refused, or 503 when the
check cannot be made now. It never reads a REMOTE_USER of the request's own: the site takes any away
before asking.

A sign-in is checked by OPNsense's own code, authcheck.php - the authentication servers and the group
of the page's Settings, through OPNsense's AuthenticationFactory, as IPsec's and OpenVPN's sign-ins are
- run once for new credentials and remembered: a browser sends the same credentials with every request,
and a one-time password in them is good for less than a minute. What is remembered is an HMAC-SHA-256
(under a random key, new at each start and never written) of the user name and the password, as read
out of the header - however the browser writes "Basic" - with the address they came from, never the
credentials, for as long as Settings says:
unused for so many minutes, at most so many hours. It is forgotten when its user changes in config.xml
- disabled, expired, out of the group, a new password - when who may sign in changes, and when the
bridge stops: each request asks config.xml whether it changed - a stat of it, its time, size and inode -
and the first after it was written is answered by what it says now.

Each address is allowed so many failed sign-ins in a window of so many minutes, and is then refused for
as many minutes - an IPv6 address by its /64, which one machine holds all of; a sign-in it already has
remembered goes on, the address being perhaps a shared one. A sign-in clears the failures of its own
user name from its address, a user's own typos behind a NAT, and nobody else's. Credentials refused once
are answered again for a minute without a check or a count, so a browser's parallel requests count as
one attempt; the same new credentials asked for at once are checked once. A sign-in that ended - unused,
too old, its user changed - is known as one for a week: the browser sends its credentials again by
itself, its one-time password long past, and their refusal is answered with the prompt and never counted
against the address, as they were right once and are no guess; a password alone that is still right signs
in again. A bridge that starts again knows none of them. Four checks run at a time,
one at a time from each address: authcheck.php makes every refusal last two seconds for each server.

What it did is written to /var/db/os-clientless/status.json for the page - today's sign-ins and
refusals, the addresses refused now, the last events - and each refusal of an address to the audit log,
where authcheck.php writes each sign-in and each refusal with its address. One bridge runs at a time:
`run` holds /var/db/os-clientless/bridge.lock.
"""

import base64
import binascii
import collections
import errno
import hashlib
import hmac
import http.server
import ipaddress
import json
import math
import os
import re
import secrets
import signal
import socketserver
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safemode                                                          # noqa: E402
import settings                                                          # noqa: E402

try:
    import fcntl
except ImportError:                                 # not on a firewall: the tests' machines
    fcntl = None
try:
    import grp
except ImportError:
    grp = None
try:
    import syslog
except ImportError:
    syslog = None

STATUS = settings.STATE_DIR + '/status.json'
LOCK = settings.STATE_DIR + '/bridge.lock'
CHECK = '/usr/local/opnsense/scripts/clientless/authcheck.php'
PHP = '/usr/local/bin/php'
REALM = 'Clientless Access'
# The header Guacamole's header authentication reads by default (its http-auth-header), which the
# bridge answers with; and the header the site sets to the address a request came from.
HEADER = 'REMOTE_USER'
CLIENT = 'X-Clientless-Client'
# OPNsense's user names: letters, digits and . _ - @, or an e-mail address (Auth's UsernameField) -
# nothing that could end a header line.
USER = re.compile(r'^[A-Za-z0-9._%+@-]{1,320}$')
PASSWORD_MAX = 4096
REFUSED_AGAIN = 60      # seconds: the same refused credentials from the same address answered without a check
LAPSED_KEEP = 7 * 86400 # seconds a sign-in that ended is known as one: a browser left open over a weekend
CHECKS = 4              # checks at one time
WAIT = 15               # seconds a request waits for its address's turn or for a free check
TIMEOUT = 30            # seconds one check may take: an LDAP server that does not answer
KEEP = 1000             # sign-ins remembered at most; the longest unused go first
KEY = secrets.token_bytes(32)   # what remembered sign-ins are keyed under: new at each start, never written
SOURCES = 10000         # addresses kept with their failures, and credentials kept as refused, at most
RECENT = 20             # events kept for the page
CONFIG_EVERY = 2.0      # seconds before a config.xml that changed and could not be read is read again
STATUS_EVERY = 30.0     # seconds between two writes of the status when nothing happened
STATUS_KEEP = 1.0       # seconds between two writes of the status at least
UNCHECKED_EVERY = 60.0  # seconds between two lines of the system log that sign-ins cannot be checked, for one reason
BUSY = 'The sign-in could not be checked now: try again.\n'

_log_lock = threading.Lock()


def log(message, error=False, audit=False):
    """The system log as clientless; or the audit log, where OPNsense's own sign-ins are, as OPNsense's
    auth_log() writes it - ident audit, facility auth."""
    if syslog is None:
        return
    with _log_lock:
        try:
            if audit:
                syslog.openlog('audit', syslog.LOG_ODELAY, syslog.LOG_AUTH)
                syslog.syslog(syslog.LOG_WARNING if error else syslog.LOG_NOTICE, message)
            else:
                syslog.openlog('clientless', syslog.LOG_PID, syslog.LOG_DAEMON)
                syslog.syslog(syslog.LOG_ERR if error else syslog.LOG_NOTICE, message)
        except Exception:               # the log is no reason to refuse a sign-in
            pass


def error_text(exc):
    code = getattr(exc, 'errno', None)
    if code:
        return '%s: %s' % (errno.errorcode.get(code, str(code)), os.strerror(code))
    return exc.__class__.__name__


def source_of(text):
    """(key, shown) of the address a request came from: an IPv4 address itself, an IPv6 one by its /64
    (an IPv4-mapped one as its IPv4 address); anything else is one source, '-'."""
    try:
        ip = ipaddress.ip_address((text or '').strip().split('%', 1)[0])
    except ValueError:
        return '-', '-'
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if ip.version == 4:
        return ip.compressed, ip.compressed
    return ipaddress.ip_network('%s/64' % ip.compressed, strict=False).compressed, ip.compressed


def credentials(value):
    """(user, password) out of an Authorization header's Basic credentials; None when there are none;
    ValueError when they cannot be read - not Basic, not base64, not UTF-8, no colon, a user name OPNsense
    would not have, a password empty, too long or with a NUL."""
    if value is None or not value.strip():
        return None
    scheme, _, token = value.strip().partition(' ')
    if scheme.lower() != 'basic' or not token.strip():
        raise ValueError('not Basic')
    try:
        text = base64.b64decode(token.strip(), validate=True).decode('utf-8')
    except (binascii.Error, ValueError, UnicodeDecodeError):
        raise ValueError('not base64 of UTF-8')
    user, colon, password = text.partition(':')
    if not colon or not USER.match(user) or not password or '\0' in password \
            or len(password.encode('utf-8')) > PASSWORD_MAX:
        raise ValueError('not a user name and a password')
    return user, password


def credentials_key(user, password, source):
    """What a sign-in is remembered and refused by: an HMAC-SHA-256 under KEY of the user name and the
    password as read, so "Basic" and "basic" are the same credentials, and of the source they came
    from. Neither a user name nor a password holds a NUL."""
    return hmac.new(KEY, ('%s\0%s\0%s' % (user, password, source)).encode('utf-8', 'replace'),
                    hashlib.sha256).hexdigest()


class NoAnswer(ValueError):
    """authcheck.php ended without an answer; done is its finished run, which the self-check looks at."""

    def __init__(self, done):
        super().__init__('no answer from authcheck.php (exit %d)' % done.returncode)
        self.done = done


class SwitchedOff(ValueError):
    """No sign-in is asked while the self-check has it switched off."""


def run_check(user, password, source, safe=True):
    """One sign-in checked by authcheck.php - OPNsense's AuthenticationFactory, the plugin's servers and
    group - the credentials on its standard input, never on its command line: {'ok', 'user', 'reason'}.
    OSError, ValueError or subprocess.TimeoutExpired when it cannot say - and ValueError while the self-check
    has the sign-in switched off (selfcheck.py), so that none is let through: the bridge answers that it
    cannot be checked now. safe False: the self-check's own sign-in, which asks all the same."""
    if safe and safemode.off('access'):
        raise SwitchedOff('the sign-in is switched off by the self-check')
    done = subprocess.run([PHP, CHECK], input=json.dumps({'user': user, 'password': password, 'source': source}),
                          capture_output=True, text=True, timeout=TIMEOUT, check=False)
    for line in reversed(done.stdout.splitlines()):
        if line.strip().startswith('{'):
            answer = json.loads(line)
            if isinstance(answer, dict) and isinstance(answer.get('ok'), bool):
                return answer
    raise NoAnswer(done)


def write_json(path, data):
    """Written whole or not at all: a new file beside the old, then renamed over it."""
    os.makedirs(os.path.dirname(path), mode=0o750, exist_ok=True)
    temporary = '%s.%d.new' % (path, os.getpid())
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(data, handle, sort_keys=True)
        handle.write('\n')
    os.chmod(temporary, 0o640)
    os.replace(temporary, path)


class Answer:
    def __init__(self, status, headers=None, body=''):
        self.status = status
        self.headers = headers or []
        self.body = body


def challenge():
    return Answer(401, [('WWW-Authenticate', 'Basic realm="%s", charset="UTF-8"' % REALM)],
                  'Sign in with your account on this firewall.\n')


def busy():
    return Answer(503, [('Retry-After', '5')], BUSY)


class Pending:
    """A check under way, for the requests that came with the same credentials meanwhile."""

    def __init__(self):
        self.done = threading.Event()
        self.answer = None


class Gate:
    """What the bridge knows between requests: the sign-ins it remembers, the credentials just refused,
    each address's failures, the checks under way, and today's counts."""

    def __init__(self, config=None, checker=run_check, clock=time.time, monotonic=time.monotonic,
                 status_path=STATUS, reader=settings.read):
        self.config = config or settings.CONFIG
        self.checker = checker
        self.clock = clock
        self.monotonic = monotonic
        self.status_path = status_path
        self.reader = reader
        self.lock = threading.Lock()
        self.conf_lock = threading.Lock()
        self.keep_lock = threading.Lock()
        self.remembered = collections.OrderedDict()     # key -> {'user', 'source', 'created', 'last', 'fingerprint'}
        self.refused = collections.OrderedDict()        # key -> monotonic time until which it is answered again
        self.lapsed = collections.OrderedDict()         # key -> monotonic time its sign-in ended
        self.pending = {}                               # key -> Pending
        self.sources = collections.OrderedDict()        # source key -> {'failures': [(time, user)], 'until', 'shown'}
        self.turns = {}                                 # source key -> [threading.Lock, requests holding it]
        self.slots = threading.BoundedSemaphore(CHECKS)
        self.recent = collections.deque(maxlen=RECENT)
        self.conf = None
        self.stamp = None
        self.unread = None                              # (stamp, monotonic time) of a reading that failed
        self.day = None
        self.counts = {'signins': 0, 'refused': 0, 'blocked': 0}
        self.started = clock()
        self.dirty = True
        self.written = None
        self.error = None
        self.unchecked = {}                             # why -> [monotonic time of its last line, sign-ins since]
        self.load()

    # --- the settings --------------------------------------------------------------------------------

    def _stamp(self):
        try:
            found = os.stat(self.config)
            return (found.st_mtime_ns, found.st_size, found.st_ino)
        except OSError:
            return None

    def load(self, changed=False):
        """config.xml read again: every sign-in remembered forgotten when who may sign in changed; else
        those of a user changed, disabled, expired or gone. changed: asked by a request that found it
        changed - nothing done when another read it meanwhile, nor when that same config.xml could not be
        read less than CONFIG_EVERY seconds ago."""
        with self.conf_lock:
            stamp = self._stamp()
            if changed and (stamp == self.stamp or (self.unread is not None and self.unread[0] == stamp
                                                    and self.monotonic() - self.unread[1] < CONFIG_EVERY)):
                return self.conf
            conf = self.reader(self.config)
            with self.lock:
                if not conf.get('read') and self.conf is not None and self.conf.get('read'):
                    # config.xml being written, or gone: the last reading stands until it reads again
                    self.unread = (stamp, self.monotonic())
                    return self.conf
                self.unread = None
                old = self.conf
                self.conf = conf
                self.stamp = stamp
                if old is not None and old.get('auth_key') != conf.get('auth_key'):
                    if self.remembered:
                        log('who may sign in changed: the %d sign-ins remembered are forgotten' % len(self.remembered))
                    for key in list(self.remembered):
                        self._forget(key)
                    self.refused.clear()
                for key in [k for k, v in self.remembered.items() if not self._still(v)]:
                    self._forget(key)
                self.dirty = True
            return conf

    def _forget(self, key):
        """A sign-in remembered forgotten, and known for LAPSED_KEEP as one that ended. Under self.lock."""
        self.remembered.pop(key, None)
        self.lapsed[key] = self.monotonic()
        self.lapsed.move_to_end(key)
        while len(self.lapsed) > SOURCES:
            self.lapsed.popitem(last=False)

    def _ended(self, key, now):
        """Whether these credentials signed in once and their sign-in ended within LAPSED_KEEP. Under self.lock."""
        when = self.lapsed.get(key)
        if when is None:
            return False
        if now - when < LAPSED_KEEP:
            return True
        del self.lapsed[key]
        return False

    def _still(self, entry):
        """Whether a remembered sign-in's user is still as it was: there, not disabled, not expired, its
        entry and its groups unchanged."""
        user = (self.conf or {}).get('users', {}).get(entry['user'])
        return bool(user) and not user['disabled'] and user['fingerprint'] == entry['fingerprint'] \
            and not settings.expired(user.get('expires', ''), self.clock())

    def settings(self):
        """The settings; config.xml asked at each request whether it changed - a stat, its time, size and
        inode - and read again when it did, so a user disabled, out of the group or given a new password
        is asked again at the first request after config.xml is written, not some time later."""
        if self._stamp() != self.stamp:
            return self.load(changed=True)
        return self.conf

    # --- the counts ----------------------------------------------------------------------------------

    def _today(self):
        day = time.strftime('%Y-%m-%d', time.localtime(self.clock()))
        if day != self.day:
            self.day = day
            self.counts = {'signins': 0, 'refused': 0, 'blocked': 0}
        return day

    def _event(self, result, user, shown, reason=''):
        self._today()
        self.recent.appendleft({'at': int(self.clock()), 'user': user, 'source': shown, 'result': result,
                                'reason': reason})
        self.dirty = True

    # --- one request ---------------------------------------------------------------------------------

    def handle(self, authorization, client):
        conf = self.settings()
        key_source, shown = source_of(client)
        with self.lock:
            self._today()
            if not conf.get('enabled'):
                # off: nobody is signed in, and nothing is counted
                return Answer(503, [], 'Clientless Access is off on this firewall.\n')
        try:
            found = credentials(authorization)
        except ValueError as exc:
            with self.lock:
                refused = self._refused_now(key_source, self.monotonic())
            return refused or self._failed(key_source, shown, '-', 'malformed', str(exc))
        if found is None:
            with self.lock:
                refused = self._refused_now(key_source, self.monotonic())
            return refused or challenge()
        user, password = found
        key = credentials_key(user, password, key_source)
        now = self.monotonic()
        with self.lock:
            # a sign-in remembered goes on while its address is refused: the address may be shared - a NAT -
            # and the refusal is for the guessing, which needs new credentials checked
            entry = self.remembered.get(key)
            if entry is not None:
                if self._valid(entry, now):
                    entry['last'] = now
                    self.remembered.move_to_end(key)
                    return Answer(200, [(HEADER, entry['user'])])
                self._forget(key)
            refused = self._refused_now(key_source, now)
            if refused:
                return refused
            until = self.refused.get(key)
            if until is not None:
                if until > now:
                    return challenge()
                del self.refused[key]
            waiting = self.pending.get(key)
            if waiting is None:
                mine = self.pending[key] = Pending()
        if waiting is not None:
            # the same credentials are being checked: their answer is this one's
            if not waiting.done.wait(TIMEOUT + 2 * WAIT + 5) or waiting.answer is None:
                return busy()
            return waiting.answer
        answer = None
        try:
            answer = self._check(key, key_source, shown, user, password)
            return answer
        finally:
            with self.lock:
                self.pending.pop(key, None)
            mine.answer = answer
            mine.done.set()

    def _valid(self, entry, now):
        conf = self.conf
        if now - entry['last'] > conf['idle'] * 60 or now - entry['created'] > conf['lifetime'] * 3600:
            return False
        return self._still(entry)

    def _refused_now(self, key_source, now):
        """A 429 while the address is refused, counted as blocked; None when it is not."""
        state = self.sources.get(key_source)
        if not state or not state['until']:
            return None
        if state['until'] > now:
            wait = int(math.ceil(state['until'] - now))
            self.counts['blocked'] += 1
            self.dirty = True
            return Answer(429, [('Retry-After', str(wait))],
                          'Too many failed sign-ins from this address: try again in %d s.\n' % wait)
        # its time is up: counted from nothing again
        state['until'] = 0
        state['failures'] = []
        return None

    def _check(self, key, key_source, shown, user, password):
        with self.lock:
            turn = self.turns.get(key_source)
            if turn is None:
                turn = self.turns[key_source] = [threading.Lock(), 0]
            turn[1] += 1
        try:
            # one check at a time from each address, CHECKS at a time in all
            if not turn[0].acquire(timeout=WAIT):
                return busy()
            try:
                with self.lock:
                    refused = self._refused_now(key_source, self.monotonic())
                if refused:
                    return refused
                if not self.slots.acquire(timeout=WAIT):
                    return busy()
                try:
                    result = self.checker(user, password, shown)
                    if result.get('ok') is not True and result.get('reason') == 'error':
                        # OPNsense's code failed on its way: no answer about these credentials
                        raise ValueError('authcheck.php: %s' % str(result.get('error') or 'an error')[:100])
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    detail = error_text(exc) if isinstance(exc, OSError) else (str(exc)[:200] or exc.__class__.__name__)
                    with self.lock:
                        self.error = {'at': int(self.clock()), 'detail': detail,
                                      'code': 'selfcheck' if isinstance(exc, SwitchedOff) else 'check'}
                        self._event('error', user, shown, 'check')
                        unsaid = self._unsaid(detail)
                    if unsaid is not None:
                        log('the sign-in of %s from %s could not be checked: %s%s' % (
                            user, shown, detail, ' (and %d more since the last such line)' % unsaid if unsaid else ''),
                            error=True)
                    return busy()
                finally:
                    self.slots.release()
                with self.lock:
                    self.error = None       # this one was checked, let in or refused
            finally:
                turn[0].release()
        finally:
            with self.lock:
                turn[1] -= 1
                if turn[1] <= 0 and self.turns.get(key_source) is turn:
                    del self.turns[key_source]
        name = str(result.get('user') or '')
        if result.get('ok') is True and USER.match(name):
            if name not in (self.conf or {}).get('users', {}) or self._stamp() != self.stamp:
                # config.xml written during this very check - a user OPNsense made, LDAP's automatic user
                # creation, or the groups LDAP's sync gave her: read again, so her sign-in is remembered
                # against what she is there now
                self.load()
            now = self.monotonic()
            with self.lock:
                user_entry = (self.conf or {}).get('users', {}).get(name, {})
                self.lapsed.pop(key, None)
                self.remembered[key] = {'user': name, 'source': shown, 'created': now, 'last': now,
                                        'fingerprint': user_entry.get('fingerprint', '')}
                while len(self.remembered) > KEEP:
                    self._forget(next(iter(self.remembered)))
                # her own failures cleared - her typos behind a shared address - and nobody else's
                state = self.sources.get(key_source)
                if state:
                    state['failures'] = [f for f in state['failures'] if f[1] != user]
                self.counts['signins'] += 1
                self._event('in', name, shown)
            return Answer(200, [(HEADER, name)])
        now = self.monotonic()
        with self.lock:
            again = self._ended(key, now)
            if again:
                # a browser's own credentials of a sign-in that ended, sent again by itself: asked for new
                # ones, answered so for a minute, and not counted - they were right once, and are no guess
                self.refused[key] = now + REFUSED_AGAIN
                self.refused.move_to_end(key)
                while len(self.refused) > SOURCES:
                    self.refused.popitem(last=False)
        if again:
            return challenge()
        return self._failed(key_source, shown, user, str(result.get('reason') or 'password'), key=key)

    def _unsaid(self, detail):
        """How many sign-ins could not be checked for this reason since the system log was last told - or None
        where it was within UNCHECKED_EVERY. None of them is counted against its address, so nothing else
        keeps whoever asks from outside, with new credentials each time, from filling the log. Under
        self.lock."""
        now = self.monotonic()
        said = self.unchecked.get(detail)
        if said is not None and now - said[0] < UNCHECKED_EVERY:
            said[1] += 1
            return None
        if len(self.unchecked) >= RECENT:
            self.unchecked.clear()
        self.unchecked[detail] = [now, 0]
        return said[1] if said is not None else 0

    def _failed(self, key_source, shown, user, reason, detail='', key=None):
        """A failed sign-in counted against its address; the address refused when it is the last allowed."""
        now = self.monotonic()
        locked_now = False
        with self.lock:
            conf = self.conf
            if key is not None:
                self.refused[key] = now + REFUSED_AGAIN
                while len(self.refused) > SOURCES:
                    self.refused.popitem(last=False)
            state = self.sources.get(key_source)
            if state is None:
                state = self.sources[key_source] = {'failures': [], 'until': 0, 'shown': shown}
                self._trim_sources(key_source, now)
            self.sources.move_to_end(key_source)
            window = conf['lockout'] * 60
            state['failures'] = [f for f in state['failures'] if now - f[0] < window] + [(now, user)]
            state['shown'] = shown
            self.counts['refused'] += 1
            self._event('refused', user, shown, reason)
            if len(state['failures']) >= conf['failures']:
                state['until'] = now + window
                locked_now = True
                self._event('locked', user, shown, str(conf['lockout']))
        if reason == 'malformed':
            log("Clientless Access authentication error for '%s' from %s: credentials that cannot be read (%s)"
                % (user, shown, detail), error=True, audit=True)
        if locked_now:
            log('Clientless Access: %s refused for %d minutes after %d failed sign-ins'
                % (key_source, conf['lockout'], conf['failures']), error=True, audit=True)
        return challenge()

    def _trim_sources(self, keep, now):
        """At most SOURCES addresses kept: the longest quiet among those not refused now go first."""
        while len(self.sources) > SOURCES:
            for key, state in self.sources.items():
                if key != keep and not (state['until'] and state['until'] > now):
                    del self.sources[key]
                    break
            else:
                self.sources.popitem(last=False)

    # --- what the page reads -------------------------------------------------------------------------

    def status(self):
        now_m, now = self.monotonic(), self.clock()
        with self.lock:
            self._today()
            for key in [k for k, v in self.remembered.items() if not self._valid(v, now_m)]:
                self._forget(key)
            locked = [{'source': k, 'shown': v['shown'], 'until': int(now + (v['until'] - now_m)),
                       'failures': len(v['failures'])}
                      for k, v in self.sources.items() if v['until'] and v['until'] > now_m]
            return {
                'pid': os.getpid(), 'started': int(self.started), 'at': int(now), 'day': self.day,
                'signins': self.counts['signins'], 'refused': self.counts['refused'],
                'blocked': self.counts['blocked'], 'remembered': len(self.remembered),
                'users': sorted({v['user'] for v in self.remembered.values()}),
                'locked': locked, 'recent': list(self.recent), 'error': self.error,
            }

    def keep(self, force=False):
        """The status written when something happened - once a second at most, so a flood of requests is
        not a flood of writes - else every STATUS_EVERY seconds."""
        with self.keep_lock:
            now = self.monotonic()
            if not force and self.written is not None and (
                    now - self.written < STATUS_KEEP or (not self.dirty and now - self.written < STATUS_EVERY)):
                return
            self.dirty = False
            self.written = now
            try:
                write_json(self.status_path, self.status())
            except OSError as exc:
                log('its status could not be written: %s' % error_text(exc), error=True)


class Handler(http.server.BaseHTTPRequestHandler):
    """forward_auth's request: GET /check, with the request's own headers. Nothing else is answered."""

    protocol_version = 'HTTP/1.1'
    server_version = 'clientless'
    sys_version = ''
    timeout = 30

    def do_GET(self):
        self._answer(True)

    def do_HEAD(self):
        self._answer(False)

    def _refuse_method(self):
        self._send(Answer(405, [('Allow', 'GET, HEAD')], 'Only GET /check is answered here.\n'), True)

    do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _refuse_method

    def _answer(self, body):
        # a body is never read here, so a request that comes with one ends its connection
        if self.headers.get('Content-Length', '0').strip() not in ('', '0') or self.headers.get('Transfer-Encoding'):
            self.close_connection = True
        if self.path.split('?', 1)[0] != '/check':
            self._send(Answer(404, [], 'Only GET /check is answered here.\n'), body)
            return
        values = self.headers.get_all('Authorization') or []
        # two Authorization headers are no credentials anyone would send: read as ones that cannot be read
        authorization = values[0] if len(values) == 1 else ('-' if values else None)
        try:
            answer = self.server.gate.handle(authorization, self.headers.get(CLIENT))
        except Exception as exc:       # never a traceback to Caddy: a 503, said in the system log
            log('a request could not be answered: %s' % exc.__class__.__name__, error=True)
            answer = busy()
        self._send(answer, body)
        self.server.gate.keep()

    def _send(self, answer, body):
        data = answer.body.encode('utf-8')
        self.send_response(answer.status)
        for name, value in answer.headers:
            self.send_header(name, value)
        self.send_header('Cache-Control', 'no-store')
        if data:
            self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if body and data:
            self.wfile.write(data)

    def address_string(self):
        return 'caddy'

    def log_message(self, format, *args):        # the gate logs each sign-in, not each request
        pass


# Who reaches the socket, by the user os-caddy runs Caddy as (its System User, settings.py's caddy.user):
# (group, the socket's mode, its directory's mode). Caddy as root - os-caddy's default - needs nobody
# else; as www, the group www: every program running as www, Caddy among them.
ACCESS = {'root': ('wheel', 0o600, 0o700), 'www': ('www', 0o660, 0o750)}


def caddy_user(conf):
    return ((conf or {}).get('caddy') or {}).get('user') or 'root'


def own(path, group):
    """path made root's and group's - on a firewall, as root; elsewhere left as it is."""
    if grp is None or os.geteuid() != 0:
        return
    try:
        os.chown(path, 0, grp.getgrnam(group).gr_gid)
    except (KeyError, OSError) as exc:
        log('%s could not be given to the group %s: %s' % (path, group, exc.__class__.__name__), error=True)


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True
    block_on_close = False

    def __init__(self, path, gate, user='root'):
        self.gate = gate
        self.path = path
        self.allowed = None
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        try:
            os.unlink(path)          # one left by a bridge that did not end: the lock says none runs
        except FileNotFoundError:
            pass
        old = os.umask(0o177)        # made 0600 from the start, root's alone until it is opened to Caddy
        try:
            socketserver.UnixStreamServer.__init__(self, path, Handler)
        finally:
            os.umask(old)
        self.permit(user)

    def permit(self, user):
        """The socket and its directory opened to the user os-caddy runs Caddy as, and to nobody else:
        root:wheel 0600 and 0700 with Caddy as root, root:www 0660 and 0750 with os-caddy's System User
        www - at the start, and again whenever that user changes in config.xml."""
        group, sock_mode, dir_mode = ACCESS.get(user, ACCESS['root'])
        folder = os.path.dirname(self.path)
        # narrowed first, then given its group, then opened: never open to a group it is not meant for
        for path, mode in ((self.path, sock_mode), (folder, dir_mode)):
            os.chmod(path, mode & 0o700)
            own(path, group)
            os.chmod(path, mode)
        self.allowed = user if user in ACCESS else 'root'


def hold(path=LOCK):
    """The bridge's lock, held for as long as it runs - one bridge at a time - or None when another holds it.
    The holder writes its pid into it."""
    os.makedirs(os.path.dirname(path), mode=0o750, exist_ok=True)
    handle = os.fdopen(os.open(path, os.O_RDWR | os.O_CREAT, 0o640), 'r+', encoding='ascii')
    if fcntl is not None:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return None
    handle.seek(0)
    handle.truncate()
    handle.write('%d\n' % os.getpid())
    handle.flush()
    return handle


def holder(path=LOCK):
    try:
        with open(path, encoding='ascii') as handle:
            pid = int(handle.read().split()[0])
    except (OSError, ValueError, IndexError):
        return None
    return pid if pid > 1 else None


def take_lock(path, service, stopped, sleep=time.sleep):
    """The lock, for `run`. Started by hand while another bridge holds it: None at once, and said. Started
    by the service: it waits, said once, until that one ends or this one is asked to stop - ending instead
    would have daemon(8) start it again every ten seconds."""
    try:
        held = hold(path)
    except OSError as exc:
        log('its lock could not be taken: %s - not started' % error_text(exc), error=True)
        return None
    if held is not None:
        return held
    other = holder(path)
    who = ' (pid %d)' % other if other else ''
    if not service:
        log('another bridge is running%s: this one ends' % who, error=True)
        return None
    log('waiting: another bridge is running%s, and this one starts when it ends' % who)
    while not stopped():
        sleep(1.0)
        try:
            held = hold(path)
        except OSError:
            continue
        if held is not None:
            return held
    return None


def serve(gate, path=settings.SOCKET, stop=None, again=None, sleep=time.sleep):
    """The bridge until a stop: requests answered on the socket, each in a thread of its own; the status
    kept; config.xml read again after a SIGHUP, and asked whether it changed at each turn as a request
    asks it, so the socket follows the user os-caddy runs Caddy as with no request at all. The loop sleeps
    half a second at a time: a request does not wait for it, as it asks config.xml itself."""
    stop = stop if stop is not None else []
    again = again if again is not None else []
    server = Server(path, gate, caddy_user(gate.conf))
    thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.5}, daemon=True)
    thread.start()
    try:
        while not stop:
            if again:
                del again[:]
                gate.load()
            user = caddy_user(gate.settings())
            if user != server.allowed:
                try:
                    server.permit(user)
                    log('its socket opened to %s, the user os-caddy runs Caddy as' % user)
                except OSError as exc:      # asked again at the next turn of the loop
                    log('its socket could not be opened to %s: %s' % (user, error_text(exc)), error=True)
                    sleep(5.0)
            gate.keep()
            sleep(0.5)
    finally:
        server.shutdown()
        server.server_close()
        try:
            os.unlink(path)
        except OSError:
            pass
        gate.keep(force=True)


ORIGIN = 'bridge.py, from os-clientless (https://github.com/AbdelmonemAwad/os-clientless)'


def main(argv):
    if (argv[1] if len(argv) > 1 else '') != 'run':
        print('usage: bridge.py run [--service]', file=sys.stderr)
        print(ORIGIN, file=sys.stderr)
        return 2
    stop, again = [], []
    signal.signal(signal.SIGTERM, lambda number, frame: stop.append(number))
    signal.signal(signal.SIGINT, lambda number, frame: stop.append(number))
    signal.signal(signal.SIGHUP, lambda number, frame: again.append(number))
    held = take_lock(LOCK, '--service' in argv[2:], lambda: bool(stop))
    if held is None:
        return 0 if stop else 1
    del again[:]
    try:
        gate = Gate()
        log('started, on %s' % settings.SOCKET)
        log(ORIGIN)
        serve(gate, settings.SOCKET, stop, again)
    except OSError as exc:
        log('it could not listen on %s: %s' % (settings.SOCKET, error_text(exc)), error=True)
        return 1
    finally:
        held.close()
    log('stopped')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
