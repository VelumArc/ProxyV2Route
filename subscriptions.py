"""Private subscription/group operations for one-shot native hosts.

Network work happens outside the library lock. Public replies never include
subscription URLs, account credentials, core outbounds or raw network errors.
"""
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.parse import urlsplit
import uuid
import library_store as store
import node_import
import subscription_fetch as net
import subscription_formats as parser

POLICIES = {'proxy-first', 'proxy-only', 'direct-only'}
MAX_TOTAL = 2000
MAX_SUBSCRIPTIONS = 100
MAX_GROUPS = 1000


def _now():
    return int(time.time() * 1000)


def _error(code):
    error = ValueError(code)
    error.code = code
    error.params = {}
    raise error


def _request(value, fields):
    if not isinstance(value, dict) or set(value) - set(fields):
        _error('INVALID_LIBRARY_REQUEST')


def _name(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 128 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        _error('INVALID_NAME')
    return value.strip()


def _revision(data, value):
    if value.get('revision') is not None and (type(value['revision']) is not int or value['revision'] != data['revision']):
        _error('LIBRARY_CHANGED')


def _secure():
    # Production storage gets the same current-user/SYSTEM-only ACL as the
    # companion. Isolated tests replace STORE and never touch application data.
    if os.name == 'nt' and node_import.STORE.parent == node_import.ROOT / 'private':
        import backend
        backend.secure_storage()


def _group_id(data, value):
    if not isinstance(value, str) or value not in store.groups(data):
        _error('GROUP_NOT_FOUND')
    return value


def _new_group(data, name):
    if len(data['groups']) >= MAX_GROUPS:
        _error('GROUP_LIMIT')
    ident = 'local-group-' + uuid.uuid4().hex
    data['groups'][ident] = {'name': _name(name)}
    return ident


def save_references(value):
    """Synchronize only local IDs. No listener, profile name or proxy data."""
    _request(value, {'owner', 'ids', 'previous'})
    previous = value.get('previous')
    owner, ids = value.get('owner'), value.get('ids')
    if (not isinstance(owner, str) or not re.fullmatch(r'[0-9a-f]{32}', owner)
            or previous is not None and (not isinstance(previous, str) or not re.fullmatch(r'[0-9a-f]{32}', previous))
            or not isinstance(ids, list) or len(ids) > MAX_TOTAL
            or any(not isinstance(node, str) or not re.fullmatch(r'local-[a-zA-Z0-9_-]{1,122}', node) for node in ids)):
        _error('INVALID_LIBRARY_REQUEST')
    _secure()
    with store.locked():
        data = store.read()
        refs = store.read_references()
        retained = sorted(set(ids).intersection(data['nodes']))
        # Two profiles copied while closed can start with the same previous
        # owner. Each replaces that entry at most once, never the other copy.
        # An offline edit can change every ID between startup and reconnect.
        # The previous opaque owner (not a matching path) identifies the entry.
        rotate = previous and previous != owner and previous in refs
        if rotate:
            del refs[previous]
        if rotate or retained != refs.get(owner, []):
            if retained:
                refs[owner] = retained
            else:
                refs.pop(owner, None)
            store.write_references(refs)
    return {'count': len(retained)}


def _refs():
    import routes
    values = {key for ids in store.read_references().values() for key in ids}
    for item in routes.load_settings()['buttons'].values():
        values.update(v.removeprefix('node:') for v in [item.get('route', ''), item.get('predecessor', ''), *item.get('chain', [])] if isinstance(v, str) and v.startswith('node:'))
    return values


def _fingerprint(node):
    value = {key: val for key, val in node.items() if key not in ('IndexId', 'Remarks', 'Subid') and not key.startswith('_subscription')}
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def _validate_nodes(nodes):
    import routes
    configs = [routes.translate(node, 'import-' + str(index), {'CoreBasicItem': {}, 'Inbound': []}) for index, node in enumerate(nodes.values())]
    executable = routes.location().get('core_path')
    if not executable:
        return
    folder = node_import.STORE.parent
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='subscription-check-', dir=folder) as temporary:
        path = Path(temporary) / 'config.json'
        path.write_text(json.dumps({'log': {'loglevel': 'none'}, 'outbounds': configs}), encoding='utf-8')
        try:
            result = subprocess.run([str(executable), 'run', '-test', '-config', str(path)], cwd=Path(executable).parent,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    timeout=10, creationflags=0x08000000 if os.name == 'nt' else 0)
        except (OSError, subprocess.TimeoutExpired):
            _error('CORE_VALIDATION_FAILED')
        if result.returncode:
            _error('CORE_VALIDATION_FAILED')


