<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 *
 * OPNsense's side of a sign-in: the plugin's authentication service (library OPNsense\Auth\Services\
 * Clientless) and authcheck.php, which the bridge runs - with stand-ins for what they reach of OPNsense:
 * the IService interface, AuthenticationFactory's servers and its check, ACL's group test and the
 * plugin's model.
 *
 * What is checked: the service found by its name, with no alias; no server while the plugin is off; the
 * servers of Settings in their order, only those asking for a one-time password while one is required,
 * every one while not; nobody allowed without a group, a member of it allowed, by gid; authcheck.php's
 * answer - signed in, a wrong password or code, a user outside the group - and the audit log's line for
 * each with the address; credentials it refuses before any check - not JSON, no password, a line break
 * in the user, a NUL, too long; an address that is none said as -; and the script run as the bridge runs
 * it, its JSON on the standard input and its answer on the standard output, exit 0, OPNsense's code
 * failing on its way answered as an error, never a sign-in.
 *
 *   php tools/test-auth.php
 */

namespace OPNsense\Auth {
    interface IService
    {
        public static function aliases();

        public function supportedAuthenticators();

        public function setUserName($username);

        public function getUserName();

        public function checkConstraints();
    }

    class AuthenticationFactory
    {
        public static $servers = [];

        public function listServers()
        {
            return self::$servers;
        }
    }
}

namespace OPNsense\Core {
    class ACL
    {
        public static $members = [];
        public static $asked = [];

        public function inGroup($username, $groupname, $byname = true)
        {
            self::$asked[] = [$username, $groupname, $byname];
            return in_array($username, self::$members[$groupname] ?? [], true);
        }
    }
}

namespace OPNsense\Clientless {
    class Clientless
    {
        public static $given = [];
        public $general;

        public function __construct()
        {
            $this->general = (object)self::$given;
        }
    }
}

namespace {
    $root = dirname(__DIR__);
    require $root . '/src/opnsense/mvc/app/library/OPNsense/Auth/Services/Clientless.php';
    require $root . '/src/opnsense/scripts/clientless/authcheck.php';

    use OPNsense\Auth\AuthenticationFactory;
    use OPNsense\Clientless\Clientless;
    use OPNsense\Core\ACL;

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

    AuthenticationFactory::$servers = [
        'Local Database' => ['name' => 'Local Database', 'type' => 'local'],
        'Local TOTP' => ['name' => 'Local TOTP', 'type' => 'totp'],
        'Directory TOTP' => ['name' => 'Directory TOTP', 'type' => 'ldap-totp'],
        'Directory' => ['name' => 'Directory', 'type' => 'ldap'],
        'RADIUS' => ['name' => 'RADIUS', 'type' => 'radius'],
    ];
    ACL::$members = ['2000' => ['alice']];

    /* --- the service --------------------------------------------------------------------------- */

    $class = new \ReflectionClass('OPNsense\Auth\Services\Clientless');
    check($class->implementsInterface('OPNsense\Auth\IService'), 'the service: one of OPNsense\'s IService');
    check(strtolower(str_replace(['-', '_'], '', 'clientless')) === strtolower($class->getShortName()),
          'found by AuthenticationFactory under the name clientless, as it looks a service up (its file name)');
    check(\OPNsense\Auth\Services\Clientless::aliases() === [], 'no alias, so no other service\'s name finds it');

    $service = new \OPNsense\Auth\Services\Clientless();
    Clientless::$given = ['enabled' => '0', 'servers' => 'Local TOTP', 'otp' => '1', 'group' => '2000'];
    check($service->supportedAuthenticators() === [], 'off: no server, so nobody signs in');
    Clientless::$given = ['enabled' => '1', 'servers' => 'Directory,Local TOTP, RADIUS ,Local Database,Directory TOTP,',
                          'otp' => '1', 'group' => '2000'];
    check($service->supportedAuthenticators() === ['Local TOTP', 'Directory TOTP'],
          'a one-time password required: only the servers asking for one, in Settings\' order');
    Clientless::$given['otp'] = '0';
    check($service->supportedAuthenticators() === ['Directory', 'Local TOTP', 'RADIUS', 'Local Database', 'Directory TOTP'],
          'none required: every server of Settings, in its order, trimmed');
    Clientless::$given['servers'] = 'Gone,Local TOTP';
    Clientless::$given['otp'] = '1';
    check($service->supportedAuthenticators() === ['Local TOTP'], 'a server no longer in System: Access: Servers left out');
    $service->setUserName('alice');
    check($service->getUserName() === 'alice', 'the user name kept for the check');

    ACL::$asked = [];
    Clientless::$given['group'] = '';
    check($service->checkConstraints() === false && ACL::$asked === [], 'no group: nobody allowed, the groups not even asked');
    Clientless::$given['group'] = '2000';
    check($service->checkConstraints() === true, 'a member of the group: allowed');
    check(ACL::$asked === [['alice', '2000', false]], 'asked as IPsec asks it: by the group\'s gid');
    $service->setUserName('bob');
    check($service->checkConstraints() === false, 'not a member: not allowed');

    /* --- authcheck.php ------------------------------------------------------------------------- */

    $lines = [];
    $audit = function ($message, $refused) use (&$lines) {
        $lines[] = [$message, $refused];
    };
    $tried = [];
    $authenticate = function ($user, $password) use (&$tried) {
        $tried[] = [$user, $password];
        return $password === '123456right';
    };
    $member = function ($user) {
        return $user === 'alice';
    };

