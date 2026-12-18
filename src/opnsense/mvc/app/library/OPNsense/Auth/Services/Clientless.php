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

namespace OPNsense\Auth\Services;

use OPNsense\Auth\AuthenticationFactory;
use OPNsense\Auth\IService;
use OPNsense\Core\ACL;

/**
 * Clientless Access as one of OPNsense's authentication services: the servers a sign-in may use and the
 * group it must be in, from the plugin's Settings - as IPsec's service takes them from IPsec's own
 * settings. AuthenticationFactory::authenticate('clientless', ...) finds it here by its name, tries each
 * server in turn, and writes what happened to the audit log.
 *
 * OPNsense reads every file of this directory whenever anyone signs in anywhere - the web GUI among
 * them - to find the service asked for: nothing here runs at load, and the plugin's model is reached only
 * when this service is the one asked for.
 */
class Clientless implements IService
{
    /* OPNsense's servers that ask for a one-time password (Auth/LocalTOTP.php, Auth/LDAPTOTP.php) */
    const OTP_TYPES = ['totp', 'ldap-totp'];

    /**
     * @var string username for the current request
     */
    private $username;

    /**
     * {@inheritdoc}
     */
    public static function aliases()
    {
        return [];
    }

    /**
     * The servers chosen in Settings, in their order - those that ask for a one-time password only while
     * one is required - and none while the plugin is off.
     */
    public function supportedAuthenticators()
    {
        $general = (new \OPNsense\Clientless\Clientless())->general;
        if ((string)$general->enabled !== '1') {
            return [];
        }
        $servers = array_values(array_filter(array_map('trim', explode(',', (string)$general->servers)), 'strlen'));
        if ((string)$general->otp !== '0') {
            $known = (new AuthenticationFactory())->listServers();
            $servers = array_values(array_filter($servers, function ($name) use ($known) {
                return isset($known[$name]['type']) && in_array($known[$name]['type'], self::OTP_TYPES, true);
            }));
        }
        return $servers;
    }

    /**
     * {@inheritdoc}
     */
    public function setUserName($username)
    {
        $this->username = $username;
    }

    /**
     * {@inheritdoc}
     */
    public function getUserName()
    {
        return $this->username;
    }

    /**
     * Signed in, and a member of the group chosen in Settings - checked as IPsec checks its group - or
     * not allowed: without a group nobody is.
     */
    public function checkConstraints()
    {
        $gid = (string)(new \OPNsense\Clientless\Clientless())->general->group;
        if ($gid === '') {
            return false;
        }
        return (new ACL())->inGroup($this->getUserName(), $gid, false);
    }
}
