<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/readme/banner-light.svg">
  <img src="docs/images/readme/banner-light.svg" alt="os-clientless - Remote access from a browser, with nothing to install" width="100%">
</picture>

<p align="center">
  <img alt="status: written, not released" src="https://img.shields.io/badge/status-written%2C%20not%20released-lightgrey.svg?style=flat-square">
  <a href="https://github.com/AbdelmonemAwad/os-clientless/actions/workflows/checks.yml"><img alt="checks on main" src="https://img.shields.io/github/actions/workflow/status/AbdelmonemAwad/os-clientless/checks.yml?branch=main&amp;style=flat-square&amp;label=checks"></a>
  <a href="LICENSE"><img alt="licence: BSD-2-Clause" src="https://img.shields.io/badge/licence-BSD--2--Clause-blue.svg?style=flat-square"></a>
  <a href="#what-is-tested"><img alt="OPNsense 26.7" src="https://img.shields.io/badge/OPNsense-26.7-d94f00.svg?style=flat-square"></a>
  <a href="https://github.com/AbdelmonemAwad/opnsense-arabic"><img alt="the page in English and in Arabic" src="https://img.shields.io/badge/GUI-English%20%C2%B7%20Arabic-2da44e.svg?style=flat-square"></a>
  <a href="https://github.com/AbdelmonemAwad/os-xgs-npu"><img alt="part of os-xgs-npu" src="https://img.shields.io/badge/part%20of-os--xgs--npu-9a6700.svg?style=flat-square"></a>
</p>

# Clientless Access for OPNsense

The members of one OPNsense group signed in to Apache Guacamole, on a host of its own, from a browser with nothing to install - by the firewall's own authentication servers, a one-time password required by default, behind os-caddy.

