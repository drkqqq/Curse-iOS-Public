"""Public builds only. The runner receives no Telegram developer parameters."""
from pathlib import Path
import plistlib
import re
import sys
import zipfile

def apply(folder):
    app = folder / 'AppDelegate.swift'
    scene = folder / 'SceneDelegate.swift'
    text = app.read_text()
    def change(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    change('        precondition(!testIsLaunched)', '''        guard let curseParameters = CurseLocalAPI.current else { return true }
        precondition(!testIsLaunched)''')
    change('let apiId: Int32 = buildConfig.apiId','let apiId: Int32 = curseParameters.id')
    change('let apiHash: String = buildConfig.apiHash','let apiHash: String = curseParameters.hash')
    change('UnauthorizedApplicationContext(apiId: buildConfig.apiId, apiHash: buildConfig.apiHash,',
           'UnauthorizedApplicationContext(apiId: apiId, apiHash: apiHash,')
    marker = '    func applicationWillTerminate(_ application: UIApplication) {'
    change(marker,marker+'\n        guard CurseLocalAPI.current != nil else { return }')
    assert 'buildConfig.apiHash' not in text
    assert text.count('buildConfig.apiId') == 1 and 'buildConfig.apiId == 1' in text
    app.write_text(text)
    text = scene.read_text()
    change('        self.isPrimaryScene = true','''        if CurseLocalAPI.current == nil {
            let setup = UIWindow(windowScene: windowScene)
            setup.rootViewController = CurseLocalSetupController()
            self.window = setup
            setup.makeKeyAndVisible()
            return
        }
        self.isPrimaryScene = true''')
    scene.write_text(text + '\n' + Path(__file__).with_name('LocalAPI.swift').read_text())

def add_settings(path):
    # The resulting IPA is signed locally after download.
    with zipfile.ZipFile(path, 'a', compression=zipfile.ZIP_DEFLATED) as z:
        prefix, = [name[:-len('Info.plist')] for name in z.namelist()
                   if re.fullmatch(r'Payload/[^/]+[.]app/Info.plist',name)]
        name = prefix + 'Settings.bundle/Root.plist'
        assert name not in z.namelist(), 'Merge settings before updating upstream'
        z.writestr(name, plistlib.dumps({'PreferenceSpecifiers': [
            {'Type': 'PSGroupSpecifier', 'Title': 'Cursé · Telegram API',
             'FooterText': 'Включи и перезапусти Cursé, чтобы заменить API ID и API Hash.'},
            {'Type':'PSToggleSwitchSpecifier', 'Key':'CurseChangeAPI',
             'Title':'Изменить параметры API', 'DefaultValue':False}
        ]}))

if __name__ == '__main__':
    if len(sys.argv) == 1:
        apply(Path('submodules/TelegramUI/Sources'))
    else:
        add_settings(sys.argv[1])
