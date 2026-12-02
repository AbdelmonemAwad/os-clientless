<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). Any copy, port,
 * translation or rewrite of this file, by any person or tool, must keep these lines and the
 * BSD-2-Clause licence text; removing them infringes the author's copyright.
 */

namespace OPNsense\Clientless\Api;

use OPNsense\Base\ApiControllerBase;
use OPNsense\Clientless\Clientless;
use OPNsense\Core\Backend;

/**
 * The page's questions and its Apply. The bridge's status, its pidfile and the site os-caddy imports
 * are root's, so they are read and written through configd: the web GUI touches none of them.
 */
class ServiceController extends ApiControllerBase
{
    private function json($action)
    {
        $result = json_decode((string)(new Backend())->configdRun('clientless ' . $action), true);
        return is_array($result) ? $result : null;
    }

    /**
     * the cards, the lines under them and the sign-ins
     */
    public function statusAction()
    {
        return $this->json('status') ?? ['state' => 'unreadable', 'error' => ['message' => gettext('No answer could be read.')]];
    }

    /**
     * The settings saved put into the firewall, in this order: the site written for os-caddy - or taken
     * away while off - and kept only once Caddy has read it; os-caddy's own reload, its configd action,
     * where the site changed and os-caddy runs; then the bridge - on, asked to read its settings again,
     * or started; off, stopped. Then what the page shows, with what the site's Apply did.
     */
    public function reconfigureAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'failed'];
        }
        $backend = new Backend();
        $site = $this->json('apply') ?? ['state' => 'refused', 'error' => 'failed', 'reload' => false];
        if (!empty($site['reload'])) {
            $backend->configdRun('caddy reload');
        }
        $on = (string)(new Clientless())->general->enabled === '1';
        $backend->configdRun($on ? 'clientless reload' : 'clientless stop');
        $result = $this->statusAction();
        $result['status'] = 'ok';
        $result['enabled'] = $on;
        $result['applied'] = $site;
        return $result;
    }
}