> ~~**Planned - nothing here runs yet.** This repository was opened on 2026-11-16 to hold
> Clientless Access as a plugin of its own. No code has been written or moved into it, and there is no
> release.~~
>
> **Written, not released (2026-11-20).** Its first part is here: the one piece the existing way of
> doing this lacked - Guacamole on another host behind os-caddy was there; signing in with the
> firewall's own users was not. Off by default. It has not run on an appliance or with a Guacamole yet:
> what was run is under [What is tested](#what-is-tested), what was not under [Not yet](#not-yet-and-why).

<p align="center"><b>Contents:</b> <a href="#what-it-does">What it does</a> &middot; <a href="#setting-it-up">Setting it up</a> &middot; <a href="#what-it-does-not-do">What it does not do</a> &middot; <a href="#not-yet-and-why">Not yet, and why</a> &middot; <a href="#what-is-tested">What is tested</a> &middot; <a href="#installation">Installation</a> &middot; <a href="#updates">Updates</a> &middot; <a href="#where-it-fits">Where it fits</a> &middot; <a href="#licence">Licence</a></p>

## What it does

**VPN: Clientless Access** (XGS: Clientless Access, order 72, when os-xgs-npu is installed), one page, off
by default:

- **the site** - a name of the owner's, served by os-caddy, OPNsense's Caddy plugin, on its HTTPS port. The
  plugin writes it as `/usr/local/etc/caddy/caddy.d/clientless.conf`, the file os-caddy's Caddyfile
  imports for "user specific configuration out of scope of this template", one route in this order:
  requests from outside the allowed networks dropped, where Settings names any (as an os-caddy access
  list drops them); any `REMOTE_USER` the request brings taken away; Caddy's `forward_auth` asking the
  bridge, below, and copying the `REMOTE_USER` it answers with onto the request; the bare name sent to
  Guacamole's path; and `reverse_proxy` to Guacamole, the browser's credentials taken away first -
  Guacamole is given the user's name, never the password. WebSockets, which Guacamole's client uses,
  are proxied by Caddy as any request;
- **the certificate** - ACME as os-caddy gets its certificates (Caddy's own challenges on os-caddy's HTTP
  and HTTPS ports, which the authority must reach, and os-caddy's ACME e-mail), ACME with os-caddy's DNS
  provider (its key, resolvers and delays, as os-caddy writes them for its own domains - nothing opened
  for the challenge), or a certificate from System: Trust with the authorities above it, written beside
  os-caddy's own as `os-clientless.pem` and `.key` (0600). An IP address as the name takes only the last;
- **Apply** - the site is written, then Caddy is asked to read the whole configuration (`caddy validate`
  on os-caddy's Caddyfile, its scratch files in a directory of their own, removed after). A site Caddy
  refuses is never left: what was there is put back and Caddy's own words are shown - unless Caddy
  refuses its configuration without this site too, which is os-caddy's to put right and is said. Then
  os-caddy's own reload, its configd action, only where the site changed and Caddy runs. While off, the
  site is taken away the same way;
- **the bridge** - `bridge.py`, a small Python program under daemon(8), the firewall's service
  `clientless`, started at boot while on. It answers on a Unix socket in `/var/run/os-clientless`, which
  only root and Caddy's user (root, or www with os-caddy's System User www) can reach - no port on the
  firewall is taken. For each request it is given the browser's Basic credentials and the address the
  request came from (Caddy's `{client_ip}`), and answers 200 with `REMOTE_USER`, or a Basic challenge,
  or 429 while the address is refused, or 503 when the check cannot be made now; it never reads a
  `REMOTE_USER` of the request's own;
- **the check** - OPNsense's own: `authcheck.php` asks `AuthenticationFactory::authenticate('clientless',
  ...)`, which finds the plugin's authentication service by its name, as it finds IPsec's - the servers
  of Settings in their order, the group of Settings by its gid. Each refusal by a server takes two
  seconds there, OPNsense's own penalty. The factory writes each sign-in and refusal to the audit log
  (System: Log Files: Audit), and the plugin adds a line with the address it came from, as the web GUI's
  login adds its own. The credentials reach the check on its standard input, never on a command line;
- **a one-time password** - required by default: only the servers that ask for one, Local + Timebased One
  Time Password and LDAP + Timebased One Time Password, are used. Users type the code and their
  password in the browser's password box, as OPNsense's own login takes them (the code first, unless the
  server's "Reverse token order" is set). Turned off, any server is used - a RADIUS server that asks for
  its own code among them - and the page says a password alone signs in;
- **who** - the members of the group of Settings, as System: Access: Groups keeps them, and nobody
  without a group: a user of an LDAP or RADIUS server needs an account on the firewall too, which LDAP's
  automatic user creation makes;
- **remembering a sign-in** - a browser sends the same credentials with every request, and a one-time
  password in them is good for less than a minute, so the bridge remembers a sign-in once checked: by a
  SHA-256 of the credentials and the address they came from, never the credentials, for 60 minutes
  without a request and 12 hours at most by default. It forgets it at once when its user changes in
  config.xml - disabled, expired, out of the group, a new password or code - and forgets every one when
  the servers, the group or the one-time password of Settings change, or a chosen server's own settings,
  and when the bridge stops. Apply keeps them otherwise;
- **guessing** - five failed sign-ins from one address in 15 minutes and the address is refused for 15
  minutes, by default (3 to 20, 1 to 1440 minutes): a 429 with its Retry-After, and a line in the audit
  log. An IPv6 address counts by its /64. A sign-in already remembered from a refused address goes on -
  the address may be shared, a NAT - while new credentials from it are refused. The same wrong
  credentials sent again within a minute are answered without a check and counted once, so a browser's
  parallel requests are one attempt; the same new credentials asked for at once are checked once; four
  checks run at a time, one at a time from each address;
- **the page** - four cards: Caddy (installed, on, running, and the site as the last Apply left it, with
  why where it is not in place), Guacamole (asked once from the firewall at its address, while on - any
  answer is its host reached), today's sign-ins with the bridge running, and today's refusals with the
  addresses refused now. Under them: the address users open, that only a rule of the owner's own on WAN
  lets it in, that Guacamole must take connections from the firewall only, and - where it is so - that
  the web GUI holds a port Caddy needs, that a password alone signs in, that os-caddy's Auto HTTPS is
  off. A Sign-ins tab lists the last 20 events, each with what came of it, and the addresses refused
  now; and Settings.

## Setting it up

**Guacamole, on a host of its own.** Its header authentication extension, `guacamole-auth-header`,
reading `REMOTE_USER` - its default - layered on an extension that holds the connections, such as its
database, with users named as on the firewall. In Guacamole's own Docker image the extension is turned
on with `HTTP_AUTH_ENABLED: "true"` (Guacamole 1.6.0's manual). Guacamole's manual says what matters most
here: the header "must be stripped from untrusted requests" - the site takes it away from every request
before the bridge's answer puts it back, and **Guacamole is to take connections from the firewall only**
(its host's own firewall, or the port it publishes bound to the address the firewall reaches): whoever
reaches it another way can give any user name. The page asks Guacamole's address once from the firewall
and says whether it answered; it cannot see who else can reach it.

**os-caddy.** Installed by `install/install.sh` where it is not, off as it installs itself: turn it on in
Services: Caddy: General Settings. Its pages then show "The configuration contains manual overwrites"
- os-caddy's notice for any file in `caddy.d`, which this plugin's site is.

**The ports.** Caddy takes 80 and 443 by default, and so does OPNsense's web GUI: 443, and 80 for its
redirect to HTTPS. Either the web GUI moves - System: Settings: Administration, its TCP port and HTTP
Redirect, as OPNsense's own Caddy how-to does it - or os-caddy takes other ports (its HTTP Port and HTTPS
Port), and users type the port. The plugin never moves either; the page says which port is held.

**The rule.** Nothing is reached from outside until a rule of the owner's own on WAN passes os-caddy's
HTTPS port to This Firewall - and its HTTP port where ACME's HTTP challenge is used. The plugin adds no
rule.

**This page.** The name, Guacamole's address (`http://192.0.2.10:8080/guacamole/` for its own images),
the servers, the group, and the certificate; the allowed networks where users come from known places.

## What it does not do

- **no Guacamole on the firewall** - Guacamole runs on another host (phase 0's settled point): it is
  neither in OPNsense's package catalogue nor in what OPNsense builds, and FreeBSD's ports would bring
  Java, Tomcat and FreeRDP onto the firewall;
- **no connections here** - which RDP, SSH or VNC connection a user gets is Guacamole's, in the extension
  the header authentication is layered on;
- **no sign-out** - Basic authentication has none: Guacamole's own Logout ends its session, and the next
  request signs in again while the browser keeps the credentials and the bridge remembers them; closing
  the browser forgets them there;
- **no form of its own** - the browser's sign-in prompt asks, as a Basic challenge does;
- **no rule, no port moved** - no firewall rule is added, and neither the web GUI's port nor os-caddy's is
  changed;
- **no L2TP** - the plan's item names it, and no L2TP or PPTP plugin exists in OPNsense 26.7; IPsec and
  WireGuard remain OPNsense's own remote access;
- **nothing in hardware** - a browser's connection ends on the firewall, at Caddy, and Caddy's to
  Guacamole starts there; os-xgs-npu's drivers, by their source, take no connection whose other end is
  the firewall's own address (phase 0's reading; not measured yet). Guacamole's own connections to inside
  hosts cross the firewall only where they are in another network, as any forwarded connection.

## Not yet, and why

- **the lab** - phase 0's lab is still to run: os-caddy installed on the second XGS 3300, Guacamole on a
  host of the lab, an RDP and an SSH session from a browser on the WAN side behind os-caddy with a valid
  certificate (the plan's acceptance), a wrong password, a user outside the group, a forged
  `REMOTE_USER` from outside, the guessing limit, and Guacamole in a FreeBSD jail on the appliance for
  one RDP session's cost on the host's processor (measured only on the owner's word). None of it has
  run: everything below was run away from an appliance;
- **Caddy's side, measured** - that os-caddy 2.2.3's Caddy takes the site as written - `forward_auth` to
  a Unix socket, `{client_ip}`, `copy_headers`, the route's order - is read from Caddy's and os-caddy's
  documentation and source, and not measured yet; nor a WebSocket through `forward_auth`;
- **OPNsense's Login Protection** - whether it reads the plugin's lines in the audit log and blocks a
  guessing address too is not measured yet; the bridge's own limit does not depend on it;
- **the cost** - of a check on an appliance, and of the bridge under many requests: not measured yet;
- **the page in a browser** - not opened yet, in either theme or language.

## What is tested

On 2026-11-20, from this branch, away from an appliance - the checks, run under Python 3.14, PHP 8.5 and
node 24 and 26:

- **the bridge** - `tools/test-bridge.py`, 98 checks: Basic credentials read, and every kind that cannot
  be; an address as a source, IPv6 by its /64; a sign-in checked once and remembered by its credentials
  and address, until unused for the idle minutes or older than the lifetime; forgotten when its user
  changes in config.xml - a new password, disabled, out of the group, its expiry date passed - and all of
  them when who may sign in changes; a user OPNsense makes during the check remembered at once; refused credentials answered again for a minute without a check; an
  address refused after its failures with its Retry-After and said in the audit log, counted from
  nothing once its time is up, a sign-in clearing its failures, one remembered going on; the same new
  credentials asked at once checked once; one check at a time from an address and four in all; a check
  that fails never a refusal counted; the status; over its Unix socket, `REMOTE_USER` answered and never
  read from the request, an `X-Forwarded-For` of the request's own never taken for the address, two
  `Authorization` headers refused, the socket 0660; the credentials on the check's standard input;
- **the site** - `tools/test-site.py`, 41 checks: the site in full for each kind of certificate,
  nothing written where it cannot be, text that would break out of the site refused, Apply - validated,
  put back when Caddy refuses it, kept when Caddy refuses its own configuration, reloaded only where it
  changed and Caddy runs, the certificate's files and modes; the names and addresses taken and refused,
  one table with the model's; the model's XML and the form in step with the scripts;
- **the page's status** - `tools/test-status.py`, 26 checks: os-caddy, the site, the address users open,
  today's counts, the ports the web GUI holds in each case, Guacamole asked for real on the loopback;
- **OPNsense's side** - `tools/test-auth.php`, 27 checks: the authentication service as the factory
  finds it, its servers with and without a one-time password, its group; `authcheck.php`'s answers and
  audit lines, and the script run as the bridge runs it. And once, away from the checks, OPNsense 26.7's
  own `AuthenticationFactory`, `Local`, `LocalTOTP` and `TOTP` classes finding the service by its name
  and signing in a user of the group with a code and a password, refusing her password alone, a user
  outside the group, a server without a one-time password while one is required, and anyone while off;
- **the model** - `tools/test-model.php`, 19 checks; **the page's API** - `tools/test-mvc.php`, 13
  checks: Apply's order, the site, os-caddy's reload, the bridge; **the page's script** -
  `tools/test-page.js`, 31 checks, under node with a stand-in jQuery; **the installation** -
  `tools/test-install.py`, 47 checks, in a temporary root: every file laid down with its mode and taken
  away, os-caddy installed where it is not and never removed, the site taken away and os-caddy reloaded
  at a removal, the package refused without os-caddy; **the self-update** - `tools/test-self-update.py`,
  45 checks, as os-blocklists has it;
- **the strings** - `tools/check-strings.py`: each of the 114 strings the GUI shows is in `source.json`;
  23 have their Arabic in opnsense-arabic already, the other 91 wait for it there;
- **the rest** - every installed file removed by the uninstaller (`tools/check-uninstall.sh`), `php -l`,
  `py_compile` and pyflakes, `sh -n`, XML and JSON, nothing private, no Arabic in the code, the copyright
  line; and, by hand, the page kit (kit).

## Installation

It is not in the OPNsense plugin repository, so there is no `pkg install os-clientless`, and there is no
release yet.

**From a checkout** of this repository, on the firewall, as root:

```sh
sh install/install.sh
```

It checks the PHP with `php -l` and the Python with `py_compile` before anything is copied, installs
os-caddy from OPNsense's repository where it is not, copies `src/` onto `/usr/local`, puts the page in the
menu (`place-menu.sh`: XGS with os-xgs-npu, VPN without), writes the site as the settings have it - none
while off - and stops the bridge, or starts it again where it is on. Safe to run again: the settings in
config.xml are kept.

`sh install/uninstall.sh` stops the bridge, takes the site away and reloads os-caddy, and removes the
plugin's files, its menu entry and what it last did. The settings stay in config.xml, and os-caddy stays
installed, with its own settings: remove it in System: Firmware: Plugins if nothing else needs it.

**From a package**, once there is a release: `tools/make-package.sh` builds it on a firewall, and
`release.yml` in a FreeBSD virtual machine for each release, as os-blocklists does. The package refuses
to install without os-caddy.

## Updates

As os-blocklists: taken by hand, to this repository's **releases** - from **XGS: Updates**, its
*Plugins* tab, where an os-xgs-npu that lists this plugin is installed, or by running
`/usr/local/opnsense/scripts/clientless/self-update.py` (`check` to ask). A release is installed only as
its owner signed it (`release.json` and its Ed25519 signature, the public key in `release-keys/`), only
forward, by the `install/install.sh` it carries. No cron entry runs it.

## Where it fits

It is one part of the [os-xgs-npu](https://github.com/AbdelmonemAwad/os-xgs-npu) project, which puts OPNsense on Sophos XGS hardware, and works the way its other plugins do: changes by pull request, a release installed from **XGS: Updates**, its Arabic in [opnsense-arabic](https://github.com/AbdelmonemAwad/opnsense-arabic)'s catalogue. It installs the same on a plain OPNsense: nothing of it touches the hardware. OPNsense's own IPsec and WireGuard, and os-caddy's own domains, are left as they are.

## Licence

BSD 2-Clause - see [LICENSE](LICENSE).
