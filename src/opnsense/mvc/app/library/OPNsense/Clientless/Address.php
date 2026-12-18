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

/**
 * The two addresses of Settings read as scripts/clientless/settings.py reads them - site_name() and
 * guacamole() there - so the page refuses what the site's Apply could not write. tools/test-model.php and
 * tools/test-site.py hold the same table of names and addresses taken and refused.
 */
class Address
{
    /* a label of a name: letters, digits and hyphens, 63 at most (settings.py LABEL) */
    const LABEL = '[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?';
    /* the path of Guacamole's address (settings.py PATH) */
    const PATH = '/^\/[A-Za-z0-9._~\/-]*$/D';

    /**
     * @return bool an IP address that is neither unspecified nor multicast
     */
    private static function usableIp($text)
    {
        $packed = @inet_pton($text);
        if ($packed === false) {
            return false;
        }
        if (strlen($packed) === 4) {
            return $packed !== "\0\0\0\0" && (ord($packed[0]) & 0xf0) !== 0xe0;
        }
        return $packed !== str_repeat("\0", 16) && ord($packed[0]) !== 0xff;
    }

    /**
     * @return bool a name of labels, not all digits
     */
    private static function isName($text)
    {
        return preg_match('/^' . self::LABEL . '(?:\.' . self::LABEL . ')*$/D', $text) === 1 &&
            !ctype_digit(str_replace('.', '', $text));
    }

    /**
     * The name users open: ['name', 'ip'] or null - a name, or an IP address.
     */
    public static function name($text)
    {
        $text = trim((string)$text);
        if ($text === '' || strlen($text) > 253 || strpos($text, '%') !== false) {
            return null;
        }
        if (filter_var($text, FILTER_VALIDATE_IP) !== false) {
            return self::usableIp($text) ? ['name' => strtolower($text), 'ip' => true] : null;
        }
        return self::isName($text) ? ['name' => strtolower($text), 'ip' => false] : null;
    }

    /**
     * Guacamole's address: ['scheme', 'host', 'port', 'path'] or null - http or https, a host by name or
     * address (IPv6 in brackets), a port or the scheme's own, a path of letters, digits and ._~/- or none;
     * no user, query or fragment.
     */
    public static function guacamole($text)
    {
        $text = trim((string)$text);
        if (strlen($text) > 2048 || !preg_match(
            '/^(https?):\/\/(\[[0-9A-Fa-f:.]+\]|[^\/:\[\]@?#\s]+)(?::([0-9]{1,5}))?(\/[^?#\s]*)?$/D',
            $text,
            $m
        )) {
            return null;
        }
        $scheme = $m[1];
        $host = $m[2];
        $path = isset($m[4]) && $m[4] !== '' ? $m[4] : '/';
        if ($host[0] === '[') {
            $inner = substr($host, 1, -1);
            if (filter_var($inner, FILTER_VALIDATE_IP, FILTER_FLAG_IPV6) === false || !self::usableIp($inner)) {
                return null;
            }
        } elseif (filter_var($host, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4) !== false) {
            if (!self::usableIp($host)) {
                return null;
            }
        } elseif (!self::isName($host)) {
            return null;
        }
        $port = isset($m[3]) && $m[3] !== '' ? (int)$m[3] : ($scheme === 'https' ? 443 : 80);
        if (
            $port < 1 || $port > 65535 || !preg_match(self::PATH, $path) || strpos($path, '//') !== false ||
            strpos($path . '/', '/../') !== false || strpos($path . '/', '/./') !== false
        ) {
            return null;
        }
        return ['scheme' => $scheme, 'host' => strtolower($host), 'port' => $port, 'path' => $path];
    }
}
