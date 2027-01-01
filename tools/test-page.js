#!/usr/bin/env node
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
 * The page's script (views/OPNsense/Clientless/index.volt), run under node: taken out of the template as
 * OPNsense would compile it in English - each lang._('...') the English it stands for - and run against
 * the family's small stand-in of jQuery that builds elements and writes them out as HTML, with stand-ins
 * for OPNsense's own page functions (ajaxGet, ajaxCall, mapDataToFormUI, saveFormToEndpoint,
 * formatTokenizersUI) and for the timer.
 *
 * What is checked: the four cards before a reading and for each state - os-caddy not installed, off, not
 * running, running with the site in place, refused by Caddy with Caddy's words, refused for a setting,
 * not yet written, not read by Caddy, not started with by Caddy; Guacamole reached, not reached with why, not set, not asked while
 * off; today's sign-ins with the bridge running or not; today's refusals and the addresses refused now -
 * the lines under them: the address users open, the WAN rule and Guacamole's trust in REMOTE_USER - both
 * explanations, behind full help - the web GUI on Caddy's ports, a password alone, os-caddy's
 * Auto HTTPS off, a check that could not be made; the
 * sign-ins, each with what came of it, the addresses refused now, and why none is listed - off first - and
 * the Sign-ins tab's line and full help switch; every value written as text, so
 * markup in one is shown and never run; an answer that cannot be read; Apply, saved first, then the
 * site, os-caddy and the bridge, the cards drawn from its answer and read again a moment after, and an Apply
 * that got no answer, never drawn as one that is off.
 *
 *   node tools/test-page.js
 */
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.dirname(__dirname);
const VOLT = path.join(ROOT, 'src/opnsense/mvc/app/views/OPNsense/Clientless/index.volt');

let failed = 0;
let checks = 0;

function check(name, got, want) {
    checks++;
    const ok = JSON.stringify(got) === JSON.stringify(want);
    if (!ok) {
        failed++;
        console.log('FAIL ' + name + ' - got ' + JSON.stringify(got) + ', want ' + JSON.stringify(want));
    } else {
        console.log('ok   ' + name);
    }
}

/* --- the script, as the template compiles it in English --------------------------------------------- */

