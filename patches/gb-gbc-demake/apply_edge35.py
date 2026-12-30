#!/usr/bin/env python3
"""Apply one exact, reversible 10-page correction to an existing GB/GBC Chinese ROM.
No original images or audio files needed beyond the user's own matching input."""
from pathlib import Path
import argparse,hashlib,json
ap=argparse.ArgumentParser();ap.add_argument('source');ap.add_argument('output');ap.add_argument('--undo',action='store_true');args=ap.parse_args()
src=Path(args.source);dest=Path(args.output)
assert src.resolve()!=dest.resolve() and not dest.exists(),'Please provide a new output path'
m=json.loads((Path(__file__).parent/'patch_manifest.json').read_text(encoding='utf8'))['roms']
buf=bytearray(src.read_bytes());sha=lambda x:hashlib.sha256(x).hexdigest()
o=next((x for x in m.values() if sha(buf)==x['candidate_sha256' if args.undo else 'source_sha256']),None)
assert o,'Source SHA-256 mismatch'
for e in o['offsets']:
 old,new=bytes.fromhex(e['old']),bytes.fromhex(e['new'])
 if args.undo:old,new=new,old
 off=e['offset'];assert buf[off:off+len(old)]==old
 buf[off:off+len(old)]=new
buf[334:336]=bytes.fromhex(o['checksum_old' if args.undo else 'checksum_new'])
assert sha(buf)==o['source_sha256' if args.undo else 'candidate_sha256']
assert int.from_bytes(buf[334:336],'big')==(sum(buf)-sum(buf[334:336]))%65536
dest.write_bytes(buf);print(sha(buf))
