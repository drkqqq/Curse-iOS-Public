"""Run from the root of the patched source tree on Linux."""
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

# Exercise the exact frame calculation used by TabBarComponent without depending on UIKit.
tab = Path("submodules/TelegramUI/Components/TabBarComponent/Sources/TabBarComponent.swift").read_text()
assert 'self.liquidLensView.isHidden = classic' in tab
assert 'isSelected: classic && isItemSelected' in tab
geometry = tab[tab.index('let length = max(0.0, availableLength)'):tab.index('itemsLayout = TabBarItemsLayout(size: CGSize(width: length, height: height)')]
geometry = geometry.replace('component.items', 'items')
layout_test = """
import Foundation
for scale: CGFloat in [2, 3] {
    func floorToScreenPixels(_ x: CGFloat) -> CGFloat { floor(x * scale) / scale }
    for availableLength: CGFloat in [320, 375, 390, 402, 430, 844] {
        for count in 2...6 {
            let items = Array(0..<count)
            for height: CGFloat in [44, 49] {
""" + geometry + """
                precondition(frames.first!.minX == 0 && abs(frames.last!.maxX - availableLength) < 0.001)
                for frame in frames { precondition(frame.width >= 44 && frame.height >= 44) }
                for i in 1..<count { precondition(abs(frames[i].minX - frames[i-1].maxX) < 0.001) }
            }
        }
    }
}
print("120 classic tab layouts OK")
"""
with tempfile.TemporaryDirectory() as temp:
    file = Path(temp) / "layout.swift"
    file.write_text(layout_test)
    subprocess.run(["swift", str(file)], check=True)
for lang in ['ru','en','uk','ar']:
    folder = root / 'Strings' / lang
    for name in ['menu','interface']:
        for key, value in json.loads((folder / (name+'.json')).read_text()).items():
            assert 'ghostgram' not in value.lower(), (lang, key)

# Exercise the exact launch mask without UIKit or a live settings store.
display = Path('submodules/Display/Source/NavigationBar.swift').read_text()
menu = (root / 'Features/Appearance/Sources/Menu/GGAppearanceMenu.swift').read_text()
for key in ('enabled', 'tabs', 'header', 'pins', 'input', 'lists'):
    assert menu.count(f'.toggle(.global(CurseClassic.{key}Setting))') == 1
    assert f'{key}: {key}Setting.value' in display
    assert f'("appearance.classic.{key}", default: true, flags: [.requiresRestart])' in display
assert menu.count('isVisible: { _ in CurseClassic.enabledSetting.value }') == 5
options = display.split('public enum CurseClassic {', 1)[1]
options = options[options.index('public struct Options'):options.index('public static let active')]
with tempfile.TemporaryDirectory() as temp:
    file = Path(temp) / 'options.swift'
    file.write_text(options + """
for mask in 0..<64 {
    let bits = (0..<6).map { (mask & (1 << $0)) != 0 }
    let value = Options(enabled: bits[0], tabs: bits[1], header: bits[2], pins: bits[3], input: bits[4], lists: bits[5])
    let actual = [value.tabs, value.header, value.pins, value.input, value.lists]
    precondition(actual == (bits[0] ? Array(bits.dropFirst()) : Array(repeating: false, count: 5)))
}
print("64 classic interface combinations OK")
""")
    subprocess.run(['swift', str(file)], check=True)
