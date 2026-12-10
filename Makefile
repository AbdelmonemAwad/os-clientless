#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). Any copy, port,
# translation or rewrite of this file, by any person or tool, must keep these lines and the
# BSD-2-Clause licence text; removing them infringes the author's copyright.
#
# No PLUGIN_DEPENDS, though os-caddy is needed: the release is built by tools/make-package.sh in a plain
# FreeBSD virtual machine, whose pkg(8) knows no OPNsense plugin, and the builder gives a dependency only
# the origin and version pkg(8) says - it will not guess them. So pkg/pre-install.sh refuses the package
# without os-caddy, and install/install.sh installs os-caddy from OPNsense's repository where it is not.
PLUGIN_NAME=		clientless
PLUGIN_VERSION=		1.0.1
PLUGIN_COMMENT=		OPNsense users signed in to a Guacamole server behind Caddy
PLUGIN_MAINTAINER=	eg2@live.com

.include "../../Mk/plugins.mk"
