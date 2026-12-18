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
 * The plugin's model (models/OPNsense/Clientless/Clientless.php) and how it reads the two addresses of
 * Settings (library OPNsense\Clientless\Address), run as a Save runs them, with stand-ins for what they
 * reach of OPNsense: BaseModel, whose fields' own checks give nothing here, as for valid entries, and
 * Message; the authentication servers' types and config.xml, through the model's own two methods.
 *
 * What is checked: the names and Guacamole addresses taken and refused, the same table as
 * tools/test-site.py reads with settings.py (tools/fixtures/addresses.json); off, nothing asked; on, a
 * name, Guacamole, a server and a group asked for; a name or an address that cannot be one; servers
 * without a one-time password while one is required, and not while none is; an address as the name with
 * ACME; the DNS challenge without a provider in os-caddy; no certificate, or one without its key - each
 * said on its own field.
 *
 *   php tools/test-model.php
 */

namespace OPNsense\Base\Messages {
    class Message
    {
        private $message;
        private $field;

        public function __construct($message, $field = '')
        {
            $this->message = $message;
            $this->field = $field;
        }

        public function getMessage()
        {
            return $this->message;
        }

        public function getField()
        {
            return $this->field;
        }
    }
}

namespace OPNsense\Base {
    class Messages implements \IteratorAggregate
    {
        public $all = [];

        public function appendMessage($message)
        {
            $this->all[] = $message;
        }

        public function getIterator(): \Iterator
        {
            return new \ArrayIterator($this->all);
        }
    }

    abstract class BaseModel
    {
        public static $given = [];
        public $general;

        public function __construct()
        {
            $this->general = (object)self::$given;
        }

        /* the fields' own checks: as for valid entries, but for those the test names */
        public static $own = [];

        public function performValidation($validateFullModel = false)
        {
            $messages = new Messages();
            foreach (self::$own as $field => $text) {
                $messages->appendMessage(new Messages\Message($text, $field));
            }
            return $messages;
        }
    }
}

namespace OPNsense\Core {
    class Config
    {
    }
}

namespace {
    if (!function_exists('gettext')) {
        function gettext($text)
        {
            return $text;
        }
    }

    $root = dirname(__DIR__);
    require $root . '/src/opnsense/mvc/app/library/OPNsense/Clientless/Address.php';
    require $root . '/src/opnsense/mvc/app/models/OPNsense/Clientless/Clientless.php';

    use OPNsense\Base\BaseModel;
    use OPNsense\Clientless\Address;

    /* the model, its two ways out to OPNsense answered here */
    class Model extends \OPNsense\Clientless\Clientless
    {
        public static $config;

        protected function serverTypes()
        {
            return ['Local Database' => 'local', 'Local TOTP' => 'totp', 'Directory TOTP' => 'ldap-totp',
                    'Directory' => 'ldap', 'RADIUS' => 'radius'];
        }

        protected function configObject()
        {
            return self::$config;
        }
    }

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

    /* config.xml as Config::object() gives it: os-caddy's General Settings, and two certificates */
    function config($provider = 'cloudflare')
    {
        return (object)[
            'OPNsense' => (object)['caddy' => (object)['general' => (object)['TlsDnsProvider' => $provider]]],
            'cert' => [(object)['refid' => 'cert-one', 'prv' => 'a2V5'], (object)['refid' => 'cert-two', 'prv' => '']],
        ];
    }

    /* [[field, message]] of a Save with these settings */
    function saved($given)
    {
        BaseModel::$given = array_merge([
            'enabled' => '1', 'domain' => 'remote.example.com', 'guacamole' => 'http://192.0.2.10:8080/guacamole/',
            'servers' => 'Local TOTP,Directory TOTP', 'otp' => '1', 'group' => '2000', 'tls' => 'acme', 'certificate' => '',
        ], $given);
        $out = [];
        foreach ((new Model())->performValidation() as $message) {
            $out[] = [$message->getField(), $message->getMessage()];
        }
        return $out;
    }

    function fields($messages)
    {
        return array_map(function ($m) {
            return $m[0];
        }, $messages);
    }

    /* --- the table --------------------------------------------------------------------------------- */

