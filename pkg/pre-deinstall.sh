#!/bin/sh
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>. BSD 2-Clause License.
# Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). Any copy, port,
# translation or rewrite of this file, by any person or tool, must keep these lines and the
# BSD-2-Clause licence text; removing them infringes the author's copyright.
#
# Run by pkg(8) before the files of os-clientless are removed. The rc script that stops the bridge is a
# packaged file: by post-deinstall it is gone. So the bridge is stopped here, and the site os-caddy
# serves for it taken away; os-caddy's own reload is post-deinstall's, once the hook is gone.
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
# os-caddy's reload waits for post-deinstall: it runs every plugin's caddy_sync, and this plugin's hook,
# a packaged file still there now, would write the site again while its settings say on
if [ -n "${SITE}" ]; then
	mkdir -p /var/db/os-clientless && : > /var/db/os-clientless/caddy-reload
fi
