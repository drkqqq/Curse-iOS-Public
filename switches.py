"""One launch snapshot shared by the tab host, chat and settings screens."""
import json
from pathlib import Path

parts = ('tabs', 'header', 'pins', 'input', 'lists')
labels = {
    'ru': ('Классический интерфейс', 'Панели, закрепы и поле ввода',
           'Выключи классический интерфейс, чтобы вернуть обычный вид. Твой выбор сохранится. После изменений полностью закрой Cursé и открой снова.',
           'Нижняя панель', 'Верхняя панель', 'Закреплённые сообщения', 'Поле ввода', 'Списки настроек Cursé'),
    'en': ('Classic interface', 'Bars, pinned messages and input',
           'Turn off the classic interface to restore the usual look. Your choices are saved. Quit and reopen Cursé to apply changes.',
           'Tab bar', 'Navigation bar', 'Pinned messages', 'Message input', 'Cursé settings lists'),
    'uk': ('Класичний інтерфейс', 'Панелі, закріплені повідомлення та поле вводу',
           'Вимкни класичний інтерфейс, щоб повернути звичний вигляд. Твій вибір збережеться. Після змін повністю закрий Cursé та відкрий знову.',
           'Нижня панель', 'Верхня панель', 'Закріплені повідомлення', 'Поле вводу', 'Списки налаштувань Cursé'),
    'ar': ('الواجهة الكلاسيكية', 'الأشرطة والرسائل المثبتة وحقل الكتابة',
           'أوقف الواجهة الكلاسيكية لاستعادة المظهر المعتاد. ستبقى اختياراتك محفوظة. أغلق Cursé بالكامل وأعد فتحه لتطبيق التغييرات.',
           'شريط التبويبات', 'الشريط العلوي', 'الرسائل المثبتة', 'حقل الكتابة', 'قوائم إعدادات Cursé')
}

def apply(base, replace):
    keys = ('title', 'subtitle', 'footer') + parts
    for lang, values in labels.items():
        path = base / 'Strings' / lang / 'appearance.json'
        data = json.loads(path.read_text())
        assert len(keys) == len(values)
        data.update({'appearance.classic.' + k: v for k, v in zip(keys, values)})
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    names = ('enabled',) + parts
    display = Path('submodules/Display/Source/NavigationBar.swift')
    settings = '\n'.join(f'    public static let {n}Setting = GGSetting<Bool>("appearance.classic.{n}", default: true, flags: [.requiresRestart])' for n in names)
    properties = '\n'.join(f'        public let {n}: Bool' for n in parts)
    params = ', '.join(f'{n}: Bool' for n in names)
    init = '\n'.join(f'            self.{n} = enabled && {n}' for n in parts)
    args = ', '.join(f'{n}: {n}Setting.value' for n in names)
    display.write_text('import GGCore\n' + display.read_text() + f"""
public enum CurseClassic {{
{settings}

    public struct Options {{
{properties}
        init({params}) {{
{init}
        }}
    }}

    // Freeze geometry until relaunch so controllers and hit targets always agree.
    public static let active = Options({args})
}}
""")
    menu = """
        _ = CurseClassic.active
        let classicTab = GGMenuTabID("appearance.classic")
        let controls = GGMenuSectionID("appearance.classic.controls")
        GGMenuRegistry.register(tab: GGMenuTabDescriptor(
            id: classicTab, parent: .category(.appearance),
            title: { GGStrings.Appearance.Classic.title },
            searchKeywords: { [GGStrings.Appearance.Classic.title] }
        ), linkIn: .appearanceTabs, order: 425, subtitle: { GGStrings.Appearance.Classic.subtitle }, icon: .system("rectangle.split.3x1"))
        GGMenuRegistry.register(section: GGMenuSectionDescriptor(
            id: controls, screen: .tab(classicTab), order: 100,
            footer: { _ in GGStrings.Appearance.Classic.footer }
        ))
"""
    for order, name in enumerate(names, 1):
        title = 'title' if name == 'enabled' else name
        visible = '' if name == 'enabled' else ', isVisible: { _ in CurseClassic.enabledSetting.value }'
        menu += f"""        GGMenuRegistry.register(GGMenuRow(
            id: "appearance.classic.{name}", section: controls, order: {order * 100},
            title: {{ GGStrings.Appearance.Classic.{title} }},
            kind: .toggle(.global(CurseClassic.{name}Setting)){visible}
        ))
"""
    marker = '        GGAppearanceMenu.registerGlass()'
    replace('Features/Appearance/Sources/Menu/GGAppearanceMenu.swift', marker, menu + marker)
