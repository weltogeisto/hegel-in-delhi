"""Read a GGUF file's metadata (never its tensors) with the standard library only, inside the box.
    python3 ggufmeta.py /box/model/FILE.gguf /box/out/NAME
Writes NAME.meta.json (the general.* and tokenizer keys, arrays as their length) and NAME.chat_template.jinja (the template as it is in
the file, to be read before the file is first served: pc/LOCAL-MIND.md, Security 4)."""
import hashlib, json, struct, sys

path, out = sys.argv[1:3]
T = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'f', 7: '?', 10: 'Q', 11: 'q', 12: 'd'}
LIMIT = 64 * 1024 * 1024           # no single string or array header may claim more than this many bytes or items


def rd(f, fmt):
    n = struct.calcsize('<' + fmt)
    b = f.read(n)
    if len(b) != n:
        raise ValueError('file ends inside its metadata')
    return struct.unpack('<' + fmt, b)[0]


def string(f):
    n = rd(f, 'Q')
    if n > LIMIT:
        raise ValueError(f'a string claims {n} bytes')
    return f.read(n).decode('utf-8', 'replace')


def value(f, t, depth=0):
    if t in T:
        return rd(f, T[t])
    if t == 8:
        return string(f)
    if t == 9:
        et, n = rd(f, 'I'), rd(f, 'Q')
        if n > LIMIT or depth > 2:
            raise ValueError(f'an array claims {n} items')
        items = [value(f, et, depth + 1) for _ in range(n)]
        return {'array_of': et, 'length': n, 'first': items[:3] if et != 9 else None}
    raise ValueError(f'unknown value type {t}')


with open(path, 'rb') as f:
    if f.read(4) != b'GGUF':
        sys.exit('not a GGUF file')
    version, tensors, kvs = rd(f, 'I'), rd(f, 'Q'), rd(f, 'Q')
    if kvs > 100000:
        sys.exit(f'{kvs} metadata keys claimed')
    meta = {}
    for _ in range(kvs):
        k = string(f)
        meta[k] = value(f, rd(f, 'I'))
tpl = meta.get('tokenizer.chat_template')
keep = {k: v for k, v in meta.items() if k != 'tokenizer.chat_template' and not (isinstance(v, str) and len(v) > 2000)}
keep['_file'] = {'gguf_version': version, 'tensors': tensors, 'keys': kvs,
                 'chat_template_chars': len(tpl) if isinstance(tpl, str) else None,
                 'chat_template_sha256': hashlib.sha256(tpl.encode()).hexdigest() if isinstance(tpl, str) else None,
                 'other_templates': sorted(k for k in meta if 'chat_template' in k and k != 'tokenizer.chat_template')}
json.dump(keep, open(out + '.meta.json', 'w'), indent=1, ensure_ascii=False)
if isinstance(tpl, str):
    open(out + '.chat_template.jinja', 'w', encoding='utf-8').write(tpl)
g = lambda k: meta.get(k)
print(json.dumps({'architecture': g('general.architecture'), 'name': g('general.name'), 'basename': g('general.basename'),
                  'finetune': g('general.finetune'), 'size_label': g('general.size_label'), 'license': g('general.license'),
                  'base_model': [meta[k] for k in sorted(meta) if k.startswith('general.base_model.') and k.endswith('.name')][:3],
                  'quantized_by': g('general.quantized_by'), 'file_type': g('general.file_type'), **keep['_file']}, ensure_ascii=False))
