import Foundation
#if canImport(UIKit)
import UIKit
import Security
#endif

// Only developer application parameters. Telegram handles account login separately.
struct CurseAppParameters: Codable, Equatable {
    let id: Int32
    let hash: String

    init?(_ rawID: String, _ rawHash: String) {
        let number = rawID.trimmingCharacters(in: .whitespacesAndNewlines)
        let digest = rawHash.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let value = Int32(number), value > 0, String(value) == number,
              digest.utf8.count == 32, digest.utf8.allSatisfy({ (48...57).contains($0) || (65...70).contains($0) || (97...102).contains($0) }),
              digest != String(repeating: "0", count: 32) else { return nil }
        self.id = value
        self.hash = digest.lowercased()
    }
}

#if canImport(UIKit)
enum CurseLocalAPI {
    private static var query: [String: Any] {
        return [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: (Bundle.main.bundleIdentifier ?? "Curse") + ".local-api.v1",
            kSecAttrAccount as String: "telegram-application",
            kSecAttrSynchronizable as String: false
        ]
    }

    private static func read() -> CurseAppParameters? {
        var request = query
        request[kSecReturnData as String] = true
        request[kSecMatchLimit as String] = kSecMatchLimitOne
        var item: CFTypeRef?
        guard SecItemCopyMatching(request as CFDictionary, &item) == errSecSuccess,
              let data = item as? Data,
              let saved = try? JSONDecoder().decode(CurseAppParameters.self, from: data)
        else { return nil }
        return CurseAppParameters(String(saved.id), saved.hash)
    }

    // One snapshot per process. Never start the network with placeholder parameters.
    static let current: CurseAppParameters? = {
        if UserDefaults.standard.bool(forKey: "CurseChangeAPI") { return nil }
        return read()
    }()

    static func save(_ params: CurseAppParameters) -> Bool {
        guard let data = try? JSONEncoder().encode(params) else { return false }
        let fields: [String: Any] = [
            kSecValueData as String: data,
            kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        ]
        let request = query.merging(fields) { _, value in value }
        var status = SecItemAdd(request as CFDictionary, nil)
        if status == errSecDuplicateItem {
            status = SecItemUpdate(query as CFDictionary, fields as CFDictionary)
        }
        guard status == errSecSuccess, read() == params else { return false }
        UserDefaults.standard.set(false, forKey: "CurseChangeAPI")
        return true
    }
}

final class CurseLocalSetupController: UIViewController {
    private let note = UILabel()
    private let button = UIButton(type: .system)

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground
        let title = UILabel()
        title.text = "Cursé"
        title.textAlignment = .center
        title.font = .systemFont(ofSize: 36, weight: .bold)
        note.font = .preferredFont(forTextStyle: .body)
        note.textColor = .secondaryLabel
        note.numberOfLines = 0
        note.textAlignment = .center
        note.text = "Для публичной сборки нужны API ID и API Hash твоего приложения с my.telegram.org/apps. Они сохраняются в Связке ключей на этом устройстве."
        button.setTitle("Настроить Telegram API", for: .normal)
        button.addTarget(self, action: #selector(editParameters), for: .touchUpInside)
        let stack = UIStackView(arrangedSubviews: [title, note, button])
        stack.axis = .vertical
        stack.spacing = 20
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: view.safeAreaLayoutGuide.centerYAnchor),
            stack.widthAnchor.constraint(equalTo: view.safeAreaLayoutGuide.widthAnchor, multiplier: 0.84),
            button.heightAnchor.constraint(greaterThanOrEqualToConstant: 48)
        ])
    }

    @objc private func editParameters() {
        let alert = UIAlertController(title: "Telegram API", message: "Только параметры приложения. Не вводи номер, пароль или код входа.", preferredStyle: .alert)
        alert.addTextField { field in
            field.placeholder = "API ID"
            field.keyboardType = .numberPad
        }
        alert.addTextField { field in
            field.placeholder = "API Hash"
            field.isSecureTextEntry = true
            field.autocapitalizationType = .none
            field.autocorrectionType = .no
            field.keyboardType = .asciiCapable
        }
        alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        alert.addAction(UIAlertAction(title: "Сохранить", style: .default) { [weak self, fields = alert.textFields] _ in
            guard let self = self, let fields = fields, fields.count == 2 else { return }
            defer { fields.forEach { $0.text = nil } }
            guard let params = CurseAppParameters(fields[0].text ?? "", fields[1].text ?? "") else {
                self.note.text = "Проверь API ID и API Hash. ID — положительное число, Hash — 32 символа от 0 до 9 и от a до f."
                return
            }
            guard CurseLocalAPI.save(params) else {
                self.note.text = "Не удалось записать данные в Связку ключей. Проверь подпись приложения и доступ к Keychain."
                return
            }
            self.note.text = "Сохранено. Полностью закрой Cursé свайпом и открой снова. Заменить параметры можно через Настройки iOS → Приложения → Cursé."
            self.button.setTitle("Изменить параметры", for: .normal)
        })
        present(alert, animated: true)
    }
}
#endif