def state(value=None, include_catalog=True):
    if value is not None:
        _request(value, set())
    data = store.read()
    now = _now()
    group_counts, subscription_counts = Counter(), Counter()
    for node in data['nodes'].values():
        if node_import.is_notice_label(node.get('Remarks')):
            continue
        group_counts[node.get('Subid', store.DEFAULT_GROUP)] += 1
        if node.get('_subscription') and not node.get('_subscription_stale'):
            subscription_counts[node['_subscription']] += 1
    groups = []
    for ident, group in store.groups(data).items():
        groups.append({'id': ident, 'name': group['name'], 'source': 'local', 'readonly': ident == store.DEFAULT_GROUP,
                       'count': group_counts[ident]})
    subscriptions = []
    due = []
    for ident, item in data['subscriptions'].items():
        status = item.get('status', 'idle')
        if status == 'updating' and item.get('_lease_until', 0) <= now:
            status = 'idle'
        public = {key: item.get(key) for key in ('name', 'group_id', 'enabled', 'interval_minutes', 'policy', 'generation', 'last_attempt', 'last_success', 'next_due', 'error_code', 'last_transport')}
        public.update(id=ident, hostname=urlsplit(item['url']).hostname, status=status,
                      count=subscription_counts[ident])
        subscriptions.append(public)
        if item['enabled'] and (item.get('next_due') or 0) <= now and item.get('_lease_until', 0) <= now:
            due.append(ident)
    result = {'revision': data['revision'], 'groups': groups, 'subscriptions': subscriptions, 'due': due}
    if include_catalog:
        import routes
        # A concurrent browser may import during v2rayN discovery. Build the
        # catalog from the same revision as its group and subscription counts.
        result['catalog'] = routes.catalog(library=data)
    return result


def groups(value):
    _request(value, {'action', 'id', 'name', 'revision'})
    _secure()
    with store.locked():
        data = store.read()
        _revision(data, value)
        action = value.get('action')
        ident = value.get('id')
        if action == 'create':
            ident = _new_group(data, value.get('name'))
        elif action in ('rename', 'remove'):
            if ident == store.DEFAULT_GROUP or ident not in data['groups']:
                _error('GROUP_NOT_EDITABLE')
            if action == 'rename':
                data['groups'][ident]['name'] = _name(value.get('name'))
            else:
                del data['groups'][ident]
                for node in data['nodes'].values():
                    if node.get('Subid') == ident:
                        node['Subid'] = store.DEFAULT_GROUP
                for item in data['subscriptions'].values():
                    if item['group_id'] == ident:
                        item['group_id'] = store.DEFAULT_GROUP
                        item['generation'] += 1
                        item.update(status='idle', _lease_until=0, _lease='')
        else:
            _error('INVALID_GROUP_ACTION')
        store.write(data)
    return {**state(), 'created_id': ident if action == 'create' else None}


