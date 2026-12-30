"""Cursé 0.3.0 • shared settings, native editors, favourites and Pulse."""
import json
from pathlib import Path

labels = {
 'title': ['Персонализация', 'Personalization', 'Персоналізація', 'التخصيص'],
 'subtitle': ['Тема, вкладки, бейдж и избранное', 'Theme, tabs, badge and favorites', 'Тема, вкладки, значок та обране', 'السمة والتبويبات والشارة والمفضلة'],
 'black': ['Чёрные панели и серебристые акценты в тёмных темах', 'Black panels and silver accents in dark themes', 'Чорні панелі та сріблясті акценти в темних темах', 'لوحات سوداء ولمسات فضية في السمات الداكنة'],
 'tabs': ['Изменить вкладки', 'Edit tabs', 'Змінити вкладки', 'تعديل التبويبات'],
 'clean': ['Скрыть Premium, Stars и Business', 'Hide Premium, Stars and Business', 'Сховати Premium, Stars і Business', 'إخفاء Premium وStars وBusiness'],
 'hidden': ['Другие пункты настроек', 'Other settings items', 'Інші пункти налаштувань', 'عناصر الإعدادات الأخرى'],
 'compact': ['Плотность компактного списка', 'Compact list density', 'Щільність компактного списку', 'كثافة القائمة المضغوطة'],
 'glow': ['Серебристое свечение', 'Silver glow', 'Сріблясте сяйво', 'توهج فضي'],
 'favorites': ['Избранное', 'Favorites', 'Обране', 'المفضلة'],
 'hint': ['Выбранные разделы появятся под поиском в настройках Cursé.', 'Selected sections appear below search in Cursé settings.', 'Обрані розділи з’являться під пошуком у налаштуваннях Cursé.', 'تظهر الأقسام المحددة أسفل البحث في إعدادات Cursé.'],
 'permission': ['Разрешение iOS','iOS permission','Дозвіл iOS','إذن iOS'],
 'background': ['Фоновый режим','Background mode','Фоновий режим','وضع الخلفية'],
 'duration': ['Фоновая работа за сеанс, с','Background time this session, s','Фонова робота за сеанс, с','وقت الخلفية بالثواني'],
 'limited': ['Тихая доставка','Quiet delivery','Тиха доставка','تسليم صامت'],
 'unknown': ['Не запрошено','Not requested','Не запитано','لم يُطلب'],
 'settings': ['Открыть настройки iOS','Open iOS settings','Відкрити налаштування iOS','فتح إعدادات iOS'],
 'interruptions': ['Прерывания аудио','Audio interruptions','Переривання аудіо','انقطاعات الصوت'],
 'banners': ['Баннеры','Banners','Банери','اللافتات'],
 'sound': ['Звук','Sound','Звук','الصوت']
}

def apply(base, replace):
    for i, lang in enumerate(('ru','en','uk','ar')):
        path = base/'Strings'/lang/'appearance.json'
        data = json.loads(path.read_text())
        data.update({'appearance.personal.'+key: values[i] for key, values in labels.items()})
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

    model = 'GGSettingsUI/Sources/Model/GGMenuSkeleton.swift'
    anchor = '    GGMenuRegistry.register(section: GGMenuSectionDescriptor(id: .appearanceTabs, screen: .category(.appearance), order: 100))'
    replace(model,anchor,anchor+'\n    CurseHome.register()')
    with (base/model).open('a') as file:
        file.write(r'''
enum CurseHome {
    static let home = GGMenuTabID("curse.personal")
    static let destinations: [GGMenuTabID] = [
        GGMenuTabID("appearance.classic"), .appearanceThemeBackground, .appearancePanels,
        .appearanceChatList, .appearanceIslandBadge, .appearanceProfileSettings,
        .moreSideloadPush, .moreFakeGifts
    ]
    static let links: [(GGMenuTabID, GGSetting<Bool>)] = destinations.map { tab in
        (tab, GGSetting<Bool>("curse.favorite." + tab.rawValue, default: false))
    }

    static func register() {
        GGMenuRegistry.register(tab: GGMenuTabDescriptor(
            id: home, parent: .category(.appearance),
            title: { GGStrings.Appearance.Personal.title },
            searchKeywords: { [GGStrings.Appearance.Personal.favorites, "Cursé Black"] }
        ), linkIn: .appearanceTabs, order: 10, subtitle: { GGStrings.Appearance.Personal.subtitle }, icon: .system("slider.horizontal.3"))
        let controls = GGMenuSectionID("curse.personal.controls")
        let favorites = GGMenuSectionID("curse.personal.favorites")
        GGMenuRegistry.register(section: GGMenuSectionDescriptor(id: controls, screen: .tab(home), order: 100))
        GGMenuRegistry.register(section: GGMenuSectionDescriptor(id: favorites, screen: .tab(home), order: 200,
            header: { GGStrings.Appearance.Personal.favorites }, footer: { _ in GGStrings.Appearance.Personal.hint }))
        for (index, pair) in links.enumerated() {
            let (tab, setting) = pair
            GGMenuRegistry.register(GGMenuRow(id: "curse.favorite." + tab.rawValue, section: favorites, order: 10 + index,
                title: { GGMenuStorage.shared.tabs[tab]?.title() ?? GGStrings.Appearance.Personal.title },
                kind: .toggle(.global(setting))))
        }
    }
}
''')
    screen = 'GGSettingsUI/Sources/Screens/GGMenuScreen.swift'
    anchor = '    var categoryEntries: [GGMenuEntry] = []'
    replace(screen,anchor,'''    // Use real tab links, keeping normal visibility checks and access handling.
    var shortcuts = [CurseHome.home]
    shortcuts += CurseHome.links.compactMap { $0.1.value ? $0.0 : nil }
    var shown = 0
    for tab in shortcuts {
        let id = "menu.link." + tab.rawValue
        guard let row = GGMenuStorage.shared.rowsById[id], ggMenuRowIsVisible(row, menuContext: menuContext) else { continue }
        if shown == 1 {
            result.entries.append(GGMenuEntry(id: .sectionHeader("curse.home.favorites"), key: GGMenuSortKey(section: 2, rank: 1, order: 1, tie: ""), section: 2, payload: .sectionHeader(GGStrings.Appearance.Personal.favorites), menuContext: menuContext))
        }
        let payload = ggMenuRowPayload(row: row, menuContext: menuContext, state: state, token: 0)
        result.entries.append(GGMenuEntry(id: .row(row.id), key: GGMenuSortKey(section: 2, rank: 1, order: shown * 2, tie: row.id), section: 2, payload: payload, menuContext: menuContext))
        shown += 1
    }
''' + anchor)
    theme(base, replace)
    interface(base, replace)
    pulse(base, replace)

