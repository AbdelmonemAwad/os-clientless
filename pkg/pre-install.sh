#!/bin/sh
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>. BSD 2-Clause License.
#
# Run by pkg(8) before the files of os-clientless are laid down. Clientless Access writes its site for
# os-caddy, OPNsense's Caddy plugin, and serves nothing without it: refused here when it is not
# installed, as a dependency pkg(8) cannot find refuses a package. (The Makefile names no
# PLUGIN_DEPENDS: the release is built in a plain FreeBSD virtual machine, whose pkg(8) knows no
# OPNsense plugin, and tools/make-package.sh will not guess an origin and a version for one.) os-caddy's
# version marker says whether it is installed: pkg(8) is not asked from inside its own transaction.
if [ ! -f /usr/local/opnsense/version/caddy ]; then
	echo "os-clientless needs os-caddy: install os-caddy in System: Firmware: Plugins first." >&2
	exit 1
fi
