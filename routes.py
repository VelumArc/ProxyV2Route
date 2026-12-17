"""Read-only v2rayN routes and non-secret shared settings."""
import json
import outbound_adapter
import os
import re
import sqlite3
import stat
from collections import Counter
from contextlib import closing
import unicodedata
from pathlib import Path
from route_labels import describe
import discovery
import node_import
import library_store
import explicit_chain

ROOT = Path(__file__).resolve().parent
HOST_SETTINGS = ROOT / 'data/host-settings.json'

PORT = 11809
MODES = ('ph', 'default')
BINDING_ID = re.compile(r'(?:ph|default|zo-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})')
SETTINGS = Path(__file__).resolve().parent/'settings.json'
PROTOCOLS = outbound_adapter.PROTOCOL_BY_ID
# Display names are separate from the explicitly implemented translator map.
CONFIG_TYPE_NAMES = {**PROTOCOLS,2:'Custom',7:'Hysteria2',8:'TUIC',9:'WireGuard',
    10:'HTTP',11:'AnyTLS',12:'Naive',13:'自定义出站',14:'MASQUE',
    101:'策略组',102:'代理链'}
UNSUPPORTED_TYPE_MESSAGES = {
    8:'随包核心不支持 TUIC，请选择跟随 v2rayN。',
    13:'不支持此自定义出站记录格式。',
}

def route_error(code,message):
    error=ValueError(message)
    error.code=code
    error.params={}
    return error

def error_info(error):
    # Preserve typed causes wrapped with a user-defined route label.
    seen=set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        code=getattr(error,'code',None)
        if isinstance(code,str) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,79}',code):
            return {'error_code':code,'error_params':getattr(error,'params',{})}
        error=error.__cause__
    return {'error_code':'COMPANION_OPERATION_FAILED','error_params':{}}

def default_settings():
    return {'version':1,'revision':0,'group_order':[],'buttons':{},'ports':{}}

