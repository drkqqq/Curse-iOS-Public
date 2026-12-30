"""Public-facing Cursé artwork. Preserve stored mode IDs and user-created badges."""
def apply(base, replace):
    ui = 'Features/Interface/Sources/'
    badge = ui + 'IslandBadge/'
    renderer = badge + 'GGIslandBadgeRenderer.swift'
    replace(renderer, 'string: "GHOSTGRAM"', 'string: "CURSÉ"')
    replace(renderer, 'trimmed.isEmpty ? "GhostGram"', 'trimmed.isEmpty ? "Cursé"')
    replace(renderer, 'if let ghost = UIImage(bundleImageName: "GGSettingsUI/Ghost"), let tinted = generateTintedImage(image: ghost, color: colors.foreground) {',
            'do {\n                    let tinted = curseMark(side: iconSide, color: colors.foreground)', 2)
    replace(renderer, '    static func parseHex(', '''    static func defaultBadge() -> UIImage? {
        // Force the built-in mode to avoid a recursive lookup for missing studio badges.
        var config = Configuration.current(accountPeer: nil, appIsDark: true)
        config.mode = "ghostgram"
        config.fitIsland = true
        return render(config)?.image
    }

    private static func curseMark(side: CGFloat, color: UIColor) -> UIImage {
        let side = max(1.0, side)
        return UIGraphicsImageRenderer(size: CGSize(width: side, height: side)).image { output in
            output.cgContext.scaleBy(x: side / 100.0, y: side / 100.0)
            let mark = UIBezierPath()
            mark.move(to: CGPoint(x: 86, y: 29))
            mark.addCurve(to: CGPoint(x: 9, y: 69), controlPoint1: CGPoint(x: 56, y: 8), controlPoint2: CGPoint(x: 6, y: 35))
            mark.addCurve(to: CGPoint(x: 84, y: 76), controlPoint1: CGPoint(x: 10, y: 106), controlPoint2: CGPoint(x: 62, y: 105))
            mark.addCurve(to: CGPoint(x: 26, y: 67), controlPoint1: CGPoint(x: 61, y: 94), controlPoint2: CGPoint(x: 25, y: 89))
            mark.addCurve(to: CGPoint(x: 77, y: 44), controlPoint1: CGPoint(x: 26, y: 45), controlPoint2: CGPoint(x: 58, y: 29))
            mark.close()
            mark.move(to: CGPoint(x: 70, y: 19))
            mark.addLine(to: CGPoint(x: 82, y: 3))
            mark.addLine(to: CGPoint(x: 94, y: 3))
            mark.addLine(to: CGPoint(x: 82, y: 19))
            mark.close()
            color.setFill()
            mark.fill()
        }
    }

    static func parseHex(''')
    replace(badge+'GGBadgeDocument.swift', 'UIImage(bundleImageName: "GGInterface/IslandBadgeGhostgram")', 'GGIslandBadgeRenderer.defaultBadge()', 2)
    replace(badge+'GGBadgeStudio.swift', '"Ghostgram"', '"Cursé"', 2)
    replace(ui+'Previews/GGContextMenuBlurPreviewView.swift', '"Чат Ghostgram" : "Ghostgram Chat"', '"Чат Cursé" : "Cursé Chat"')
    replace(renderer, 'proportional Ghost icon + balanced "GHOSTGRAM" label', 'Cursé mark and label')
    assert '"GHOSTGRAM"' not in (base / renderer).read_text()
