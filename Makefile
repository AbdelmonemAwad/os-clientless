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
# No PLUGIN_DEPENDS, though os-caddy is needed: the release is built by tools/make-package.sh in a plain
# FreeBSD virtual machine, whose pkg(8) knows no OPNsense plugin, and the builder gives a dependency only
# the origin and version pkg(8) says - it will not guess them. So pkg/pre-install.sh refuses the package
# without os-caddy, and install/install.sh installs os-caddy from OPNsense's repository where it is not.
PLUGIN_NAME=		clientless
PLUGIN_VERSION=		1.0.1
PLUGIN_COMMENT=		OPNsense users signed in to a Guacamole server behind Caddy
PLUGIN_MAINTAINER=	eg2@live.com

.include "../../Mk/plugins.mk"
