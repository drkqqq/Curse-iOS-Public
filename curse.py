"""Cursé 0.2.0 Alpha. Apply only to a fresh checkout of GhostGram v2 build 20021."""
import json
import labs
import branding
import classic
from pathlib import Path
import re
import subprocess
import sys

base = Path("Ghostgram")
ui = "GGSettingsUI/Sources/"
push = "Features/SideloadPush/Sources/"

def replace(file, old, new, n=1):
    p = base / file
    s = p.read_text()
    if s.count(old) != n:
        raise ValueError(f"{file}: expected {n} matches for {old[:65]!r}, got {s.count(old)}")
    p.write_text(s.replace(old, new))

def section(file, start, end, new=""):
    p = base / file
    s = p.read_text()
    a = s.index(start)
    b = s.index(end, a + len(start))
    p.write_text(s[:a] + new + s[b:])

def setting(file, key, old, new):
    replace(file, f'("{key}", default: {old}', f'("{key}", default: {new}')

# Preserve data keys, group names and links to the original source and licenses.
menu = ui + "Screens/GGMenuScreen.swift"
section(menu, '    (id: "rework", url:', '\n]', '')
section(menu, '    result.entries.append(GGMenuEntry(id: .sectionHeader("root.links")', '\n}\n\nprivate func ggBuildSectionEntries')
# No public community links in this alpha.
replace(menu, 'icon: GGMenuIcon)] = [\n\n]', 'icon: GGMenuIcon)] = []')
about = ui + "Screens/GGSettingsDataScreens.swift"
section(about, '    let _ = GGUpdateChecker.autoCheckEnabled', '    GGMenuRegistry.register(GGMenuRow(\n        id: "menu.about.version"')
section(about, '    GGMenuRegistry.register(GGMenuRow(\n        id: "menu.about.checkUpdates"', '    GGMenuRegistry.register(GGMenuRow(\n        id: "menu.about.source"')
replace(about, 'private let ggPrivacyPolicyUrl = "https://gconnect.cc/privacy"', '')
replace(about, 'https://github.com/Fuilex/GhostGram-v2"', 'https://github.com/drkqqq/Curse-iOS-Public"')
setting(ui+'Screens/GGUpdateChecker.swift','about.autoCheckUpdates','true','false')
setting('GGCore/Sources/Strings/GGLocalization.swift','core.language','""','"ru"')
icons = ui+"Style/GGMenuIcons.swift"
section(icons, '    if let image = UIImage(bundleImageName: ggHeaderGhostName)', '\n}\n\nprivate func ggRenderSettingsTile', '''
    guard let image = UIImage(bundleImageName: ggSettingsTileName) else {
        return UIImage(systemName: "c.circle.fill")?.withTintColor(color, renderingMode: .alwaysOriginal)
    }
    let rect = CGRect(x: 0, y: 0, width: side, height: side)
    return UIGraphicsImageRenderer(size: rect.size).image { _ in
        UIBezierPath(roundedRect: rect, cornerRadius: side * 0.225).addClip()
        image.draw(in: rect)
    }''')
section(icons,'    case .ghost:\n        if let image', '\n    }\n    guard let tinted', '''    case .ghost:
        tinted = UIImage(systemName: "c.circle")?.withTintColor(color, renderingMode: .alwaysOriginal)''')

# Opaque Telegram panels where supported. The user can restore the system style.
ap = 'Features/Appearance/Settings/Sources/GGAppearanceSettings.swift'
for k, old, new in [('kind','GGGlassKind.system.rawValue','GGGlassKind.telegram.rawValue'),
                    ('followSystem','true','false'),('transparency','50.0','0.0'),('interactive','true','false')]:
    setting(ap, 'appearance.liquidGlass.'+k, old, new)