def save(value):
    _request(value, {'id', 'name', 'url', 'group_id', 'enabled', 'interval_minutes', 'policy', 'revision'})
    _secure()
    with store.locked():
        data = store.read()
        _revision(data, value)
        ident = value.get('id')
        if ident is not None and (not isinstance(ident,str) or ident not in data['subscriptions']):
            _error('SUBSCRIPTION_NOT_FOUND')
        old = data['subscriptions'].get(ident, {})
        if not old and len(data['subscriptions']) >= MAX_SUBSCRIPTIONS:
            _error('SUBSCRIPTION_LIMIT')
        name = _name(value.get('name', old.get('name')))
        url = net.validate_url(value.get('url') or old.get('url'))
        interval = value.get('interval_minutes', old.get('interval_minutes', 60))
        if type(interval) is not int or not 5 <= interval <= 43200:
            _error('INVALID_INTERVAL')
        enabled = value.get('enabled', old.get('enabled', False))
        policy = value.get('policy', old.get('policy', 'proxy-first'))
        if type(enabled) is not bool or not isinstance(policy,str) or policy not in POLICIES:
            _error('INVALID_SUBSCRIPTION_SETTINGS')
        group = value.get('group_id', old.get('group_id'))
        group = _group_id(data, group) if group else _new_group(data, name)
        ident = ident or 'subscription-' + uuid.uuid4().hex
        history = old if old.get('url') == url else {}
        item = {**old, 'name': name, 'url': url, 'group_id': group, 'enabled': enabled, 'interval_minutes': interval,
                'policy': policy, 'generation': old.get('generation', 0) + 1, 'status': 'idle', 'error_code': '',
                'last_attempt': history.get('last_attempt'), 'last_success': history.get('last_success'),
                'last_transport': history.get('last_transport'), 'next_due': _now() + interval * 60000 if enabled else None,
                '_lease': '', '_lease_until': 0}
        data['subscriptions'][ident] = item
        for node in data['nodes'].values():
            if node.get('_subscription') == ident:
                node['Subid'] = group
                if old and old.get('url') != url:
                    # Keep active paths usable until the new source refreshes,
                    # but never count the old nodes as fetched from the new URL.
                    node['_subscription_stale'] = True
        store.write(data)
    return {**state(), 'created_id': ident}


def context(value):
    """Sensitive internal reply: native → background only, never options RPC."""
    _request(value, {'id'})
    if not isinstance(value.get('id'), str):
        _error('SUBSCRIPTION_NOT_FOUND')
    item = store.read()['subscriptions'].get(value.get('id'))
    if not item:
        _error('SUBSCRIPTION_NOT_FOUND')
    return {'url': item['url'], 'generation': item['generation'], 'policy': item['policy'], 'savedNodeRefs': True}


def remove(value):
    _request(value, {'id', 'keep_nodes', 'revision'})
    if type(value.get('keep_nodes', True)) is not bool:
        _error('INVALID_LIBRARY_REQUEST')
    _secure()
    with store.locked():
        data = store.read()
        _revision(data, value)
        ident = value.get('id')
        if not isinstance(ident,str) or ident not in data['subscriptions']:
            _error('SUBSCRIPTION_NOT_FOUND')
        refs = _refs()
        for key, node in list(data['nodes'].items()):
            if node.get('_subscription') != ident:
                continue
            if not value.get('keep_nodes', True) and key not in refs:
                del data['nodes'][key]
            else:
                node.pop('_subscription', None)
                node.pop('_subscription_stale', None)
        del data['subscriptions'][ident]
        store.write(data)
    return state()


def _reuse_moved_nodes(current, incoming, group):
    # Removing a group preserves IDs. A backup can also have an ID from
    # another allocator. Reuse a unique exact match without changing its ID.
    names = {node['Remarks'] for key, node in incoming.items() if key not in current}
    if not names:
        return incoming
    import routes
    def identity(node):
        try:
            outbound = routes.translate(node, 'independent', {'CoreBasicItem': {}, 'Inbound': []})
            return node['Remarks'], json.dumps(outbound, sort_keys=True, allow_nan=False)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            return None

    matches = {}
    for key, node in current.items():
        if (node.get('Subid', store.DEFAULT_GROUP) != group or node.get('Remarks') not in names
                or node.get('_source') != 'local' or node.get('_subscription') or node.get('IndexId') != key):
            continue
        signature = identity(node)
        if signature:
            matches[signature] = key if signature not in matches else None
    if not matches:
        return incoming
    result = {}
    for key, node in incoming.items():
        old = matches.get(identity(node)) if key not in current else None
        if old and old not in incoming:
            # Keep metadata from the restored record, but adopt this node so
            # another window cannot roll it back after an explicit import.
            key, node = old, dict(current[old])
            node.pop('_profileBundle', None)
        result[key] = node
    return result