def theme(base, replace):
    with (base/'GGCore/Sources/Settings/GGSetting.swift').open('a') as file:
        file.write('''
public enum CursePalette {
    public static let black = GGSetting<Bool>("curse.personal.black", default: false)
}
''')
    snapshot = 'Features/Appearance/Settings/Sources/GGAppearanceSnapshot.swift'
    replace(snapshot, '    public var amoled = false', '    public var silver = false\n    public var amoled = false')
    replace(snapshot, 'result.amoled = GGAppearanceSettings.amoled.value', '''result.silver = CursePalette.black.value
        result.amoled = result.silver || GGAppearanceSettings.amoled.value''')
    path = 'Features/Appearance/Sources/Theme/GGAppearanceTheme.swift'
    marker = '            inAppNotification = inAppNotification.withUpdated(fillColor: elevated)'
    replace(path,marker,marker+'''
            if snapshot.silver {
                let silver = UIColor(rgb: 0xd4d7de)
                list = list.withUpdated(itemAccentColor: silver)
                rootController = rootController.withUpdated(
                    tabBar: rootController.tabBar.withUpdated(selectedIconColor: silver, selectedTextColor: silver),
                    navigationBar: rootController.navigationBar.withUpdated(buttonColor: silver, accentTextColor: silver)
                )
            }''')
    nav = Path('submodules/Display/Source/NavigationBar.swift')
    nav.write_text(nav.read_text().replace('public enum CurseClassic {','''public enum CurseClassic {
    public static var darkPanel: CGFloat { return CursePalette.black.value ? 0.0 : 0.11 }'''))
