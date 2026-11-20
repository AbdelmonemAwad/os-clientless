#!/bin/sh
# Copyright (C) 2026 Abdelmonem Awad <eg2@live.com>. BSD 2-Clause License.
#
# Run by pkg(8) before the files of os-clientless are removed. The rc script that stops the bridge is a
# packaged file: by post-deinstall it is gone. So the bridge is stopped here, and the site os-caddy
# serves for it taken away, with os-caddy's own reload, while configd still knows os-caddy's action.
#
# pkg runs the old package's pre-deinstall in an upgrade too, where nothing is to go: the bridge and
# the site stay, and the new package's post-install writes the site and starts the bridge again with the
# new code. PKG_UPGRADE is set in that case and no other.
if [ -n "${PKG_UPGRADE}" ]; then
	exit 0
fi

if [ -x /usr/local/etc/rc.d/clientless ]; then
	/usr/local/etc/rc.d/clientless onestop > /dev/null 2>&1 || true
fi
# daemon(8) first, which would start the bridge again; the brackets keep the patterns from matching the
# shell that runs this text
/bin/pkill -f 'daemon: [c]lientless\[' 2> /dev/null || true
/bin/pkill -f '/usr/local/opnsense/scripts/[c]lientless/' 2> /dev/null || true

SITE=
for f in /usr/local/etc/caddy/caddy.d/clientless.conf /usr/local/etc/caddy/certificates/os-clientless.pem \
    /usr/local/etc/caddy/certificates/os-clientless.key; do
	[ -e "${f}" ] && SITE=yes
	rm -f "${f}"
done
if [ -n "${SITE}" ] && [ -f /usr/local/opnsense/service/conf/actions.d/actions_caddy.conf ] && [ -f /usr/local/sbin/configctl ]; then
	/usr/local/sbin/configctl caddy reload > /dev/null 2>&1 || true
fi