def normalize_settings(value):
    if not isinstance(value,dict) or value.get('version') != 1:
        raise route_error('NATIVE_SETTINGS_FORMAT','设置格式不正确')
    revision=value.get('revision')
    if type(revision) is not int or revision<0: raise route_error('NATIVE_SETTINGS_REVISION','设置版本不正确')
    buttons=value.get('buttons',{})
    if not isinstance(buttons,dict) or any(not isinstance(slot,str) or not BINDING_ID.fullmatch(slot) for slot in buttons):
        raise route_error('NATIVE_BINDING_ID','线路绑定标识不正确')
    order=value.get('group_order',[])
    # Up to 1,000 user groups, plus the default group and v2rayN groups.
    if not isinstance(order,list) or len(order)>4096 or any(not isinstance(g,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',g) for g in order) or len(order)!=len(set(order)):
        raise route_error('NATIVE_GROUP_ORDER','分组排序格式不正确')
    result={'version':1,'revision':revision,'group_order':order,'buttons':{}}
    for slot in buttons:
        b=buttons[slot]
        name=b.get('label','') if isinstance(b,dict) else ''
        name=name.strip() if isinstance(name,str) else ''
        route=b.get('route','') if isinstance(b,dict) else ''
        # ZWJ and ZWNJ join visible glyphs in emoji and many writing systems.
        visible=name.replace('\u200d','').replace('\u200c','')
        if (not 1<=len(name)<=128 or
                not any(unicodedata.category(c)[0] not in 'ZM' and c not in '\u115f\u1160\u2800\u3164\uffa0' for c in visible) or
                any(unicodedata.category(c).startswith('C') or c in '\u2028\u2029' for c in visible)):
            raise route_error('NATIVE_BUTTON_NAME','按钮名称需要 1–128 个可见字符')
        if not isinstance(route,str) or (route!='follow' and not re.fullmatch(r'node:[A-Za-z0-9_-]{1,128}',route)):
            raise route_error('NATIVE_ROUTE_INVALID','请选择有效线路')
        predecessor=b.get('predecessor','inherit')
        if predecessor not in ('inherit','none') and (not isinstance(predecessor,str) or not re.fullmatch(r'node:[A-Za-z0-9_-]{1,128}',predecessor)):
            raise route_error('NATIVE_PREDECESSOR_INVALID','请选择有效前置代理')
        if route=='follow' and predecessor not in ('inherit','none'):raise route_error('NATIVE_FOLLOW_PREDECESSOR','跟随 v2rayN 时前置由 v2rayN 管理')
        result['buttons'][slot]={'label':name,'route':route,'predecessor':predecessor}
        if 'chain' in b:
            result['buttons'][slot]['chain']=explicit_chain.normalize(route,b['chain'])
            result['buttons'][slot]['predecessor']='none'
    ports=value.get('ports',{})
    if not isinstance(ports,dict) or any(slot not in buttons or type(port) is not int or not 1024<=port<=65535 for slot,port in ports.items()) or len(set(ports.values()))!=len(ports):
        raise route_error('NATIVE_ROUTE_PORTS','线路端口记录不正确')
    result['ports']=dict(ports)
    return result

def load_settings():
    return normalize_settings(json.loads(SETTINGS.read_text(encoding='utf-8'))) if SETTINGS.exists() else default_settings()

def location():
    report = discovery.inspect_candidates()
    options = json.loads(HOST_SETTINGS.read_text(encoding='utf-8')) if HOST_SETTINGS.exists() else {}
    bundled = ROOT / 'cores/xray/xray.exe'
    core = options.get('corePath') or (str(bundled) if bundled.is_file() else report.get('core_path'))
    if core and not Path(core).is_file(): core = None
    return {**report, 'core_path': core, 'core_available': bool(core),
            'configured_core': options.get('corePath')}

def host_settings(report):
    # Keep broken manual selections editable. The runtime still requires a
    # validated directory and executable before using either path.
    folder=report.get('selected')
    if not folder and report.get('error_code')=='invalid_manual_selection':
        folder=next((c.get('path') for c in report.get('rejected',[]) if c.get('source')=='selected'),None)
    return {'v2raynRoot':folder,'corePath':report.get('configured_core') or report.get('core_path')}

def core_path():
    core = location()['core_path']
    if not core: raise route_error('NATIVE_CORE_MISSING','Xray core is unavailable; install the companion package / 缺少 Xray 核心，请安装配套本地组件')
    return Path(core)
CUSTOM_OUTBOUND = re.compile(r'[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}\.(?:json|txt)', re.I)


def read_custom_outbound(directory, node):
    """Read the single Xray outbound v2rayN saved next to its database."""
    from proxy_import_formats import validate_outbound
    name = node.get('Address')
    if node.get('CoreType') != 2 or not isinstance(name, str) or not CUSTOM_OUTBOUND.fullmatch(name):
        return
    limit = 256 * 1024
    try:
        path = directory / name
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_size > limit or
                any(getattr(item, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                    for item in (directory.lstat(), info))):
            return
        with path.open('rb') as source:
            if not os.path.samestat(info, os.fstat(source.fileno())):
                return
            raw = source.read(limit + 1)
        if len(raw) > limit:
            return
        value = outbound_adapter.object_value(raw.decode('utf-8-sig'), 'outbound')
        value.pop('tag', None)  # The extension supplies its own routing tags.
        if '{{' in json.dumps(value):
            return
        node['_outbound'] = validate_outbound(value)
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError):
        # One unavailable record must not prevent other routes from loading.
        return


# SQLite compares identifiers without case, but the dictionaries consumed by
# the adapter do not. Normalize the columns we read once per result set.
_DB_COLUMNS = {name.casefold(): name for name in (
    'IndexId', 'Subid', 'ConfigType', 'Remarks', 'Id', 'PrevProfile', 'NextProfile',
    'Address', 'Port', 'Ports', 'CoreType', 'Username', 'Password', 'Extra', 'Cert',
    'Finalmask', 'MuxEnabled', 'AllowInsecure', 'CertSha', 'ProtoExtra', 'Network',
    'TransportExtra', 'StreamSecurity', 'Sni', 'Fingerprint', 'Alpn', 'PublicKey',
    'ShortId', 'SpiderX', 'Mldsa65Verify', 'EchConfigList', 'VerifyPeerCertByName',
)}


def _read_rows(cursor, identity, *required):
    fields = [_DB_COLUMNS.get(col[0].casefold(), col[0]) for col in cursor.description]
    if not {identity, *required}.issubset(fields):
        raise ValueError('Missing v2rayN columns')
    records = {}
    for values in cursor:
        row = {key: value for key, value in zip(fields, values) if not key.startswith('_')}
        if row[identity] is None or not isinstance(row.get('Remarks') or '', str):
            raise ValueError('Invalid v2rayN record')
        key = str(row[identity])
        if key in records:
            raise ValueError('Duplicate v2rayN identifier')
        records[key] = row
    return records


def read_external(root):
    directory = Path(root) / 'guiConfigs'
    gui = json.loads((directory / 'guiNConfig.json').read_text(encoding='utf-8-sig'))
    if not isinstance(gui, dict):
        raise ValueError('Invalid v2rayN settings')
    with closing(sqlite3.connect((directory / 'guiNDB.db').as_uri() + '?mode=ro', uri=True)) as db:
        nodes = _read_rows(db.execute('SELECT * FROM ProfileItem'), 'IndexId', 'Remarks', 'Subid', 'ConfigType')
        groups = _read_rows(db.execute('SELECT * FROM SubItem'), 'Id')
    for node in nodes.values():
        if node.get('ConfigType') == 13:
            read_custom_outbound(directory, node)
    return gui, nodes, groups


def snapshot(root=None, discover=True, *, library=None, external_errors=None):
    """Keep independent nodes usable when the optional v2rayN source fails.

    Only the external read is recoverable. A local read failure or colliding
    identifier must not make a binding resolve against a different source.
    """
    selected = root if root is not None else location()['selected'] if discover else None
    gui={'CoreBasicItem': {}, 'Inbound': []};nodes={};groups={}
    if selected:
        try:
            gui,nodes,groups=read_external(selected)
        except (OSError, ValueError, sqlite3.Error):
            if external_errors is not None:
                external_errors.append('v2rayN configuration is unreadable / v2rayN 配置暂时无法读取')
    if library is None: library=library_store.read()
    local=library['nodes']
    if set(local)&set(nodes):raise route_error('NATIVE_NODE_ID_COLLISION','Node identifier collision / 节点标识冲突')
    nodes.update(local)
    for ident,group in library_store.groups(library).items():
        if ident in groups:raise route_error('NATIVE_GROUP_ID_COLLISION','Group identifier collision / 分组标识冲突')
        groups[ident]={'Remarks':group['name'],'PrevProfile':'','NextProfile':'','_source':'local'}
    return gui,nodes,groups

def follow_port(gui):
    inbound=gui.get('Inbound')
    if not inbound:
        raise route_error('NATIVE_V2RAYN_UNAVAILABLE','v2rayN is unavailable / 未找到 v2rayN')
    port=inbound[0].get('LocalPort') if isinstance(inbound,list) and isinstance(inbound[0],dict) else None
    if not re.fullmatch(r'[0-9]{1,5}',str(port)) or not 1<=int(port)<=65535:
        raise route_error('NATIVE_V2RAYN_PORT','v2rayN 本地端口无效')
    return int(port)

def predecessor_index(nodes):
    # Group references resolve only against v2rayN. Never borrow a local import
    # with a matching display name, or guess between subscription duplicates.
    by_id={};by_name={}
    for node in nodes.values():
        if node.get('_source')=='local':continue
        by_id[str(node['IndexId'])]=node
        by_name.setdefault(str(node.get('Remarks') or '').strip(),[]).append(node)
    return by_id,by_name

def build_choice(choice,data=None,predecessor='inherit',chain=None,*,index=None):
    gui,nodes,groups=data or snapshot()
    if chain is not None and choice!='follow':
        config,meta=explicit_chain.build(choice,(gui,nodes,groups),chain,translate)
        config['inbounds']=[{'tag':'chrome','listen':'127.0.0.1','port':PORT,'protocol':'socks','settings':{'auth':'noauth','udp':False}}]
        return config,{'listen':f'127.0.0.1:{PORT}',**meta}
    if chain is not None:explicit_chain.normalize(choice,chain)
    meta={'listen':f'127.0.0.1:{PORT}','chain':[],'chain_values':[]}
    if choice=='follow':
        if predecessor not in ('inherit','none'):raise route_error('NATIVE_FOLLOW_PREDECESSOR','跟随 v2rayN 时前置由 v2rayN 管理')
        port=follow_port(gui)
        outbounds=[{'tag':'exit','protocol':'socks','settings':{'servers':[{'address':'127.0.0.1','port':port}]}}]
        meta['upstream_port']=port
    else:
        node=nodes.get(choice.removeprefix('node:'))
        if node is None: raise route_error('NATIVE_ROUTE_MISSING','线路已不存在，请重新选择')
        outbounds=[];seen=set()
        def inherited_parent(n,group):
            reference=str(group.get('PrevProfile') or '').strip() if group else ''
            if not reference:return None
            by_id,by_name=index if index is not None else predecessor_index(nodes)
            if reference in by_id:return by_id[reference]
            matches=by_name.get(reference,[])
            if not matches:raise route_error('NATIVE_PREDECESSOR_MISSING','分组前置代理不存在，请重新选择')
            if len(matches)!=1:raise route_error('NATIVE_PREDECESSOR_AMBIGUOUS','分组前置代理重名，请指定节点')
            return matches[0]
        def add(n,tag,override='inherit'):
            if n['IndexId'] in seen or len(seen)>=6: raise route_error('NATIVE_PREDECESSOR_CYCLE','前置代理循环或超过六层')
            seen.add(n['IndexId'])
            group=groups.get(str(n['Subid']))
            ob=translate(n,tag,gui)
            if group and group.get('NextProfile'): raise route_error('NATIVE_SUCCESSOR_UNSUPPORTED','此分组包含尚未支持的后置代理')
            if override=='none':parent=None
            elif override=='inherit':parent=inherited_parent(n,group)
            elif isinstance(override,str) and override.startswith('node:'):
                parent=nodes.get(override[5:])
                if parent is None:raise route_error('NATIVE_PREDECESSOR_MISSING','指定的前置代理已不存在，请重新选择')
            else:raise route_error('NATIVE_PREDECESSOR_SETTINGS','前置代理设置无效')
            outbounds.append(ob)
            if parent:
                pretag=f'pre-{len(seen)}'
                explicit_chain.own_sockets(ob.setdefault('streamSettings',{}),pretag)
                add(parent,pretag)
            meta['chain'].append(n.get('Remarks') or '未命名节点')
            meta['chain_values'].append('node:'+str(n['IndexId']))
        add(node,'exit',predecessor)
    return {'log':{'loglevel':'error','access':'none'},'inbounds':[{'tag':'chrome','listen':'127.0.0.1','port':PORT,
      'protocol':'socks','settings':{'auth':'noauth','udp':False}}],'outbounds':outbounds},meta

def build(mode,settings=None):
    settings=settings or load_settings()
    if mode not in settings['buttons']: raise route_error('NATIVE_BINDING_UNKNOWN','Unknown binding')
    binding=settings['buttons'][mode]
    config,meta=build_choice(binding['route'],predecessor=binding.get('predecessor','inherit'),chain=binding.get('chain'))
    return config,{'mode':mode,**meta}

def catalog(*, library=None):
    report=location();external_errors=[]
    data=snapshot(report['selected'],discover=False,library=library,external_errors=external_errors)
    gui,nodes,groups=data
    read_error=external_errors[0] if external_errors else ''
    settings=load_settings();positions={g:i for i,g in enumerate(settings.get('group_order',[]))}
    index=predecessor_index(nodes)
    reason='';code=''
    try:follow_port(gui)
    except ValueError as exc:reason=str(exc);code=exc.code
    items=[{'value':'follow','label':'Follow v2rayN / 跟随 v2rayN','group':'Quick actions / 快捷选项','group_id':'follow','supported':not code,'chain':[],
      'source':'v2rayn','country':None,'suggested_label':'Follow v2rayN',
      'reason':reason,'reasonCode':code,'reasonParams':{}}]
    for ident,n in nodes.items():
        if node_import.is_notice_label(n.get('Remarks')):
            continue
        item={'value':'node:'+ident,'label':n['Remarks'] or '未命名节点',
          'group':groups.get(str(n['Subid']),{}).get('Remarks') or '未分组',
          'group_id':str(n['Subid']) or '_ungrouped',
          'protocol':n.get('_outbound',{}).get('protocol') or CONFIG_TYPE_NAMES.get(n['ConfigType'],'未适配类型'),'supported':True,
          'source':'local' if n.get('_source')=='local' else 'v2rayn'}
        if not n['Remarks']:item['label_key']='nativeUnnamedNode'
        if not groups.get(str(n['Subid']),{}).get('Remarks'):item['group_key']='ungrouped'
        if not n.get('_outbound',{}).get('protocol'):
            key={2:'nativeProtocolCustom',13:'nativeProtocolOutbound',101:'nativeProtocolGroup',102:'nativeProtocolChain'}.get(n['ConfigType'])
            if key:item['protocol_key']=key
            elif n['ConfigType'] not in CONFIG_TYPE_NAMES:item['protocol_key']='nativeProtocolUnknown'
        item.update(describe(item['label'],item['group']))
        if n.get('_source')=='local' and isinstance(n.get('_country'),str) and re.fullmatch('[a-z]{2}',n['_country']):
            item['country']=n['_country']
        if n.get('_source')=='local':
            item.update(origin_kind='subscription' if n.get('_subscription') else 'manual',
                        subscription_id=n.get('_subscription'),stale=bool(n.get('_subscription_stale')))
        try:
            _,meta=build_choice(item['value'],data,index=index)
            item.update(chain=meta['chain'],chain_values=meta['chain_values'],chain_supported=True)
        except (ValueError,KeyError,TypeError) as exc:
            info=error_info(exc)
            code=info['error_code'] if info['error_code']!='COMPANION_OPERATION_FAILED' else 'NATIVE_ROUTE_UNAVAILABLE'
            item.update(supported=False,reason=str(exc),reasonCode=code,reasonParams=info['error_params'],override_supported=False)
            try:
                # A broken inherited predecessor must not make an otherwise
                # supported endpoint impossible to select with an override.
                build_choice(item['value'],data,'none',index=index)
                item.update(override_supported=True,chain_supported=True)
            except (ValueError,KeyError,TypeError):
                # Explicit chains replace the group path, including successors.
                try:translate(n,'chain-check',gui);item['chain_supported']=True
                except (ValueError,KeyError,TypeError):item['chain_supported']=False
        items.append(item)
    items[1:]=sorted(items[1:],key=lambda n:(positions.get(n['group_id'],len(positions)),n['group'].casefold(),n['label'].casefold(),n['value']))
    counts=Counter(item['group_id'] for item in items[1:])
    public_groups={ident:{'id':ident,'name':group.get('Remarks') or '未分组',
       **({'name_key':'ungrouped'} if not group.get('Remarks') else {}),
       'source':'local' if group.get('_source')=='local' else 'v2rayn',
       'readonly':group.get('_source')!='local' or ident==library_store.DEFAULT_GROUP,
       'count':counts[ident]} for ident,group in groups.items()}
    for item in items[1:]:
        if item['group_id'] not in public_groups:
            public_groups[item['group_id']]={'id':item['group_id'],'name':item['group'],**({'name_key':item['group_key']} if item.get('group_key') else {}),'source':item['source'],'readonly':True,'count':counts[item['group_id']]}
    ordered_groups=sorted(public_groups.values(),key=lambda group:(positions.get(group['id'],len(positions)),group['name'].casefold(),group['id']))
    return {'ok':True,'settings':settings,'routes':items,'groups':ordered_groups,'discovery':report,'error':read_error,'errorCode':'NATIVE_CATALOG_UNREADABLE' if read_error else '','errorParams':{},
            'hostSettings':host_settings(report)}

def translate(n,tag,gui):
    """Compatibility entry point; compilation lives in the independent adapter."""
    if (n.get('_source')=='local' or n.get('ConfigType')==13) and isinstance(n.get('_outbound'),dict):
        from proxy_import_formats import validate_outbound
        return {'tag':tag,**validate_outbound(n['_outbound'])}
    kind=n.get('ConfigType')
    if type(kind) is not int or kind not in PROTOCOLS:
        raise route_error({8:'NATIVE_UNSUPPORTED_TUIC',13:'NATIVE_UNSUPPORTED_CUSTOM'}.get(kind,'NATIVE_UNSUPPORTED_TYPE'),UNSUPPORTED_TYPE_MESSAGES.get(kind,'该类型无法作为独立节点使用，请选择跟随 v2rayN。'))
    return outbound_adapter.compile_record(n,tag,gui)
