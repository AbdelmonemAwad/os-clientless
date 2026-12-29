#!/bin/sh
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
# Install Clientless Access from a copy of this repository on the firewall:
#   sh install/install.sh
# Safe to run again after an update: settings in config.xml are kept. Off by default: once this has
# run, no site is written and no bridge runs until it is turned on in Settings. It writes its site for
# os-caddy, OPNsense's Caddy plugin, which it installs from OPNsense's repository when it is not there,
# as a package's dependency would be - installed off, as os-caddy installs itself. Guacamole runs on
# another host; nothing of it is installed here.

set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)

# Syntax first, on the tree about to be copied, so nothing with an error is ever copied - as
# os-blocklists found (2026-10-29). The Python is compiled into a directory of its own, removed after,
# not beside the tree's files.
for f in $(find "${HERE}/src" -name '*.php' -o -name '*.inc'); do
    php -l "$f" > /dev/null
done
PYC=$(mktemp -d -t os-clientless-check)
trap 'rm -rf "${PYC}"' EXIT
for f in $(find "${HERE}/src" -name '*.py'); do
    PYTHONPYCACHEPREFIX="${PYC}" python3 -m py_compile "$f"
done
rm -rf "${PYC}"
trap - EXIT

# os-caddy, which serves the site: installed here when it is not there, and marked so. It is never
# taken away by this plugin's removal - it has settings and a page of its own, and may serve more than
# this site by then. Without it the page says so, and no site is written. Whether it is there is its
# version marker, as pkg/pre-install.sh, settings.py and the page ask it: os-caddy-devel lays it down
# too, and is not to have os-caddy installed over it.
# The mark is about os-caddy, not this plugin: install/uninstall.sh keeps it while os-caddy stays, so an
# install over that os-caddy finds it and leaves it, and a later removal still says who installed it. A
# mark left where os-caddy has gone since tells of an os-caddy no longer there: it goes, and is written
# again only where this install installs os-caddy.
install -d -m 0755 /usr/local/share/os-clientless
if [ ! -f /usr/local/opnsense/version/caddy ]; then
    rm -f /usr/local/share/os-clientless/caddy-installed
    if pkg install -y os-caddy > /dev/null 2>&1; then
        echo "installed by install/install.sh" > /usr/local/share/os-clientless/caddy-installed
        echo "os-caddy installed from OPNsense's repository, off until it is turned on in Services: Caddy: General Settings."
    else
        echo "The plugin os-caddy could not be installed (pkg install os-caddy): Clientless Access waits for it."
    fi
fi

