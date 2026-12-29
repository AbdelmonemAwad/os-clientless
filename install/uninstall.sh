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
# Remove Clientless Access: the bridge stopped, its files, its place in the menu and among the services
# and the authentication services, then the site os-caddy serves for it taken away and os-caddy reloaded
# once its hook is gone, the page as PHP compiled it, and its state in /var/db/os-clientless - what the bridge last did. It
# changes nothing on the firewall but what it laid down: no rule, no user, no other site of os-caddy's.
# Kept: the settings in config.xml, and os-caddy itself, which has settings and a page of its own - and,
# while os-caddy stays, the record that install/install.sh installed it.

# the bridge first, while the rc script that stops it is there
/usr/local/etc/rc.d/clientless onestop > /dev/null 2>&1 || true
# a bridge the rc script did not find - daemon(8) first, which would start it again - and what it
# started; the brackets keep the patterns from matching a shell that carries this text
/bin/pkill -f 'daemon: [c]lientless\[' 2> /dev/null || true
/bin/pkill -f '/usr/local/opnsense/scripts/[c]lientless/' 2> /dev/null || true

# selfcheck: begin - written by os-xgs-npu's tools/selfcheck/generate.py from selfcheck.json
# The self-check (selfcheck.py): a run still going stopped, and its hooks, its hourly look and its line in
# OPNsense's status removed by their own names. The bracket keeps the pattern from matching a shell that
# carries this text.
/bin/pkill -f '/usr/local/opnsense/scripts/[c]lientless/selfcheck' 2> /dev/null || true
rm -f /usr/local/etc/rc.syshook.d/start/50-clientless-selfcheck \
    /usr/local/etc/rc.syshook.d/update/50-clientless-selfcheck \
    /usr/local/etc/cron.d/clientless-selfcheck \
    /usr/local/opnsense/mvc/app/library/OPNsense/System/Status/ClientlessSelfCheckStatus.php
# pkg keeps a file it finds in the place of one of its own as <name>.pkgsave, and cron and OPNsense's hooks run
# whatever lies in their folders: such a copy of a file of the plugin's is taken away.
rm -f /usr/local/etc/cron.d/clientless-selfcheck.pkgsave \
    /usr/local/etc/rc.syshook.d/start/50-clientless-selfcheck.pkgsave \
    /usr/local/etc/rc.syshook.d/update/50-clientless-selfcheck.pkgsave
# selfcheck: end

# the hook, the rc script, the actions and the authentication service, then everything else src/ lays down
rm -f /usr/local/etc/inc/plugins.inc.d/clientless.inc
rm -f /usr/local/etc/rc.d/clientless
rm -f /usr/local/opnsense/service/conf/actions.d/actions_clientless.conf
rm -f /usr/local/opnsense/mvc/app/library/OPNsense/Auth/Services/Clientless.php
rm -rf /usr/local/opnsense/scripts/clientless
# the menu file place-menu.sh wrote, which is not one of src/'s files
rm -f /usr/local/opnsense/mvc/app/models/OPNsense/Clientless/Menu/Menu.xml
rmdir /usr/local/opnsense/mvc/app/models/OPNsense/Clientless/Menu 2>/dev/null || true
rm -rf /usr/local/opnsense/mvc/app/models/OPNsense/Clientless
rm -rf /usr/local/opnsense/mvc/app/controllers/OPNsense/Clientless
rm -rf /usr/local/opnsense/mvc/app/views/OPNsense/Clientless
rm -rf /usr/local/opnsense/mvc/app/library/OPNsense/Clientless
# then the site os-caddy imports and its certificate, and os-caddy's own reload, so the name is served no
# more - once the hook is gone: os-caddy's reload runs every plugin's caddy_sync, and this plugin's would
# write the site again while its settings say on
SITE=
for f in /usr/local/etc/caddy/caddy.d/clientless.conf /usr/local/etc/caddy/certificates/os-clientless.pem \
    /usr/local/etc/caddy/certificates/os-clientless.key; do
    [ -e "${f}" ] && SITE=yes
    rm -f "${f}"
done
if [ -n "${SITE}" ] && [ -f /usr/local/opnsense/service/conf/actions.d/actions_caddy.conf ]; then
    configctl caddy reload > /dev/null 2>&1 || true
fi
# whether install/install.sh installed os-caddy, said in the last line. Its record is about os-caddy, not
# this plugin: kept while os-caddy stays - its version marker, as install.sh asks it - so an install over
# that os-caddy and a later removal still say so; the one file of its own this removal leaves. Where
# os-caddy is not there, the record goes with the rest, and the last line does not say os-caddy stays.
CADDY_LINE=
CADDY_NOTE=
if [ -f /usr/local/opnsense/version/caddy ]; then
    CADDY_LINE=", and os-caddy stays installed"
    if [ -f /usr/local/share/os-clientless/caddy-installed ]; then
        CADDY_NOTE=" (install/install.sh installed it: System: Firmware: Plugins removes it where nothing else needs it)"
    fi
fi
if [ -n "${CADDY_NOTE}" ]; then
    find /usr/local/share/os-clientless -mindepth 1 -maxdepth 1 ! -name caddy-installed -exec rm -rf {} +
else
    rm -rf /usr/local/share/os-clientless
fi
# what the bridge last did, the result of the last Apply; its socket and its pidfiles if it had to be killed
rm -rf /var/db/os-clientless /var/run/os-clientless
rm -f /var/run/clientless.pid /var/run/clientless.daemon.pid
service configd restart > /dev/null
# PHP keeps them in its own temporary directory on 26.7 (/var/lib/php/tmp); /tmp is where they were.
# And the page as PHP compiled it.
rm -f /var/lib/php/tmp/opnsense_menu_cache.xml /var/lib/php/tmp/opnsense_acl_cache.json \
    /tmp/opnsense_menu_cache.xml /tmp/opnsense_acl_cache.json
find /var/lib/php/cache -maxdepth 1 -iname '*_views_opnsense_clientless_*' -delete 2> /dev/null || true

echo "Clientless Access removed; its settings stay in config.xml${CADDY_LINE}${CADDY_NOTE}"
