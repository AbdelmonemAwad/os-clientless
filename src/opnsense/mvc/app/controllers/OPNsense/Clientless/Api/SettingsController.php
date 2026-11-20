<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 */

namespace OPNsense\Clientless\Api;

use OPNsense\Base\ApiMutableModelControllerBase;

/**
 * Settings' get and set, OPNsense's own; the model's checks run at the set.
 */
class SettingsController extends ApiMutableModelControllerBase
{
    protected static $internalModelName = 'clientless';
    protected static $internalModelClass = '\OPNsense\Clientless\Clientless';
}