    $table = json_decode(file_get_contents(__DIR__ . '/fixtures/addresses.json'), true);
    $got = [];
    foreach ($table['names'] as $text => $want) {
        $found = Address::name($text);
        $got[$text] = $found === null ? null : ['name' => $found['name'], 'ip' => $found['ip']];
    }
    $differ = array_keys(array_filter($table['names'], function ($want, $text) use ($got) {
        return $got[$text] !== $want;
    }, ARRAY_FILTER_USE_BOTH));
    check($differ === [], 'names: each taken or refused as the table says' . ($differ ? ' - not: ' . json_encode($differ) : ''));
    $got = [];
    foreach ($table['guacamole'] as $text => $want) {
        $got[$text] = Address::guacamole($text);
    }
    $differ = array_keys(array_filter($table['guacamole'], function ($want, $text) use ($got) {
        return $got[$text] !== $want;
    }, ARRAY_FILTER_USE_BOTH));
    check($differ === [], 'Guacamole\'s addresses: each taken or refused as the table says' . ($differ ? ' - not: ' . json_encode($differ) : ''));

    /* --- a Save ------------------------------------------------------------------------------------ */

    Model::$config = config();
    check(saved([]) === [], 'on, everything given: nothing said');
    check(saved(['enabled' => '0', 'domain' => '', 'guacamole' => '', 'servers' => '', 'group' => '']) === [],
          'off with nothing given: nothing said');
    check(fields(saved(['domain' => '', 'guacamole' => '', 'servers' => '', 'group' => ''])) ===
          ['general.domain', 'general.guacamole', 'general.servers', 'general.group'],
          'on with nothing given: a name, Guacamole, a server and a group asked for, each on its field');
    check(saved(['domain' => '0.0.0.0']) ===
          [['general.domain', 'A name, such as remote.example.com, or an IP address.']],
          'a name HostnameField takes and the site could not be served at: said on Name');
    BaseModel::$own = ['general.domain' => 'the field says it'];
    check(saved(['domain' => 'remote example.com']) === [['general.domain', 'the field says it']],
          'a name HostnameField refuses itself: said once, in its words');
    BaseModel::$own = [];
    check(fields(saved(['guacamole' => 'http://user@192.0.2.10/'])) === ['general.guacamole'], 'Guacamole that cannot be: said on Guacamole');
    check(saved(['servers' => 'Local TOTP,Directory,RADIUS']) === [['general.servers',
          'With a one-time password required, only servers of the types Local + Timebased One Time Password and LDAP + Timebased One Time Password.']],
          'a server without a one-time password while one is required: said once, on the servers');
    check(saved(['servers' => 'Directory,RADIUS,Local Database', 'otp' => '0']) === [],
          'none required: any server');
    check(saved(['servers' => 'Gone']) !== [], 'a server no longer there: not one that asks for a one-time password');
    check(fields(saved(['domain' => '192.0.2.1'])) === ['general.domain'], 'an address as the name with ACME: said on Name');
    check(saved(['domain' => '2001:db8::1', 'tls' => 'certificate', 'certificate' => 'cert-one']) === [],
          'an address as the name with a certificate from System: Trust: taken');
    check(saved(['tls' => 'dns']) === [], 'the DNS challenge, os-caddy with a DNS provider: taken');
    Model::$config = config('');
    check(fields(saved(['tls' => 'dns'])) === ['general.tls'], 'the DNS challenge without a provider in os-caddy: said on Certificate');
    Model::$config = (object)[];
    check(fields(saved(['tls' => 'dns'])) === ['general.tls'], 'os-caddy not installed: no provider either');
    Model::$config = config();
    check(fields(saved(['tls' => 'certificate'])) === ['general.certificate'], 'no certificate chosen: said on the certificate');
    check(saved(['tls' => 'certificate', 'certificate' => 'cert-two']) === [['general.certificate',
          'This certificate is kept without its private key, which Caddy needs to serve it.']],
          'a certificate without its private key: said');
    check(saved(['tls' => 'certificate', 'certificate' => 'cert-one']) === [], 'a certificate with its key: taken');

    echo $failed ? "$failed of $checks checks failed\n" : "$checks checks passed\n";
    exit($failed ? 1 : 0);
}