section('Features/Appearance/Sources/Menu/GGAppearanceMenu.swift','        // Dedicated flexible Local Premium section', '        GGMenuRegistry.register(section: GGMenuSectionDescriptor(id: GGAppearanceMenu.profileInfo,')
# Keep bundled library notices. Do not initialize the proxy engine, storefront or remote services.
vpn = 'Features/Vless/Sources/GGVlessModule.swift'
replace(vpn,'        GGVlessModule.registerMenu()', '')
section(vpn,'        GGLifecycleHooks.rootControllersDidLoad.register', '\n    }\n\n    private static func registerMenu')
setting('Features/ProfileExport/Sources/NickBadge/GGNickBadgeService.swift','nickBadge.isEnabled','true','false')
setting('Features/RegDate/Sources/Settings/GGRegDateSettings.swift','regDate.show','true','false')
for module in ['GGRegDate','GGTikTok','GGCameraMasks']:
    replace('Features/Sources/GGFeatures.swift','        '+module+'Module.register()', '')
skeleton = ui+'Model/GGMenuSkeleton.swift'
section(skeleton,'        GGSkeletonTab(id: .moreVpn,','\n')

# Pulse uses local alerts only. Keep the existing silent audio opt-in and stop-on-disable.
p = push+'GGSideloadPushSettings.swift'
for key in ['showMessageText','showAvatars','shareDecryptKey']:
    setting(p,'sideloadPush.'+key,'true','false')
m = push+'GGSideloadPushMenu.swift'
section(m,'        GGMenuRegistry.register(section: GGMenuSectionDescriptor(\n            id: GGSideloadPushMenu.relaySection','        // MARK: Local Background')
mp = base/m
mp.write_text(mp.read_text().split('        // MARK: Web Push Relay (')[0].rstrip()+'\n    }\n}\n')
module = push+'GGSideloadPushModule.swift'
replace(module,' || GGSideloadPushSettings.webPushEnabled.value','')
replace(module,'            GGWebPushRegistrar.shared.attach(context: context)','')
replace(module,'            GGWebPushRegistrar.shared.detach(accountId: accountId)','')
section(module,'        self.settingsDisposables.add(\n            (GGSideloadPushSettings.webPushEnabled.signal','            |> distinctUntilChanged\n            |> deliverOnMainQueue).start(next: { suppress in', '''        self.settingsDisposables.add(
            (GGSideloadPushSettings.localKeepAlive.signal
''')
replace(push+'GGLocalNotificationDispatcher.swift','"Ghostgram"','"Cursé"',3)
# Stay local even when old exported settings contain a relay URL.
for path in [base/m,base/module]:
    assert 'GGWebPushRegistrar.' not in path.read_text()
assert 'sideloadPush.testLocal' in mp.read_text()
assert '("sideloadPush.localKeepAlive", default: false)' in (base/p).read_text()

# Keep native list controls readable when glass is turned off.
for file in ['GGMenuEntries.swift','GGChoiceListScreen.swift','GGSettingsDataScreens.swift']:
    p = base / ui / 'Screens' / file
    p.write_text(p.read_text().replace('systemStyle: .glass', 'systemStyle: .legacy'))
replace(push+'GGNotificationAvatarScreen.swift','self.previewTitleLabel.text = "Ghostgram"','self.previewTitleLabel.text = "Cursé"')
replace('Features/Interface/Sources/AppIcons/GGAppIconScreen.swift','?? "Ghostgram"','?? "Cursé"')
replace('Features/Interface/Sources/Menu/InterfaceMenu.swift','"GhostGram"','"Cursé"',2)
# The test is a timer, not proof of network delivery. Allow time to lock the screen.
replace(push+'GGLocalNotificationDispatcher.swift','UNTimeIntervalNotificationTrigger(timeInterval: 1.0, repeats: false)','UNTimeIntervalNotificationTrigger(timeInterval: 5.0, repeats: false)')
replace(push+'GGLocalNotificationDispatcher.swift','content.sound = .default','content.sound = GGSideloadPushSettings.soundEnabled.value ? .default : nil')
replace(push+'GGLocalNotificationDispatcher.swift','            if let context {\n                let _ = (context.engine.data.get','            if GGSideloadPushSettings.showAvatars.value, let context {\n                let _ = (context.engine.data.get')
scheduled = {'ru':'Заблокируй экран. Проверка через 5 секунд.', 'en':'Lock the screen. Test in 5 seconds.', 'uk':'Заблокуйте екран. Перевірка через 5 секунд.', 'ar':'اقفل الشاشة. سيصلك إشعار تجريبي خلال 5 ثوانٍ.'}

