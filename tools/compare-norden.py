r"""Norden UI, old against new, file by file (2.0.0 was made from 1.2.6; Norden UI moves on).

    python -I compare-norden.py <old extracted archive> <new extracted archive> [--list]

Compares by SHA-256 and path, and prints what an update of Norden UI - Black has to look at: SWFs and Wheeler SVGs that are
new, changed or gone (each needs, or no longer needs, the recolour), files that only moved (same bytes, another path: no new
recolour), installer options that are new or gone, and the paths build-fomod.py names itself, when one of those is missing.
Reads only; the archives are somebody else's files and nothing in them is run.
"""
import collections
import hashlib
import os
import re
import sys

ART = ('.swf', '.svg')
# the paths and counts build-fomod.py relies on
NAMED = [r'Patches\Norden 1.2.3 16x9\SKSE\Plugins\moreHUD', r'Patches\Norden 1.2.3 21x9\SKSE\Plugins\moreHUD',
         r'Patches\Norden default 3D item position 1.1\MCM\Settings\SkyUI_SE.ini', r'fomod\ModuleConfig.xml']
SKYUI_INIS = 8


def tree(root):
    out = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(dp, f)
            h = hashlib.sha256()
            with open(p, 'rb') as handle:
                for block in iter(lambda: handle.read(1 << 20), b''):
                    h.update(block)
            out[os.path.relpath(p, root).lower()] = (h.hexdigest(), os.path.relpath(p, root))
    return out


def options(root):
    p = os.path.join(root, 'fomod', 'ModuleConfig.xml')
    if not os.path.isfile(p):
        return set()
    raw = open(p, 'rb').read()
    text = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig', 'replace')
    out, step = set(), ''
    for kind, name in re.findall(r'<(installStep|plugin) name="([^"]*)"', text):
        if kind == 'installStep':
            step = name
        else:
            out.add('%s > %s' % (step, name))
    return out


def main():
    args = [a for a in sys.argv[1:] if a != '--list']
    if len(args) != 2 or not all(os.path.isdir(a) for a in args):
        raise SystemExit(__doc__)
    old, new = (tree(a) for a in args)
    old_hashes = {h for h, _ in old.values()}
    new_hashes = {h for h, _ in new.values()}
    groups = collections.OrderedDict((k, []) for k in ('new', 'changed', 'moved here', 'gone', 'moved away', 'same'))
    for key, (h, shown) in new.items():
        groups['same' if key in old and old[key][0] == h else 'changed' if key in old else 'moved here' if h in old_hashes else 'new'].append(shown)
    for key, (h, shown) in old.items():
        if key not in new:
            groups['moved away' if h in new_hashes else 'gone'].append(shown)
    print('%-12s %6s %6s %6s' % ('', 'swf', 'svg', 'other'))
    for name, files in groups.items():
        ext = collections.Counter(os.path.splitext(f)[1].lower() for f in files)
        print('%-12s %6d %6d %6d' % (name, ext['.swf'], ext['.svg'], len(files) - ext['.swf'] - ext['.svg']))
    a, b = (options(x) for x in args)
    print('installer options: %d before, %d now' % (len(a), len(b)))
    for name in sorted(b - a):
        print('  + ' + name)
    for name in sorted(a - b):
        print('  - ' + name)
    for name in NAMED:
        if not os.path.exists(os.path.join(args[1], name)):
            print('build-fomod.py names a path that is not there now: ' + name)
    inis = sum(1 for k in new if k.startswith('patches' + os.sep) and k.endswith(os.sep.join(('mcm', 'settings', 'skyui_se.ini'))))
    if inis != SKYUI_INIS:
        print('build-fomod.py expects %d SkyUI_SE.ini files, there are %d' % (SKYUI_INIS, inis))
    if '--list' in sys.argv:
        for name in ('new', 'changed', 'moved here', 'gone'):
            for f in sorted(groups[name]):
                if f.lower().endswith(ART):
                    print('%s\t%s' % (name, f))


if __name__ == '__main__':
    main()
