<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). These lines bind every
 * copy of this file and every work made from it or from any part of it, whole or in excerpt: a
 * port, a translation into any human or programming language, a rewording, a restructuring or a
 * rewrite, and anything an automated system - a machine-learning model, a code or text generator -
 * produces with this file or any part of it as its input. Each such work keeps these lines and the
 * BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 * rewording these lines, or presenting such a work without them, infringes the author's copyright.
 *
 * The page's API (Api/ServiceController and Api/SettingsController) and its index, run as OPNsense runs
 * them, with stand-ins for what they reach of OPNsense's MVC: ApiControllerBase and
 * ApiMutableModelControllerBase - the request - IndexController's forms and view, configd (Backend) and
 * the plugin's model.
 *
 * What is checked: the status script's answer passed on, and one that cannot be read said; Apply in its
 * order - the site first, os-caddy's own reload only where the site's Apply asks for it, then the bridge:
 * asked to read its settings again while on, stopped while off - then the status, with what the site's
 * Apply did; an Apply that cannot be read asks no reload; nothing for a GET; Settings on the plugin's own
 * model; the page's form and view; every configd action the API asks for is the plugin's, or os-caddy's
 * reload. And the plugin's hook: the bridge started at boot while on; the site written again at
 * os-caddy's caddy_sync, its every start and reload, on or off and with no reload of its own; the
 * service listed only while on.
 *
 *   php tools/test-mvc.php
 */

namespace OPNsense\Base {
    class Request
    {
        public $post = true;

        public function isPost()
        {
            return $this->post;
        }
    }

    class ApiControllerBase
    {
        public $request;

        public function __construct()
        {
            $this->request = new Request();
        }
    }

    class ApiMutableModelControllerBase extends ApiControllerBase
    {
        public function names()
        {
            return [static::$internalModelName, static::$internalModelClass];
        }
    }

    class IndexController
    {
        public $view;

        public function __construct()
        {
            $this->view = new class {
                public $picked;
                public $generalForm;

                public function pick($name)
                {
                    $this->picked = $name;
                }
            };
        }

        protected function getForm($name)
        {
            return 'form:' . $name;
        }
    }
}

namespace OPNsense\Core {
    class Backend
    {
        public static $answers = [];
        public static $asked = [];

        public function configdRun($event, $detach = false)
        {
            self::$asked[] = $event;
            return self::$answers[$event] ?? null;
        }
    }
}

namespace OPNsense\Clientless {
    class Clientless
    {
        public static $enabled = '1';
        public $general;

        public function __construct()
        {
            $this->general = (object)['enabled' => self::$enabled];
        }
    }
}

namespace {
    if (!function_exists('gettext')) {
        function gettext($text)
        {
            return $text;
        }
    }

    $root = dirname(__DIR__) . '/src/opnsense/mvc/app/controllers/OPNsense/Clientless';
    require $root . '/Api/ServiceController.php';
    require $root . '/Api/SettingsController.php';
    require $root . '/IndexController.php';

    use OPNsense\Clientless\Clientless;
    use OPNsense\Core\Backend;

    $failed = 0;
    $checks = 0;

    function check($ok, $what)
    {
        global $failed, $checks;
        $checks++;
        if (!$ok) {
            $failed++;
            echo "FAIL $what\n";
        } else {
            echo "ok   $what\n";
        }
    }

    function fresh()
    {
        Backend::$asked = [];
    }

    $service = new OPNsense\Clientless\Api\ServiceController();
    Backend::$answers['clientless status'] = json_encode(['state' => 'on', 'counts' => ['signins' => 2]]);
    fresh();
    $got = $service->statusAction();
    check($got['state'] === 'on' && Backend::$asked === ['clientless status'], 'status: the status script\'s answer');
    Backend::$answers['clientless status'] = 'Execute error';
    $got = $service->statusAction();
    check($got['state'] === 'unreadable' && $got['error']['message'] === 'No answer could be read.',
          'status: an answer that is no JSON said as such');
    Backend::$answers['clientless status'] = json_encode(['state' => 'on']);

    $service->request->post = false;
    fresh();
    check($service->reconfigureAction() === ['status' => 'failed'] && Backend::$asked === [], 'Apply: nothing for a GET');
    $service->request->post = true;

