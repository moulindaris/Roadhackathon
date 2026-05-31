# Fix emoji mojibake in templates
# The files were saved with UTF-8 emoji that got re-encoded as Windows-1252,
# producing garbled sequences like "ðŸŒ±" for each emoji.

import os

def mb(emoji_char):
    """Convert an emoji to its mojibake representation (UTF-8 bytes read as cp1252)."""
    return emoji_char.encode('utf-8').decode('cp1252', errors='replace')

EMOJI_LIST = [
    '\U0001F331',  # 🌱 seedling
    '⭐',      # ⭐ star
    '\U0001F4CB',  # 📋 clipboard
    '\U0001F52D',  # 🔭 telescope
    '\U0001F6E1',  # 🛡 shield
    '\U0001F440',  # 👀 eyes
    '\U0001F4CD',  # 📍 pin
    '⚠',      # ⚠ warning
    '\U0001F916',  # 🤖 robot
    '✅',      # ✅ check
    '\U0001F536',  # 🔶 orange diamond
    '\U0001F3C6',  # 🏆 trophy
    '\U0001F947',  # 🥇 gold medal
    '\U0001F948',  # 🥈 silver medal
    '\U0001F949',  # 🥉 bronze medal
    '\U0001F573',  # 🕳 hole
    '\U0001F6A7',  # 🚧 construction
    '\U0001F4A7',  # 💧 droplet
    '\U0001F6AB',  # 🚫 no entry
    '\U0001F4CD',  # 📍 pin (dup ok)
    '\U0001F4CA',  # 📊 bar chart
    '\U0001F4C8',  # 📈 chart up
    '\U0001F4C9',  # 📉 chart down
    '\U0001F4A1',  # 💡 bulb
    '\U0001F3AF',  # 🎯 target
    '\U0001F4C5',  # 📅 calendar
    '\U0001F525',  # 🔥 fire
    '\U0001F30A',  # 🌊 wave
    '\U0001F30D',  # 🌍 earth
    '\U0001F9E0',  # 🧠 brain
    '\U0001F6A8',  # 🚨 siren
    '\U0001F6F0',  # 🛰 satellite
    '\U0001F681',  # 🚁 helicopter
    '⚡',      # ⚡ lightning
    '\U0001F50D',  # 🔍 magnifier
    '\U0001F4B0',  # 💰 money
    '\U0001F4D2',  # 📒 ledger
    '\U0001F501',  # 🔁 repeat
    '\U0001F3C5',  # 🏅 medal
    '\U0001F6E4',  # 🛤 track
    '\U0001F4C3',  # 📃 page
    '\U0001F4CE',  # 📎 paperclip
    '\U0001F527',  # 🔧 wrench
    '\U0001F528',  # 🔨 hammer
    '\U0001F4F1',  # 📱 phone
    '\U0001F5A5',  # 🖥 desktop
    '\U0001F6B6',  # 🚶 walking
    '\U0001F4AF',  # 💯 hundred
    '\U0001F4CC',  # 📌 pushpin
    '\U0001F517',  # 🔗 link
    'ℹ',      # ℹ info
    '\U0001F514',  # 🔔 bell
    '\U0001F4E3',  # 📣 megaphone
    '\U0001F6A6',  # 🚦 traffic light
    '\U0001F4BB',  # 💻 laptop
    '\U0001F4DD',  # 📝 memo
    '\U0001F4E7',  # 📧 email
    '\U0001F4DE',  # 📞 phone receiver
    '❤',      # ❤ heart
    '\U0001F4C4',  # 📄 document
    '\U0001F310',  # 🌐 globe
    '\U0001F38F',  # 🎏 carp streamer
    '\U0001F3D7',  # 🏗 building construction
    '\U0001F9F1',  # 🧱 brick
    '\U0001F697',  # 🚗 car
    '\U0001F69A',  # 🚚 truck
    '\U0001F6A9',  # 🚩 flag
    '\U0001F4F8',  # 📸 camera
    '\U0001F4F0',  # 📰 newspaper
    '\U0001F465',  # 👥 group
    '\U0001F464',  # 👤 person
    '\U0001F466',  # 👦 boy
    '\U0001F4AA',  # 💪 muscle
    '\U0001F44D',  # 👍 thumbs up
    '\U0001F44B',  # 👋 wave
    '\U0001F91D',  # 🤝 handshake
    '\U0001F4B8',  # 💸 money wings
    '☔',      # ☔ umbrella rain
    '\U0001F327',  # 🌧 cloud rain
    '\U0001F4AE',  # 💮 white flower
    '\U0001F396',  # 🎖 medal ribbon
    '\U0001F3C4',  # 🏄 surfing
    '☀',      # ☀ sun
    '☁',      # ☁ cloud
    '⛅',      # ⛅ partly cloudy
    '\U0001F333',  # 🌳 tree
    '\U0001F334',  # 🌴 palm
    '\U0001F335',  # 🌵 cactus
    '\U0001F30E',  # 🌎 americas
    '\U0001F30F',  # 🌏 asia pacific
    '\U0001F9EA',  # 🧪 test tube
    '\U0001F52C',  # 🔬 microscope
    '\U0001F4F6',  # 📶 signal bars
    '\U0001F4E1',  # 📡 antenna
    '\U0001F4BB',  # 💻 laptop (dup)
    '\U0001F5C3',  # 🗃 card box
    '\U0001F5C4',  # 🗄 file cabinet
    '\U0001F512',  # 🔒 lock
    '\U0001F513',  # 🔓 unlock
    '\U0001F511',  # 🔑 key
    '\U0001F6AA',  # 🚪 door
    '\U0001F3E2',  # 🏢 office
    '\U0001F3E5',  # 🏥 hospital
    '\U0001F3EB',  # 🏫 school
    '\U0001F6E3',  # 🛣 motorway
    '⚓',      # ⚓ anchor
    '\U0001F6DF',  # 🛟 ring buoy
    '\U0001F9ED',  # 🧭 compass
    '\U0001F4E6',  # 📦 package
    '\U0001F4EC',  # 📬 mailbox open
    '\U0001F6BC',  # 🚼 baby symbol
]

