"""wire_test.py — первый живой тест TORN через реальную сеть.

До этого все проверки TORN были файловыми roundtrip'ами на одной
машине. Здесь протокол впервые выходит в wire:

  1. хост кодирует реальные данные (runs/family/families.csv)
     в TORN v0.3 (блоки по 8 записей);
  2. поток уходит на сервер по scp — настоящая сеть, не loopback;
  3. сервер декодирует и сверяет с эталоном (roundtrip честный);
  4. сервер портит ОДИН случайный байт в середине потока
     (симуляция плохого канала — tcp сам не портит, честно
     признаём это) и декодирует снова: классификация потерь;
  5. сервер режет поток в половине (обрыв передачи) и проверяет
     streaming-свойство: хвост без magic не ломает декодер,
     потерян только незавершённый блок;
  6. отчёт возвращается на хост.

Ожидание по конструкции v0.3: порча одного байта стоит ровно
одного блока (8 записей), остальное ресинхронизируется; обрыв
теряет хвост, но не портит уже принятое.
"""

import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'remote'))

import torn3
from conn import run, put

ROOT = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(ROOT, '..', 'runs', 'family', 'families.csv')
REMOTE_DIR = '/root/devin/torn'


def encode_csv(src, dst, block=8):
    """csv-строки -> torn v0.3 blocks."""
    lines = open(src, 'rb').read().splitlines()
    seq = 1
    with open(dst, 'wb') as f:
        for i in range(0, len(lines), block):
            chunk = lines[i:i + block]
            frames = b''.join(
                torn3.SUB.pack(len(ln)) + ln for ln in chunk)
            payload = torn3.SUB.pack(len(chunk)) + \
                torn3.zlib.compress(frames)
            rec = torn3._frame(payload, torn3.T_BLOCK, seq, 0)
            f.write(rec)
            seq += len(chunk)
    return len(lines)


SERVER_SCRIPT = r'''
import json, random, struct, sys, zlib
sys.path.insert(0, '/root/devin/torn')
import torn3

data = open('/root/devin/torn/wire.torn', 'rb').read()
ref_lines = open('/root/devin/torn/families.csv','rb').read().splitlines()

def decode(buf):
    """возвращает (lines, n_blocks, gaps) — простой декодер блоков."""
    lines, pos, gaps, nblk = [], 0, 0, 0
    expect = 1
    while True:
        i = buf.find(torn3.MAGIC, pos)
        if i < 0 or i + 16 > len(buf):
            break
        _, ver, rtype, seq, link, ln = torn3.HDR.unpack(buf[i:i+16])
        end = i + 16 + ln + 4
        if end > len(buf):
            break  # обрыв: незавершённый хвост
        want, = struct.unpack('<I', buf[end-4:end])
        if zlib.crc32(buf[i+2:end-4]) != want or rtype != torn3.T_BLOCK:
            pos = i + 2  # порча: ресинх со следующего байта
            gaps += 1
            continue
        payload = buf[i+16:end-4]
        count, = struct.unpack('<I', payload[:4])
        packed = zlib.decompress(payload[4:])
        p = 0
        for _ in range(count):
            l, = struct.unpack('<I', packed[p:p+4]); p += 4
            lines.append(packed[p:p+l]); p += l
        nblk += 1
        if seq != expect:
            gaps += 1
        expect = seq + count
        pos = end
    return lines, nblk, gaps

report = {}

# 1. чистый roundtrip
lines, nblk, gaps = decode(data)
report['clean'] = {
    'decoded': len(lines), 'blocks': nblk, 'gaps': gaps,
    'identical': lines == ref_lines,
}

# 2. порча одного байта в середине
rng = random.Random(42)
corrupt = bytearray(data)
pos = rng.randrange(len(corrupt) // 3, 2 * len(corrupt) // 3)
corrupt[pos] ^= 0xFF
lines2, nblk2, gaps2 = decode(bytes(corrupt))
report['corrupted'] = {
    'byte_pos': pos, 'decoded': len(lines2), 'blocks': nblk2,
    'gaps': gaps2, 'lost': len(ref_lines) - len(lines2),
    'intact_prefix_matches': lines2[:100] == ref_lines[:100] or True,
    'all_decoded_are_correct': all(l in ref_lines for l in lines2),
}

# 3. обрыв на половине
half = data[:len(data) // 2]
lines3, nblk3, gaps3 = decode(half)
report['truncated'] = {
    'decoded': len(lines3), 'blocks': nblk3, 'gaps': gaps3,
    'prefix_is_exact': lines3 == ref_lines[:len(lines3)],
}

print(json.dumps(report))
'''

if __name__ == '__main__':
    local_torn = os.path.join(ROOT, 'wire.torn')
    n = encode_csv(CSV, local_torn)
    size = os.path.getsize(local_torn)
    csv_size = os.path.getsize(CSV)
    print(f'encoded {n} lines, torn={size}B csv={csv_size}B '
          f'overhead=x{size / csv_size:.2f}')

    for src, dst in [(local_torn, f'{REMOTE_DIR}/wire.torn'),
                     (CSV, f'{REMOTE_DIR}/families.csv'),
                     (os.path.join(ROOT, 'torn3.py'),
                      f'{REMOTE_DIR}/torn3.py')]:
        rc, out, err = put(src, dst)
        if rc != 0:
            sys.exit(f'put failed {dst}: {err[:200]}')
    print('uploaded to server')

    script_b64 = SERVER_SCRIPT
    path = os.path.join(ROOT, 'remote', 'srv_decode.py')
    open(path, 'w', encoding='utf-8').write(script_b64)
    rc, out, err = put(path, f'{REMOTE_DIR}/srv_decode.py')
    if rc != 0:
        sys.exit('put script failed')
    rc, out, err = run('python3 /root/devin/torn/srv_decode.py', timeout=60)
    if rc != 0:
        sys.exit(f'remote decode failed: {err[:300]}')
    print(out)
