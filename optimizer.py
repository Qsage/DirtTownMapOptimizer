"""Conservative, order-preserving Dirt Town paint and sculpt batching. Python 3.11+."""
import argparse, json, math, re, tomllib, os, tempfile
from pathlib import Path
from dataclasses import dataclass

SAFE = set(
    'tool material x z radius thickness points brush yaw_deg taper density layer hardness front height_min height_max curve'.split())
ROW = re.compile(r'^\s*\{[^\n]*\}\s*,?\s*$')
HEADER = re.compile(r'^\s*recipe\s*=\s*\[\s*(?:#.*)?$')
END = re.compile(r'^\s*\]\s*(?:#.*)?$')
NAME = re.compile(r'^(\s*name\s*=\s*)("(?:[^"\\]|\\.)*"|\'[^\']*\')(\s*(?:#.*)?)$', re.M)


def finite(v): return type(v) in (int, float) and math.isfinite(v)


def paint_eligible(r):
    if not isinstance(r, dict) or r.get('tool') != 'paint' or set(r) - SAFE: return False
    if not {'material', 'x', 'z', 'radius', 'thickness', 'points'} <= r.keys(): return False
    if not isinstance(r['material'], str) or not all(
        finite(r[k]) for k in ('x', 'z', 'radius', 'thickness')): return False
    p = r['points']
    return bool(isinstance(p, list) and p and all(
        isinstance(a, list) and len(a) == 3 and all(finite(v) for v in a) and a[2] == 0 for a in p) and p[0][:2] == [
                    r['x'], r['z']])


SCULPT_FIELDS = {'raise': 'thickness', 'lower': 'thickness', 'lift': 'thickness',
                 'flatten': 'weight', 'smooth': 'weight', 'terrace': 'weight',
                 'spread': None}
SCULPT_COMMON = {'tool', 'x', 'z', 'radius', 'hardness', 'points'}
SCULPT_EXTRA = {'raise': {'thickness'}, 'lower': {'thickness'}, 'lift': {'thickness'},
                'flatten': {'height', 'weight'}, 'smooth': {'weight'},
                'terrace': {'height', 'step', 'weight'}, 'spread': {'thickness'}}


def sculpt_eligible(r):
    if not isinstance(r, dict) or r.get('tool') not in SCULPT_FIELDS: return False
    tool = r['tool']
    if set(r) != SCULPT_COMMON | SCULPT_EXTRA[tool]: return False
    if not all(finite(v) for k, v in r.items() if k not in ('tool', 'points')): return False
    p = r['points']
    if not isinstance(p, list) or not p or not all(
        isinstance(a, list) and len(a) == 3 and all(finite(v) for v in a) for a in p): return False
    if p[0][:2] != [r['x'], r['z']]: return False
    f = SCULPT_FIELDS[tool]
    return p[0][2] == r[f] if f else all(a[2] == 0 for a in p)


def eligible(r, sculpt=True):
    return paint_eligible(r) or (sculpt and sculpt_eligible(r))


def val(v):
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, str): return json.dumps(v, ensure_ascii=False)
    if finite(v): return repr(v)
    if isinstance(v, list): return '[' + ', '.join(map(val, v)) + ']'
    raise ValueError('Unsupported paint parameter')


def signature(r, experimental=False):
    ignore = {'x', 'z', 'points'}
    if experimental and sculpt_eligible(r): ignore.add(SCULPT_FIELDS[r['tool']])
    return tuple(sorted((k, type(v).__name__, val(v)) for k, v in r.items() if k not in ignore))


def serialize(r, points, indent, ending, comma):
    r = dict(r);
    r['points'] = points;
    r['x'], r['z'] = points[0][:2]
    return indent + '{ ' + ', '.join(k + ' = ' + val(v) for k, v in r.items()) + ' }' + (',' if comma else '') + ending


def expanded(rows, sculpt=True, experimental=False):
    for r in rows:
        if eligible(r, sculpt):
            field = SCULPT_FIELDS.get(r['tool']) if experimental and sculpt_eligible(r) else None
            for p in r['points']:
                item = {**r, 'x': p[0], 'z': p[1], 'points': [p]}
                if field:
                    item[field] = p[2]
                yield item
        else:
            yield r


def verify(a, b, sculpt=True, experimental=False):
    from itertools import zip_longest
    sentinel = object()
    if {k: v for k, v in a.items() if k != 'recipe'} != {k: v for k, v in b.items() if k != 'recipe'}: raise ValueError(
        'Non-recipe data changed')
    if any(x != y for x, y in
           zip_longest(expanded(a['recipe'], sculpt, experimental), expanded(b['recipe'], sculpt, experimental),
                       fillvalue=sentinel)): raise ValueError('Recipe verification failed: output discarded')


def counts(d, tools=('paint',)):
    p = [r for r in d['recipe'] if isinstance(r, dict) and r.get('tool') in tools]
    return len(p), sum(len(r['points']) for r in p if isinstance(r.get('points'), list))


@dataclass
class Result:
    old_bytes: int;
    new_bytes: int;
    old_paint: int;
    new_paint: int;
    points: int
    old_sculpt: int = 0;
    new_sculpt: int = 0;
    sculpt_points: int = 0

    @property
    def saved(self): return 100 * (1 - self.new_bytes / max(1, self.old_bytes))


