"""Run from the root of the patched source tree on Linux and macOS."""
from pathlib import Path
import json
import subprocess
import tempfile

root = Path("Ghostgram")
profile = root / "Features/ProfileExport/Sources"
registration = (profile / "GGProfileExportModule.swift").read_text()
for symbol in ["GGFakeGiftsHooks.register()", "GGFakeGiftsMenu.register()", "GGFakeGiftsLegacy.registerMigrations()"]:
    assert registration.count(symbol) == 1, symbol
for symbol in ["GGLocalStars.register()", "GGNickBadgeService.shared.start()"]:
    assert symbol not in registration, symbol
assert '("fakeGifts.isEnabled", default: false)' in (profile / 'FakeGifts/GGFakeGiftsStore.swift').read_text()
for lang in ['ru','en','uk','ar']:
    folder = root / "Strings" / lang
    assert json.loads((folder / "menu.json").read_text())["menu.tab.more.fakeGifts"] == "Cursé Labs"
    assert len([k for k in json.loads((folder / "sideloadPush.json").read_text()) if k.startswith("sideloadPush.labs.")]) == 9
src = (root / "Features/SideloadPush/Sources/GGLocalNotificationDispatcher.swift").read_text()
assert src.count("pulseCounts.record(") == 1
assert src.index("pulseCounts.record(") > src.index("private func scheduleLocalNotification(")
counter = src[src.index("final class CursePulseCounts {"):src.index("final class GGLocalNotificationDispatcher {")]
test = """
let counts = CursePulseCounts()
precondition(counts.read() == (0, 0))
DispatchQueue.concurrentPerform(iterations: 10000) { index in
    counts.record(success: index % 4 != 0)
}
precondition(counts.read() == (7500, 2500))
precondition(counts.read(reset: true) == (7500, 2500))
precondition(counts.read() == (0, 0))
counts.record(success: false)
precondition(counts.read() == (0, 1))
print("Pulse session counters OK")
"""
with tempfile.TemporaryDirectory() as temp:
    file = Path(temp) / "main.swift"
    file.write_text("import Foundation\nimport Dispatch\n" + counter + test)
    subprocess.run(["swiftc", "-swift-version", "5", str(file), "-o", temp + "/test"], check=True)
    subprocess.run([temp + "/test"], check=True)

graphics_imports = """import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif
"""
for lang in ['ru','en','uk','ar']:
    folder = root / 'Strings' / lang
    for name in ['menu','interface']:
        for key, value in json.loads((folder / (name+'.json')).read_text()).items():
            assert 'ghostgram' not in value.lower(), (lang, key)

# A saved preference from 0.3.0 must not register the removed UI or a stale shortcut.
for path in root.rglob('*.swift'):
    text = path.read_text(errors='replace')
    for key in ('CurseClassic', 'appearance.classic.', 'curse.personal.classic', 'GGStrings.Appearance.Classic.'):
        assert key not in text, (path, key)
for lang in ['ru','en','uk','ar']:
    assert not any(key.startswith('appearance.classic.') for key in json.loads((root/'Strings'/lang/'appearance.json').read_text()))
assert 'CursePalette.black' in (root/'Features/Appearance/Settings/Sources/GGAppearanceSnapshot.swift').read_text()
print("Native UI and Cursé Black checks OK")

# Simulate a background run, interruption, repeated start, reset and resumption.
keep = (root/'Features/SideloadPush/Sources/GGBackgroundKeepAlive.swift').read_text()
clock = keep[keep.index('struct CursePulseClock {'):]
snap = (root/'Features/Interface/Sources/Core/InterfaceSnapshots.swift').read_text()
scale = snap[snap.index('let reduction = CGFloat'):snap.index('        let previewLines = Int(InterfaceSettings.previewLines.value)')]
scale = scale.split('        }', 1)[0].replace('InterfaceSettings.density.value', 'setting')
test = """
var c = CursePulseClock()
c.start(10)
c.start(15)
c.pause(25, interrupted: true)
c.pause(30, interrupted: true)
precondition(c.read(40) == (15, 1))
c.start(50)
precondition(c.read(55, reset: true) == (20, 1))
precondition(c.read(58) == (3, 0))
c.pause(60)
precondition(c.read(80) == (5, 0))
for setting in [-1.0, 5, 16, 25, 100] {
    var rowScale: CGFloat = 1.0
    var avatarScale: CGFloat = 1.0
""" + scale + """
    precondition(rowScale >= 0.75 && rowScale <= 0.95)
    precondition(avatarScale >= 0.70 && avatarScale <= 0.92)
    if setting == 16 { precondition(abs(rowScale - 0.84) < 0.001 && abs(avatarScale - 0.8) < 0.001) }
}
print("Pulse clock and compact density OK")
"""
with tempfile.TemporaryDirectory() as temp:
    file = Path(temp)/'personal.swift'
    file.write_text(graphics_imports + clock + test)
    subprocess.run(['swift', str(file)], check=True)
for lang in ['ru','en','uk','ar']:
    data = json.loads((root/'Strings'/lang/'appearance.json').read_text())
    assert len([k for k in data if k.startswith('appearance.personal.') and data[k]]) == 19
assert 'CurseHome.register()' in (root/'GGSettingsUI/Sources/Model/GGMenuSkeleton.swift').read_text()
assert 'CurseHome.links.compactMap' in (root/'GGSettingsUI/Sources/Screens/GGMenuScreen.swift').read_text()
