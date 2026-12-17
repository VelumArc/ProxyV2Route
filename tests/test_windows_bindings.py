"""Synthetic Windows-only integration tests. No registry edits or external traffic."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

import local_ports
import windows_state

if os.name == 'nt':
    import backend
    import routes
    import upgrade_install

CORE = Path(__file__).resolve().parents[1] / 'cores/xray/xray.exe'


class StateWrites(unittest.TestCase):
    def test_transient_sharing_violation_is_bounded(self):
        denied = PermissionError()
        denied.winerror = 32
        with patch('windows_state.time.sleep'), patch('windows_state.os.replace',
                side_effect=[denied, None]) as rename:
            windows_state.replace_state('candidate', 'destination')
            self.assertEqual(rename.call_count, 2)
        with patch('windows_state.time.sleep'), patch('windows_state.os.replace',
                side_effect=denied) as rename:
            with self.assertRaises(PermissionError):
                windows_state.replace_state('candidate', 'destination')
            self.assertEqual(rename.call_count, 5)
        with patch('windows_state.os.replace', side_effect=OSError('disk full')) as rename:
            with self.assertRaises(OSError):
                windows_state.replace_state('candidate', 'destination')
            rename.assert_called_once()


@unittest.skipUnless(os.name == 'nt', 'Windows controller')
class GroupOrderTests(unittest.TestCase):
    def reorder(self, previous, submitted, groups, *, error='', discovery=None):
        old = {**routes.default_settings(), 'revision': 8, 'group_order': previous}
        catalog = {'groups': [{'id': name} for name in groups], 'routes': [],
                   'errorCode': error, 'discovery': discovery or {}}
        with patch.object(routes, 'load_settings', return_value=old), \
             patch.object(routes, 'catalog', return_value=catalog), \
             patch.object(backend, 'atomic_json') as write:
            controller = backend.Controller()
            self.addCleanup(controller.close)
            controller.reorder({'groups': submitted, 'revision': 8})
            write.assert_called_once()
            saved = write.call_args.args[1]
            self.assertEqual(saved['revision'], 9)
            return saved['group_order']

    def test_only_reorders_visible_groups_while_external_library_is_unavailable(self):
        old = ['z', 'local-group-one', 'a', 'local-imports']
        requested = ['local-imports', 'local-group-one']
        for missing in ({'error': 'NATIVE_CATALOG_UNREADABLE'},
                        {'discovery': {'error_code': 'invalid_manual_selection'}}):
            self.assertEqual(self.reorder(old, requested, requested, **missing),
                             ['z', 'local-imports', 'a', 'local-group-one'])
        # A successful scan can remove obsolete groups. Empty groups an older
        # picker did not send should keep their position.
        self.assertEqual(self.reorder(old, requested, [*requested, 'a', 'new']),
                         ['local-imports', 'a', 'local-group-one', 'new'])

    def test_at_capacity_default_and_external_groups_can_still_be_sorted(self):
        import subscriptions
        all_groups = ['local-group-' + str(i) for i in range(subscriptions.MAX_GROUPS)]
        all_groups += ['local-imports', 'external']
        self.assertEqual(self.reorder([], all_groups, all_groups), all_groups)


@unittest.skipUnless(os.name == 'nt', 'Windows listener ownership')
class PortTests(unittest.TestCase):
    def test_detects_owner_without_contacting_service(self):
        with local_ports.reserve() as server:
            server.listen()
            port = server.getsockname()[1]
            self.assertEqual(local_ports.conflicts([port]), {port})
            self.assertIn(port, local_ports.owned_listeners(os.getpid()))
            self.assertNotIn(port, local_ports.owned_listeners(0))
            server.setblocking(False)
            with self.assertRaises(BlockingIOError):
                server.accept()
        self.assertFalse(local_ports.conflicts([port]))

    def test_occupied_and_excluded_new_ports_are_not_reused(self):
        with local_ports.reserve() as occupied:
            denied = PermissionError(10013, 'fixture exclusion')
            with patch('local_ports.reserve', side_effect=denied) as reserve:
                with self.assertRaises(ValueError):
                    local_ports.allocate()
                self.assertLessEqual(reserve.call_count, 32)
            reserved = {occupied.getsockname()[1]}
            for _ in range(12):
                port = local_ports.allocate(reserved)
                self.assertNotIn(port, reserved)
                reserved.add(port)

    def test_busy_udp_block_uses_independent_os_candidates(self):
        original = local_ports.reserve
        candidates = []
        def reserve(port=0, kind=socket.SOCK_STREAM):
            if port and kind == socket.SOCK_DGRAM:
                raise OSError(10048, 'UDP already bound in the TCP candidate block')
            sock = original(port, kind)
            if not port and kind == socket.SOCK_DGRAM:
                candidates.append(sock.getsockname()[1])
            return sock

        with patch('local_ports.reserve', side_effect=reserve):
            selected = local_ports.allocate()
        self.assertIn(selected, candidates)
        with original(selected), original(selected, socket.SOCK_DGRAM):
            pass

    def test_upgrade_needs_proof_for_a_changed_binding(self):
        saved = {'buttons': {'ph': {}}, 'ports': {'ph': 12345}}
        status = {'slots': {'ph': {'ok': True, 'port': 54321}},
                  'ports': {'ph': 54321}, 'running': True}
        offline = {'kind': 'offline-graph', 'ports': saved['ports']}
        with self.assertRaises(RuntimeError):
            upgrade_install.verify_readiness(status, saved, offline)
        status['relocated'] = {'ph': 12345}
        with self.assertRaises(RuntimeError):
            upgrade_install.verify_readiness(status, saved, dict(offline, kind='running-companion'))
        self.assertTrue(upgrade_install.verify_readiness(status, saved, offline)['ok'])


@unittest.skipUnless(os.name == 'nt' and CORE.is_file(), 'Requires the verified Windows runtime')
class CoreTests(unittest.TestCase):
    def setUp(self):
        s = ExitStack()
        self.addCleanup(s.close)
        root = Path(s.enter_context(tempfile.TemporaryDirectory()))
        self.path = root / 'settings.json'
        s.enter_context(patch.object(routes, 'SETTINGS', self.path))
        s.enter_context(patch.object(routes, 'location', return_value={'selected': None, 'core_path': CORE}))
        s.enter_context(patch.object(routes, 'snapshot', return_value=(
            {'Inbound': [{'LocalPort': 1080}]}, {}, {})))
        s.enter_context(patch.object(routes, 'catalog', side_effect=lambda: {'settings': routes.load_settings()}))
        s.enter_context(patch.object(backend, 'PRIVATE', root))
        self.server = s.enter_context(local_ports.reserve())
        self.server.listen()
        self.server.setblocking(False)
        self.busy = self.server.getsockname()[1]
        self.saved = routes.default_settings()
        self.saved['buttons'] = {name: dict(label=name, route='follow', predecessor='inherit')
                                 for name in ('ph', 'default')}
        self.saved['ports'] = {'ph': self.busy, 'default': local_ports.allocate({self.busy})}
        self.path.write_text(json.dumps(self.saved), 'utf-8')
        self.controller = backend.Controller()
        s.callback(self.controller.close)

    def test_repair_persist_restore_and_avoid_foreign_listener(self):
        c = self.controller
        response = c.ensure()
        self.assertTrue(response['status']['ok'], response['status']['error'])
        saved = routes.load_settings()
        self.assertNotEqual(saved['ports']['ph'], self.busy)
        self.assertEqual(saved['ports']['default'], self.saved['ports']['default'])
        self.assertEqual(saved['buttons'], self.saved['buttons'])
        self.assertEqual(response['status']['ports'], saved['ports'])
        self.assertTrue(set(c.ports.values()) <= local_ports.owned_listeners(c.child.pid))
        self.assertGreater(saved['revision'], self.saved['revision'])
        with self.assertRaises(ValueError):
            c.configure(self.saved)
        pid = c.child.pid
        self.assertEqual(c.ensure()['status']['pid'], pid)
        c.stop_child()
        self.assertEqual(c.ensure()['status']['ports'], saved['ports'])
        with self.assertRaises(BlockingIOError):
            self.server.accept()

    def test_race_after_check_does_not_report_false_success(self):
        c = self.controller
        self.saved['ports']['ph'] = local_ports.allocate(set(self.saved['ports'].values()))
        self.path.write_text(json.dumps(self.saved), 'utf-8')
        real_start = c.start_child
        listeners = []
        def start(config, core):
            if not listeners:
                extra = local_ports.reserve(self.saved['ports']['ph'])
                self.addCleanup(extra.close)
                extra.listen()
                listeners.append(extra)
            real_start(config, core)
        with patch.object(c, 'start_child', side_effect=start):
            result = c.ensure()['status']
        self.assertTrue(result['ok'], result['error'])
        self.assertNotEqual(result['ports']['ph'], self.saved['ports']['ph'])
        self.assertEqual(result['ports']['default'], self.saved['ports']['default'])
        self.assertEqual(routes.load_settings()['ports'], result['ports'])
        self.assertTrue(set(result['ports'].values()) <= local_ports.owned_listeners(c.child.pid))

    def test_failure_keeps_last_good_state(self):
        c = self.controller
        self.assertTrue(c.ensure()['status']['ok'])
        old = self.path.read_bytes()
        pid = c.child.pid
        next_settings = routes.load_settings()
        next_settings['buttons']['zo-00000000-0000-4000-8000-000000000005'] = dict(label='New', route='follow')
        with patch('local_ports.allocate', side_effect=ValueError('exhausted')):
            with self.assertRaises(ValueError):
                c.configure(next_settings)
        self.assertEqual(old, self.path.read_bytes())
        self.assertEqual(c.status()['pid'], pid)
        self.assertTrue(c.status()['ok'])
        original = backend.atomic_json
        with patch.object(backend, 'atomic_json') as write:
            def only_settings(path, value):
                if path == self.path:
                    raise PermissionError('persistent lock')
                return original(path, value)
            write.side_effect = only_settings
            with self.assertRaises(PermissionError):
                c.configure(next_settings)
        self.assertEqual(old, self.path.read_bytes())
        self.assertEqual(routes.load_settings()['ports'], c.status()['ports'])
        self.assertTrue(c.status()['ok'])
