"""Read-only protocol fixtures. Run python -m unittest discover -s tests."""
import base64
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import node_import
import outbound_adapter as adapter
import routes


PIN = ':'.join(['ab'] * 32)
KEY = base64.b64encode(bytes(range(32))).decode()
GUI = {'HysteriaItem': {'UpMbps': 100, 'DownMbps': 200, 'HopInterval': 15}}


def fixture(kind=7, extra=None, **changes):
    node = dict(IndexId='demo', Remarks='Demo', Subid='demo-group', ConfigType=kind,
                Address='example.invalid', Port=443, Password='fixture-only',
                StreamSecurity='tls', Sni='host.invalid', Network='',
                ProtoExtra=json.dumps(extra or {}), TransportExtra='{"RawHeaderType":"none"}')
    return {**node, **changes}


def compile_demo(node, gui=GUI):
    return routes.translate(node, 'exit', gui)


def catalog(data):
    with patch.object(routes, 'location', return_value={'selected': None}), \
            patch.object(routes, 'snapshot', return_value=data), \
            patch.object(routes, 'load_settings', return_value=routes.default_settings()):
        return {r['value']: r for r in routes.catalog()['routes']}


class ProtocolCompatibility(unittest.TestCase):
    def test_account_lines_keep_the_server_and_decode_once(self):
        import subscription_formats
        for parse in (node_import.parse_links, subscription_formats.parse):
            for link in ('proxy.example.test:8899:demo:test@123',
                         'proxy.example.test:8899:demo:test%40123',
                         'demo:test%40123@proxy.example.test:8899',
                         'http://demo:test%40123@proxy.example.test:8899'):
                node, = parse(link).values()
                remote = node['_outbound']['settings']
                self.assertEqual((remote['address'], remote['port']), ('proxy.example.test', 8899))
                self.assertTrue(remote['user'] == 'demo' and remote['pass'] == 'test@123')
            node, = parse('proxy.example.test:8899:demo:test%2540').values()
            self.assertTrue(node['_outbound']['settings']['pass'] == 'test%40')
            node, = parse('demo:123@proxy.example.test:8899').values()
            self.assertEqual((node['Address'], node['Port']), ('proxy.example.test', 8899))

    def test_ipv6_first_and_bom_in_pasted_or_encoded_lists(self):
        import subscription_formats
        def encoded(text):
            return base64.b64encode(text.encode('utf-8-sig')).decode()
        remote = 'http://proxy.example.test:8888#Demo'
        dual = '[2001:db8::1]:8080\n' + remote
        for parse in (node_import.parse_links, subscription_formats.parse):
            for text in (dual, '\ufeff' + dual, encoded(dual), json.dumps(dual.splitlines())):
                nodes = parse(text)
                self.assertEqual({(n['Address'], n['Port']) for n in nodes.values()},
                                 {('2001:db8::1', 8080), ('proxy.example.test', 8888)})
            for text in ('\ufeff' + remote, '\ufeff' + json.dumps([remote]), encoded(remote)):
                self.assertEqual(parse(text), parse(remote))
            for invalid in ('[not-json]', '[2001:db8::2]oops:8080', '[1, 2, 3]'):
                with self.assertRaises(ValueError):
                    parse(invalid)

    def test_boolean_options_are_explicit(self):
        import subscription_formats
        template = {'type':'http', 'server':'proxy.example.test', 'port':8899}
        for parse in (node_import.parse_links, subscription_formats.parse):
            for flag in ('tls', 'skip-cert-verify'):
                for negative in (False, 'false', 'False', 0, '0'):
                    self.assertEqual(parse(json.dumps({**template, flag:negative})),
                                     parse(json.dumps(template)))
                for invalid in ('sometimes', 3, ['false']):
                    with self.assertRaises(ValueError):
                        parse(json.dumps({**template, flag:invalid}))
            self.assertEqual(parse(json.dumps({**template, 'tls':'true'})),
                             parse(json.dumps({**template, 'tls':True})))

    def test_hy2_scan_uses_version_two_at_both_layers(self):
        node = fixture(extra={'SalamanderPass': 'demo-mask'}, AllowInsecure='true', CertSha=PIN)
        before = deepcopy(node)
        out = compile_demo(node)
        self.assertEqual(node, before)
        self.assertEqual(out['protocol'], 'hysteria')
        self.assertEqual(out['settings'], {'address': 'example.invalid', 'port': 443, 'version': 2})
        stream = out['streamSettings']
        self.assertEqual(stream['network'], 'hysteria')
        self.assertEqual(stream['hysteriaSettings'], {'version': 2, 'auth': 'fixture-only'})
        tls = stream['tlsSettings']
        self.assertNotIn('allowInsecure', tls)
        self.assertEqual(tls['pinnedPeerCertSha256'].replace(':', ''), 'ab' * 32)
        self.assertEqual(tls['serverName'], 'host.invalid')
        mask = stream['finalmask']
        self.assertEqual(mask['quicParams'], dict(congestion='brutal', brutalUp='100mbps', brutalDown='200mbps'))
        self.assertEqual(mask['udp'], [{'type': 'salamander', 'settings': {'password': 'demo-mask'}}])
        self.assertNotIn('demo-mask', repr(adapter.normalize_record(node)))

    def test_inactive_xdrive_editor_defaults(self):
        default = dict(XdriveService='s3', XdriveS3Region='auto', XdriveS3PathStyle=True)
        for kind in (1, 5, 7):
            baseline = fixture(kind, Password='00000000-0000-4000-8000-000000000001')
            for saved in [default, {'XdriveService': 'google-drive'}]:
                node = {**baseline, 'TransportExtra': json.dumps(saved)}
                self.assertEqual(compile_demo(node), compile_demo(baseline))
        for extra in [dict(default, XdriveS3Endpoint='example.invalid'),
                      dict(default, XdriveS3Region='custom'), {'XdriveService': 'local'}]:
            with self.assertRaises(ValueError):
                compile_demo(fixture(TransportExtra=extra))
        with self.assertRaises(ValueError):
            compile_demo(fixture(1, Network='xdrive', TransportExtra=default))

    def test_hopping_and_bandwidth(self):
        out = compile_demo(fixture(extra={'Ports': '5000:5005,6000', 'UpMbps': 0, 'DownMbps': 0}))
        mask = out['streamSettings']['finalmask']
        self.assertEqual(mask['quicParams'], {'congestion': 'bbr'})
        hop = mask['udp'][0]
        self.assertEqual(hop['type'], 'udphop')
        self.assertEqual(hop['settings']['remotePorts'], '5000-5005,6000')
        self.assertEqual(hop['settings']['interval'], '15')
        out = compile_demo(fixture(extra={'Ports': '5000-6000', 'HopInterval': '10', 'UpMbps': 5}), {})
        mask = out['streamSettings']['finalmask']
        self.assertEqual(mask['udp'][0]['settings']['interval'], '10')
        self.assertEqual(mask['quicParams'], {'congestion': 'brutal', 'brutalUp': '5mbps'})

    def test_hy2_does_not_weaken_tls_or_drop_active_options(self):
        for record in (fixture(Password=''), fixture(AllowInsecure=True), fixture(CertSha='incorrect'),
                       fixture(StreamSecurity='reality'), fixture(Network='grpc'), fixture(extra={'Ports': '9:7'}),
                       fixture(extra={'Ports': '1-70000'}), fixture(extra={'Ports': '1-2', 'HopInterval': 'x'}),
                       fixture(extra={'Hy2RealmUrl': 'fixture-only'}), fixture(extra={'UnknownOption': 'fixture-only'})):
            with self.subTest(keys=list(json.loads(record['ProtoExtra']))):
                with self.assertRaises(ValueError) as caught:
                    compile_demo(record)
                self.assertNotIn('fixture-only', str(caught.exception))

    def test_wireguard_ipv6_userspace(self):
        node = fixture(9, {'WgPublicKey': KEY, 'WgInterfaceAddress': '10.0.0.2/32,fd00::2/128',
                           'WgReserved': '1, 2, 3', 'WgDns': '1.1.1.1', 'WgMtu': 1420},
                       Address='::1', Password=KEY, Sni='', StreamSecurity='')
        out = compile_demo(node)
        self.assertEqual(out['protocol'], 'wireguard')
        settings = out['settings']
        self.assertTrue(settings['noKernelTun'])
        self.assertEqual(settings['peers'][0]['endpoint'], '[::1]:443')
        self.assertEqual(settings['address'], ['10.0.0.2/32', 'fd00::2/128'])
        self.assertEqual(settings['remoteDNS'], ['1.1.1.1'])
        self.assertEqual(settings['reserved'], [1, 2, 3])
        for extra in ({'WgPublicKey': 'invalid'}, {'WgPublicKey': KEY, 'WgReserved': '1,2'},
                      {'WgPublicKey': KEY, 'WgInterfaceAddress': 'not-a-cidr'}):
            with self.assertRaises(ValueError):
                compile_demo({**node, 'ProtoExtra': json.dumps(extra)})

    def test_masque_tls_path_and_headers(self):
        node = fixture(14, {'MasquePath': '/tunnel', 'MasqueHeaders': 'X-Test: example'}, Username='demo')
        out = compile_demo(node)
        self.assertEqual(out['protocol'], 'masque')
        stream = out['streamSettings']
        self.assertEqual(stream['network'], 'masque')
        self.assertEqual(stream['masqueSettings']['path'], '/tunnel')
        headers = stream['masqueSettings']['headers']
        self.assertEqual(headers['X-Test'], 'example')
        self.assertEqual(headers['Authorization'], 'Basic ZGVtbzpmaXh0dXJlLW9ubHk=')
        with self.assertRaises(ValueError):
            compile_demo(fixture(14, {'MasqueHeaders': 'broken'}))

    def test_no_guessing_when_predecessors_collide(self):
        nodes = {'demo': fixture(), 'a': fixture(IndexId='a', Subid='g', Remarks='Same'),
                 'b': fixture(IndexId='b', Subid='g', Remarks='Same', Port=8443)}
        groups = {'demo-group': {'Remarks': 'Group', 'PrevProfile': 'Same', 'NextProfile': ''}}
        data = GUI, nodes, groups
        items = catalog(data)
        item = items['node:demo']
        self.assertEqual(item['reasonCode'], 'NATIVE_PREDECESSOR_AMBIGUOUS')
        self.assertTrue(item['override_supported'] and item['chain_supported'])
        self.assertNotIn('fixture-only', json.dumps(items))
        self.assertNotIn('example.invalid', json.dumps(items))
        with self.assertRaises(ValueError):
            routes.build_choice('node:demo', data)
        self.assertEqual(routes.build_choice('node:demo', data, 'none')[1]['chain_values'], ['node:demo'])
        self.assertEqual(routes.build_choice('node:demo', data, 'node:b')[1]['chain_values'], ['node:b', 'node:demo'])
        nodes['demo']['Password'] = ''
        item = catalog(data)['node:demo']
        self.assertFalse(item['override_supported'] or item['chain_supported'])
        self.assertNotEqual(item['reasonCode'], 'NATIVE_PREDECESSOR_AMBIGUOUS')

    def test_unavailable_group_or_protocol_does_not_fall_back(self):
        for kind in (2, 8, 11, 12, 13, 101, 102, 999):
            item = catalog((GUI, {'demo': fixture(kind)}, {}))['node:demo']
            self.assertFalse(item['supported'] or item['override_supported'] or item['chain_supported'])
            self.assertTrue(item['reasonCode'].startswith('NATIVE_'))

    def test_bad_follow_port_is_unavailable_at_scan(self):
        for inbound in ([{}], [None], [{'LocalPort': True}], [{'LocalPort': 0}], [{'LocalPort': 'oops'}]):
            data = ({'Inbound': inbound}, {'demo': fixture()}, {})
            self.assertFalse(catalog(data)['follow']['supported'])
            self.assertTrue(catalog(data)['node:demo']['supported'])
            with self.assertRaises(ValueError):
                routes.build_choice('follow', data)

    def test_hy2_clash_links_and_direct_json_agree(self):
        import proxy_import_formats as formats
        import subscription_formats
        data = {'name': 'Example', 'type': 'hy2', 'server': '2001:db8::1', 'port': 443,
                'ports': '443,8000-9000', 'hop-interval': 10, 'up': '5 Mbps', 'down': 10,
                'password': 'fixture:only', 'sni': 'host.invalid', 'obfs': 'gecko',
                'obfs-password': 'fixture-mask', 'obfs-min-packet-size': 500,
                'obfs-max-packet-size': 1100, 'fingerprint': PIN, 'alpn': ['h3']}
        records = subscription_formats.parse(json.dumps({'proxies': [data]}))
        item = formats.parse_object(data)
        self.assertEqual(records, {item['IndexId']: item})
        link = node_import.parse_link('hysteria2://fixture%3Aonly@[2001:db8::1]:443,8000-9000'
            '?hopInterval=10&up=5&down=10&sni=host.invalid&obfs=gecko&obfs-password=fixture-mask'
            '&minPacketSize=500&maxPacketSize=1100&pinSHA256=' + PIN + '&alpn=h3#Example')
        self.assertEqual(item, link)
        for fields in ({'hop-interval': 4}, {'up': '40 MB/s'}, {'fingerprint': 'bad'},
                       {'ports': '99999'}, {'skip-cert-verify': True}, {'obfs': 'invalid'}):
            with self.assertRaises(ValueError):
                formats.parse_object({**data, **fields})

    def test_invalid_hop_and_pin(self):
        for query in ('mport=5000-5002&hopInterval=4', 'mport=1-10&hopInterval=1-10',
                      'insecure=1', 'insecure=1&pinSHA256=ab', 'pinSHA256=' + 'ab:' * 32):
            with self.assertRaises(ValueError):
                node_import.parse_link('hy2://placeholder@example.invalid:443?' + query)

    def test_mkcp_scan_and_share_links(self):
        ident = '11111111-1111-4111-8111-111111111111'
        data = {'add': 'example.invalid', 'id': ident, 'port': 443, 'net': 'kcp',
                'type': 'wechat-video', 'path': 'seed-demo', 'tls': 'tls'}
        encoded = base64.b64encode(json.dumps(data).encode()).decode()
        options = '?type=mkcp&security=tls&headerType=wechat-video&seed=seed-demo'
        local = fixture(1, Network='kcp', Password=ident, TransportExtra=json.dumps(
            {'KcpHeaderType': 'wechat-video', 'KcpSeed': 'seed-demo'}))
        for item in [local, node_import.parse_link('vmess://' + encoded),
                     node_import.parse_link('vless://' + ident + '@example.invalid:443' + options),
                     node_import.parse_link('trojan://demo@example.invalid:443' + options)]:
            stream = compile_demo(item)['streamSettings']
            self.assertEqual(stream['network'], 'kcp')
            self.assertEqual(stream['finalmask']['udp'], [
                {'type': 'mkcp-legacy', 'settings': {'value': 'seed-demo'}},
                {'type': 'mkcp-legacy', 'settings': {'header': 'wechat'}}])
        self.assertEqual(compile_demo(local, {'KcpItem': {'Mtu': 1280}})['streamSettings']['kcpSettings']['mtu'], 1280)
        for extra in [{'KcpMtu': -1}, {'KcpHeaderType': 'unknown'}, {'WsPath': '/incorrect'}]:
            with self.assertRaises(ValueError):
                compile_demo({**local, 'TransportExtra': json.dumps(extra)})
        with self.assertRaises(ValueError):
            node_import.parse_link('vless://' + ident + '@example.invalid:443?type=ws&seed=wrong')

    def test_v2rayn_outbound_uses_live_json_without_copying(self):
        filename = '11111111-1111-4111-8111-111111111111.json'
        custom = {'tag': '{{tag}}', 'protocol': 'trojan',
                  'settings': {'address': 'example.invalid', 'password': 'fixture-only', 'port': 443},
                  'streamSettings': {'security': 'tls'}}
        with TemporaryDirectory() as td, patch.object(routes.library_store, 'read', return_value={'nodes': {}, 'groups': {}}):
            cfg = Path(td) / 'guiConfigs'
            cfg.mkdir()
            (cfg / 'guiNConfig.json').write_text('{}', encoding='utf8')
            db = sqlite3.connect(cfg / 'guiNDB.db')
            try:
                db.execute('CREATE TABLE ProfileItem (IndexId TEXT, ConfigType INT, Remarks TEXT, Subid TEXT, CoreType INT, Address TEXT)')
                db.execute('CREATE TABLE SubItem (Id TEXT, Remarks TEXT)')
                db.executemany('INSERT INTO ProfileItem VALUES (?,13,?,0,?,?)',
                               [('demo', 'Demo', 2, filename), ('wrong', 'Sing-box', 3, filename),
                                ('path', 'Relative', 2, '../' + filename)])
                db.commit()
            finally:
                db.close()
            (cfg / filename).write_text(json.dumps(custom), encoding='utf-8-sig')
            (Path(td) / filename).write_text(json.dumps(custom), encoding='utf8')
            data = routes.snapshot(Path(td))
            entries = catalog(data)
            self.assertTrue(entries['node:demo']['supported'])
            self.assertEqual(entries['node:demo']['protocol'], 'trojan')
            self.assertEqual(entries['node:demo']['source'], 'v2rayn')
            for ident in ('wrong', 'path'):
                self.assertFalse(entries['node:' + ident]['supported'])
            for private in ('fixture-only', 'example.invalid', filename):
                self.assertNotIn(private, json.dumps(entries))
            self.assertEqual(routes.build_choice('node:demo', data)[0]['outbounds'],
                             [compile_demo(node_import.parse_links(json.dumps(custom)).popitem()[1])])
            custom['settings']['port'] = 8443
            (cfg / filename).write_text(json.dumps(custom), encoding='utf8')
            changed = routes.build_choice('node:demo', routes.snapshot(Path(td)))[0]['outbounds'][0]
            self.assertEqual(changed['settings']['port'], 8443)
            self.assertEqual(changed['tag'], 'exit')
            for bad in ['{', '[' + json.dumps(custom) + ']', '{"outbounds":[]}',
                        '{"tag":1,' + json.dumps(custom)[1:], ' ' * 262145 + json.dumps(custom),
                        json.dumps({**custom, 'streamSettings': {'security': 'tls', 'tlsSettings': {'allowInsecure': True}}}),
                        json.dumps({**custom, 'streamSettings': {'sockopt': {'dialerProxy': 'wrong'}}}),
                        json.dumps({**custom, 'streamSettings': {'security': 'tls', 'tlsSettings': {'serverName': '{{detour}}'}}}),
                        json.dumps({'protocol': 'vless', 'settings': {'address': 'example.invalid', 'port': 443, 'encryption': 'none'}})]:
                (cfg / filename).write_text(bad, encoding='utf8')
                self.assertFalse(catalog(routes.snapshot(Path(td)))['node:demo']['supported'])

    def test_share_link_and_scan_agree(self):
        node = node_import.parse_link('hy2://fixture-only@example.invalid:443?sni=host.invalid&mport=8000-9000&up=5&down=10')
        scan = fixture(extra={'Ports': '8000-9000', 'UpMbps': 5, 'DownMbps': 10})
        self.assertEqual(compile_demo(node)['streamSettings']['finalmask'],
                         compile_demo(scan, {})['streamSettings']['finalmask'])
        with self.assertRaises(ValueError):
            node_import.parse_link('hy2://example.invalid:443')


if __name__ == '__main__':
    unittest.main()
