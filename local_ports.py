"""Loopback listeners shared by the Windows companion and its probe workers."""
import ctypes
from ctypes import wintypes as W
import socket
import struct

LOOPBACK = '127.0.0.1'
RETRIES = 3


def reserve(port=0, kind=socket.SOCK_STREAM):
    sock = socket.socket(socket.AF_INET, kind)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind((LOOPBACK, port))
    except BaseException:
        sock.close()
        raise
    return sock


def in_use(exc):
    return getattr(exc, 'winerror', None) in (10013, 10048) or exc.errno in (10013, 10048)


def conflicts(ports):
    busy = set()
    for port in ports:
        try:
            reserve(port).close()
        except OSError as exc:
            if not in_use(exc):
                raise
            busy.add(port)
    return busy


def allocate(reserved=()):
    """Let Windows use its configured dynamic pool, honoring local exclusions."""
    for _ in range(32):
        try:
            with reserve() as probe:
                port = probe.getsockname()[1]
                if port < 1024 or port in reserved:
                    continue
                # Leave services which also use UDP on the same number alone.
                with reserve(port, socket.SOCK_DGRAM):
                    return port
        except OSError as exc:
            if not in_use(exc):
                raise
    raise ValueError('No free local listener / Windows 暂时未能分配空闲端口，请稍后重试')


def owned_listeners(pid):
    """Only accept the child's exact IPv4 loopback listeners. Never send a
    readiness handshake to an unknown service that won the bind race.
    """
    get_table = ctypes.WinDLL('iphlpapi').GetExtendedTcpTable
    get_table.argtypes = [ctypes.c_void_p, ctypes.POINTER(W.DWORD), W.BOOL,
                          W.ULONG, ctypes.c_int, W.ULONG]
    get_table.restype = W.DWORD
    size = W.DWORD(4096)
    for _ in range(4):
        table = ctypes.create_string_buffer(size.value)
        # TCP_TABLE_OWNER_PID_LISTENER, MIB_TCPTABLE_OWNER_PID on Windows.
        code = get_table(table, ctypes.byref(size), False, socket.AF_INET, 3, 0)
        if code == 122:  # ERROR_INSUFFICIENT_BUFFER
            continue
        if code:
            raise ctypes.WinError(code)
        count, = struct.unpack_from('<I', table)
        listeners = set()
        for i in range(count):
            _, address, port, _, _, owner = struct.unpack_from('<I4sIIII', table, 4 + 24*i)
            if owner == pid and address == socket.inet_aton(LOOPBACK):
                listeners.add(socket.ntohs(port & 0xffff))
        return listeners
    raise OSError('Windows listener table changed repeatedly')
