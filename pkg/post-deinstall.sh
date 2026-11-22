#!/bin/sh
# Copyright (C) 2026 Abdelmonem Awad <eg2@live.com>. BSD 2-Clause License.
#
# Run by pkg(8) after the files of os-clientless have been removed. The bridge was stopped and the site
# taken away in pre-deinstall, while the rc script that stops it was there; os-caddy is reloaded here,
# with the hook gone. Kept: the settings in
# config.xml, and os-caddy.
#
# Should pkg run it in an upgrade, where nothing is to go, PKG_UPGRADE is set: what the bridge last
# did and the menu stay, and the new package's post-install writes the menu again.
if [ -n "${PKG_UPGRADE}" ]; then
	exit 0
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

# The menu file place-menu.sh wrote is not one of the package's files, so pkg left it, and the
# model's directory with it. The menu is cached by PHP in /var/lib/php/tmp on 26.7, in /tmp before;
# the page as PHP compiled it, in /var/lib/php/cache.
rm -f /usr/local/opnsense/mvc/app/models/OPNsense/Clientless/Menu/Menu.xml
rmdir /usr/local/opnsense/mvc/app/models/OPNsense/Clientless/Menu /usr/local/opnsense/mvc/app/models/OPNsense/Clientless 2>/dev/null || true
rm -f /var/lib/php/tmp/opnsense_menu_cache.xml /tmp/opnsense_menu_cache.xml
find /var/lib/php/cache -maxdepth 1 -iname '*_views_opnsense_clientless_*' -delete 2> /dev/null || true

# Nor what Python compiles beside a script it imports, which would keep the scripts' directory; nor
# what the bridge last did in /var/db; nor its socket's directory; nor what the self-update keeps; nor
# the pidfiles if the bridge had to be killed. The plugin's own directories go once empty: pkg removes
# the files it laid down, and not every directory.
rm -rf /usr/local/opnsense/scripts/clientless/__pycache__ /var/db/os-clientless /var/run/os-clientless \
    /usr/local/share/os-clientless
rm -f /var/run/clientless.pid /var/run/clientless.daemon.pid
for d in /usr/local/opnsense/scripts/clientless /usr/local/opnsense/mvc/app/library/OPNsense/Clientless \
    /usr/local/opnsense/mvc/app/controllers/OPNsense/Clientless /usr/local/opnsense/mvc/app/models/OPNsense/Clientless \
    /usr/local/opnsense/mvc/app/views/OPNsense/Clientless; do
	[ -d "${d}" ] && find "${d}" -depth -type d -empty -delete 2> /dev/null
done

echo "Clientless Access removed; its settings stay in config.xml, and os-caddy stays installed"