    $got = clientless_check(['user' => 'alice', 'password' => '123456right', 'source' => '198.51.100.7'], $authenticate, $member, $audit);
    check($got === ['ok' => true, 'user' => 'alice'], 'signed in: ok, the user');
    check($lines === [["Clientless Access: user 'alice' signed in from 198.51.100.7", false]], 'the audit log: who, from where');
    check($tried === [['alice', '123456right']], 'the factory asked once, with the credentials as given');

    $lines = [];
    $got = clientless_check(['user' => 'alice', 'password' => '000000wrong', 'source' => '2001:db8::7'], $authenticate, $member, $audit);
    check($got === ['ok' => false, 'reason' => 'password'], 'a member with a wrong password or code: refused, password');
    check($lines === [["Clientless Access authentication error for 'alice' from 2001:db8::7", true]],
          'the audit log: as the web GUI writes its own refusals, with the address');
    $lines = [];
    $got = clientless_check(['user' => 'bob', 'password' => '123456right0', 'source' => '198.51.100.8'], $authenticate, $member, $audit);
    check($got === ['ok' => false, 'reason' => 'group'], 'a user outside the group: refused, group');
    check($lines === [["Clientless Access authentication error for 'bob' from 198.51.100.8 (not in the group)", true]],
          'the audit log says why');

    $tried = [];
    $lines = [];
    $refused = [
        'not JSON' => null,
        'no password' => ['user' => 'alice'],
        'a password not text' => ['user' => 'alice', 'password' => 123456],
        'an empty password' => ['user' => 'alice', 'password' => ''],
        'a line break in the user' => ['user' => "alice\r\nREMOTE_USER: root", 'password' => 'x'],
        'a NUL in the password' => ['user' => 'alice', 'password' => "a\0b"],
        'a password too long' => ['user' => 'alice', 'password' => str_repeat('x', 4097)],
    ];
    $answers = [];
    foreach ($refused as $what => $input) {
        $answers[$what] = clientless_check($input, $authenticate, $member, $audit);
    }
    check($answers === array_fill_keys(array_keys($refused), ['ok' => false, 'reason' => 'input']),
          'credentials that cannot be credentials: refused as input, each');
    check($tried === [], 'and the factory never asked for them');
    check(in_array(["Clientless Access authentication error for '-' from -", true], $lines, true),
          'a user name that is none written as -, as is an address that is none');

    /* --- run as the bridge runs it ------------------------------------------------------------- */

    $tmp = sys_get_temp_dir() . '/os-clientless-test-' . getmypid();
    @mkdir($tmp . '/script', 0700, true);
    file_put_contents($tmp . '/script/load_phalcon.php', '<?php
namespace OPNsense\Auth { class AuthenticationFactory {
    public function authenticate($service, $user, $password) {
        file_put_contents(getenv("SEEN"), json_encode([$service, $user, $password]));
        if ($password === "boom") { throw new \RuntimeException("x"); }
        return $password === "123456right";
    } } }
namespace OPNsense\Clientless { class Clientless { public $general; public function __construct() { $this->general = (object)["group" => "2000"]; } } }
namespace OPNsense\Core { class ACL { public function inGroup($u, $g, $b) { return $u === "alice"; } } }
');
    $script = $root . '/src/opnsense/scripts/clientless/authcheck.php';
    $run = function ($input) use ($tmp, $script) {
        $spec = [0 => ['pipe', 'r'], 1 => ['pipe', 'w'], 2 => ['pipe', 'w']];
        $process = proc_open([PHP_BINARY, '-d', 'include_path=' . $tmp, $script], $spec, $pipes, null,
                             ['SEEN' => $tmp . '/seen', 'PATH' => getenv('PATH')]);
        fwrite($pipes[0], $input);
        fclose($pipes[0]);
        $out = stream_get_contents($pipes[1]);
        fclose($pipes[1]);
        fclose($pipes[2]);
        return [proc_close($process), $out];
    };
    [$code, $out] = $run(json_encode(['user' => 'alice', 'password' => '123456right', 'source' => '198.51.100.7']));
    check($code === 0 && json_decode($out, true) === ['ok' => true, 'user' => 'alice'], 'the script: JSON in, the answer out, exit 0');
    check(json_decode((string)file_get_contents($tmp . '/seen'), true) === ['clientless', 'alice', '123456right'],
          'the factory asked for the service clientless, with the credentials from the standard input');
    [$code, $out] = $run(json_encode(['user' => 'bob', 'password' => '123456right0']));
    check($code === 0 && json_decode($out, true) === ['ok' => false, 'reason' => 'group'], 'the script: a user outside the group');
    [$code, $out] = $run(json_encode(['user' => 'alice', 'password' => 'boom']));
    check($code === 0 && json_decode($out, true) === ['ok' => false, 'reason' => 'error', 'error' => 'RuntimeException'],
          'OPNsense\'s code failing on its way: an error, never a sign-in, exit 0');
    [$code, $out] = $run('not json');
    check($code === 0 && json_decode($out, true) === ['ok' => false, 'reason' => 'input'], 'the script: no JSON, refused as input');
    @unlink($tmp . '/seen');
    @unlink($tmp . '/script/load_phalcon.php');
    @rmdir($tmp . '/script');
    @rmdir($tmp);

    echo $failed ? "$failed of $checks checks failed\n" : "$checks checks passed\n";
    exit($failed ? 1 : 0);
}