def interface(base, replace):
    folder = 'Features/Interface/Sources/'
    settings = folder+'Settings/InterfaceSettings.swift'
    anchor = '    static let compactList = GGSetting<Bool>("interface.chatList.compact", default: false)'
    replace(settings, anchor,anchor+'''
    static let density = GGSetting<Double>("curse.personal.density", default: 16.0)
    static let clean = GGSetting<Bool>("curse.personal.clean", default: false)
    static let glow = GGSetting<Bool>("curse.personal.glow", default: false)''')
    snap = folder+'Core/InterfaceSnapshots.swift'
    replace(snap, '            rowScale *= 0.84\n            avatarScale *= 0.8', '''            let reduction = CGFloat(min(25.0, max(5.0, InterfaceSettings.density.value))) / 100.0
            rowScale *= 1.0 - reduction
            avatarScale *= 0.96 - reduction''')
    replace(snap, 'hiddenSettingsItems: Set(InterfaceSettings.hiddenSettingsItems.value),',
            'hiddenSettingsItems: Set(InterfaceSettings.hiddenSettingsItems.value).union(InterfaceSettings.clean.value ? ["premium", "stars", "business"] : []),')
    menu = folder+'Menu/InterfaceMenu.swift'
    anchor = '        InterfaceMenu.registerIslandBadge()'
    replace(menu,anchor,anchor+r'''
        let personal = GGMenuSectionID("curse.personal.controls")
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.black", section: personal, order: 10,
            title: { "Cursé Black" }, subtitle: { GGStrings.Appearance.Personal.black },
            kind: .toggle(.global(CursePalette.black))))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.classic", section: personal, order: 20,
            title: { GGStrings.Appearance.Classic.title }, kind: .action({ $0.open(tab: GGMenuTabID("appearance.classic")) })))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.tabs", section: personal, order: 30,
            title: { GGStrings.Appearance.Personal.tabs }, subtitle: { GGStrings.Interface.Menu.tabOrganizerInfo },
            kind: .action({ $0.push(GGTabBarScreens.makeOrganizer(context: $0.context)) })))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.panels", section: personal, order: 40,
            title: { GGStrings.Menu.Tab.Appearance.panels }, kind: .action({ $0.open(tab: .appearancePanels) })))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.badge", section: personal, order: 50,
            title: { GGStrings.Interface.Menu.islandBadge }, kind: .action({ $0.open(tab: .appearanceIslandBadge) })))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.chats", section: personal, order: 60,
            title: { GGStrings.Interface.Menu.compactList }, subtitle: { GGStrings.Menu.Tab.Appearance.chatList },
            kind: .action({ $0.open(tab: .appearanceChatList) })))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.clean", section: personal, order: 70,
            title: { GGStrings.Appearance.Personal.clean }, kind: .toggle(.global(InterfaceSettings.clean))))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.hidden", section: personal, order: 80,
            title: { GGStrings.Appearance.Personal.hidden },
            kind: .action({ $0.push(GGSettingsTabScreens.makeScreen(context: $0.context)) })))
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.pulse", section: personal, order: 90,
            title: { GGStrings.SideloadPush.Labs.counts }, kind: .action({ $0.open(tab: .moreSideloadPush) })))''')
    anchor = '        let tab = GGMenuTabID.appearanceChatList'
    replace(menu, anchor, anchor+r'''
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.density", section: .main(of: tab), order: 250,
            title: { GGStrings.Appearance.Personal.compact },
            kind: .slider(.global(InterfaceSettings.density), range: 5.0 ... 25.0, step: 1.0, format: { "−\(Int($0.rounded()))%" }),
            isVisible: { _ in InterfaceSettings.compactList.value }))''')
    anchor = '        let badgeOn: (GGMenuContext) -> Bool = { _ in InterfaceSettings.islandBadge.value }'
    replace(menu,anchor,anchor+'''
        GGMenuRegistry.register(GGMenuRow(id: "curse.personal.glow", section: main, order: 150,
            title: { GGStrings.Appearance.Personal.glow }, kind: .toggle(.global(InterfaceSettings.glow)), isVisible: badgeOn))''')
    renderer = folder+'IslandBadge/GGIslandBadgeRenderer.swift'
    replace(renderer, '        var border: Bool','        var glow: Bool\n        var border: Bool')
    replace(renderer, '                border: InterfaceSettings.islandBadgeBorder.value,','''                glow: InterfaceSettings.glow.value,
                border: InterfaceSettings.islandBadgeBorder.value,''')
    replace(renderer, '    static func defaultBadge()', '''    static func applyGlow(_ view: UIImageView, enabled: Bool) {
        view.layer.shadowColor = UIColor(white: 0.94, alpha: 1.0).cgColor
        view.layer.shadowOffset = .zero
        view.layer.shadowRadius = 3.0
        view.layer.shadowOpacity = enabled ? 0.65 : 0.0
    }

    static func defaultBadge()''')
    replace(renderer,'                self.badgeImageView.image = result.image','''                GGIslandBadgeRenderer.applyGlow(self.badgeImageView, enabled: config.glow)
                self.badgeImageView.image = result.image''')
    badge = folder+'IslandBadge/GGIslandBadge.swift'
    replace(badge,'            InterfaceSettings.islandBadgeBorder.signal','            combineLatest(InterfaceSettings.islandBadgeBorder.signal, InterfaceSettings.glow.signal)')
    replace(badge, '            self.imageView.image = self.image','''            self.imageView.image = self.image
            GGIslandBadgeRenderer.applyGlow(self.imageView, enabled: InterfaceSettings.glow.value)''')

