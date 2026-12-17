"""Read-only protocol fixtures. Run python -m unittest discover -s tests."""
import base64
from copy import deepcopy
import json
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

    def test_share_link_and_scan_agree(self):
        node = node_import.parse_link('hy2://fixture-only@example.invalid:443?sni=host.invalid&mport=8000-9000&up=5&down=10')
        scan = fixture(extra={'Ports': '8000-9000', 'UpMbps': 5, 'DownMbps': 10})
        self.assertEqual(compile_demo(node)['streamSettings']['finalmask'],
                         compile_demo(scan, {})['streamSettings']['finalmask'])
        with self.assertRaises(ValueError):
            node_import.parse_link('hy2://example.invalid:443')


if __name__ == '__main__':
    unittest.main()
