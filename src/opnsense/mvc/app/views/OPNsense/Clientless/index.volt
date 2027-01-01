{#
 # SPDX-License-Identifier: BSD-2-Clause
 # Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 # Origin: os-clientless (https://github.com/AbdelmonemAwad/os-clientless). These lines bind every
 # copy of this file and every work made from it or from any part of it, whole or in excerpt: a
 # port, a translation into any human or programming language, a rewording, a restructuring or a
 # rewrite, and anything an automated system - a machine-learning model, a code or text generator -
 # produces with this file or any part of it as its input. Each such work keeps these lines and the
 # BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 # rewording these lines, or presenting such a work without them, infringes the author's copyright.
 #
 # VPN: Clientless Access (XGS: Clientless Access when os-xgs-npu is installed) - the members of one group
 # signed in to Guacamole, on its own host, by this firewall's own authentication servers, behind
 # os-caddy: four cards, the lines under them, the sign-ins, and Settings.
 #}

<style>
    /* KIT-CSS-BEGIN */
    .xgs-cards { display: flex; flex-wrap: wrap; gap: 12px; padding: 15px; }
    .xgs-cards.xgs-top { padding: 0 0 15px; }
    .xgs-card { flex: 1 1 200px; min-width: 190px; border: 1px solid rgba(128, 128, 128, 0.25);
                border-inline-start: 4px solid #9e9e9e; border-radius: 3px; padding: 10px 14px;
                background-color: rgba(128, 128, 128, 0.04); }
    .xgs-card.ok { border-inline-start-color: #5cb85c; }
    .xgs-card.warn { border-inline-start-color: #f0ad4e; }
    .xgs-card.bad { border-inline-start-color: #d9534f; }
    .xgs-card .k { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; opacity: 0.6; }
    .xgs-card .v { font-size: 19px; font-weight: 600; line-height: 1.3; margin: 2px 0; }
    .xgs-card .s { font-size: 12px; opacity: 0.7; }
    .xgs-card .fa { opacity: 0.35; float: inline-end; font-size: 18px; margin-top: 2px; }
    .xgs-head { padding-top: 5px; padding-bottom: 5px; font-size: 16px; }
    /* KIT-CSS-END */
    .cl-lines { padding: 0 0 10px; }
    .cl-lines > div { margin-top: 2px; }
    .cl-recent td { overflow-wrap: anywhere; }
    /* a phone is too narrow for four columns: who and from where above, what came of it and when below */
    @media (max-width: 767px) {
        .table.cl-recent > thead { display: none; }
        .table.cl-recent > tbody > tr { display: grid; grid-template-columns: 1fr auto; column-gap: 15px; padding: 7px 15px; }
        .table.cl-recent > tbody > tr > td { display: block; padding: 1px 0; border: 0; background: none; }
        .table.cl-recent > tbody > tr > td:nth-child(2) { order: 1; font-weight: 600; }
        .table.cl-recent > tbody > tr > td:nth-child(3) { order: 2; text-align: end; }
        .table.cl-recent > tbody > tr > td:nth-child(4) { order: 3; }
        .table.cl-recent > tbody > tr > td:nth-child(1) { order: 4; text-align: end; }
    }
    /* the tab's one line of context; the full help switch at the end of the line */
    .cl-bar { padding: 10px 15px; }
    .cl-bar .pull-right > * { margin-inline-start: 6px; }
</style>

<script>
    $(document).ready(function () {
        /* KIT-JS-BEGIN */
        /* A string as OPNsense's API and Volt's lang._() hand it over - escaped - made plain for .text(). */
        function plain(value) {
            return $('<textarea/>').html(value === null || value === undefined ? '' : String(value)).text();
        }

        /* One card: cls '' (grey, no judgement), 'ok', 'warn' or 'bad'; icon a Font Awesome name. */
        function card(cls, icon, key, value, sub) {
            return $('<div class="xgs-card"/>').addClass(cls)
                .append($('<i class="fa"/>').addClass(icon))
                .append($('<div class="k"/>').text(plain(key)))
                .append($('<div class="v"/>').text(plain(value)))
                .append($('<div class="s"/>').text(plain(sub || ' ')));
        }

        /* Until the first reading: the same cards, their keys, and an ellipsis for every value. */
        function cards_wait(target, keys) {
            $(target).empty();
            $.each(keys, function (i, key) {
                $(target).append(card('', 'fa-ellipsis-h', key, '…', ''));
            });
        }

        /* The selected tab kept in the address, as on OPNsense's own tabbed pages. */
        function keep_tab() {
            if (window.location.hash !== '') {
                $('a[href="' + window.location.hash + '"]').tab('show');
            }
            $('.nav-tabs a').on('shown.bs.tab', function (e) {
                history.pushState(null, null, e.target.hash);
            });
        }
        /* KIT-JS-END */

        /* a part the self-check has switched off (selfcheck.py), or whose switch is not done yet: said above the tabs,
           whichever is open */
        function say_held(target, part, how) {
            $(target).text(!how ? '' : plain(part) + ': ' + plain(how === 'late' ?
                "{{ lang._('not yet switched off, or on again, by the self-check: something it relies on in OPNsense changed. It is tried every hour, and at the next boot or update; until then it may be as it was.') }}" :
                "{{ lang._('switched off by the self-check: something it relies on in OPNsense changed. It is switched on again when a later check passes: every hour, and at the next boot or update.') }}")).toggle(!!how);
        }

        /* why the site is not in place: caddysite.py's code, in the page's language; the program's words after it */
        const refusals = {
            'invalid': "{{ lang._('Caddy refused the site:') }}",
            'caddy-invalid': "{{ lang._('Caddy refuses its own configuration, without this site too:') }}",
            'incomplete': "{{ lang._('Settings are not complete: a name, Guacamole, a server and a group.') }}",
            'ip-acme': "{{ lang._('An address has no ACME certificate: choose one from System: Trust.') }}",
            'no-dns-provider': "{{ lang._('os-caddy has no DNS provider.') }}",
            'dns-key': "{{ lang._('os-caddy\'s DNS provider or key cannot be written into the site.') }}",
            'certificate': "{{ lang._('The certificate chosen is not in System: Trust.') }}",
            'certificate-key': "{{ lang._('The certificate chosen has no private key.') }}",
            'write': "{{ lang._('The site could not be written:') }}",
            'failed': "{{ lang._('Apply failed:') }}"
        };

        /* why a sign-in was refused: bridge.py's and authcheck.php's reason */
        const reasons = {
            'password': "{{ lang._('refused: wrong password or code') }}",
            'group': "{{ lang._('refused: not in the group') }}",
            'malformed': "{{ lang._('refused: credentials that cannot be read') }}",
            'input': "{{ lang._('refused: credentials that cannot be read') }}"
        };

        function count(n) {
            return n === null || n === undefined || n === '' ? '-' : Number(n).toLocaleString();
        }

        /* a port, a status code: a number as it is written, never with a thousands separator */
        function number(n) {
            return n === null || n === undefined || n === '' ? '-' : String(n);
        }

        /* a date, an address or a port is one piece: in a line that runs from right to left it keeps its own order */
        function whole(text) {
            return '\u2068' + text + '\u2069';
        }

        /* text with such pieces in it: each in an element of its own, so that none is copied with a mark */
        function put($where, text) {
            return $where.html($('<span/>').text(text).html().replace(/\u2068/g, '<bdi>').replace(/\u2069/g, '</bdi>'));
        }

        function when(ts) {
            return ts ? whole(new Date(ts * 1000).toLocaleString()) : '-';
        }

        /* the quiet lines under the cards, each shown only when it has something to say */
        const LINES = ['#cl-address', '#cl-wan', '#cl-trust', '#cl-https', '#cl-http', '#cl-otp', '#cl-acme', '#cl-auto', '#cl-error',
            '#cl-locked'];

        function line(id, text) {
            const $line = $(id);
            if (!text) {
                $line.hide().text('');
                return;
            }
            put($line, text).show();
        }

        /* the site as the last Apply left it: [class, words] */
        function site_state(d) {
            const s = d.site || {};
            if (s.state === 'refused' || (s.error && s.state === 'unchecked')) {
                return [s.error === 'caddy-invalid' || s.error === 'invalid' ? 'bad' : 'warn',
                    plain(refusals[s.error] || "{{ lang._('Apply failed:') }}") + (s.detail ? ' ' + plain(s.detail) : '')];
            }
            if (!s.there) {
                return ['warn', plain("{{ lang._('no site yet: Apply writes it') }}")];
            }
            /* what it copies changed since - a certificate renewed in System: Trust, os-caddy's DNS key - and
               os-caddy has not started or reloaded since, which would have written it again */
            if (s.current === false) {
                return ['warn', plain("{{ lang._('site in place, not as the settings give it now: Apply writes it again') }}")];
            }
            /* Caddy could not be asked about it, or has started no configuration since it was written: it refused
               the reload - a port the site needs held by another program - and goes on with what it had */
            if (s.state === 'unchecked' || s.taken === false) {
                return ['warn', plain("{{ lang._('site in place, not read by Caddy yet') }}")];
            }
            return ['ok', plain("{{ lang._('site in place') }}")];
        }

        function draw(d) {
            const $cards = $('#cl-cards').empty();
            say_held('#cl-held', "{{ lang._('Sign-in') }}", d && d.selfcheck);
            /* a call that failed hands over the request itself, whose state is a function */
            if (!d || typeof d.state !== 'string' || !d.state || d.state === 'unreadable') {
                $cards.append(card('bad', 'fa-desktop', "{{ lang._('Clientless Access') }}", "{{ lang._('Its status could not be read.') }}",
                    d && d.error ? d.error.message : ''));
                $.each(LINES, function (i, id) {
                    line(id, '');
                });
                $('#cl-recent').empty();
                $('#cl-none').hide();
                return;
            }
            const on = !!d.enabled;
            const c = d.counts || {};
            const caddy = d.caddy || {};
            const bridge = d.bridge || {};
            const guac = d.guacamole || {};

            /* os-caddy: installed, on, running - and the site in it */
            let cc, cv, cs;
            if (!caddy.installed) {
                [cc, cv, cs] = [on ? 'bad' : '', "{{ lang._('not installed') }}", "{{ lang._('System: Firmware: Plugins, os-caddy') }}"];
            } else if (!caddy.enabled) {
                [cc, cv, cs] = [on ? 'warn' : '', "{{ lang._('off') }}", "{{ lang._('Services: Caddy: General Settings') }}"];
            } else if (!caddy.running) {
                [cc, cv, cs] = [on ? 'bad' : '', "{{ lang._('not running') }}", "{{ lang._('System: Services') }}"];
            } else {
                [cc, cv, cs] = ['ok', "{{ lang._('running') }}", ''];
            }
            if (on && caddy.installed) {
                const st = site_state(d);
                cc = cc === 'ok' || (cc === 'warn' && st[0] === 'bad') ? st[0] : cc;
                cs = st[1];
            }
            $cards.append(card(cc, 'fa-globe', "{{ lang._('Caddy') }}", cv, cs));

            /* Guacamole, asked from this firewall while on */
            if (!on) {
                $cards.append(card('', 'fa-desktop', "{{ lang._('Guacamole') }}", "{{ lang._('not asked') }}", "{{ lang._('asked while on') }}"));
            } else if (!guac.set) {
                $cards.append(card('warn', 'fa-desktop', "{{ lang._('Guacamole') }}", "{{ lang._('not set') }}", ''));
            } else if (guac.reached) {
                $cards.append(card('ok', 'fa-desktop', "{{ lang._('Guacamole') }}", "{{ lang._('reached') }}",
                    plain("{{ lang._('HTTP %s') }}").replace('%s', number(guac.code))));
            } else {
                $cards.append(card('bad', 'fa-desktop', "{{ lang._('Guacamole') }}", "{{ lang._('not reached') }}", guac.error || ''));
            }

            /* today's sign-ins, and the bridge that makes them */
            let bs = "{{ lang._('off') }}";
            if (on) {
                bs = bridge.running ? plain("{{ lang._('bridge running · %s signed in now') }}").replace('%s', count((bridge.users || []).length))
                    : plain("{{ lang._('bridge not running: Apply starts it') }}");
            }
            $cards.append(card(on ? (!bridge.running ? 'bad' : (d.selfcheck ? 'warn' : 'ok')) : '', 'fa-right-to-bracket', "{{ lang._('Sign-ins today') }}",
                count(c.signins), bs));

            /* today's refusals, and the addresses refused now */
            $cards.append(card(c.locked ? 'warn' : '', 'fa-ban', "{{ lang._('Refused today') }}", count(c.refused),
                c.locked ? plain("{{ lang._('addresses refused now: %s') }}").replace('%s', count(c.locked))
                    : "{{ lang._('no address refused now') }}"));

            const p = d.ports || {};
            line('#cl-address', on && d.address ? plain("{{ lang._('Users open %s') }}").replace('%s', whole(plain(d.address))) : '');
            line('#cl-wan', on ? plain("{{ lang._('Reached from outside only through a rule of your own on WAN to os-caddy\'s HTTPS port, %s: this plugin adds none.') }}").replace('%s', whole(number(p.https))) : '');
            line('#cl-trust', on ? plain("{{ lang._('Guacamole trusts the user name this firewall sends it (REMOTE_USER): it is to take connections from this firewall only.') }}") : '');
            line('#cl-https', on && p.conflict_https ? plain("{{ lang._('The web GUI listens on port %s, os-caddy\'s HTTPS port: move the GUI to another port in System: Settings: Administration (TCP port), or give os-caddy another HTTPS port - this plugin never moves either.') }}").replace('%s', whole(number(p.https))) : '');
            line('#cl-http', on && p.conflict_http ? plain("{{ lang._('The web GUI holds port %s, os-caddy\'s HTTP port - itself or its redirect to HTTPS: turn HTTP Redirect off or move the GUI in System: Settings: Administration, or give os-caddy another HTTP port.') }}").replace('%s', whole(number(p.http))) : '');
            line('#cl-otp', on && !d.otp ? plain("{{ lang._('A password alone signs in: no one-time password is asked.') }}") : '');
            /* an ACME authority sends its challenges to ports 80 and 443 of the name (RFC 8555 8.3, RFC 8737 3):
               with os-caddy on neither, Caddy's own challenges cannot be answered */
            line('#cl-acme', on && caddy.installed && d.tls === 'acme' && p.http !== 80 && p.https !== 443 ?
                plain("{{ lang._('An ACME authority sends its challenges to ports 80 and 443 of the name, and os-caddy listens on %s and %s: forward those ports to it on WAN, or choose os-caddy\'s DNS provider or a certificate from System: Trust.') }}")
                    .replace('%s', whole(number(p.http))).replace('%s', whole(number(p.https))) : '');
            let auto = '';
            if (on && caddy.installed && d.tls !== 'certificate') {
                if (caddy.auto_https === 'off') {
                    auto = plain("{{ lang._('os-caddy\'s Auto HTTPS is off: Caddy gets no certificate for this name.') }}");
                } else if (caddy.auto_https === 'disable_certs') {
                    auto = plain("{{ lang._('os-caddy\'s Auto HTTPS is set to Disable Certs: Caddy gets no certificate for this name.') }}");
                }
            }
            line('#cl-auto', auto);
            line('#cl-error', on && bridge.error ? plain("{{ lang._('The last sign-in could not be checked:') }}") + ' ' + whole(plain(bridge.error.detail)) : '');

            /* the last events, newest first */
            const $rows = $('#cl-recent').empty();
            $.each(d.recent || [], function (i, e) {
                let what = "{{ lang._('signed in') }}";
                if (e.result === 'refused') {
                    what = reasons[e.reason] || "{{ lang._('refused') }}";
                } else if (e.result === 'locked') {
                    what = plain("{{ lang._('address refused for %s min') }}").replace('%s', number(e.reason));
                } else if (e.result === 'error') {
                    what = "{{ lang._('not checked') }}";
                }
                $rows.append($('<tr/>')
                    .append(put($('<td/>'), when(e.at)))
                    .append(put($('<td/>'), whole(plain(e.user))))
                    .append(put($('<td/>'), whole(plain(e.source))))
                    .append($('<td/>').text(plain(what))));
            });
            /* none listed: why - off first - and where the rest are */
            $('#cl-none').text(plain(on ? "{{ lang._('No sign-in since the bridge started: the last 20 are kept, the audit log has them all (System: Log Files: Audit).') }}" :
                "{{ lang._('Clientless Access is off: turn it on in Settings.') }}")).toggle(!(d.recent || []).length);
            line('#cl-locked', (d.locked || []).length ? plain("{{ lang._('Refused now:') }}") + ' ' + $.map(d.locked, function (x) {
                return whole(plain(x.shown || x.source)) + ' (' + plain("{{ lang._('until %s') }}").replace('%s', when(x.until)) + ')';
            }).join(', ') + '.' : '');
        }

        function refresh() {
            ajaxGet('/api/clientless/service/status', {}, function (data) {
                draw(data);
            });
        }

        $('#refreshAct').click(function () {
            refresh();
        });

        /* Settings' Apply: saved, then the site, os-caddy's reload and the bridge; read again a moment after */
        mapDataToFormUI({'frm_general': '/api/clientless/settings/get'}).done(function () {
            formatTokenizersUI();
            $('.selectpicker').selectpicker('refresh');
        });
        $('#applyAct').click(function () {
            const $button = $(this).prop('disabled', true);
            $('#frm_general_progress').addClass('fa fa-spinner fa-pulse');
            const done = function () {
                $('#frm_general_progress').removeClass('fa fa-spinner fa-pulse');
                $button.prop('disabled', false);
            };
            saveFormToEndpoint('/api/clientless/settings/set', 'frm_general', function () {
                ajaxCall('/api/clientless/service/reconfigure', {}, function (data) {
                    done();
                    draw(data);
                    setTimeout(refresh, 3000);
                });
            }, false, done);
        });

        cards_wait('#cl-cards', ["{{ lang._('Caddy') }}", "{{ lang._('Guacamole') }}", "{{ lang._('Sign-ins today') }}",
            "{{ lang._('Refused today') }}"]);
        refresh();
        keep_tab();
    });
</script>

<div class="xgs-cards xgs-top" id="cl-cards"></div>
<div class="text-muted clearfix cl-lines">
    <button id="refreshAct" class="btn btn-default btn-xs pull-right" type="button" title="{{ lang._('Refresh') }}"><i class="fa fa-fw fa-refresh"></i></button>
    {# the explanation: shown with full help; the WAN rule and Guacamole's trust stay lines, the owner acts on them #}
    <div class="hidden" data-for="help_for_page">{{ lang._('Guacamole on its own host, behind os-caddy: each request is let through only once this firewall\'s own servers have signed its user in - a member of the group, with a one-time password where one is required.') }}</div>
    <div id="cl-address" style="display: none;"></div>
    <div id="cl-wan" style="display: none;"></div>
    <div id="cl-trust" style="display: none;"></div>
    <div id="cl-https" class="text-warning" style="display: none;"></div>
    <div id="cl-http" class="text-warning" style="display: none;"></div>
    <div id="cl-otp" class="text-warning" style="display: none;"></div>
    <div id="cl-acme" class="text-warning" style="display: none;"></div>
    <div id="cl-auto" class="text-warning" style="display: none;"></div>
    <div id="cl-error" class="text-warning" style="display: none;"></div>
</div>

<div id="cl-held" class="alert alert-warning" role="alert" style="display: none; margin: 0 0 10px;"></div>
<ul class="nav nav-tabs" data-tabs="tabs" id="maintabs">
    <li class="active"><a data-toggle="tab" href="#settings">{{ lang._('Settings') }}</a></li>
    <li><a data-toggle="tab" href="#signins">{{ lang._('Sign-ins') }}</a></li>
</ul>

<div class="tab-content content-box">
    <div id="settings" class="tab-pane active">
        {{ partial("layout_partials/base_form", ['fields': generalForm, 'id': 'frm_general', 'apply_btn_id': 'applyAct']) }}
    </div>
    <div id="signins" class="tab-pane">
        <div class="cl-bar clearfix">
            <span class="pull-right">
                <span><i class="fa fa-info-circle fa-sm fa-fw text-primary"></i> <small>{{ lang._('full help') }}</small> <a href="#"><i class="fa fa-toggle-off fa-fw text-danger" id="show_all_help_signins"></i></a></span>
            </span>
            <span class="text-muted">{{ lang._('The last sign-ins through this firewall, newest first.') }}</span>
        </div>
        <div id="cl-locked" class="text-warning" style="display: none; padding: 10px 15px 0;"></div>
        <table class="table table-striped table-condensed cl-recent">
            <thead>
                <tr>
                    <th>{{ lang._('Time') }}</th>
                    <th>{{ lang._('User') }}</th>
                    <th>{{ lang._('Address') }}</th>
                    <th>{{ lang._('Result') }}</th>
                </tr>
            </thead>
            <tbody id="cl-recent"></tbody>
        </table>
        <div id="cl-none" class="text-muted" style="display: none; padding: 0 15px 15px;"></div>
    </div>
</div>

{{ partial("OPNsense/Clientless/credit") }}
