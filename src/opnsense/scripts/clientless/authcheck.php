#!/usr/local/bin/php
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
 * One sign-in checked by OPNsense's own code, for the bridge (bridge.py), which runs this once for each
 * new set of credentials:
 *
 *   stdin    {"user": "...", "password": "...", "source": "198.51.100.7"}
 *   stdout   {"ok": true, "user": "..."} or {"ok": false, "reason": "password" | "group" | "input"}
 *
 * AuthenticationFactory::authenticate('clientless', ...) does the check, as OPNsense's other sign-ins
 * are done: it finds the plugin's service (Auth/Services/Clientless.php), which names the authentication
 * servers and the group of Settings; it tries each server - a one-time password in the password where
 * the server asks for one, as OPNsense's own login takes it - and each failure takes two seconds there
 * (Auth/Base.php); and it writes what it did to the audit log. This adds the address the request came
 * from, which the factory does not know, in a line of the audit log of its own, as the web GUI's login
 * adds its own (authgui.inc). The credentials come on the standard input, never on the command line.
 * The reason is the page's: "group" where the user is not in the group, whatever the password - the
 * browser is told nothing but to sign in again. It prints JSON and exits 0 whatever happens.
 *
 * Every refusal takes the same time, whatever was wrong. The factory spends its two seconds only over a
 * server's own refusal (Base::authenticate()): a password a server accepts for a user outside the group
 * is refused at once, a wrong one after two seconds - so the time alone would tell the right password of
 * any user outside the group, root among them. A refusal here - a wrong password or code, a user outside
 * the group, credentials that cannot be - lasts at least two seconds for each server the service tries,
 * what a wrong password costs when every server refuses it.
 */

/* the user names OPNsense keeps (Auth's UsernameField), as bridge.py's USER */
const CLIENTLESS_USER = '/^[A-Za-z0-9._%+@-]{1,320}$/';
const CLIENTLESS_PASSWORD_MAX = 4096;
/* seconds a refusal lasts at least for each server tried: the factory's own figure (Auth/Base.php) */
const CLIENTLESS_REFUSAL = 2.0;

/**
 * a line in the audit log, as OPNsense's auth_log() writes one: ident audit, facility auth
 */
function clientless_audit($message, $refused)
{
    openlog('audit', LOG_ODELAY, LOG_AUTH);
    syslog($refused ? LOG_WARNING : LOG_NOTICE, $message);
    closelog();
}

/**
 * @param mixed $input the bridge's JSON, decoded
 * @param callable $authenticate function ($user, $password): bool - the factory's check
 * @param callable $member function ($user): bool - in the group of Settings
 * @param callable $audit function ($message, $refused)
 * @param float $floor seconds every refusal lasts at least
 * @param callable|null $sleep function ($seconds) - waits; usleep() by default
 * @param callable|null $clock function (): float - seconds; microtime(true) by default
 * @return array the answer
 */
function clientless_check($input, $authenticate, $member, $audit, $floor = CLIENTLESS_REFUSAL, $sleep = null, $clock = null)
{
    $clock = $clock ?? function () {
        return microtime(true);
    };
    $sleep = $sleep ?? function ($seconds) {
        usleep((int)round($seconds * 1000000));
    };
    $start = $clock();
    /* a refusal, once what is left of the floor has passed */
    $refused = function ($reason) use ($start, $floor, $clock, $sleep) {
        $left = $floor - ($clock() - $start);
        if ($left > 0) {
            $sleep($left);
        }
        return ['ok' => false, 'reason' => $reason];
    };
    if (!is_array($input) || !is_string($input['user'] ?? null) || !is_string($input['password'] ?? null)) {
        return $refused('input');
    }
    $user = $input['user'];
    $password = $input['password'];
    $source = $input['source'] ?? '';
    if (!is_string($source) || filter_var($source, FILTER_VALIDATE_IP) === false) {
        $source = '-';
    }
    $named = preg_match(CLIENTLESS_USER, $user) === 1;
    if (!$named || $password === '' || strlen($password) > CLIENTLESS_PASSWORD_MAX || strpos($password, "\0") !== false) {
        $audit(sprintf("Clientless Access authentication error for '%s' from %s", $named ? $user : '-', $source), true);
        return $refused('input');
    }
    if ($authenticate($user, $password) === true) {
        $audit(sprintf("Clientless Access: user '%s' signed in from %s", $user, $source), false);
        return ['ok' => true, 'user' => $user];
    }
    $reason = $member($user) ? 'password' : 'group';
    $audit(sprintf(
        "Clientless Access authentication error for '%s' from %s%s",
        $user,
        $source,
        $reason === 'group' ? ' (not in the group)' : ''
    ), true);
    return $refused($reason);
}

if (PHP_SAPI === 'cli' && isset($_SERVER['SCRIPT_FILENAME']) && realpath($_SERVER['SCRIPT_FILENAME']) === __FILE__) {
    try {
        require_once('script/load_phalcon.php');
        /* the servers the factory will try: the service's that System: Access: Servers has */
        $known = (new \OPNsense\Auth\AuthenticationFactory())->listServers();
        $servers = (new \OPNsense\Auth\Services\Clientless())->supportedAuthenticators();
        $tried = count(array_filter($servers, function ($name) use ($known) {
            return isset($known[$name]);
        }));
        $answer = clientless_check(
            json_decode((string)stream_get_contents(STDIN), true),
            function ($user, $password) {
                return (new \OPNsense\Auth\AuthenticationFactory())->authenticate('clientless', $user, $password);
            },
            function ($user) {
                $gid = (string)(new \OPNsense\Clientless\Clientless())->general->group;
                return $gid !== '' && (new \OPNsense\Core\ACL())->inGroup($user, $gid, false);
            },
            'clientless_audit',
            CLIENTLESS_REFUSAL * max(1, $tried)
        );
    } catch (\Throwable $e) {
        /* refused, and the bridge says why in the system log; never a sign-in */
        $answer = ['ok' => false, 'reason' => 'error', 'error' => get_class($e)];
    }
    echo json_encode($answer) . "\n";
    exit(0);
}
