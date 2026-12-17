"""Build local IP country tables for the Windows companion.

Input: DB-IP Country Lite, December 2026, CC BY 4.0.
https://db-ip.com/db/download/ip-to-country-lite
https://creativecommons.org/licenses/by/4.0/
The adaptation stores the country dictionary and sorted range starts in
columns. Browser packages do not contain a copy of the database.
"""
import argparse
import gzip
import hashlib
import ipaddress
from pathlib import Path
import zlib

SOURCE = 'https://download.db-ip.com/free/dbip-country-lite-2026-12.csv.gz'
CSV_SHA256 = 'e6737dffa9fa0b5586ae25ccfebfd8fcc3d81bcc85e842735d414495a1c50fa0'
ROOT = Path(__file__).resolve().parent


def tables(source):
    raw = gzip.decompress(source.read_bytes())
    if hashlib.sha256(raw).hexdigest() != CSV_SHA256:
        raise ValueError('Unexpected DB-IP CSV digest')
    expected = {4: 0, 6: 0}
    codes = {'ZZ': 0}
    rows = {4: bytearray(), 6: bytearray()}
    for line in raw.splitlines():
        first, last, code = line.decode('ascii').split(',')
        start, end = ipaddress.ip_address(first), ipaddress.ip_address(last)
        family = start.version
        if (end.version != family or int(start) != expected[family] or end < start
                or len(code) != 2 or not code.isalpha() or not code.isupper()):
            raise ValueError('Invalid or non-contiguous IP country range')
        expected[family] = int(end) + 1
        index = codes.setdefault(code, len(codes))
        rows[family].extend(start.packed)
        rows[family].append(index)
    if expected != {4: 1 << 32, 6: 1 << 128}:
        raise ValueError('Incomplete address space')
    # Layout: magic, address width, 256 two-letter codes, one column per
    # address byte, then one byte per country index. No converter at runtime.
    dictionary = ''.join(codes).encode('ascii').ljust(512, b'\0')
    for family, data in rows.items():
        width = 4 if family == 4 else 16
        columns = b''.join(data[i::width+1] for i in range(width+1))
        blob = zlib.compress(b'V2C1' + bytes([width]) + dictionary + columns, 9)
        if len(blob) > 750000:
            raise ValueError('Country table exceeds native messaging frame budget')
        yield ROOT / 'assets' / f'ip-country-{family}.zlib', blob


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help=SOURCE)
    parser.add_argument('--check', action='store_true', help='Compare decompressed bytes without writing')
    args = parser.parse_args()
    for path, blob in tables(args.source):
        if args.check:
            if zlib.decompress(path.read_bytes()) != zlib.decompress(blob):
                raise ValueError('Packaged data differs from the source: ' + path.name)
        else:
            path.write_bytes(blob)
        print(path.name, len(blob), hashlib.sha256(blob).hexdigest())


if __name__ == '__main__':
    main()
