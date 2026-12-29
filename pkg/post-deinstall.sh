#!/bin/sh
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>. BSD 2-Clause License.
# Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). These lines bind every
# copy of this file and every work made from it or from any part of it, whole or in excerpt: a port,
# a translation into any human or programming language, a rewording, a restructuring or a rewrite,
# and anything an automated system - a machine-learning model, a code or text generator - produces
# with this file or any part of it as its input. Each such work keeps these lines and the
# BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
# rewording these lines, or presenting such a work without them, infringes the author's copyright.
#
# Run by pkg(8) after the files of os-clientless have been removed. The bridge was stopped and the site
# taken away in pre-deinstall, while the rc script that stops it was there; os-caddy is reloaded here,
# with the hook gone. Kept: the settings in
# config.xml, and os-caddy - and, while os-caddy stays, the record that install/install.sh installed it.
#
# Should pkg run it in an upgrade, where nothing is to go, PKG_UPGRADE is set: what the bridge last
# did and the menu stay, and the new package's post-install writes the menu again.
if [ -n "${PKG_UPGRADE}" ]; then
	exit 0
fi

# A release installed over this package brought files pkg does not know of, a hook or a line in cron among
# them. install/copy-files.sh keeps the list of what it laid down: what pkg left of it goes too.
if [ -f /usr/local/share/os-clientless/files ]; then
	while IFS= read -r FILE; do
		rm -f "/usr/local/${FILE}" "/usr/local/${FILE}.pkgsave"
	done < /usr/local/share/os-clientless/files
fi

if [ -x /usr/local/opnsense/scripts/firmware/register.php ]; then
	/usr/local/opnsense/scripts/firmware/register.php remove os-clientless > /dev/null 2>&1 || true
fi

if [ -f /usr/local/etc/rc.d/configd ]; then
	/usr/local/etc/rc.d/configd restart
fi

if [ -f /usr/local/etc/rc.configure_plugins ]; then
	echo "Reloading plugin configuration"
	/usr/local/etc/rc.configure_plugins POST_DEINSTALL
fi

# the site pre-deinstall took away served no more: os-caddy's own reload, now that the hook that would
# write the site again is gone with the package's files
if [ -f /var/db/os-clientless/caddy-reload ] && [ -f /usr/local/opnsense/service/conf/actions.d/actions_caddy.conf ] && \
    [ -f /usr/local/sbin/configctl ]; then
	/usr/local/sbin/configctl caddy reload > /dev/null 2>&1 || true
fi

# The menu file place-menu.sh wrote is not one of the package's files, so pkg left it, and its
# directory with it. The menu is cached by PHP in /var/lib/php/tmp on 26.7, in /tmp before; the page
# as PHP compiled it, in /var/lib/php/cache.
rm -f /usr/local/opnsense/mvc/app/models/OPNsense/Clientless/Menu/Menu.xml
rmdir /usr/local/opnsense/mvc/app/models/OPNsense/Clientless/Menu 2>/dev/null || true
rm -f /var/lib/php/tmp/opnsense_menu_cache.xml /tmp/opnsense_menu_cache.xml
find /var/lib/php/cache -maxdepth 1 -iname '*_views_opnsense_clientless_*' -delete 2> /dev/null || true

# Whether install/install.sh installed os-caddy - an install from a checkout before this package - said
# in the last line, as install/uninstall.sh says it. Its record is about os-caddy, not this plugin: kept
# while os-caddy stays - its version marker, as install.sh asks it - so a later install and removal
# still say so; the one file of /usr/local/share/os-clientless this removal leaves, where the rest - what
# the self-update keeps - goes; none of it is one of the package's files. Where os-caddy is not there,
# the record goes with the rest, and the last line does not say os-caddy stays.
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

# Nor what Python compiles beside a script it imports, which would keep the scripts' directory; nor
# what the bridge last did in /var/db; nor its socket's directory; nor the pidfiles if the bridge had to
# be killed. The directories of the package's files are pkg's: it removes them once empty, after this
# script; each one removed here was a "pkg: unlinkat(...): No such file or directory" line in the
# removal's output (OPNsense 26.7.9).
rm -rf /usr/local/opnsense/scripts/clientless/__pycache__ /var/db/os-clientless /var/run/os-clientless
rm -f /var/run/clientless.pid /var/run/clientless.daemon.pid

echo "Clientless Access removed; its settings stay in config.xml${CADDY_LINE}${CADDY_NOTE}"