def import_links(value, *, include_state=False):
    """Import into an existing group or atomically create a named group."""
    _request(value, {'text', 'group_id', 'group_name', 'revision'})
    if 'group_name' in value and 'group_id' in value:
        _error('INVALID_LIBRARY_REQUEST')
    group_name = _name(value['group_name']) if 'group_name' in value else None
    _secure()
    incoming = node_import.parse_links(value.get('text'))
    _validate_nodes(incoming)
    with store.locked():
        data = store.read()
        _revision(data, value)
        group = _new_group(data, group_name) if group_name is not None else _group_id(data, value.get('group_id') or store.DEFAULT_GROUP)
        if group != store.DEFAULT_GROUP:
            updated = {}
            for node in incoming.values():
                node['IndexId'] = 'local-' + hashlib.sha256((group + ':' + _fingerprint(node)).encode()).hexdigest()[:32]
                node['Subid'] = group
                updated[node['IndexId']] = node
            incoming = updated
        current = data['nodes']
        if not group_name:
            incoming = _reuse_moved_nodes(current, incoming, group)
        if len(set(current) | set(incoming)) > MAX_TOTAL:
            _error('NODE_LIMIT')
        result = {'added': len(set(incoming) - set(current)), 'updated': len(set(incoming) & set(current)), 'ids': list(incoming)}
        data['nodes'] = {**current, **incoming}
        store.write(data)
    # Return the same snapshot to the node library. A second read could fail
    # after a successful commit or mix a newer revision with older routes.
    snapshot = state()
    return {**(snapshot if include_state else {'catalog': snapshot['catalog']}), 'import_result': result,
            **({'created_group_id': group} if group_name is not None else {})}


def remove_node(value):
    _request(value, {'id'})
    ident = value.get('id')
    if not isinstance(ident, str):
        _error('INVALID_LIBRARY_REQUEST')
    ident = ident.removeprefix('node:')
    _secure()
    with store.locked():
        data = store.read()
        if ident not in data['nodes']:
            _error('NODE_NOT_FOUND')
        if ident in _refs():
            _error('NODE_IN_USE')
        del data['nodes'][ident]
        store.write(data)
    return {'catalog': state()['catalog']}


