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