ru = {
    "menu.category.more": "Система",
    "menu.category.moreInfo": "Уведомления, язык и настройки Cursé",
    "menu.category.privacyInfo": "Статус, прочтение и видимость",
    "menu.category.messagesInfo": "История, отправка и просмотр сообщений",
    "menu.tab.more.sideloadPush": "Pulse · Уведомления",
    "menu.tab.more.sideloadPushInfo": "Фоновая работа, звук и фильтры",
    "menu.tab.more.ghostgramSettings": "Настройки Cursé",
    "menu.tab.more.aboutInfo": "Версия, исходный код и лицензии",
    "menu.settings.languageFooter": "Меняет язык раздела Cursé. Для основного приложения выбери язык в настройках Telegram.",
    "menu.root.searchPlaceholder": "Поиск по Cursé",
    "sideloadPush.menu.localHeader": "Pulse · Доставка",
    "sideloadPush.menu.localKeepAlive": "Уведомления в фоне",
    "sideloadPush.menu.localKeepAliveInfo": "Поддерживать соединение при блокировке экрана",
    "sideloadPush.menu.localFooter": "Pulse использует беззвучное аудио. Это увеличивает расход заряда. Если закрыть Cursé свайпом или iOS приостановит приложение, уведомления могут перестать приходить.",
    "sideloadPush.menu.testLocal": "Проверить уведомления",
    "sideloadPush.test.localBody": "Локальные уведомления включены. Для проверки фоновой доставки заблокируй экран и попроси прислать сообщение.",
    "sideloadPush.menu.optionsHeader": "Звук и фильтры",
}
en = {
    "menu.tab.more.sideloadPush":"Pulse · Notifications",
    "menu.tab.more.sideloadPushInfo":"Background delivery, sound and filters",
    "menu.category.moreInfo":"Notifications, language and Cursé settings",
    "menu.settings.languageFooter":"Changes the Cursé menu language. Use Telegram settings for the rest of the app.",
    "sideloadPush.menu.localHeader":"Pulse",
    "sideloadPush.menu.localKeepAlive":"Background notifications",
    "sideloadPush.menu.localFooter":"Pulse plays silent audio in the background and can increase battery use. Delivery may stop if you close Cursé or iOS suspends it.",
    "sideloadPush.test.localBody":"Local alerts work. Lock the screen and ask someone to send a message to test background delivery."
}
for lang in ['en','ru','ar','uk']:
    overrides = {'ru':ru,'en':en}.get(lang,{})
    seen=set()
    for path in (base/'Strings'/lang).glob('*.json'):
        if path.stem in ('nickBadge','vless','fakeGifts'): continue
        data=json.loads(path.read_text())
        for key,v in data.items():
            seen.add(key)
            if key=="sideloadPush.test.scheduled":
                v=scheduled[lang]
            elif key=='menu.about.licenseFooter':
                v={'ru':'Cursé · GNU GPL v2. Авторы и исходные проекты указаны в документации репозитория.',
                   'en':'Cursé · GNU GPL v2. See the repository documentation for credits and upstream sources.',
                   'uk':'Cursé · GNU GPL v2. Автори та вихідні проєкти вказані в документації репозиторію.',
                   'ar':'Cursé · GNU GPL v2. راجع وثائق المستودع لمعرفة المؤلفين والمشاريع الأصلية.'}[lang]
            elif key=='menu.root.version':
                v='0.2.0 Alpha · {version}'
            elif key=='menu.about.sourceCode':
                pass
            elif 'https://' not in v and '@' not in v:
                v=re.sub(r'\bGhost[Gg]ram(?: v2)?\b','Cursé',v)
            data[key]=overrides.get(key,v)
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    assert set(overrides)<=seen, set(overrides)-seen
branding.apply(base, replace)
classic.apply()
labs.apply(base, replace, section)
subprocess.run([sys.executable,'Ghostgram/Strings/generate.py'],check=True)
print('Cursé 0.2.0 Alpha settings applied')
