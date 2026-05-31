"""
Binary-level emoji mojibake fixer.
UTF-8 emoji bytes were misread as cp1252, then re-saved as UTF-8.
This script identifies and reverses that double-encoding.
"""
import os, glob

def make_fix_table():
    """Build a table of (broken_utf8_bytes -> correct_utf8_bytes) for all emoji and symbols
    that could have been mojibake'd through cp1252."""
    fixes = {}
    # All Unicode codepoints that could appear as emoji in these templates
    candidates = (
        list(range(0x0080, 0x0600)) +   # Latin/Greek/Cyrillic/Arabic — covers ·, —, …, smart quotes
        list(range(0x2000, 0x3000)) +   # general punctuation, arrows, etc.
        list(range(0x1F000, 0x1FFFF)) + # emoji block
        [0xFE0F, 0x26A0, 0x2705, 0x2B50, 0x274C]
    )
    for cp in candidates:
        try:
            char = chr(cp)
            utf8  = char.encode('utf-8')
            # Try to decode those bytes as cp1252
            mojibake = utf8.decode('cp1252')  # raises if any byte undefined in cp1252
            # Re-encode the mojibake chars as utf-8
            broken_utf8 = mojibake.encode('utf-8')
            if broken_utf8 != utf8 and len(broken_utf8) > len(utf8):
                fixes[broken_utf8] = utf8
        except (UnicodeDecodeError, UnicodeEncodeError):
            pass
    # Also handle bytes that are *undefined* in cp1252 (0x81, 0x8D, 0x8F, 0x90, 0x9D)
    # These become U+00xx in the mojibake (the C1 control chars)
    # For 4-byte emoji F0 9F XX YY where YY is undefined in cp1252:
    for hi in range(0x80, 0xC0):
        for lo in range(0x80, 0xC0):
            cp_base = 0x1F000 + (hi - 0x80) * 64 + (lo - 0x80)
            for cp in range(cp_base, cp_base + 64):
                if cp > 0x1FFFF:
                    break
                try:
                    char = chr(cp)
                    utf8 = char.encode('utf-8')
                    if len(utf8) != 4:
                        continue
                    # Check each byte: if any is undefined in cp1252 it raises
                    try:
                        mojibake = utf8.decode('cp1252')
                        broken = mojibake.encode('utf-8')
                        if broken != utf8:
                            fixes[broken] = utf8
                    except (UnicodeDecodeError, UnicodeEncodeError):
                        # One or more bytes undefined in cp1252.
                        # Manually handle: each byte either maps via cp1252 or stays as C1 control
                        broken_chars = ''
                        ok = True
                        for b in utf8:
                            try:
                                broken_chars += bytes([b]).decode('cp1252')
                            except UnicodeDecodeError:
                                # Undefined in cp1252 — maps to U+00xx (same codepoint)
                                broken_chars += chr(b)
                        broken = broken_chars.encode('utf-8')
                        if broken != utf8 and len(broken) > len(utf8):
                            fixes[broken] = utf8
                except Exception:
                    pass
    return fixes

FIXES = make_fix_table()

# Sort longest-match first to avoid partial replacements
SORTED_FIXES = sorted(FIXES.items(), key=lambda x: -len(x[0]))

def fix_file(path):
    with open(path, 'rb') as f:
        data = f.read()
    original = data
    for broken, correct in SORTED_FIXES:
        data = data.replace(broken, correct)
    if data != original:
        with open(path, 'wb') as f:
            f.write(data)
        return True
    return False

files = glob.glob('templates/*.html')
fixed = []
for fpath in sorted(files):
    if fix_file(fpath):
        fixed.append(fpath)
        print(f'Fixed: {fpath}')

if not fixed:
    print('No changes needed — all files clean.')
else:
    print(f'\nFixed {len(fixed)} file(s).')
