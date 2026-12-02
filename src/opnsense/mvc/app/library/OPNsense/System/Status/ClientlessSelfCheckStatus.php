<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). Any copy, port,
 * translation or rewrite of this file, by any person or tool, must keep these lines and the
 * BSD-2-Clause licence text; removing them infringes the author's copyright.
 *
 * Clientless Access's safe mode in OPNsense's own status, the bell in its header, where OPNsense says what needs the
 * owner's eye. OPNsense 26.7's SystemStatus takes every class of this folder that extends AbstractStatus, by
 * its file name. Written by os-xgs-npu's tools/selfcheck/generate.py from selfcheck.json.
 *
 * It reads the self-check's record (scripts/clientless/selfcheck.py, /var/db/os-clientless/selfcheck.json) and runs nothing. Where
 * a part is switched off, a warning names it and links to the plugin's page. It has no X (persistent): the
 * part comes back on by itself when a later check passes, and closing the warning would not bring it back. A
 * part whose feature is not turned on - the record's "in_use" false - is left out: nothing of the owner's
 * stops for it.
 */

namespace OPNsense\System\Status;

use OPNsense\System\AbstractStatus;
use OPNsense\System\SystemStatusCode;

class ClientlessSelfCheckStatus extends AbstractStatus
{
    public function __construct()
    {
        $this->internalPriority = 50;
        $this->internalPersistent = true;
        $this->internalTitle = gettext('Clientless Access');
        $this->internalLocation = '/ui/clientless';
    }

    public function collectStatus()
    {
        $path = defined('CLIENTLESS_SELFCHECK_STATUS') ? CLIENTLESS_SELFCHECK_STATUS : '/var/db/os-clientless/selfcheck.json';
        if (!is_readable($path)) {
            return;
        }
        $record = json_decode((string)@file_get_contents($path), true);
        $off = is_array($record) && is_array($record['off'] ?? null) ? $record['off'] : [];
        $names = [
            'access' => gettext('Sign-in'),
        ];
        $parts = [];
        $since = null;
        foreach ($names as $part => $name) {
            if (!is_array($off[$part] ?? null) || ($off[$part]['in_use'] ?? true) === false) {
                continue;
            }
            $parts[] = $name;
            $at = (int)($off[$part]['since'] ?? 0);
            if ($at > 0 && ($since === null || $at < $since)) {
                $since = $at;
            }
        }
        if (empty($parts)) {
            return;
        }
        $title = gettext('Clientless Access');
        $this->internalStatus = SystemStatusCode::WARNING;
        $this->internalTimestamp = $since;
        $this->internalMessage = sprintf(
            gettext('Something %1$s relies on in OPNsense changed, found by its check at boot or after an update. Switched off until a later check passes: %2$s. The rest of %1$s works.'),
            $title,
            implode(', ', $parts)
        );
    }
}
