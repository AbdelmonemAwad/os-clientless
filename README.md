<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/top/os-clientless-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="https://npuforge.org/readme/top/os-clientless-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/top/os-clientless-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://npuforge.org/readme/top/os-clientless-narrow-light.svg">
  <img src="https://npuforge.org/readme/top/os-clientless-light.svg" alt="os-clientless - Remote access from a browser, with nothing to install. os-xgs-npu turns two, December 2024 to December 2026. Thank you to everyone who tested, reported and contributed. Happy New Year 2027." width="100%">
</picture>

<p align="center">⚠️ <a href="https://npuforge.org/before-you-install/"><b>Before you install</b></a>: no warranty &middot; official source and licence</p>

<p align="center">
  <a href="https://github.com/AbdelmonemAwad/os-clientless/releases/latest"><img alt="the newest release" src="https://img.shields.io/github/v/release/AbdelmonemAwad/os-clientless?sort=semver&amp;style=flat-square&amp;label=release&amp;color=8250df"></a>
  <a href="https://github.com/AbdelmonemAwad/os-clientless/actions/workflows/checks.yml"><img alt="checks on main" src="https://img.shields.io/github/actions/workflow/status/AbdelmonemAwad/os-clientless/checks.yml?branch=main&amp;style=flat-square&amp;label=checks"></a>
  <a href="https://www.bestpractices.dev/projects/17981"><img alt="OpenSSF Best Practices" src="https://www.bestpractices.dev/projects/17981/badge"></a>
  <a href="LICENSE"><img alt="licence: BSD-2-Clause" src="https://img.shields.io/badge/licence-BSD--2--Clause-blue.svg?style=flat-square"></a>
  <a href="#what-is-tested"><img alt="OPNsense 26.7" src="https://img.shields.io/badge/OPNsense-26.7-d94f00.svg?style=flat-square"></a>
  <a href="https://github.com/AbdelmonemAwad/opnsense-arabic"><img alt="the page in English and in Arabic" src="https://img.shields.io/badge/GUI-English%20%C2%B7%20Arabic-2da44e.svg?style=flat-square"></a>
  <a href="https://github.com/AbdelmonemAwad/os-xgs-npu"><img alt="part of os-xgs-npu" src="https://img.shields.io/badge/part%20of-os--xgs--npu-9a6700.svg?style=flat-square"></a>
</p>

# Clientless Access for OPNsense

The members of one OPNsense group signed in to Apache Guacamole, on a host of its own, from a browser with nothing to install - by the firewall's own authentication servers, a one-time password required by default, behind os-caddy.

