from pathlib import Path
import tempfile, subprocess, zipfile, plistlib
from local_api import add_settings

with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp)
    ipa = temp / "sample.ipa"
    with zipfile.ZipFile(ipa,'w') as archive:
        archive.writestr('Payload/App.app/Info.plist',b'example')
    add_settings(ipa)
    with zipfile.ZipFile(ipa) as archive:
        assert archive.testzip() is None
        settings = plistlib.loads(archive.read('Payload/App.app/Settings.bundle/Root.plist'))
        assert settings['PreferenceSpecifiers'][1]['Key'] == 'CurseChangeAPI'
        assert archive.read('Payload/App.app/Info.plist') == b'example'
    swift = temp / 'main.swift'
    swift.write_text(Path(__file__).with_name('LocalAPI.swift').read_text() + """
let sample = String(repeating: "A", count: 32)
let value = CurseAppParameters("123", sample)!
precondition(value.id == 123 && value.hash == sample.lowercased())
let roundtrip = try JSONDecoder().decode(CurseAppParameters.self, from: JSONEncoder().encode(value))
precondition(roundtrip == value)
for invalid in ["0","-1","2147483648","1a","","001"] {
    precondition(CurseAppParameters(invalid, sample) == nil)
}
for invalid in ["", "xyz", sample + "a", String(repeating: "0", count: 32), String(repeating: "x", count: 32)] {
    precondition(CurseAppParameters("1", invalid) == nil)
}
print("Local API validation and settings bundle OK")
""")
    subprocess.run(['swift', str(swift)], check=True)