def pulse(base, replace):
    path = 'Features/SideloadPush/Sources/'
    keep = path+'GGBackgroundKeepAlive.swift'
    replace(keep, '    private var isRunning = false', '''    private var clock = CursePulseClock()

    func metrics(reset: Bool = false) -> (seconds: Int, interruptions: Int) {
        self.lock.lock()
        defer { self.lock.unlock() }
        return self.clock.read(ProcessInfo.processInfo.systemUptime, reset: reset)
    }

    private var isRunning = false''')
    replace(keep,'    private func startPlayerLocked() {','''    private func startPlayerLocked() {
        self.clock.pause(ProcessInfo.processInfo.systemUptime)''')
    replace(keep, '                self.player = audioPlayer', '''                self.clock.start(ProcessInfo.processInfo.systemUptime)
                self.player = audioPlayer''')
    replace(keep,'                self.player?.pause()', '''                self.clock.pause(ProcessInfo.processInfo.systemUptime, interrupted: true)
                self.player?.pause()''')
    replace(keep,'        self.player = nil\n        self.isRunning = false', '''        self.clock.pause(ProcessInfo.processInfo.systemUptime)
        self.player = nil
        self.isRunning = false''',2)
    with (base/keep).open('a') as file:
        file.write('''
// Called under the existing player lock. No polling, timers or persistent data.
struct CursePulseClock {
    private var started: Double?
    private var total = 0.0
    private var interruptions = 0
    mutating func start(_ now: Double) {
        if started == nil { started = now }
    }
    mutating func pause(_ now: Double, interrupted: Bool = false) {
        guard let since = started else { return }
        total += max(0, now - since)
        started = nil
        if interrupted { interruptions += 1 }
    }
    mutating func read(_ now: Double, reset: Bool = false) -> (seconds: Int, interruptions: Int) {
        let duration = total + max(0, now - (started ?? now))
        let result = (Int(duration), interruptions)
        if reset {
            total = 0
            interruptions = 0
            if started != nil { started = now }
        }
        return result
    }
}
''')
    menu = path+'GGSideloadPushMenu.swift'
    replace(menu, 'import PromptUI', 'import PromptUI\nimport UIKit\nimport UserNotifications')
    anchor = '        let screen = GGMenuScreenID.tab(.moreSideloadPush)'
    replace(menu,anchor,anchor+'''
        GGMenuRegistry.register(GGMenuRow(
            id: "curse.pulse.check", section: GGSideloadPushMenu.localSection, order: 10,
            title: { GGStrings.SideloadPush.Labs.counts }, icon: .system("waveform.path.ecg"),
            kind: .action({ context in showDiagnostics(context) })
        ))''')
    replace(menu,'                _ = GGLocalNotificationDispatcher.shared.pulseCounts.read(reset: true)', '''                _ = GGBackgroundKeepAlive.shared.metrics(reset: true)
                _ = GGLocalNotificationDispatcher.shared.pulseCounts.read(reset: true)''')
    p = base/menu
    text = p.read_text()
    a = text.index('                let result = GGLocalNotificationDispatcher.shared.pulseCounts.read()')
    b = text.index('            })',a)
    p.write_text(text[:a]+'                showDiagnostics(context)\n'+text[b:]+r'''
private func showDiagnostics(_ context: GGMenuContext) {
    UNUserNotificationCenter.current().getNotificationSettings { status in
        DispatchQueue.main.async {
            let counts = GGLocalNotificationDispatcher.shared.pulseCounts.read()
            let clock = GGBackgroundKeepAlive.shared.metrics()
            func flag(_ value: Bool) -> String { value ? GGStrings.SideloadPush.Labs.enabled : GGStrings.SideloadPush.Labs.disabled }
            let permission: String
            switch status.authorizationStatus {
            case .authorized, .ephemeral: permission = GGStrings.SideloadPush.Labs.enabled
            case .provisional: permission = GGStrings.Appearance.Personal.limited
            case .denied: permission = GGStrings.SideloadPush.Labs.disabled
            default: permission = GGStrings.Appearance.Personal.unknown
            }
            let lines = [
                "\(GGStrings.Appearance.Personal.permission) · \(permission)",
                "\(GGStrings.Appearance.Personal.banners) · \(flag(status.alertSetting == .enabled))",
                "\(GGStrings.Appearance.Personal.sound) · \(flag(status.soundSetting == .enabled))",
                "\(GGStrings.Appearance.Personal.background) · \(flag(GGSideloadPushSettings.localKeepAlive.value))",
                "\(GGStrings.Appearance.Personal.duration) · \(clock.seconds)",
                "\(GGStrings.Appearance.Personal.interruptions) · \(clock.interruptions)",
                "\(GGStrings.SideloadPush.Labs.accepted) · \(counts.accepted)    \(GGStrings.SideloadPush.Labs.errors) · \(counts.errors)"
            ]
            let alert = UIAlertController(title: "Pulse", message: lines.joined(separator: "\n") + "\n\n" + GGStrings.SideloadPush.Labs.footer, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: GGStrings.Appearance.Personal.settings, style: .default) { _ in
                if let url = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(url) }
            })
            alert.addAction(UIAlertAction(title: "OK", style: .cancel))
            context.presentNative(alert)
        }
    }
}
''')