> **1.0.6, the latest (2027-01-01):** the Sign-ins tab can be read on a phone, and an Arabic page keeps its
> dates and addresses whole ([its
> notes](https://github.com/AbdelmonemAwad/os-clientless/releases/tag/v1.0.6)). 1.0.5 (2026-12-29): Apply
> asks Caddy again for a site it refused, and the page says when Caddy has not read it. Its first part is
> here since
> 1.0.0, the first release
> (2026-12-02): the one piece the existing way of doing this lacked - Guacamole on another host behind
> os-caddy was there; signing in with the firewall's own users was not. Off by default. 1.0.1 to 1.0.4
> changed its self-check, its source headers and its comments, as each release's notes say. Before 1.0.0
> it ran on two appliances with OPNsense 26.7.9_1: on the XGS 136 (2026-11-21) and the second XGS 3300
> (2026-11-22) against a stand-in for Guacamole, and on that 3300 against a real Guacamole 1.6.0, an SSH
> session from it through os-caddy (2026-11-29); on both again on 2026-11-30, the 136 through that day's
> tree against the stand-in and both with the two fixes it gave. What was run is under
> [What is tested](#what-is-tested), what was not under [Not yet](#not-yet-and-why).

<p align="center"><b>Contents:</b> <a href="#what-it-does">What it does</a> &middot; <a href="#setting-it-up">Setting it up</a> &middot; <a href="#what-it-does-not-do">What it does not do</a> &middot; <a href="#not-yet-and-why">Not yet, and why</a> &middot; <a href="#what-is-tested">What is tested</a> &middot; <a href="#installation">Installation</a> &middot; <a href="#updates">Updates</a> &middot; <a href="#where-it-fits">Where it fits</a> &middot; <a href="#licence">Licence</a></p>

<p>
<a href="https://npuforge.org/docs/manual/clientless-access/"><picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/tour/os-clientless-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="https://npuforge.org/readme/tour/os-clientless-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/tour/os-clientless-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://npuforge.org/readme/tour/os-clientless-narrow-light.svg">
  <img src="https://npuforge.org/readme/tour/os-clientless-light.svg" alt="XGS: Clientless Access in OPNsense on an XGS 3300, one tab after the other, and under each page what was measured: 48 pictures a second of a remote desktop in the browser while its text scrolls. The appliance was 22 % busy; 0.3 to 0.5 s to check a password with its code; 0.0014 s for each request behind it. The names and addresses shown are made up." width="100%">
</picture></a>
</p>

**Its page** on the second XGS 3300, one tab after the other, and under each what was measured. The names and addresses
here are made up; the sign-ins were made on that appliance. What each part of it does, step by step:
[the user guide](https://npuforge.org/docs/manual/clientless-access/).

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
  are proxied by Caddy as any request; Caddy ends every one at a reload - os-caddy's every Apply, and
  this page's where the site changes - unless told to wait, so the site has it keep them open for the
  sign-in's lifetime at most (`stream_close_delay`): a session open then goes on, one open when the
  plugin is turned off too - Guacamole's own Active Sessions ends one at once;
- **the certificate** - ACME as os-caddy gets its certificates (Caddy's own challenges, which an ACME
  authority sends to ports 80 and 443 of the name - HTTP-01 to 80, TLS-ALPN-01 to 443 - so os-caddy's
  own ports, or forwarded to them on WAN where os-caddy listens on others; and os-caddy's ACME e-mail),
  ACME with os-caddy's DNS provider (its key, resolvers and delays, as os-caddy writes them for its own
  domains - nothing opened for the challenge), or a certificate from System: Trust with the authorities
  above it, written beside os-caddy's own as `os-clientless.pem` and `.key` (0600). An IP address as the
  name takes only the last. What the site copies - that certificate, os-caddy's DNS provider and key - is
  written again at os-caddy's every start and reload, where os-caddy exports its own certificates from
  System: Trust again: a certificate renewed in place reaches the name once os-caddy is reloaded after
  the renewal, as os-caddy's own domains need, and until then the Caddy card says the site in place is
  not what the settings give now;
- **Apply** - the site is written, then Caddy is asked to read the whole configuration (`caddy validate`
  on os-caddy's Caddyfile, its scratch files in a directory of their own, removed after). A site Caddy
  refuses is never left: what was there is put back and Caddy's own words are shown - unless Caddy
  refuses its configuration without this site too, which is os-caddy's to put right and is said. Then
  os-caddy's own reload, its configd action, where Caddy runs and the site changed, or Caddy has not
  started with it since it was written. `caddy validate` does not look at the ports, so a reload can still
  be refused - for one the web GUI holds, say - and Caddy goes on with what it had: the Caddy card then
  says that Caddy has not read the site yet, and once the port is free Apply asks again. While off, the
  site is taken away the same way;
- **the bridge** - `bridge.py`, a small Python program under daemon(8), the firewall's service
  `clientless`, started at boot while on. It answers on a Unix socket in `/var/run/os-clientless`, which
  only the user os-caddy runs Caddy as can reach: root alone (0600) with Caddy as root, os-caddy's
  default, and the group www too (0660) with os-caddy's System User www - every program running as www,
  Caddy among them - followed when that setting changes, and before Caddy starts again: os-caddy's start
  runs this plugin's `caddysite.py sync`, which asks the bridge to read config.xml at once and waits for
  its socket, three seconds at most. os-caddy's own help has Caddy
  turned off and on again, each with Apply, for such a change: a Caddy left running as www after the
  setting went back to root is refused by the socket until it starts again. No port on the firewall is
  taken. For each
  request it is given the browser's Basic credentials and the address the
  request came from (Caddy's `{client_ip}`), and answers 200 with `REMOTE_USER`, or a Basic challenge,
  or 429 while the address is refused, or 503 when the check cannot be made now; it never reads a
  `REMOTE_USER` of the request's own;
- **the check** - OPNsense's own: `authcheck.php` asks `AuthenticationFactory::authenticate('clientless',
  ...)`, which finds the plugin's authentication service by its name, as it finds IPsec's - the servers
  of Settings in the order their list shows them, the group of Settings by its gid. Every refusal takes
  as long, whatever was wrong: at least two seconds for each server tried, what OPNsense's own penalty
  makes a wrong password cost. The factory alone refuses a user outside the group at once when a server
  took their password, so its time would tell that password; it tells nothing here. The factory writes
  each sign-in and refusal to the audit log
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
  keyed hash (HMAC-SHA-256, under a random key new at each start of the bridge and never written) of the user name,
  the password and the address they came from, never the credentials, for 60 minutes without a request
  and 12 hours at most by default. It forgets it when its user changes in
  config.xml - disabled, expired, out of the group, a new password or code - and forgets every one when
  the servers, the group or the one-time password of Settings change, or a chosen server's own settings,
  and when the bridge stops; Apply keeps them otherwise. Each request asks config.xml whether it
  changed - its time, size and inode - so a change holds from the first request after config.xml is
  written, with Apply or without. Forgetting stops the next request: a session
  already open in Guacamole - one WebSocket, asked for once - goes on until it ends, and Guacamole's own
  Active Sessions ends one at once;
- **a sign-in that ended** - the browser keeps sending the same credentials by itself, its one-time
  password long past. For a week they are known as a sign-in that ended: still checked - a password
  alone that is still right signs in again - but a refusal of them is answered with the prompt and
  never counted against the address, as they were right once. A bridge that starts again, at a boot or
  an update, knows none of them: a browser still holding old credentials then counts once a minute
  until its user types new ones;
- **guessing** - five failed sign-ins from one address in 15 minutes and the address is refused for 15
  minutes, by default (3 to 20, 1 to 1440 minutes): a 429 with its Retry-After, and a line in the audit
  log. An IPv6 address counts by its /64. A sign-in already remembered from a refused address goes on -
  the address may be shared, a NAT - while new credentials from it are refused; a sign-in clears the
  failures of its own user name from its address, their own typos, and nobody else's. The same wrong
  credentials sent again within a minute are answered without a check and counted once, so a browser's
  parallel requests are one attempt - "Basic" however the browser writes it; the same new credentials
  asked for at once are checked once; four checks run at a time, one at a time from each address. So
  wrong passwords from enough addresses at once keep the four checks busy, two seconds each, and a new
  sign-in then waits up to 15 seconds and is told to try again (503), while those remembered go on. A
  sign-in that cannot be checked at all - PHP being replaced by an update, the self-check having switched
  the sign-in off - is a 503 too and counts against nobody; the system log says why once a minute, with how
  many there were since. A directory server that does not answer is a refusal to OPNsense's factory, and is
  counted as one: while
  an LDAP or RADIUS server is down, an address is refused once its failed sign-ins are spent. This limit is the gate's
  only one: OPNsense's Login Protection blocks an address on SSH's port and the web GUI's
  (`filter.lib.inc`), never on os-caddy's;
- **the page** - four cards: Caddy (installed, on, running, and the site as the last Apply left it, with
  why where it is not in place, and whether Caddy has read it - told by the copy Caddy keeps of the
  configuration it runs), Guacamole (asked once from the firewall at its address, while on - any
  answer is its host reached), today's sign-ins with the bridge running, and today's refusals with the
  addresses refused now. Under them: the address users open, that only a rule of the owner's own on WAN
  lets it in, that Guacamole must take connections from the firewall only, and - where it is so - that
  the web GUI holds a port Caddy needs, that a password alone signs in, that ACME's challenges cannot
  reach os-caddy's ports, that os-caddy's Auto HTTPS leaves the name without a certificate. A Sign-ins
  tab lists the last 20 events, each with what came of it, and the addresses refused now; and Settings.

## Setting it up

**Guacamole, on a host of its own.** Its header authentication extension, `guacamole-auth-header`,
reading `REMOTE_USER` - its default - layered on an extension that holds the connections, such as its
database, with users named as on the firewall. In Guacamole's own Docker image the extension is turned
on with `HTTP_AUTH_ENABLED: "true"` (Guacamole 1.6.0's manual). Guacamole's manual says what matters most
here: the header "must be stripped from untrusted requests" - the site takes it away from every request
before the bridge's answer puts it back, and **Guacamole is to take connections from the firewall only**
(its host's own firewall, or the port it publishes bound to the address the firewall reaches): whoever
reaches it another way can give any user name. The page asks Guacamole's address once from the firewall
and says whether it answered; it cannot see who else can reach it. Three more points on that host:

- **Guacamole's own accounts** - a member of the group, once through the gate, can still post a user
  name and password of the extension the header authentication is layered on to Guacamole's
  `/api/tokens`, its default administrator `guacadmin` among them; which extension answers first is
  Guacamole's order. Change that administrator's password, or remove it once a user of the firewall's
  is Guacamole's administrator;
- **nothing between Caddy and Guacamole** - Caddy to Guacamole's own Tomcat, as its images publish it:
  a proxy such as nginx in between drops header names with an underscore by default
  (`underscores_in_headers off`), `REMOTE_USER` with them, and nobody would be signed in;
- **https to Guacamole** - Caddy, and the page's question, check Guacamole's certificate against this
  firewall's trust store: an authority of its own goes there, in System: Trust. The page asks with the
  store as it is now, and Caddy with the store as it was when Caddy started - a reload does not read it
  again: once the authority is added, os-caddy is turned off and on again, each with Apply.

**os-caddy.** Installed by `install/install.sh` where it is not, off as it installs itself: turn it on in
Services: Caddy: General Settings. Its pages then show "The configuration contains manual overwrites"
- os-caddy's notice for any file in `caddy.d`, which this plugin's site is.

**The ports.** Caddy takes 80 and 443 by default, and so does OPNsense's web GUI: 443, and 80 for its
redirect to HTTPS. Either the web GUI moves - System: Settings: Administration, its TCP port and HTTP
Redirect, as OPNsense's own Caddy how-to does it - or os-caddy takes other ports (its HTTP Port and HTTPS
Port), and users type the port. The plugin never moves either; the page says which port is held. With
os-caddy on other ports, an ACME authority's challenges - always to ports 80 and 443 of the name - reach
Caddy only through a port forward of the owner's own on WAN; else os-caddy's DNS provider, or a
certificate from System: Trust, serves the name.

**The rule.** Nothing is reached from outside until a rule of the owner's own on WAN passes os-caddy's
HTTPS port to This Firewall - and, where Caddy's own ACME challenges get the certificate, ports 80 and
443 of the name to os-caddy's HTTP and HTTPS ports. The plugin adds no rule.

**A certificate renewed.** A certificate of System: Trust renewed in place - by os-acme-client, or a
lab authority's new one - reaches the name at os-caddy's next start or reload, as it reaches os-caddy's
own domains: whatever renews it is to reload os-caddy after (configd's `caddy reload`, os-caddy's
"Reload Caddy service"), or the page's Apply writes it at once.

**This page.** The name, Guacamole's address (`http://192.0.2.10:8080/guacamole/` for its own images),
the servers, the group, and the certificate; the allowed networks where users come from known places.

## What it does not do

- **no Guacamole on the firewall** - Guacamole runs on another host: it is
  neither in OPNsense's package catalogue nor in what OPNsense builds, FreeBSD's ports would bring
  Java, Tomcat and FreeRDP onto the firewall, and one busy desktop takes half to four fifths of a core of
  an XGS 3300 there ([measured in a jail](#guacamole-on-the-appliance-itself-measured));
- **no connections here** - which RDP, SSH or VNC connection a user gets is Guacamole's, in the extension
  the header authentication is layered on;
- **no sign-out** - Basic authentication has none: Guacamole's own Logout ends its session, and the next
  request signs in again while the browser keeps the credentials and the bridge remembers them; closing
  the browser forgets them there;
- **no form of its own** - the browser's sign-in prompt asks, as a Basic challenge does;
- **no rule, no port moved** - no firewall rule is added, and neither the web GUI's port nor os-caddy's is
  changed;
- **no L2TP** - no L2TP or PPTP plugin exists in OPNsense 26.7; IPsec and
  WireGuard remain OPNsense's own remote access;
- **nothing in hardware** - a browser's connection ends on the firewall, at Caddy, and Caddy's to
  Guacamole starts there; os-xgs-npu's drivers, by their source, take no connection whose other end is
  the firewall's own address (the first reading; not measured yet). Guacamole's own connections to inside
  hosts cross the firewall only where they are in another network, as any forwarded connection.

## Not yet, and why

- **an RDP session to a Windows computer** - the RDP sessions that ran
  ([below](#guacamole-on-the-appliance-itself-measured)) went to xrdp, on FreeBSD;
- **the real Guacamole from the XGS 136** - the lab's Guacamole host takes connections from the second
  XGS 3300's address only, so the 136 ran against the stand-in;
- **ACME, either kind** - no lab name is public, so neither Caddy's own challenges nor os-caddy's DNS
  provider has got a certificate for this site yet: it needs a public DNS name and a WAN port forward
  or a DNS provider's key. The lab served the name with a lab authority's certificate;
- **a plain OPNsense** - the installation and removal on an OPNsense without os-xgs-npu: the lab's
  virtual machine for it was not running;
- **an update from the buttons of XGS: Updates** - os-xgs-npu lists this plugin on its *Plugins* tab
  since 0.2.0-alpha.2. The update to 1.0.2 ran on the second XGS 3300 on 2026-12-21 through the tab's own
  runner, `plugins.py update os-clientless`, called from a shell
  ([os-xgs-npu#1409](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1409): two updates started a
  moment apart ran at once, three of that evening's seven installs failed at the first try and each
  updated at the next; since os-xgs-npu#1410, released in 0.2.0-alpha.5, the second is answered `busy`);
  from the page's Update button it was not tried.

## What is tested

### On appliances

On two appliances with OPNsense 26.7.9_1, the plugin installed as an owner installs it - this tree
copied onto the box, then `install/install.sh` on a box without os-caddy - with os-caddy on ports 8088
and 8443, a lab authority's certificate for the name from System: Trust, a Local + Timebased One Time
Password server and a group of two lab users, one in it and one not. Settings were saved through the
model and Apply run as the page runs it; the page's data was read through configd's `clientless status`,
the scripts its API calls. Each run ended with the box put back as it was kept: config.xml and its
backups as before, the lab's users, authority, files and stand-ins gone.

**XGS 136, 2026-11-21 23:13-23:26 UTC**, at an earlier commit of the branch of [#1](https://github.com/AbdelmonemAwad/os-clientless/pull/1), which
became 1.0.0, before the page's tidy and the fixes of 2026-11-22 below, Guacamole a stand-in on the box's loopback that reports what
reaches it:

- **installation** - 9 s, os-caddy 2.2.3 and caddy-custom 2.11.9 installed by `install.sh`, 25 of 25
  files laid down as in the tree, the page under XGS at order 72, off; the page's data while off, the
  web GUI's 80 and 443 said to be held;
- **settings** - six wrong ones each refused with its message, nothing saved;
- **on** - the site written in its documented order and os-caddy reloaded, the certificate's files 0600
  and 0644, the socket 0600 in a 0700 directory, no new TCP port;
- **sign-ins** - no credentials 401 with the Basic challenge; a member's code and password 200 in
  0.44 s, Guacamole's place given `REMOTE_USER` and no `Authorization`; remembered, 0.01 s; the bare
  name 302 to `/guacamole/`; a forged `REMOTE_USER` replaced, and without credentials 401, never passed
  on; a client's `X-Forwarded-For` not taken for the address; a WebSocket through `forward_auth`, 101;
- **refusals** - a wrong password, a user outside the group, a password alone, a code five minutes old:
  2.06-2.07 s each; the same wrong credentials again within a minute 0.01 s, not counted;
- **guessing** - from the PC on the WAN side: five failures, then 429 with Retry-After 900, for a new
  user name and a forged `REMOTE_USER` too, and the audit log's line; from a refused address, new right
  credentials 429 and a sign-in remembered before it 200;
- **Login Protection** - running, and its table stayed empty: its rule, `.*Authentication error for .*`,
  is case-sensitive and the audit lines say "authentication error for", so it does not read them; its
  rules cover SSH's port and the web GUI's, never os-caddy's (`filter.lib.inc`), and the bridge's
  limit is the gate's only one;
- **the rest** - a password alone 200 with the one-time password off; a request from outside the
  allowed networks dropped; sign-ins remembered forgotten when the servers or the one-time password
  change; Caddy as www (os-caddy's System User), the socket 0660 root:www and a sign-in 200, and back to
  root, 0600; the site written again by os-caddy's own reload (caddy_sync); Guacamole's address with
  nobody there, `ECONNREFUSED` on the page; turned off, the site taken away and the bridge stopped;
- **removal**, with the plugin off - 1 s, 0 of 25 files, configd without the plugin's actions, the
  settings kept; os-caddy then removed in System: Firmware: Plugins, caddy-custom with it.

**Second XGS 3300, 2026-11-22 17:45-18:19 UTC**, with the page tidied since the run above - its
explanations behind full help - and each fix below as it came, the same stand-in, over https too:

- **the first reading** - no package of Guacamole, Tomcat, FreeRDP or OpenJDK in the enabled
  repositories; os-caddy 2.2.3, os-caddy-devel 2.2.3 and caddy-custom 2.11.9 in OPNsense's;
- **as on the 136** - the installation (8 s), seven wrong settings, the sign-ins (a new one 200 in
  0.31-0.33 s), the refusals (2.06-2.07 s), the guessing from the PC, a refused address, the one-time
  password off, the allowed networks and the forgetting, a disabled user forgotten too (401);
- **five faults, fixed on that branch and each run again after its fix** - Caddy as www got 502 for the
  first requests after os-caddy was turned off and on, the socket still root's: with the socket opened
  to Caddy's user before Caddy runs, three rounds with a request at once each time and never a 502;
  every os-caddy reload ended an open WebSocket (close 1001): with the site keeping an open session
  across Caddy's reload, a session went on across an Apply that changed the site, os-caddy's own reload
  and the plugin turned off; with Guacamole over https, Caddy gave 502 after the trust store was written
  until it started again: the help says so now, and a restart gave 200 and a WebSocket 101; the removal
  with the plugin on left the name served: with os-caddy reloaded once the removal's hook is gone, 0 of
  25 files, no site files, the name refused, the settings and os-caddy kept; the package's removal
  printed 12 `pkg: unlinkat` lines: with the package's directories left to pkg,
  `tools/make-package.sh` on the box, `pkg add`, a sign-in 200, `pkg delete`, no such line and nothing
  left;
- **the web GUI on chosen interfaces** - on every interface, Caddy's reload asked for 80 and 443 was
  refused (address already in use) and Caddy kept serving its own ports; with Listen Interfaces the
  management interface only, Caddy started on 443 and 80 beside it, each answering on its address. The
  page's port lines still say there is a conflict then: they take a web GUI on Caddy's port as holding
  it;
- **the cost** - on the box, in sequence: a new check 0.31-0.33 s; 300 remembered requests on one
  connection 0.42 s, 1.4 ms each and 2.4 ms the worst, 0.47 ms of the bridge's processor time each; the
  bridge 35.5 MiB resident, the load average unchanged;
- **the page's data** - the counts, the last 20 events with their reasons and the addresses refused,
  as what was done.

**Second XGS 3300, 2026-11-29 20:24-20:39 UTC**, at the last of those five fixes, os-caddy 2.2.4 and
caddy-custom 2.11.9.1, and **a real Guacamole 1.6.0** - its Docker images, PostgreSQL, header
authentication on - on a lab host that takes connections from the 3300's address only:

- **installation again** - the earlier one removed, os-caddy removed in System: Firmware: Plugins, then
  `install.sh`: 9 s, os-caddy installed, 25 of 25 files; run again, 2 s, os-caddy not installed again;
- **https to Guacamole, as the help says** - the trust store not written: the page's question
  `CERTIFICATE_VERIFY_FAILED`, a sign-in 502; written: the page's question 200 and Caddy still 502,
  before and after os-caddy's reload; os-caddy off with Apply, then on with Apply: three sign-ins 200 in
  0.01-0.02 s and a WebSocket 101;
- **the real Guacamole** - the page's question 200; through os-caddy, `/guacamole/` Guacamole's page 200;
  its `/api/tokens` with no Guacamole credentials 200 in 0.02 s as the member, by its header
  authentication; with a forged `REMOTE_USER` of `guacadmin`, answered as the member; no credentials
  401 from the bridge, Guacamole not asked; the member saw the one connection given to them, and no
  system permission;
- **an SSH session** - to the lab host, through Guacamole's WebSocket tunnel through os-caddy: 101 in
  0.02 s, the first drawing at 0.45 s, about 160 instructions in 12 s and no error; the keys typed made
  a file on that host, owned by the account Guacamole signed in with; Guacamole logged the member
  authenticated by header, connected and disconnected, 11.9 s, and its history names the 3300's address
  as the remote host; Guacamole's sign-out 204, its old token 403 after;
- **refusals in front of it** - a wrong password, a user outside the group, a password alone: 401 in
  2.06-2.07 s each, and not a line in Guacamole's log;
- **from the PC on the WAN side** - the name's certificate verified against the lab authority; 401 with
  the Basic challenge for `/guacamole/`, `/api/tokens` and a WebSocket upgrade;
- **removal with the plugin on**, in front of the real Guacamole - 2 s, 0 of 25 files, the name gone from
  Caddy's running configuration and refused, the settings and os-caddy kept, the web GUI 200.

**Second XGS 3300, 2026-11-30 03:38-03:44 UTC**, with the next fix - the record that `install.sh`
installed os-caddy, kept by a removal while os-caddy stays:

- **installation** on a box without os-caddy - 11 s, os-caddy installed and the record written; again,
  pkg not asked and the record as it was;
- **removal with os-caddy staying**, the plugin on - 2 s, the record the one file left, the last line
  saying `install/install.sh` installed os-caddy; an install over that os-caddy, pkg not asked and the
  record kept; the next removal, the plugin off, the same line;
- **os-caddy removed** in System: Firmware: Plugins - an install took the stale record away and wrote it
  again once it had installed os-caddy; a removal with os-caddy gone ended without naming it, the
  directory gone with the record.

**XGS 136, 2026-11-30 15:14-15:28 UTC**, with the code of the run above, the stand-in again, os-caddy
2.2.4 and caddy-custom 2.11.9.1:

- **the first reading** - only OPNsense's repository enabled; no package of Guacamole, Tomcat, FreeRDP or
  OpenJDK; os-caddy 2.2.4 and caddy-custom 2.11.9.1 in it;
- **installation** - the earlier one removed with its own `uninstall.sh` and os-caddy in System:
  Firmware: Plugins; then `install.sh`: 10 s, os-caddy installed and the record written, 25 of 25 files,
  the page under XGS at order 72, off; run again, 2 s, pkg not asked, the record as it was;
- **as before** - seven wrong settings refused, config.xml unchanged; the sign-ins (a new one 200 in
  0.33 s, remembered 0.01 s, `REMOTE_USER` given and a forged one replaced, a WebSocket 101); the
  refusals, 2.06-2.10 s each; from the PC, five failures 401 in 2.10-2.15 s, then 429 with Retry-After
  900 in 0.08 s, for a new user name and a forged header too; the one-time password off, the allowed
  networks;
- **the five fixes of 2026-11-22** - Caddy as www: three rounds, a sign-in at once 200 in 0.01-0.34 s
  each time and never a 502, the socket root:www and back to root:wheel; an open WebSocket kept across
  an Apply that changed the site, os-caddy's own reload and the plugin turned off; https to Guacamole as
  the help says - unverified, 502; the trust store written, the page's question 200 and Caddy 502 until
  os-caddy was turned off and on, then three sign-ins 200 and a WebSocket 101; the removal with the
  plugin on, 2 s, 0 of 25 files, the name refused, the settings and os-caddy kept; the package's
  removal, no `pkg: unlinkat` line and no file of the plugin left;
- **the web GUI on chosen interfaces** - on every interface, Caddy's Apply on 80 and 443 failed and the
  page said why; with Listen Interfaces the management interface only, the web GUI 200 there and a
  request through Caddy on 443 of another interface 200 in 0.31 s;
- **the cost** - a new check 0.32 s; 300 remembered requests on one connection 0.37 s, 1.2 ms each and
  2.2 ms the worst, 0.37 ms of the bridge's processor time each; the bridge 36.1 MiB resident, Caddy
  59.1 MiB, the load average 0.14 before and after;
- **the record of os-caddy** - removed with os-caddy staying, the plugin on and off, and an install over
  it: the record the one file left, its inode the same, the last line saying `install.sh` installed
  os-caddy; an install with pkg's database untouched;
- **two faults, fixed on that branch since** - the package's removal took the record away with the
  directory and always said os-caddy stays; a sign-in remembered for a user disabled in config.xml was
  still let through until the bridge next read config.xml - 200 at 1.01 s after the save, a new check
  from about 1.3 s, and up to 0.5 s after the page's Apply.

**Both appliances, 2026-11-30, with those two fixes** (the code that branch was merged with, apart from
the self-update's answer with no release, which ran away from an appliance, below) - the second XGS 3300
15:47-15:53 UTC, the XGS 136 16:43-16:48 UTC, each from its earlier install removed with its own
`uninstall.sh`:

- **the package's removal** - `tools/make-package.sh` on the box (174 KiB), `pkg add` over the record
  `install.sh` wrote, a sign-in 200 in 0.31-0.33 s; `pkg delete`: the record the one file left, the same
  inode, no `pkg: unlinkat` line, and the last line saying `install.sh` installed os-caddy; again with
  os-caddy removed first in System: Firmware: Plugins: the last line without os-caddy and the directory
  gone;
- **a user disabled** - in config.xml with no Apply, the sign-in remembered for them sent again 0.01-0.02
  s after the save: a new check, 401 in 2.06-2.07 s; after an Apply that changed the servers and the
  one-time password, sent 0.30-0.31 s after the save: 401 in 2.07-2.09 s;
- **Caddy as www** - three rounds each, a sign-in at once 200 and never a 502, the socket following;
- **the cost** - 300 remembered requests: on the 136, 1.2-1.3 ms each and 0.37-0.40 ms of the bridge's
  processor time, against 1.2 ms and 0.37 ms before the change; on the 3300, 1.4 ms and 0.43-0.47 ms,
  against 1.4 ms and 0.47 ms.

**XGS 136, 2026-12-29 02:08-02:13 UTC**, OPNsense 26.7.11 with os-caddy 2.2.5, 1.0.4 and then what came
since, from the page in a browser, with another program on Caddy's HTTPS port while Clientless Access was
turned on:

- **a reload Caddy refused** (`bind: address already in use`) - 1.0.4 showed the site in place, in green,
  and once the port was free its Apply asked nothing: no listener, no answer, until os-caddy's own Apply.
  What came since says *site in place, not read by Caddy yet*, in amber, and its next Apply had Caddy
  listening and a sign-in without credentials answered 401; two more Applies asked for no reload;
- **sign-ins that cannot be checked** - 60 of them, each 503: 60 lines in the system log with 1.0.4, 1 since,
  and the next line after a minute naming the 59 others.

The page with that code was opened on the second XGS 3300 on 2026-12-28 too, in English and in Arabic, each
tab of it: no error in the browser's console and no request that failed.

### Guacamole on the appliance itself, measured

Guacamole belongs on a host of its own ([Setting it up](#setting-it-up)). What it takes of the appliance where it
does not have one was measured on the **second XGS 3300, 2026-12-30 03:50-03:56 UTC** - an AMD Ryzen
Embedded V1780B, four cores and eight threads, 16 GB - with OPNsense 26.7.11, 1.0.5, os-caddy 2.2.5 on port
8443, and Guacamole 1.6.0 from FreeBSD's own packages (guacd, Tomcat 9, OpenJDK 25, FreeRDP 2.11.8; 1.4 GB
of disk) in a jail that listens on the appliance's loopback alone.

**One RDP session, from the sign-in to the sign-out:** no credentials, 401 in 0.07 s; the password without its
code, 401 in 2.1 s; code and password, 200 in 0.3 to 0.5 s; Guacamole's own sign-in by the header, as the
member; the connection and its WebSocket; the desktop's first picture 1.3 to 1.4 s after that; the
sign-out, 204. The desktop is 1920x1080 in 24-bit colour, behind xrdp.

**What it takes**, over 60 seconds each, in per cent of one of the eight threads:

| the desktop shows | guacd | Tomcat | Caddy | this plugin's bridge | the whole appliance | pictures a second | Mbit/s | longest wait for one |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nothing that moves | 0 % | 0.1 % | 0 % | 0 % | 2.4 % busy | - | 0.004 | - |
| text scrolling | 83 % | 9.3 % | 1.1 % | 0 % | 22 % busy | 48 | 6.9 | 0.4 s |
| a film | 57 % | 10.2 % | 0.9 % | 0 % | 18 % busy | 24 | 9.1 | 0.3 s |

Memory: guacd 105 to 122 MB, Tomcat about 255 MB, Caddy 56 MB, the bridge 35 MB. xrdp stood in the same jail,
where another computer has it as a rule: it took 56 % of a thread for the text and 17 % for the film, and that
is in the appliance's figure.

**Five RDP sessions at once** (02:50 UTC the same day, from Guacamole without the site in front of it), again
with xrdp on the appliance:

| the five desktops show | guacd, all five | Tomcat | the whole appliance | pictures a second, each | longest wait for one |
|---|---:|---:|---:|---:|---:|
| text scrolling | 420 % | 37 % | 98 % busy | 40 to 48 | 1.3 s |
| a film | 320 % | 41 % | 75 % busy | 20 to 25 | 0.8 s |

So a desktop nobody touches costs nothing, and one that moves without a pause takes a half to four fifths of a
thread, nearly all of it in guacd, which decodes the desktop and packs its pictures again; the sign-in, the
site and the bridge are not what costs. A few such sessions at once take the processor the firewall works with.

![A console window with the measurement: one RDP session through the site with a still desktop, scrolling text and a film, then five sessions at once](docs/images/guacamole-on-the-appliance-2026-12-30.png)

### Away from an appliance

The checks, run under Python 3.14, PHP 8.5 and node 24 and 26 on the branch of the first release - first
on 2026-11-20, last on 2026-11-30 at its tip - and since then by the checks workflow at every change; the
counts below are those of main's checks at 1.0.3 (2026-12-22), and the bridge's, the site's, the
status's and the page's those of 2026-12-27:

- **the bridge** - `tools/test-bridge.py`, 125 checks: Basic credentials read, and every kind that
  cannot be; an address as a source, IPv6 by its /64; a sign-in checked once and remembered by its user
  name, password and address - "Basic" however it is written - until unused for the idle minutes or
  older than the lifetime; forgotten when its user changes in config.xml - a new password, disabled, out
  of the group, its expiry date passed - and all of them when who may sign in changes, at the first
  request after config.xml is written, config.xml read again only once it changed; a user OPNsense
  makes or changes during the check remembered against what config.xml says after it; a sign-in that
  ended, its credentials sent again by the browser, never counted for a week, a password alone signing
  in again; refused credentials answered again for a minute without a check; an address refused after
  its failures with its Retry-After and said in the audit log, counted from nothing once its time is
  up, a sign-in clearing its own user's failures and nobody else's, one remembered going on; the same
  new credentials asked at once checked once; one check at a time from an address and four in all; a
  check that fails never a refusal counted, and 300 of them in 30 seconds one line in the system log; the
  status; over its Unix socket, `REMOTE_USER` answered and
  never read from the request, an `X-Forwarded-For` of the request's own never taken for the address,
  two `Authorization` headers refused, the socket and its directory opened to the user os-caddy runs
  Caddy as and following a change of it; the credentials on the check's standard input;
- **the site** - `tools/test-site.py`, 70 checks: the site in full for each kind of certificate,
  nothing written where it cannot be, text that would break out of the site refused, Apply - validated,
  put back when Caddy refuses it, kept when Caddy refuses its own configuration, reloaded only where it
  changed or Caddy has not started with it, and Caddy runs, the certificate's files and modes, an open
  session kept at a reload for the sign-in's lifetime; os-caddy's start and reload - a certificate
  renewed in place and os-caddy's DNS key written again, no reload asked, the files Caddy's user's, the
  bridge's socket opened to Caddy's user before Caddy starts; the names and addresses taken and refused,
  one table with the model's; the model's XML and the form in step with the scripts; what the help and
  this README say of what the code does;
- **the page's status** - `tools/test-status.py`, 33 checks: os-caddy, the site and whether it is still
  what config.xml gives and Caddy has read it, the address users open, today's counts, the ports the web GUI holds in each
  case, Guacamole asked for real on the loopback; the sign-in switched off by the self-check;
- **OPNsense's side** - `tools/test-auth.php`, 33 checks: the authentication service as the factory
  finds it, its servers with and without a one-time password, its group; `authcheck.php`'s answers and
  audit lines, every refusal as long - two seconds for each server tried - and the script run as the
  bridge runs it, its refusals timed. And once, away from the checks, OPNsense 26.7's
  own `AuthenticationFactory`, `Local`, `LocalTOTP` and `TOTP` classes finding the service by its name
  and signing in a user of the group with a code and a password, refusing their password alone, a user
  outside the group, a server without a one-time password while one is required, and anyone while off;
- **the model** - `tools/test-model.php`, 19 checks; **the page's API and the hook** -
  `tools/test-mvc.php`, 16 checks: Apply's order, the site, os-caddy's reload, the bridge; the bridge
  at boot, the site at os-caddy's every start and reload; **the page's script** - `tools/test-page.js`,
  41 checks, under node with a stand-in jQuery; **the installation** - `tools/test-install.py`, 59
  checks, in a temporary root: every file laid down with its mode and taken away, os-caddy installed
  where its version marker is not and never removed - os-caddy-devel left as it is - each removal saying
  when install.sh installed it, that record kept while os-caddy stays, through a removal, the package's
  removal and an install over it, and gone where os-caddy is, neither removal then saying os-caddy
  stays, the site taken away and os-caddy reloaded at a removal once the
  hook is gone, the package refused without os-caddy; **the self-update** - `tools/test-self-update.py`, 67 checks, as
  os-blocklists has it, and a repository with no release said as none, not as a failure;
- **how a release is laid down** (2026-12-27) - `tools/test-copy-files.py`, 41 checks: each file whole, by a
  rename, and none of them where the disk has no room for all; the release keys it holds and no other; and what
  the package's removal takes of a release installed over it;
- **the self-check** - `tools/test-selfcheck.py`, 20 checks: the sign-in's part passing where OPNsense's
  sign-in refuses a user that does not exist, and failing where it lets one through, answers oddly or
  cannot be asked; no answer, and nothing switched, where it could not decide for want of time, memory or
  a library; the credentials on the standard input, never on the command line; no sign-in let through
  while the part is off; and `tools/test-selfcheck-core.py`, 262 checks of the self-check's common part,
  written here by os-xgs-npu's self-check kit;
- **the strings** - `tools/check-strings.py`: each of the 125 strings the GUI shows is in `source.json`;
  all 125 have their Arabic in opnsense-arabic;
- **the rest** - every installed file removed by the uninstaller (`tools/check-uninstall.sh`), `php -l`,
  `py_compile` and pyflakes, `sh -n`, XML and JSON, nothing private, no Arabic in the code, the copyright
  line; and, by hand, the page kit (kit).

## Installation

It is not in the OPNsense plugin repository, so there is no `pkg install os-clientless`. Its releases,
each with its package, are under [Releases](https://github.com/AbdelmonemAwad/os-clientless/releases).

**From a checkout** of this repository, on the firewall, as root:

```sh
sh install/install.sh
```

It checks the PHP with `php -l` and the Python with `py_compile` before anything is copied, installs
os-caddy from OPNsense's repository where it is not, copies `src/` onto `/usr/local`, puts the page in the
menu (`place-menu.sh`: XGS with os-xgs-npu, VPN without), writes the site as the settings have it - none
while off - and stops the bridge, or starts it again where it is on. Safe to run again: the settings in
config.xml are kept, and where the disk has no room for the new files, the ones before stay as they were.

`sh install/uninstall.sh` stops the bridge, takes the site away and reloads os-caddy, and removes the
plugin's files, its menu entry and what it last did. The settings stay in config.xml, and os-caddy stays
installed, with its own settings: remove it in System: Firmware: Plugins if nothing else needs it - the
removal's last line says when `install/install.sh` installed it. That record,
`/usr/local/share/os-clientless/caddy-installed`, is the one file the removal leaves while os-caddy
stays, so that an install over that os-caddy and a later removal still say so; a removal or an install
finding os-caddy gone takes it away.

**From a package**, attached to each release: `tools/make-package.sh` builds it on a firewall, and
`release.yml` in a FreeBSD virtual machine for each release, as os-blocklists does. The package refuses
to install without os-caddy. Its removal, `pkg delete os-clientless`, does what `install/uninstall.sh`
does, and keeps that record of os-caddy the same way.

## Updates

As os-blocklists: taken by hand, to this repository's **releases** - from **XGS: Updates**, its
*Plugins* tab, where an os-xgs-npu that lists this plugin is installed (0.2.0-alpha.2 or later), or by running
`/usr/local/opnsense/scripts/clientless/self-update.py` (`check` to ask). A release is installed only as
signed with the project's release key (`release.json` and its Ed25519 signature, the public key in `release-keys/`), only
forward, by the `install/install.sh` it carries. No cron entry runs it. Where no release is published,
a check says "no release is published yet" (status `none`), not a failure.

## Where it fits

It is one part of the [os-xgs-npu](https://github.com/AbdelmonemAwad/os-xgs-npu) project, which puts OPNsense on Sophos XGS hardware, and works the way its other plugins do: changes by pull request, a release installed from **XGS: Updates**, its Arabic in [opnsense-arabic](https://github.com/AbdelmonemAwad/opnsense-arabic)'s catalogue. It installs the same on a plain OPNsense: nothing of it touches the hardware. OPNsense's own IPsec and WireGuard, and os-caddy's own domains, are left as they are.

<!-- selfcheck: begin - written by os-xgs-npu's tools/selfcheck/generate.py from selfcheck.json -->

## Self-check

At boot, after every update of OPNsense and after every install or update of the plugin, Clientless Access looks at
what it relies on in OPNsense as it is on this firewall now: the files, classes, methods, configd actions and
templates its `contract.json` names, and what its own checks read (`configctl clientless selfcheck` runs it by
hand). Where something of a part no longer holds, that part alone is switched off - the rest of the plugin
and the traffic go on - and OPNsense's status, the bell in its header, names it, where it is in use, until a
later check passes again: within the hour, at the next boot or after the next update. Each part in use that is
switched off is an error line in the system log under `clientless`, which os-xgs-npu's problem reporter sends,
keeps or leaves as its owner chose.

| Part | Switched off | What it looks at |
|---|---|---|
| Sign-in | No sign-in is let through: the bridge answers every one that it cannot be checked now, so nobody reaches the Guacamole server through the plugin until a check passes. The page says so above its tabs. | OPNsense's own sign-in, through the plugin's service, refusing a user that does not exist with any password (a refused sign-in in the audit log at each check), and the authentication classes it is made of. |

Also looked at, each a warning in the system log that switches nothing off: what an Apply uses of OPNsense's
and of os-caddy's, Caddy's reload among it.

What cannot be looked at for a while - a library of PHP's or Python's left out in the middle of an
update, the firewall short of memory or room - is no failure: every part stays as it is, on or off,
a line in the system log says so, and the next hour looks again. What still fails after three hours of that,
with the library still left out, has failed.

The self-checks of all the plugins installed look one after another, so that they do not load the firewall
together; one that has waited half an hour for its turn looks all the same. The record of the
last one is `/var/db/os-clientless/selfcheck.json`. It cannot see what no file and no command shows: how OPNsense
behaves with real traffic.

<!-- selfcheck: end -->

## Licence

BSD 2-Clause - see [LICENSE](LICENSE).
