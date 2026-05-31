import glob

bad = ['Â·', 'â€"', 'â€¦', 'ðŸ', 'Â·', 'ðŸ¥', 'Loadingâ€¦', 'â"€']
all_clean = True
for fname in sorted(glob.glob('templates/*.html')):
    with open(fname, encoding='utf-8') as f:
        content = f.read()
    found = [p for p in bad if p in content]
    if found:
        print(f'BROKEN: {fname}: {found}')
        all_clean = False

if all_clean:
    print('All templates clean.')