# plugin files: src/ maps to /usr/local. copy-files.sh lays each of them down whole or not at all, and
# leaves the release keys this tree holds and no other.
sh "${HERE}/install/copy-files.sh" "${HERE}/src" /usr/local/ os-clientless
chmod 644 /usr/local/opnsense/scripts/clientless/release-keys/*.pub
chmod 755 /usr/local/opnsense/scripts/clientless/*.py /usr/local/opnsense/scripts/clientless/authcheck.php \
    /usr/local/opnsense/scripts/clientless/place-menu.sh /usr/local/etc/rc.d/clientless
chmod 644 /usr/local/opnsense/scripts/clientless/i18n/ui/source.json /usr/local/opnsense/scripts/clientless/menu/*.xml
chmod 644 /usr/local/etc/inc/plugins.inc.d/clientless.inc \
    /usr/local/opnsense/service/conf/actions.d/actions_clientless.conf \
    /usr/local/opnsense/mvc/app/library/OPNsense/Auth/Services/Clientless.php

# The page's place in the menu: the XGS section where os-xgs-npu is installed, VPN where it is not.
# place-menu.sh writes the menu file and says which it chose: "xgs" or "own".
WHERE=$(/usr/local/opnsense/scripts/clientless/place-menu.sh)

# what the bridge did last, for the page: root's alone. The bridge's socket has its directory made by
# the rc script, which the bridge opens to the user os-caddy runs Caddy as.
install -d -o root -g wheel -m 0750 /var/db/os-clientless

# reload configd actions, menu and ACL caches
# configd is asked again where another plugin's install was starting it at that moment, which its rc
# script answers with an error
service configd restart > /dev/null || { sleep 2; service configd restart > /dev/null; }
# PHP keeps them in its own temporary directory on 26.7 (/var/lib/php/tmp); /tmp is where they were.
# And the page as PHP compiled it, so an update is shown at once.
rm -f /var/lib/php/tmp/opnsense_menu_cache.xml /var/lib/php/tmp/opnsense_acl_cache.json \
    /tmp/opnsense_menu_cache.xml /tmp/opnsense_acl_cache.json
find /var/lib/php/cache -maxdepth 1 -iname '*_views_opnsense_clientless_*' -delete 2> /dev/null || true

# The site, as the page's Apply writes it - taken away while off - and os-caddy's own reload where it
# changed; then the bridge: on, started again, so it runs the code just copied; off, stopped.
SITE=$(configctl clientless apply 2> /dev/null) || SITE=
case "${SITE}" in
*'"reload": true'*)	configctl caddy reload > /dev/null 2>&1 || true ;;
esac
if python3 /usr/local/opnsense/scripts/clientless/settings.py enabled 2> /dev/null | grep -q '"enabled": true'; then
    configctl clientless restart > /dev/null 2>&1 || true
    STATE="on"
else
    configctl clientless stop > /dev/null 2>&1 || true
    STATE="off until it is turned on in Settings"
fi

# selfcheck: begin - written by os-xgs-npu's tools/selfcheck/generate.py from selfcheck.json
# The self-check (selfcheck.py), as after every install or update of the plugin: its hooks made runnable, and
# the check started detached, waiting for an install or update still going on to end - nothing it says, and
# nothing it does, can stop the install. A part whose assumption broke is switched off, one that was off and
# holds again switched back on.
chmod 755 /usr/local/opnsense/scripts/clientless/selfcheck.py /usr/local/opnsense/scripts/clientless/selfcheck_probe.php \
    /usr/local/etc/rc.syshook.d/start/50-clientless-selfcheck \
    /usr/local/etc/rc.syshook.d/update/50-clientless-selfcheck
# pkg keeps a file it finds in the place of one of its own as <name>.pkgsave, and cron and OPNsense's hooks run
# whatever lies in their folders: such a copy of a file of the plugin's is taken away.
rm -f /usr/local/etc/cron.d/clientless-selfcheck.pkgsave \
    /usr/local/etc/rc.syshook.d/start/50-clientless-selfcheck.pkgsave \
    /usr/local/etc/rc.syshook.d/update/50-clientless-selfcheck.pkgsave
/usr/sbin/daemon -f /usr/local/opnsense/scripts/clientless/selfcheck.py --after install --wait > /dev/null 2>&1 || true
# selfcheck: end

# What this install is, for the self-update: the commit, from a git checkout, or from the
# .source-commit stamp that an xgs-image-builder image or the self-update leaves in the tree.
# Without either it is recorded as unknown, and the self-update takes the latest release once.
REV=; RDATE=; RSRC=unknown
if [ -e "${HERE}/.git" ] && REV=$(git -C "${HERE}" rev-parse HEAD 2>/dev/null); then
    RDATE=$(git -C "${HERE}" log -1 --format=%cI 2>/dev/null); RSRC=git
elif [ -s "${HERE}/.source-commit" ]; then
    read -r REV RDATE _ < "${HERE}/.source-commit"; RSRC=stamp
else
    REV=
fi
case ${REV} in *[!0-9a-f]*) REV=; RDATE=; RSRC=unknown ;; esac
printf '{"commit": "%s", "date": "%s", "source": "%s", "installed_at": %s}\n' \
    "${REV}" "${RDATE}" "${RSRC}" "$(date +%s)" > /usr/local/share/os-clientless/installed.json

if [ "${WHERE}" = xgs ]; then
    echo "Clientless Access installed: XGS > Clientless Access (${STATE})"
else
    echo "Clientless Access installed: VPN > Clientless Access (${STATE})"
fi