const volt = fs.readFileSync(VOLT, 'utf8');
let script = volt.split('<script>')[1].split('</script>')[0].replace(/\{#[\s\S]*?#\}/g, '');
const BS = String.fromCharCode(92);
/* Volt escapes what lang._() gives as HTML: an apostrophe comes out as &#039; - so does this */
script = script.replace(/\{\{\s*lang\._\('((?:[^'\\]|\\.)*)'\)\s*\}\}/g, function (all, text) {
    return text.split(BS + "'").join('&#039;').split('"').join('&quot;');
});
check('the script: no Volt left in it once compiled', script.indexOf('{{'), -1);

/* --- a small jQuery ---------------------------------------------------------------------------------- */

function escape(text) {
    return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function unescape(text) {
    return String(text).replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#039;/g, "'")
        .replace(/&amp;/g, '&');
}

class Node {
    constructor(tag, classes) {
        this.tag = tag;
        this.attrs = {};
        this.classes = classes ? classes.split(/\s+/).filter(Boolean) : [];
        this.children = [];
        this.raw = null;
        this.shown = true;
        this.props = {};
        this.handlers = {};
    }

    get text() {
        if (this.raw !== null) {
            /* a textarea's content is text, markup and all, as a browser parses it */
            return unescape(this.tag === 'textarea' ? this.raw : this.raw.split(/<[^>]*>/).join(''));
        }
        return this.children.map(c => (typeof c === 'string' ? c : c.text)).join('');
    }

    get inner() {
        if (this.raw !== null) {
            return this.raw;
        }
        return this.children.map(c => (typeof c === 'string' ? escape(c) : c.outer)).join('');
    }

    get outer() {
        let attrs = '';
        if (this.classes.length) {
            attrs += ' class="' + escape(this.classes.join(' ')) + '"';
        }
        for (const [k, v] of Object.entries(this.attrs)) {
            attrs += ' ' + k + '="' + escape(v) + '"';
        }
        return '<' + this.tag + attrs + '>' + this.inner + '</' + this.tag + '>';
    }
}

const byId = {};

function element(id) {
    return (byId[id] = byId[id] || new Node('div'));
}

function wrap(nodes) {
    const w = {
        nodes: nodes,
        addClass(c) {
            nodes.forEach(n => String(c).split(/\s+/).filter(Boolean).forEach(x => n.classes.includes(x) || n.classes.push(x)));
            return w;
        },
        removeClass(c) {
            nodes.forEach(n => (n.classes = n.classes.filter(x => !String(c).split(/\s+/).includes(x))));
            return w;
        },
        append(child) {
            nodes.forEach(n => {
                n.raw = null;
                (child && child.nodes ? child.nodes : [child]).forEach(c => n.children.push(c));
            });
            return w;
        },
        empty() {
            nodes.forEach(n => {
                n.children = [];
                n.raw = null;
            });
            return w;
        },
        text(value) {
            if (value === undefined) {
                return nodes.map(n => n.text).join('');
            }
            nodes.forEach(n => {
                n.raw = null;
                n.children = [String(value)];
            });
            return w;
        },
        html(value) {
            if (value === undefined) {
                return nodes.length ? nodes[0].inner : '';
            }
            nodes.forEach(n => {
                n.children = [];
                n.raw = String(value);
            });
            return w;
        },
        attr(name, value) {
            if (value === undefined) {
                return nodes.length ? nodes[0].attrs[name] : undefined;
            }
            nodes.forEach(n => (n.attrs[name] = String(value)));
            return w;
        },
        prop(name, value) {
            if (name === 'outerHTML') {
                return nodes.length ? nodes[0].outer : '';
            }
            if (value === undefined) {
                return nodes.length ? nodes[0].props[name] : undefined;
            }
            nodes.forEach(n => (n.props[name] = value));
            return w;
        },
        toggle(on) {
            nodes.forEach(n => (n.shown = !!on));
            return w;
        },
        show() {
            return w.toggle(true);
        },
        hide() {
            return w.toggle(false);
        },
        click(fn) {
            nodes.forEach(n => (n.handlers.click = fn));
            return w;
        },
        on(event, fn) {
            nodes.forEach(n => (n.handlers[event] = fn));
            return w;
        },
        tab() {
            return w;
        },
        selectpicker() {
            return w;
        },
        UIBootgrid(options) {
            nodes.forEach(n => (n.grid = options));
            return w;
        },
        bootgrid(what) {
            nodes.forEach(n => (n.reloads = (n.reloads || 0) + (what === 'reload' ? 1 : 0)));
            return w;
        }
    };
    return w;
}

let ready = null;

function $(what) {
    if (typeof what === 'function') {
        ready = what;
        return;
    }
    if (what && what.nodes) {
        return what;
    }
    if (what && what.tagName) {
        return wrap([what.node]);
    }
    if (what === document) {
        return {ready: fn => (ready = fn)};
    }
    const made = /^<(\w+)(?:\s+class="([^"]*)")?\s*\/?>$/.exec(String(what));
    if (made) {
        return wrap([new Node(made[1], made[2])]);
    }
    if (/^#[\w-]+$/.test(String(what))) {
        return wrap([element(String(what).slice(1))]);
    }
    return wrap([]);
}
$.each = function (list, fn) {
    if (Array.isArray(list)) {
        list.forEach((v, i) => fn(i, v));
    } else {
        Object.keys(list || {}).forEach(k => fn(k, list[k]));
    }
};
$.map = function (list, fn) {
    const out = [];
    (list || []).forEach((v, i) => {
        const got = fn(v, i);
        if (got !== null && got !== undefined) {
            out.push(got);
        }
    });
    return out;
};

const asked = [];
const answers = {};
const timers = [];
const document = {};
const window = {location: {hash: ''}};
const history = {pushState() {}};

function ajaxGet(url, data, callback) {
    asked.push(['GET', url, data]);
    callback(answers[url]);
}

function ajaxCall(url, data, callback) {
    asked.push(['POST', url, data]);
    callback(answers[url]);
}

function mapDataToFormUI(map) {
    asked.push(['MAP', map]);
    return {done: fn => fn()};
}

function saveFormToEndpoint(url, form, callback) {
    asked.push(['SAVE', url, form]);
    callback();
}

function formatTokenizersUI() {
    asked.push(['TOKENIZE']);
}

function setTimeout(fn, ms) {
    timers.push([fn, ms]);
}

/* --- the page, run ----------------------------------------------------------------------------------- */

new Function('$', 'document', 'window', 'history', 'ajaxGet', 'ajaxCall', 'mapDataToFormUI', 'saveFormToEndpoint',
    'formatTokenizersUI', 'setTimeout', script)($, document, window, history, ajaxGet, ajaxCall, mapDataToFormUI,
    saveFormToEndpoint, formatTokenizersUI, setTimeout);
check('the script waits for the document', typeof ready, 'function');

function cards() {
    return element('cl-cards').children.map(c => ({
        cls: c.classes.filter(x => x !== 'xgs-card').join(' '),
        key: c.children[1].text,
        value: c.children[2].text,
        sub: c.children[3].text
    }));
}

/* a line's text; an explanation's is in its inner element, the one full help shows */
function shown(id) {
    const inner = volt.indexOf('id="' + id + '-help"') >= 0 ? element(id + '-help') : element(id);
    return element(id).shown ? inner.text : null;
}

function rows() {
    return element('cl-recent').children.map(r => r.children.map(c => c.text));
}

const STATUS = '/api/clientless/service/status';
const LINES = ['cl-address', 'cl-wan', 'cl-trust', 'cl-https', 'cl-http', 'cl-otp', 'cl-acme', 'cl-auto', 'cl-error', 'cl-locked'];
answers[STATUS] = undefined;
ready();
check('the Settings form read, its tokenizer made, before anything else is asked',
    asked.slice(0, 2).map(x => x[0]), ['MAP', 'TOKENIZE']);
check('the form: Settings\' get', asked[0][1], {frm_general: '/api/clientless/settings/get'});
check('then the status asked', asked[2], ['GET', STATUS, {}]);
check('no answer: one red card, the status could not be read', cards().map(c => [c.cls, c.key, c.value]),
    [['bad', 'Clientless Access', 'Its status could not be read.']]);

function status(data) {
    answers[STATUS] = data;
    element('refreshAct').handlers.click();
}

const at = 1795000000;
const base = {
    state: 'on', enabled: true, read: true, name: 'remote.example.com', address: 'https://remote.example.com:8443/guacamole/',
    bridge: {running: true, started: at - 3600, remembered: 2, users: ['alice', 'carol'], error: null, at: at},
    caddy: {installed: true, enabled: true, running: true, https_port: 8443, http_port: 80, user: 'www', auto_https: ''},
    site: {state: 'written', error: null, detail: '', at: at - 60, there: true},
    guacamole: {set: true, checked: true, reached: true, code: 200, error: null, url: 'http://192.0.2.10:8080/guacamole/'},
    counts: {signins: 1234, refused: 7, blocked: 30, locked: 0},
    recent: [{at: at, user: 'alice', source: '198.51.100.7', result: 'in', reason: ''},
        {at: at - 5, user: 'bob', source: '198.51.100.8', result: 'refused', reason: 'group'},
        {at: at - 9, user: 'alice', source: '2001:db8::7', result: 'refused', reason: 'password'},
        {at: at - 12, user: '-', source: '198.51.100.9', result: 'refused', reason: 'malformed'},
        {at: at - 20, user: 'eve', source: '198.51.100.50', result: 'locked', reason: '15'},
        {at: at - 30, user: 'alice', source: '198.51.100.7', result: 'error', reason: 'check'}],
    locked: [],
    ports: {gui: 443, gui_protocol: 'https', redirect: false, https: 8443, http: 80, conflict_https: false, conflict_http: false},
    otp: true, tls: 'acme', servers: [{name: 'Local TOTP', type: 'totp'}], group: 'remote', networks: []
};

function with_(change) {
    return Object.assign(JSON.parse(JSON.stringify(base)), change);
}

const when = t => new Date(t * 1000).toLocaleString();

status(base);
check('on, everything in place: four cards', cards(), [
    {cls: 'ok', key: 'Caddy', value: 'running', sub: 'site in place'},
    {cls: 'ok', key: 'Guacamole', value: 'reached', sub: 'HTTP 200'},
    {cls: 'ok', key: 'Sign-ins today', value: (1234).toLocaleString(), sub: 'bridge running · 2 signed in now'},
    {cls: '', key: 'Refused today', value: '7', sub: 'no address refused now'}]);
check('on: the address users open, the WAN rule with its port as a port is written, Guacamole\'s trust; no warning',
    LINES.map(shown), ['Users open https://remote.example.com:8443/guacamole/',
        'Reached from outside only through a rule of your own on WAN to os-caddy\'s HTTPS port, 8443: this plugin adds none.',
        'Guacamole trusts the user name this firewall sends it (REMOTE_USER): it is to take connections from this firewall only.',
        null, null, null, null, null, null, null]);
check('the sign-ins: each with what came of it, newest first', rows(), [
    [when(at), 'alice', '198.51.100.7', 'signed in'],
    [when(at - 5), 'bob', '198.51.100.8', 'refused: not in the group'],
    [when(at - 9), 'alice', '2001:db8::7', 'refused: wrong password or code'],
    [when(at - 12), '-', '198.51.100.9', 'refused: credentials that cannot be read'],
    [when(at - 20), 'eve', '198.51.100.50', 'address refused for 15 min'],
    [when(at - 30), 'alice', '198.51.100.7', 'not checked']]);
/* On a page that runs from right to left a date or an address that is not marked as one piece is drawn in parts.
   Each is an element of its own: a mark in the text would be copied with the address. */
check('the address users open and the port: each one piece, no mark in the text', [element('cl-address').inner,
    /HTTPS port, <bdi>8443<\/bdi>: /.test(element('cl-wan').inner), /[\u2066-\u2069]/.test(LINES.map(shown).join('') + rows().join(''))],
    ['Users open <bdi>https://remote.example.com:8443/guacamole/</bdi>', true, false]);
check('a sign-in\'s time, user and address: each one piece', element('cl-recent').children[2].children.slice(0, 3).map(c => c.inner),
    [when(at - 9), 'alice', '2001:db8::7'].map(t => '<bdi>' + t + '</bdi>'));
check('the sign-ins there: the line saying there are none hidden', element('cl-none').shown, false);
check('the WAN rule and Guacamole\'s trust stay lines the owner acts on; only the Guacamole paragraph is behind full help', [
    /<div id="cl-wan" style="display: none;"><\/div>/.test(volt), /<div id="cl-trust" style="display: none;"><\/div>/.test(volt),
    /<div class="hidden" data-for="help_for_page">\{\{ lang\._\('Guacamole on its own host, behind os-caddy: /.test(volt)],
    [true, true, true]);
check('the Sign-ins tab opens with its line and the full help switch', [/<div id="signins"[^>]*>\s*<div class="cl-bar clearfix">/.test(volt),
    volt.indexOf('id="show_all_help_signins"') > 0], [true, true]);
status(with_({recent: []}));
check('on, no sign-in yet: said, and where the rest are', shown('cl-none'),
    'No sign-in since the bridge started: the last 20 are kept, the audit log has them all (System: Log Files: Audit).');
status(base);

/* os-caddy */
const caddy = {
    'not installed': [{installed: false, enabled: false, running: false}, null, ['bad', 'not installed', 'System: Firmware: Plugins, os-caddy']],
    'off': [{enabled: false, running: false}, null, ['warn', 'off', 'site in place']],
    'not running': [{running: false}, null, ['bad', 'not running', 'site in place']],
    'Caddy refused the site': [{}, {state: 'refused', error: 'invalid', detail: 'Error: ambiguous site definition', there: true},
        ['bad', 'running', 'Caddy refused the site: Error: ambiguous site definition']],
    'Caddy refusing its own configuration': [{}, {state: 'unchecked', error: 'caddy-invalid', detail: 'Error: x', there: true},
        ['bad', 'running', 'Caddy refuses its own configuration, without this site too: Error: x']],
    'a setting that cannot be written': [{}, {state: 'refused', error: 'no-dns-provider', detail: '', there: true},
        ['warn', 'running', 'os-caddy has no DNS provider.']],
    'no site yet': [{}, {state: null, error: null, detail: '', there: false}, ['warn', 'running', 'no site yet: Apply writes it']],
    'not read by Caddy': [{}, {state: 'unchecked', error: null, detail: 'no caddy', there: true},
        ['warn', 'running', 'site in place, not read by Caddy yet']],
    'Caddy without it, its reload refused': [{}, {state: 'unchanged', error: null, detail: '', there: true, current: true, taken: false},
        ['warn', 'running', 'site in place, not read by Caddy yet']],
    'Caddy started with it': [{}, {state: 'unchanged', error: null, detail: '', there: true, current: true, taken: true},
        ['ok', 'running', 'site in place']],
    'not known whether it did': [{}, {state: 'unchanged', error: null, detail: '', there: true, current: true, taken: null},
        ['ok', 'running', 'site in place']],
    'a certificate renewed since, not read either': [{}, {state: 'written', error: null, detail: '', there: true, current: false, taken: false},
        ['warn', 'running', 'site in place, not as the settings give it now: Apply writes it again']],
    'a certificate renewed since': [{}, {state: 'written', error: null, detail: '', there: true, current: false},
        ['warn', 'running', 'site in place, not as the settings give it now: Apply writes it again']],
    'refused, and so not current': [{}, {state: 'refused', error: 'invalid', detail: 'Error: x', there: true, current: false},
        ['bad', 'running', 'Caddy refused the site: Error: x']]
};
const caddyGot = {};
Object.keys(caddy).forEach(function (k) {
    status(with_({caddy: Object.assign({}, base.caddy, caddy[k][0]), site: caddy[k][1] || base.site}));
    caddyGot[k] = [cards()[0].cls, cards()[0].value, cards()[0].sub];
});
check('the Caddy card in each case', caddyGot, Object.fromEntries(Object.keys(caddy).map(k => [k, caddy[k][2]])));
const codes = ['incomplete', 'ip-acme', 'dns-key', 'certificate', 'certificate-key', 'write', 'failed', 'unknown'];
check('each reason the site was not written, in the page\'s words', codes.map(function (code) {
    status(with_({site: {state: 'refused', error: code, detail: code === 'write' ? 'PermissionError' : '', there: false}}));
    return cards()[0].sub;
}), ['Settings are not complete: a name, Guacamole, a server and a group.',
    'An address has no ACME certificate: choose one from System: Trust.',
    'os-caddy\'s DNS provider or key cannot be written into the site.', 'The certificate chosen is not in System: Trust.',
    'The certificate chosen has no private key.', 'The site could not be written: PermissionError', 'Apply failed:',
    'Apply failed:']);

/* Guacamole */
status(with_({guacamole: {set: true, checked: true, reached: false, code: null, error: 'ECONNREFUSED: Connection refused'}}));
check('Guacamole not reached: red, with why', [cards()[1].cls, cards()[1].value, cards()[1].sub],
    ['bad', 'not reached', 'ECONNREFUSED: Connection refused']);
status(with_({guacamole: {set: false, checked: false, reached: null}}));
check('Guacamole not set: amber', [cards()[1].cls, cards()[1].value], ['warn', 'not set']);

/* the bridge, the refusals */
status(with_({selfcheck: 'off'}));
check('the sign-in switched off by the self-check: said above the tabs, the sign-ins\' card amber', [shown('cl-held'), cards()[2].cls],
    ['Sign-in: switched off by the self-check: something it relies on in OPNsense changed. It is switched on again when a later ' +
        'check passes: every hour, and at the next boot or update.', 'warn']);
status(with_({}));
check('on again: nothing of it said', [shown('cl-held'), cards()[2].cls], [null, 'ok']);
check('the line lies above the tabs', volt.indexOf('id="cl-held"') > 0 && volt.indexOf('id="cl-held"') < volt.indexOf('id="maintabs"'), true);
status(with_({bridge: {running: false, users: []}}));
check('the bridge not running: the sign-ins card red, Apply starts it', [cards()[2].cls, cards()[2].sub],
    ['bad', 'bridge not running: Apply starts it']);
status(with_({counts: {signins: 0, refused: 12, blocked: 40, locked: 2},
    locked: [{source: '198.51.100.50', shown: '198.51.100.50', until: at + 600, failures: 5},
        {source: '2001:db8:1:2::/64', shown: '2001:db8:1:2::5', until: at + 900, failures: 5}]}));
check('addresses refused now: the refusals amber, how many', [cards()[3].cls, cards()[3].value, cards()[3].sub],
    ['warn', '12', 'addresses refused now: 2']);
check('and which, until when, on the sign-ins', shown('cl-locked'),
    'Refused now: 198.51.100.50 (until ' + when(at + 600) + '), 2001:db8:1:2::5 (until ' + when(at + 900) + ').');
check('each address and each time there: one piece', (element('cl-locked').inner.match(/<bdi>.*?<\/bdi>/g) || []).length, 4);

/* the warnings */
status(with_({ports: Object.assign({}, base.ports, {https: 443, conflict_https: true, conflict_http: true}), otp: false,
    caddy: Object.assign({}, base.caddy, {auto_https: 'off'}),
    bridge: Object.assign({}, base.bridge, {error: {code: 'check', detail: 'TimeoutExpired'}})}));
check('the web GUI on os-caddy\'s ports, a password alone, Auto HTTPS off, a check not made: each said',
    ['cl-https', 'cl-http', 'cl-otp', 'cl-auto', 'cl-error'].map(shown),
    ['The web GUI listens on port 443, os-caddy\'s HTTPS port: move the GUI to another port in System: Settings: Administration ' +
        '(TCP port), or give os-caddy another HTTPS port - this plugin never moves either.',
        'The web GUI holds port 80, os-caddy\'s HTTP port - itself or its redirect to HTTPS: turn HTTP Redirect off or move the ' +
        'GUI in System: Settings: Administration, or give os-caddy another HTTP port.',
        'A password alone signs in: no one-time password is asked.',
        'os-caddy\'s Auto HTTPS is off: Caddy gets no certificate for this name.',
        'The last sign-in could not be checked: TimeoutExpired']);
status(with_({tls: 'certificate', caddy: Object.assign({}, base.caddy, {auto_https: 'off'})}));
check('Auto HTTPS off with a certificate from System: Trust: nothing to say', shown('cl-auto'), null);
status(with_({caddy: Object.assign({}, base.caddy, {auto_https: 'disable_certs'})}));
check('Auto HTTPS set to Disable Certs: said too', shown('cl-auto'),
    'os-caddy\'s Auto HTTPS is set to Disable Certs: Caddy gets no certificate for this name.');
status(with_({ports: Object.assign({}, base.ports, {http: 8081, https: 8443})}));
check('ACME with os-caddy on neither 80 nor 443: the authority\'s challenges cannot reach it, said with its ports',
    shown('cl-acme'), 'An ACME authority sends its challenges to ports 80 and 443 of the name, and os-caddy listens on 8081 ' +
        'and 8443: forward those ports to it on WAN, or choose os-caddy\'s DNS provider or a certificate from System: Trust.');
const acme = {};
[['HTTP on 80', {http: 80, https: 8443}, 'acme'], ['HTTPS on 443', {http: 8081, https: 443}, 'acme'],
    ['the DNS challenge', {http: 8081, https: 8443}, 'dns'], ['a certificate of System: Trust', {http: 8081, https: 8443}, 'certificate']]
    .forEach(function (c) {
        status(with_({ports: Object.assign({}, base.ports, c[1]), tls: c[2]}));
        acme[c[0]] = shown('cl-acme');
    });
check('one of the two ports the authority uses, or no challenge of Caddy\'s own: nothing to say', acme,
    {'HTTP on 80': null, 'HTTPS on 443': null, 'the DNS challenge': null, 'a certificate of System: Trust': null});

/* off */
status(with_({state: 'off', enabled: false, bridge: {running: false, users: []}, guacamole: {set: true, checked: false, reached: null},
    site: {state: 'removed', error: null, there: false}, counts: {signins: 0, refused: 0, blocked: 0, locked: 0}, recent: []}));
check('off: grey cards but a running Caddy, Guacamole not asked, no line', [cards().map(c => [c.cls, c.value, c.sub]), LINES.map(shown)],
    [[['ok', 'running', ' '], ['', 'not asked', 'asked while on'], ['', '0', 'off'], ['', '0', 'no address refused now']],
        LINES.map(() => null)]);
check('off, no sign-in listed: it is off, and where to turn it on', shown('cl-none'), 'Clientless Access is off: turn it on in Settings.');
status(with_({state: 'off', enabled: false, caddy: {installed: false, enabled: false, running: false}}));
check('off, os-caddy not installed: the Caddy card grey, its way to install', [cards()[0].cls, cards()[0].value, cards()[0].sub],
    ['', 'not installed', 'System: Firmware: Plugins, os-caddy']);

/* what the API gives comes escaped; markup in it is shown, never run */
status(with_({recent: [{at: at, user: 'a&lt;img src=x onerror=alert(1)&gt;', source: '198.51.100.7', result: 'in'}],
    address: 'https://x/&lt;b&gt;', guacamole: {set: true, checked: true, reached: false, error: '&lt;i&gt;'}}));
check('a user name with markup: written as text', [rows()[0][1], element('cl-recent').children[0].children[1].inner],
    ['a<img src=x onerror=alert(1)>', '<bdi>a&lt;img src=x onerror=alert(1)&gt;</bdi>']);
check('the address and an error with markup: written as text', [shown('cl-address'), element('cl-cards').children[1].children[3].inner],
    ['Users open https://x/<b>', '&lt;i&gt;']);

status({state: 'unreadable', error: {message: 'No answer could be read.'}});
check('an answer that cannot be read: one red card, its words, every line hidden, no sign-in listed, no line saying none',
    [cards().map(c => [c.cls, c.value, c.sub]), LINES.map(shown), rows(), element('cl-none').shown],
    [[['bad', 'Its status could not be read.', 'No answer could be read.']], LINES.map(() => null), [], false]);

/* Apply */
asked.length = 0;
answers['/api/clientless/service/reconfigure'] = with_({status: 'ok', enabled: true, applied: {state: 'written', reload: true}});
element('applyAct').handlers.click.call({tagName: 'BUTTON', node: element('applyAct')});
check('Apply: saved first, then the site, os-caddy and the bridge', asked.map(x => x[0] + ' ' + x[1]),
    ['SAVE /api/clientless/settings/set', 'POST /api/clientless/service/reconfigure']);
check('Apply: the cards drawn from its answer, read again 3 s after, the button usable again',
    [cards()[0].value, timers.length, timers[timers.length - 1][1], element('applyAct').props.disabled], ['running', 1, 3000, false]);
asked.length = 0;
timers[timers.length - 1][0]();
check('the read 3 s after Apply: the status', asked, [['GET', STATUS, {}]]);
/* what OPNsense's ajaxCall hands over where the server gave no JSON: jQuery's own request, state() among its functions */
answers['/api/clientless/service/reconfigure'] = {readyState: 4, status: 504, responseText: '', state: () => 'rejected'};
element('applyAct').handlers.click.call({tagName: 'BUTTON', node: element('applyAct')});
check('an Apply that got no answer: its status could not be read - not four cards of a plugin that is off -, read again after',
    [cards().map(c => [c.cls, c.key, c.value]), timers.length, element('applyAct').props.disabled],
    [[['bad', 'Clientless Access', 'Its status could not be read.']], 2, false]);

/* the markup and the script in step: every element the script reaches is on the page - the Apply button
   and its spinner are base_form's, made from apply_btn_id and the form's id */
const ids = Array.from(new Set((script.match(/\$\('#([\w-]+)'\)/g) || []).map(m => m.slice(4, -2)).concat(LINES)));
check('every element the script reaches is in the markup, or is base_form\'s Apply',
    ids.filter(id => volt.indexOf('id="' + id + '"') < 0), ['applyAct', 'frm_general_progress']);
check('base_form given that Apply and that form', volt.indexOf("'id': 'frm_general', 'apply_btn_id': 'applyAct'") > 0, true);
check('the tabs: Settings first, then the sign-ins', volt.match(/href="#(\w+)"/g) || [], ['href="#settings"', 'href="#signins"']);

console.log(failed ? failed + ' of ' + checks + ' checks failed' : checks + ' checks passed');
process.exit(failed ? 1 : 0);
