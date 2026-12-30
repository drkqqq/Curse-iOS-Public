"""Cursé Labs. Apply after the base UI patch, before generating GGStrings."""
import json

# Keep the existing per-account gift store. Do not register the balance or badge services.
def apply(base, replace, section):
    profile = 'Features/ProfileExport/Sources/GGProfileExportModule.swift'
    section(profile, '        // Nick badge: slots,', '        // Fake gifts: the profile')
    section(profile, '        // Local stars: the Stars balance', '        // «Локальный премиум»')
    skeleton = 'GGSettingsUI/Sources/Model/GGMenuSkeleton.swift'
    replace(skeleton, 'fakeGiftsInfo }, icon: .bundle("Chat/Context Menu/Gift"), emoji: "🎁"',
            'fakeGiftsInfo }, icon: .system("flask"), emoji: "🧪"')
    push = 'Features/SideloadPush/Sources/'
    dispatcher = push + 'GGLocalNotificationDispatcher.swift'
    replace(dispatcher, '    private var isAppActive = true', """    private var isAppActive = true
    let pulseCounts = CursePulseCounts()""")
    replace(dispatcher, 'final class GGLocalNotificationDispatcher {', """// Session totals across accounts. No message content, IDs or timestamps.
final class CursePulseCounts {
    private let lock = NSLock()
    private var accepted = 0
    private var errors = 0

    func record(success: Bool) {
        lock.lock()
        defer { lock.unlock() }
        if success { accepted += 1 } else { errors += 1 }
    }

    func read(reset: Bool = false) -> (accepted: Int, errors: Int) {
        lock.lock()
        defer { lock.unlock() }
        let counts = (accepted, errors)
        if reset {
            accepted = 0
            errors = 0
        }
        return counts
    }
}

final class GGLocalNotificationDispatcher {""")
    replace(dispatcher, '            if error == nil {\n                self.scheduleEmptyCleanup()', """            self.pulseCounts.record(success: error == nil)
            if error == nil {
                self.scheduleEmptyCleanup()""")
    menu = push + 'GGSideloadPushMenu.swift'
    replace(menu, '        let screen = GGMenuScreenID.tab(.moreSideloadPush)', r'''        let screen = GGMenuScreenID.tab(.moreSideloadPush)
        let labs = GGMenuSectionID("curse.labs.pulse")
        GGMenuRegistry.register(section: GGMenuSectionDescriptor(
            id: labs, screen: .tab(.moreFakeGifts), order: 310,
            header: { "Pulse" },
            footer: { _ in GGStrings.SideloadPush.Labs.footer }
        ))
        GGMenuRegistry.register(GGMenuRow(
            id: "curse.labs.settings", section: labs, order: 100,
            title: { GGStrings.SideloadPush.Labs.settings },
            kind: .action({ context in context.open(tab: .moreSideloadPush) })
        ))
        GGMenuRegistry.register(GGMenuRow(
            id: "curse.labs.counts", section: labs, order: 200,
            title: { GGStrings.SideloadPush.Labs.counts },
            kind: .action({ context in
                let result = GGLocalNotificationDispatcher.shared.pulseCounts.read()
                let label = GGSideloadPushSettings.localKeepAlive.value
                    ? GGStrings.SideloadPush.Labs.enabled : GGStrings.SideloadPush.Labs.disabled
                context.presentToast("\(label) · \(GGStrings.SideloadPush.Labs.accepted) \(result.accepted) · \(GGStrings.SideloadPush.Labs.errors) \(result.errors)")
            })
        ))
        GGMenuRegistry.register(GGMenuRow(
            id: "curse.labs.reset", section: labs, order: 300,
            title: { GGStrings.SideloadPush.Labs.reset },
            kind: .action({ context in
                _ = GGLocalNotificationDispatcher.shared.pulseCounts.read(reset: true)
                context.presentToast(GGStrings.SideloadPush.Labs.cleared)
            })
        ))''')
    keys = ['settings','counts','enabled','disabled','accepted','errors','reset','cleared','footer']
    labels = {
        'ru': ['Настроить уведомления','Проверить Pulse','Вкл.','Выкл.','Принято','Ошибок','Сбросить счётчики','Счётчики сброшены','Считаем запросы для сообщений со всех аккаунтов с момента запуска или сброса. Тест по таймеру не учитывается. Если iOS приняла запрос, это ещё не значит, что баннер появился.'],
        'en': ['Notification settings','Check Pulse','On','Off','Accepted','Errors','Reset counters','Counters reset','Message requests across all accounts since launch or reset. Timer tests are excluded. Acceptance by iOS does not guarantee a visible banner.'],
        'uk': ['Налаштувати сповіщення','Перевірити Pulse','Увімк.','Вимк.','Прийнято','Помилок','Скинути лічильники','Лічильники скинуто','Запити для повідомлень з усіх облікових записів від запуску або скидання. Тест за таймером не враховано. Прийнятий запит не гарантує показу банера.'],
        'ar': ['إعدادات الإشعارات','فحص Pulse','مفعّل','متوقف','مقبول','أخطاء','تصفير العدادات','تم تصفير العدادات','طلبات إشعارات الرسائل لكل الحسابات منذ التشغيل أو التصفير. لا يشمل اختبار المؤقت. قبول الطلب لا يضمن ظهور الإشعار.']
    }
    descriptions = {
        'ru': ('Локальные подарки и диагностика Pulse','Исходный код Cursé'),
        'en': ('Local gifts and Pulse diagnostics','Cursé source code'),
        'uk': ('Локальні подарунки та діагностика Pulse','Вихідний код Cursé'),
        'ar': ('هدايا محلية وتشخيص Pulse','شفرة Cursé المصدرية')
    }
    for lang, values in labels.items():
        folder = base / 'Strings' / lang
        def update(name, changes, new=False):
            path = folder / (name + '.json')
            data = json.loads(path.read_text())
            if not new and not changes.keys() <= data.keys():
                raise ValueError(f'Missing {lang} keys: {changes.keys()-data.keys()}')
            data.update(changes)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
        update('sideloadPush', {'sideloadPush.labs.'+k:v for k,v in zip(keys,values)}, True)
        update('menu', {'menu.tab.more.fakeGifts':'Cursé Labs',
                        'menu.tab.more.fakeGiftsInfo':descriptions[lang][0],
                        'menu.about.sourceCode':descriptions[lang][1]})
        if lang in ('ru','en'):
            ru = lang == 'ru'
            update('fakeGifts', {
                'fakeGifts.menu.enable':'Локальные подарки' if ru else 'Local gifts',
                'fakeGifts.menu.enableInfo':'Только на этом устройстве. Другие люди их не видят. Выключение скрывает подарки, сохраняя коллекцию.' if ru else 'Only you can see these on this device. Turning this off hides your collection without deleting it.',
                'fakeGifts.menu.list':'Моя коллекция' if ru else 'My collection',
                'fakeGifts.menu.add':'Добавить локально' if ru else 'Add locally'
            })