    Clientless::$enabled = '1';
    Backend::$answers['clientless apply'] = json_encode(['state' => 'written', 'reload' => true, 'error' => null]);
    fresh();
    $got = $service->reconfigureAction();
    check(Backend::$asked === ['clientless apply', 'caddy reload', 'clientless reload', 'clientless status'],
          'Apply, on, the site written: the site, os-caddy\'s own reload, the bridge asked to read its settings again, the status');
    check($got['status'] === 'ok' && $got['enabled'] === true && $got['state'] === 'on' && $got['applied']['state'] === 'written',
          'Apply, on: what the page shows, with what the site\'s Apply did');
    Backend::$answers['clientless apply'] = json_encode(['state' => 'unchanged', 'reload' => false, 'error' => null]);
    fresh();
    $service->reconfigureAction();
    check(Backend::$asked === ['clientless apply', 'clientless reload', 'clientless status'],
          'Apply, on, the site unchanged: os-caddy not reloaded');
    Backend::$answers['clientless apply'] = 'Execute error';
    fresh();
    $got = $service->reconfigureAction();
    check(Backend::$asked === ['clientless apply', 'clientless reload', 'clientless status'] && $got['applied']['error'] === 'failed',
          'Apply whose answer cannot be read: no reload asked, said as failed');
    Clientless::$enabled = '0';
    Backend::$answers['clientless apply'] = json_encode(['state' => 'removed', 'reload' => true, 'error' => null]);
    fresh();
    $got = $service->reconfigureAction();
    check(Backend::$asked === ['clientless apply', 'caddy reload', 'clientless stop', 'clientless status'],
          'Apply, off: the site taken away, os-caddy reloaded, the bridge stopped, the status');
    check($got['enabled'] === false, 'Apply, off: said off');

    $settings = new OPNsense\Clientless\Api\SettingsController();
    check($settings->names() === ['clientless', '\OPNsense\Clientless\Clientless'], 'Settings: the plugin\'s own model, clientless');

    $index = new OPNsense\Clientless\IndexController();
    $index->indexAction();
    check($index->view->picked === 'OPNsense/Clientless/index' && $index->view->generalForm === 'form:general',
          'the page: its view and its Settings form');

    /* every configd action the API asks for is the plugin's, or os-caddy's reload (www/caddy's actions_caddy.conf) */
    $actions = file_get_contents(dirname(__DIR__) . '/src/opnsense/service/conf/actions.d/actions_clientless.conf');
    preg_match_all('/^\[(\w+)\]$/m', $actions, $found);
    check($found[1] === ['status', 'apply', 'start', 'stop', 'restart', 'reload', 'selfcheck'],
          'configd: status, apply, start, stop, restart and reload, the API\'s and the service\'s');
    $asked = [];
    foreach (['clientless apply', 'caddy reload', 'clientless reload', 'clientless stop', 'clientless status'] as $event) {
        $asked[] = explode(' ', $event)[0] === 'caddy' || in_array(explode(' ', $event)[1], $found[1], true);
    }
    check(!in_array(false, $asked, true), 'every action Apply asks for is there');

    /* the plugin's hook (plugins.inc.d/clientless.inc), as OPNsense's plugins_configure() calls it */
    $ran = [];
    function configd_run($event)
    {
        global $ran;
        $ran[] = 'configd ' . $event;
    }
    function mwexecf($command)
    {
        global $ran;
        $ran[] = 'run ' . $command;
    }
    require dirname(__DIR__) . '/src/etc/inc/plugins.inc.d/clientless.inc';
    check(clientless_configure() === ['bootup' => ['clientless_configure_do'], 'caddy_sync' => ['clientless_caddy_sync']],
          'the hook: the bridge at boot, and the site at os-caddy\'s caddy_sync - its every start and reload');
    $config = ['OPNsense' => ['Clientless' => ['general' => ['enabled' => '1']]]];
    clientless_caddy_sync();
    clientless_configure_do();
    $services = clientless_services();
    check($ran === ['run /usr/local/opnsense/scripts/clientless/caddysite.py sync', 'configd clientless start']
          && count($services) === 1 && $services[0]['name'] === 'clientless' && $services[0]['pidfile'] === '/var/run/clientless.pid',
          'on: os-caddy\'s start or reload writes the site again, no reload of its own; the boot starts the bridge; one service');
    $ran = [];
    $config = ['OPNsense' => ['Clientless' => ['general' => ['enabled' => '0']]]];
    clientless_caddy_sync();
    clientless_configure_do();
    check($ran === ['run /usr/local/opnsense/scripts/clientless/caddysite.py sync'] && clientless_services() === [],
          'off: the site still put right at os-caddy\'s start or reload - a site left behind taken away - no bridge, no service');

    echo $failed ? "$failed of $checks checks failed\n" : "$checks checks passed\n";
    exit($failed ? 1 : 0);
}