# Also fix common text mojibake
TEXT_FIXES = [
    ('â', '—'),   # â€" → —
    ('â¦', '…'),   # â€¦ → …
    ('â', '’'),   # â€™ → '
    ('â', '‘'),   # â€˜ → '
    ('â', '“'),   # â€œ → "
    ('â', '”'),   # â€ → "
    ('Â·', '·'),         # Â· → ·
    ('Ã¢â¬â¢', '’'),  # Ã¢â¬â¢ → '
]

# Build replacement pairs: mojibake_string -> correct_emoji
REPLACEMENTS = []
seen = set()
for emoji in EMOJI_LIST:
    try:
        bad = emoji.encode('utf-8').decode('cp1252', errors='replace')
        if bad != emoji and bad not in seen and '?' not in bad:
            REPLACEMENTS.append((bad, emoji))
            seen.add(bad)
    except Exception:
        pass

# Also handle variation selector U+FE0F (️)
VS16 = '️'
try:
    vs_bad = VS16.encode('utf-8').decode('cp1252', errors='replace')
    if vs_bad != VS16 and '?' not in vs_bad:
        REPLACEMENTS.append((vs_bad, VS16))
except Exception:
    pass

FILES = [
    'templates/dashboard.html',
    'templates/detect.html',
    'templates/report.html',
    'templates/corruption.html',
]

for fname in FILES:
    if not os.path.exists(fname):
        print(f'SKIP: {fname}')
        continue
    with open(fname, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()
    original = content

    for bad, good in REPLACEMENTS:
        content = content.replace(bad, good)

    if content != original:
        with open(fname, 'w', encoding='utf-8') as f:
            f.write(content)
        diffs = sum(1 for bad, _ in REPLACEMENTS if bad in original)
        print(f'Fixed: {fname}  ({diffs} pattern types replaced)')
    else:
        print(f'Clean: {fname}')

print('Done.')
