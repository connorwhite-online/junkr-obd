import sys, importlib
sys.path.insert(0, '.')
mods = sys.argv[1].split(',')
out = ['<html><head><style>body{margin:10px;background:#fff;font-family:Liberation Sans} .fig{display:block;margin:8px 0 24px 0;border:1px dashed #ccc} h3{font-size:12px}</style></head><body>']
for m in mods:
    mod = importlib.import_module(m)
    for name in sorted(dir(mod)):
        if name.startswith('fig_') and (len(sys.argv) < 4 or name in sys.argv[3].split(',')):
            r = getattr(mod, name)()
            if not isinstance(r, str): r = r.svg()
            out.append('<h3>%s.%s</h3>' % (m, name))
            out.append(r.replace('<svg class="fig"', '<svg class="fig" style="width:680px"'))
out.append('</body></html>')
open(sys.argv[2], 'w').write(''.join(out))