def refresh(value, fetcher=net.fetch, validator=_validate_nodes):
    _request(value, {'id', 'transport', 'trigger', 'expected_generation'})
    if value.get('trigger', 'manual') not in ('manual', 'automatic'):
        _error('INVALID_LIBRARY_REQUEST')
    transport = net.validate_transport(value.get('transport', {'kind': 'unavailable'}))
    _secure()
    ident = value.get('id')
    if not isinstance(ident,str):
        _error('SUBSCRIPTION_NOT_FOUND')
    lease = uuid.uuid4().hex
    with store.locked():
        data = store.read()
        item = data['subscriptions'].get(ident)
        if not item:
            _error('SUBSCRIPTION_NOT_FOUND')
        if value.get('expected_generation') is not None and (type(value['expected_generation']) is not int or value['expected_generation'] != item['generation']):
            _error('SUBSCRIPTION_CHANGED')
        now = _now()
        if item.get('_lease_until', 0) > now:
            return {**state(), 'refresh': {'ok': False, 'code': 'BUSY'}}
        if value.get('trigger') == 'automatic' and (not item['enabled'] or (item.get('next_due') or 0) > now):
            return {**state(), 'refresh': {'ok': False, 'code': 'NOT_DUE'}}
        item.update(status='updating', last_attempt=now, error_code='', _lease=lease, _lease_until=now + 65000)
        generation, url, policy = item['generation'], item['url'], item['policy']
        store.write(data)
    modes = [({'kind': 'direct'}, 'direct')] if policy == 'direct-only' else [(transport, 'proxy')]
    if policy == 'proxy-first':
        modes.append(({'kind': 'direct'}, 'direct'))
    incoming = None
    code = 'UPDATE_FAILED'
    used = None
    attempts = []
    deadline = time.monotonic() + 42
    for route, label in modes:
        # Direct mode is not a failed proxy attempt: do it only once, in the
        # explicitly allowed fallback stage. Proxy-only must never go direct.
        if label == 'proxy' and route['kind'] in ('direct', 'unavailable'):
            attempts.append({'transport': 'proxy', 'code': 'PROXY_UNAVAILABLE'})
            code = 'PROXY_UNAVAILABLE'
            continue
        try:
            text = fetcher(url, route, deadline=min(deadline, time.monotonic() + 18))
            candidate = parser.parse(text)
            validator(candidate)
            incoming, used, code = candidate, label, 'UPDATED'
            attempts.append({'transport': label, 'code': 'OK'})
            break
        except (net.FetchError, parser.FormatError) as exc:
            code = exc.code
        except (ValueError, OSError, subprocess.TimeoutExpired):
            code = 'VALIDATION_FAILED'
        attempts.append({'transport': label, 'code': code})
        if time.monotonic() >= deadline:
            break
    counts = {'added': 0, 'updated': 0, 'removed': 0, 'retained': 0}
    with store.locked():
        data = store.read()
        item = data['subscriptions'].get(ident)
        if not item or item['generation'] != generation or item.get('_lease') != lease:
            return {**state(), 'refresh': {'ok': False, 'code': 'SUBSCRIPTION_CHANGED', 'attempts': attempts}}
        if incoming is not None:
            current = data['nodes']
            owned = {key: node for key, node in current.items() if node.get('_subscription') == ident}
            candidates = {}
            for node in incoming.values():
                node = copy.deepcopy(node)
                key = 'local-' + hashlib.sha256((ident + ':' + _fingerprint(node)).encode()).hexdigest()[:32]
                node.update(IndexId=key, Subid=item['group_id'], _subscription=ident)
                candidates[key] = node
            refs = _refs()
            removed = set(owned) - set(candidates)
            retained = removed & refs
            total = (set(current) - (removed - retained)) | set(candidates)
            if len(total) > MAX_TOTAL:
                incoming, code = None, 'NODE_LIMIT'
            else:
                counts = {'added': len(set(candidates) - set(owned)), 'updated': len(set(candidates) & set(owned)),
                          'removed': len(removed - retained), 'retained': len(retained)}
                for key in removed - retained:
                    del current[key]
                for key in retained:
                    current[key]['_subscription_stale'] = True
                current.update(candidates)
                item.update(last_success=_now(), last_transport=used)
        item.update(status='ok' if incoming is not None else 'error', error_code='' if incoming is not None else code,
                    next_due=_now() + item['interval_minutes'] * 60000 if item['enabled'] else None,
                    _lease='', _lease_until=0)
        store.write(data)
    return {**state(), 'refresh': {'ok': incoming is not None, 'code': code, 'transport': used, 'attempts': attempts, **counts}}


def handle(command, settings=None):
    handlers = {'profileNodeRefs': save_references, 'libraryGroups': groups, 'subscriptionSave': save,
                'subscriptionRemove': remove, 'subscriptionRefresh': refresh,
                'subscriptionState': state, 'subscriptionContext': context,
                'libraryImport': lambda value: import_links(value, include_state=True),
                'importLinks': import_links, 'removeNode': remove_node}
    if command not in handlers:
        _error('INVALID_LIBRARY_COMMAND')
    return handlers[command]({} if settings is None else settings)