def optimize(text, limit=1024, rename=None, sculpt=True, experimental=False, progress_callback=None):
    report = progress_callback or (lambda percent, stage: None)
    report(5, "Parsing source TOML...")
    if not 1 <= limit <= 65536: raise ValueError('Batch size must be 1..65536')
    a = tomllib.loads(text);
    rows = a.get('recipe')
    if not isinstance(rows, list): raise ValueError('No recipe array found')
    out = [];
    pending = [];
    points = [];
    key = None;
    inside = False;
    seen = False

    def flush():
        nonlocal pending, points, key
        if len(pending) == 1:
            out.append(pending[0][0])
        elif pending:
            line, r = pending[0];
            last = pending[-1][0];
            ending = '\r\n' if last.endswith('\r\n') else '\n' if last.endswith('\n') else ''
            out.append(serialize(r, points, re.match(r'^\s*', line).group(), ending, last.rstrip().endswith(',')))
        pending = [];
        points = [];
        key = None

    lines = text.splitlines(keepends=True)
    total = max(1, len(text))
    processed = 0
    last_percent = 10
    report(10, "Optimizing strokes...")
    for line in lines:
        percent = 10 + int(65 * processed / total)
        if percent > last_percent:
            report(percent, "Optimizing strokes...")
            last_percent = percent
        processed += len(line)
        if not seen and HEADER.match(line): inside = True; seen = True; out.append(line); continue
        if inside and END.match(line): flush(); inside = False; out.append(line); continue
        r = None
        if inside and ROW.match(line) and 'tool' in line:
            try:
                r = tomllib.loads('r = [' + line.rstrip() + ']')['r'][0]
            except (ValueError, IndexError):
                pass
        try:
            k = signature(r, experimental) if eligible(r, sculpt) else None
        except ValueError:
            k = None
        if k is None or len(r['points']) > limit or limit == 1:
            flush();
            out.append(line);
            continue
        if k != key or len(points) + len(r['points']) > limit: flush()
        key = k;
        pending.append((line, r));
        points.extend(r['points'])
    flush();
    result = ''.join(out)
    report(75, 'Validating optimized TOML...')
    b = tomllib.loads(result);
    verify(a, b, sculpt, experimental)
    report(88, 'Checking map metadata...')
    if rename is not None:
        if not re.fullmatch(r'[a-z0-9_]+', rename): raise ValueError(
            'Map name: lowercase Latin letters, digits and underscores only')
        if 'name' not in a: raise ValueError('No top-level map name')
        result, num = NAME.subn(lambda m: m[1] + val(rename) + m[3], result, count=1)
        if num != 1: raise ValueError('Cannot safely rename map')
        c = tomllib.loads(result);
        verify({**a, 'name': rename}, c, sculpt, experimental)
    report(92, "Calculating statistics...")
    op, pts = counts(a);
    np, _ = counts(b)
    os_, sp = counts(a, SCULPT_FIELDS);
    ns, _ = counts(b, SCULPT_FIELDS)
    return result, Result(len(text.encode()), len(result.encode()), op, np, pts, os_, ns, sp)


def run(src, dst, limit=1024, rename=False, sculpt=True, experimental=False, progress_callback=None):
    report = progress_callback or (lambda percent, stage: None)
    report(0, "Reading source map...")
    src, dst = Path(src), Path(dst)
    if src.resolve() == dst.resolve(): raise ValueError('Source and destination must differ')
    if dst.exists(): raise FileExistsError('Destination already exists; choose a new file')
    raw = src.read_bytes();
    bom = raw.startswith(b'\xef\xbb\xbf');
    text = raw.decode('utf-8-sig')
    result, stats = optimize(text, limit, dst.stem if rename else None, sculpt, experimental, progress_callback=report)
    payload = (b'\xef\xbb\xbf' if bom else b'') + result.encode();
    stats.old_bytes = len(raw);
    stats.new_bytes = len(payload)
    # Exclusive create prevents overwriting an existing file.
    report(96, 'Writing optimized map...')
    with dst.open('xb') as f:
        f.write(payload)
    report(100, 'Complete')
    return stats


def main():
    p = argparse.ArgumentParser(description=__doc__);
    p.add_argument('source');
    p.add_argument('output');
    p.add_argument('--batch', type=int, default=1024);
    p.add_argument('--rename', action='store_true', help='Set map name to output filename stem');
    p.add_argument('--no-sculpt', action='store_true');
    p.add_argument('--experimental-sculpt', action='store_true',
                   help='Allow differing sculpt header strength; game behavior unverified');
    a = p.parse_args()
    s = run(a.source, a.output, a.batch, a.rename, not a.no_sculpt, a.experimental_sculpt);
    print(
        f'Paint: {s.old_paint:,} -> {s.new_paint:,}; points: {s.points:,}; size: {s.old_bytes:,} -> {s.new_bytes:,} bytes ({s.saved:.2f}% saved)')
    print(f'Sculpt: {s.old_sculpt:,} -> {s.new_sculpt:,}; points: {s.sculpt_points:,}')


if __name__ == '__main__': main()
