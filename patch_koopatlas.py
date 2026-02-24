"""
patch_koopatlas.py — patches Koopatlas exportMap to auto-compress to LZ11
Run: python patch_koopatlas.py
"""
import os, shutil

BASE     = r"C:\Users\quinn\Desktop\Wii Hacks"
UI_PY    = os.path.join(BASE, "Koopatlas-Updated", "src", "ui.py")
LZ11_DST = os.path.join(BASE, "lz11.py")
LZ11_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lz11.py")

# 1. Copy lz11.py
print(f"lz11.py -> {LZ11_DST}")
if os.path.isfile(LZ11_DST):
    print("  Already there, skipping.")
elif os.path.isfile(LZ11_SRC):
    shutil.copy2(LZ11_SRC, LZ11_DST)
    print("  Copied.")
else:
    print("ERROR: lz11.py not found next to this script.")
    raise SystemExit(1)

# 2. Load file normalised to LF
print(f"\nPatching {UI_PY}")
with open(UI_PY, "rb") as f:
    raw = f.read()
crlf = b"\r\n" in raw
text = raw.replace(b"\r\n", b"\n").decode("utf-8")

# Check already patched
if "_lz11_compress" in text:
    print("  Already patched - nothing to do.")
    raise SystemExit(0)

# 3. Find the line "        KP.map.export(target)" inside exportMap
# and insert our block right after it.
MARKER = "        KP.map.export(target)\n\n    def screenshot"
INSERT_AFTER = "        KP.map.export(target)\n"

EXTRA = """\
        # Auto-compress to LZ11 after export
        try:
            import sys as _sys, os as _os
            _lz11_dir = _os.path.normpath(
                _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), '..'))
            if _lz11_dir not in _sys.path:
                _sys.path.insert(0, _lz11_dir)
            from lz11 import compress as _lz11_compress
            with open(target, 'rb') as _f:
                _raw = _f.read()
            if target.endswith('.kpbin'):
                _lz_target = target[:-6] + '_kpbin.LZ'
            else:
                _lz_target = target + '.LZ'
            QtWidgets.QMessageBox.information(self, 'Compressing',
                'Compressing to LZ11...\\nThis may take 1-2 minutes for large maps.')
            _compressed = _lz11_compress(_raw)
            with open(_lz_target, 'wb') as _f:
                _f.write(_compressed)
            QtWidgets.QMessageBox.information(self, 'Export Complete',
                'Exported: ' + _os.path.basename(target) +
                '\\n\\nCompressed: ' + _os.path.basename(_lz_target) +
                '\\n\\nCopy the .LZ file to SD:\\\\NewerSMBW\\\\Maps\\\\')
        except Exception as _e:
            QtWidgets.QMessageBox.warning(self, 'Compression Failed',
                'Export succeeded but LZ compression failed:\\n' + str(_e))
"""

if MARKER not in text:
    print("ERROR: Could not find insertion point in ui.py.")
    print("  Looking for: KP.map.export(target) followed by def screenshot")
    raise SystemExit(1)

# Insert after the KP.map.export(target) line (before def screenshot)
text = text.replace(
    INSERT_AFTER + "\n    def screenshot",
    INSERT_AFTER + EXTRA + "\n    def screenshot",
    1
)

# 4. Backup and write
backup = UI_PY + ".bak"
shutil.copy2(UI_PY, backup)
print(f"  Backup: {backup}")

out = text.encode("utf-8")
if crlf:
    out = out.replace(b"\n", b"\r\n")
with open(UI_PY, "wb") as f:
    f.write(out)

print("  Done! Restart Koopatlas and use File -> Export to auto-compress.")
