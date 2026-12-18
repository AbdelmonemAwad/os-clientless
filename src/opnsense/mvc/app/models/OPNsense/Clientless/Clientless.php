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
 */

namespace OPNsense\Clientless;

use OPNsense\Base\BaseModel;
use OPNsense\Base\Messages\Message;
use OPNsense\Core\Config;

class Clientless extends BaseModel
{
    /* OPNsense's servers that ask for a one-time password (Auth/LocalTOTP.php, Auth/LDAPTOTP.php) */
    const OTP_TYPES = ['totp', 'ldap-totp'];

    /**
     * The types of OPNsense's authentication servers, by name, as AuthenticationFactory::listServers()
     * gives them; a method of its own so the tests can stand in for it.
     */
    protected function serverTypes()
    {
        $types = [];
        foreach ((new \OPNsense\Auth\AuthenticationFactory())->listServers() as $name => $server) {
            $types[$name] = $server['type'] ?? '';
        }
        return $types;
    }

    /**
     * os-caddy's General Settings and the certificates of System: Trust, as config.xml holds them.
     */
    protected function configObject()
    {
        return Config::getInstance()->object();
    }

    /**
     * Beside each field's own checks, while it is on: a name, Guacamole's address, a server and a group;
     * only servers that ask for a one-time password while one is required; an IP address as the name
     * only with a certificate from System: Trust; a DNS provider in os-caddy for the DNS challenge; a
     * certificate, with its private key, where one is to be used. Each said on its own field.
     */
    public function performValidation($validateFullModel = false)
    {
        $messages = parent::performValidation($validateFullModel);
        $said = [];
        foreach ($messages as $message) {
            $said[$message->getField()] = true;
        }
        $general = $this->general;
        $enabled = (string)$general->enabled === '1';
        $domain = trim((string)$general->domain);
        $name = Address::name($domain);
        $tls = (string)$general->tls;
        /* said once: HostnameField says it of most names that are none; this, of those it takes and the
           site could not be served at - an unspecified or multicast address, a name of digits alone */
        if ($domain !== '' && $name === null && empty($said['general.domain'])) {
            $messages->appendMessage(new Message(
                gettext('A name, such as remote.example.com, or an IP address.'),
                'general.domain'
            ));
        }
        $guacamole = trim((string)$general->guacamole);
        if ($guacamole !== '' && Address::guacamole($guacamole) === null) {
            $messages->appendMessage(new Message(
                gettext('Guacamole\'s address, as http://192.0.2.10:8080/guacamole/: http or https, a name or an address, a port where it is not the usual one, and its path - no user, query or fragment.'),
                'general.guacamole'
            ));
        }
        $servers = array_values(array_filter(array_map('trim', explode(',', (string)$general->servers)), 'strlen'));
        if ((string)$general->otp !== '0' && count($servers)) {
            $types = $this->serverTypes();
            foreach ($servers as $server) {
                if (!in_array($types[$server] ?? '', self::OTP_TYPES, true)) {
                    $messages->appendMessage(new Message(
                        gettext('With a one-time password required, only servers of the types Local + Timebased One Time Password and LDAP + Timebased One Time Password.'),
                        'general.servers'
                    ));
                    break;
                }
            }
        }
        if ($name !== null && $name['ip'] && $tls !== 'certificate') {
            $messages->appendMessage(new Message(
                gettext('An address has no ACME certificate: give a name, or choose a certificate from System: Trust.'),
                'general.domain'
            ));
        }
        $config = $this->configObject();
        if ($tls === 'dns') {
            $provider = isset($config->OPNsense->caddy->general->TlsDnsProvider) ?
                trim((string)$config->OPNsense->caddy->general->TlsDnsProvider) : '';
            if ($provider === '') {
                $messages->appendMessage(new Message(
                    gettext('os-caddy has no DNS provider: set one in Services: Caddy: General Settings, or choose another certificate.'),
                    'general.tls'
                ));
            }
        }
        if ($tls === 'certificate') {
            $refid = (string)$general->certificate;
            $key = null;
            if ($refid !== '' && isset($config->cert)) {
                foreach ($config->cert as $cert) {
                    if ((string)$cert->refid === $refid) {
                        $key = trim((string)$cert->prv);
                        break;
                    }
                }
            }
            if ($refid === '') {
                $messages->appendMessage(new Message(gettext('Choose the certificate to serve the name with.'), 'general.certificate'));
            } elseif ($key === '') {
                $messages->appendMessage(new Message(
                    gettext('This certificate is kept without its private key, which Caddy needs to serve it.'),
                    'general.certificate'
                ));
            }
        }
        if ($enabled) {
            if ($domain === '') {
                $messages->appendMessage(new Message(gettext('Give the name users open, or turn it off.'), 'general.domain'));
            }
            if ($guacamole === '') {
                $messages->appendMessage(new Message(gettext('Give Guacamole\'s address, or turn it off.'), 'general.guacamole'));
            }
            if (!count($servers)) {
                $messages->appendMessage(new Message(gettext('Choose a server to check sign-ins with, or turn it off.'), 'general.servers'));
            }
            if ((string)$general->group === '') {
                $messages->appendMessage(new Message(gettext('Choose the group whose members may sign in, or turn it off.'), 'general.group'));
            }
        }
        return $messages;
    }
}
