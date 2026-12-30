"""Classic navigation, pinned messages and chat input. Preserve native controls and gestures."""
from pathlib import Path

def apply():
    root = Path('submodules/TelegramUI')
    nav = root / 'Components/NavigationBarComponent/Sources/NavigationBarComponent.swift'
    chat = root / 'Sources/ChatControllerNode.swift'
    field = root / 'Components/Chat/ChatTextInputPanelNode/Sources/ChatTextInputPanelNode.swift'

    def change(file, prefix, transform):
        text = file.read_text()
        matches = [line for line in text.splitlines() if line.strip().startswith(prefix) and 'isVisible: false' not in line]
        if len(matches) != 1:
            raise ValueError(f'{file.name}: expected one {prefix}, got {len(matches)}')
        old, = matches
        new = transform(old)
        if old == new or text.count(old) != 1:
            raise ValueError(f'No unique patch for {prefix}')
        file.write_text(text.replace(old, new))

    def flat(line):
        return line.replace('isInteractive: true, transition:', 'isInteractive: !CurseClassic.active.input, isVisible: !CurseClassic.active.input, transition:')

    # Keep custom cover tint on profile screens. Use a solid bar for ordinary navigation.
    change(nav, 'func update(component: NavigationBarComponent,', lambda line: line + """
            if CurseClassic.active.header {
                self.backgroundColor = component.theme.glassTintColor == nil
                    ? (component.theme.overallDarkAppearance ? UIColor(white: CurseClassic.darkPanel, alpha: 1.0) : UIColor(white: 0.96, alpha: 1.0))
                    : UIColor.clear
            }""")
    for prefix in ['leftButtonsBackgroundContainer.update(size:', 'background.update(size: frame.size,', 'backBackgroundContainer.update(size: backFrame.size,']:
        change(nav, prefix, lambda line: line.replace('isInteractive: true, transition:', 'isInteractive: !CurseClassic.active.header, isVisible: !CurseClassic.active.header || component.theme.glassTintColor != nil, transition:'))

    change(chat, 'transition.updateFrame(node: self.inputPanelBackgroundNode,', lambda line: line + """
        if CurseClassic.active.input {
            self.inputPanelBackgroundNode.backgroundColor = self.chatPresentationInterfaceState.theme.overallDarkAppearance
                ? UIColor(white: CurseClassic.darkPanel, alpha: 1.0) : UIColor(white: 0.96, alpha: 1.0)
        }""")
    change(field, 'self.attachmentButtonBackground.update(size:', flat)
    change(field, 'self.textInputContainerBackgroundView.update(size:', lambda line: line.replace(
        'isInteractive: isTextInputGlassInteractive, transition:',
        'isInteractive: isTextInputGlassInteractive, isVisible: !CurseClassic.active.input || isAgentLayout, transition:') + """
        if CurseClassic.active.input {
            self.textInputContainerBackgroundView.backgroundColor = isAgentLayout
                ? UIColor.clear : (interfaceState.theme.overallDarkAppearance ? UIColor(white: 0.20, alpha: 1.0) : UIColor.white)
            self.textInputContainerBackgroundView.layer.cornerRadius = isAgentLayout ? 0.0 : floor(minimalInputHeight * 0.5)
        }""")

    def swap(file, old, new, count=1):
        text = file.read_text()
        if text.count(old) != count:
            raise ValueError(f"{file.name}: expected {count} occurrences of {old!r}, found {text.count(old)}")
        file.write_text(text.replace(old, new))

    # Keep the host frame, the item hit map and the inset reported to each controller in sync.
    host = Path('submodules/TabBarUI/Sources/TabBarContollerNode.swift')
    swap(host, 'let tabBarSideInset: CGFloat\n        if isSystemLayout {', '''let tabBarSideInset: CGFloat
        if CurseClassic.active.tabs && sidePlacement == nil {
            tabBarBottomInset = max(params.layout.insets(options: []).bottom, keyboardBottomInset)
            tabBarSideInset = 0.0
        } else if isSystemLayout {''')
    tabs = root / 'Components/TabBarComponent/Sources/TabBarComponent.swift'
    swap(tabs, 'private let contextGestureContainerView: ContextControllerSourceView', '''private let classicPanel = UIView()
        private let classicSeparator = UIView()
        private let contextGestureContainerView: ContextControllerSourceView''')
    swap(tabs, 'self.addSubview(self.backgroundContainer)', '''self.classicPanel.isUserInteractionEnabled = false
            self.addSubview(self.classicPanel)
            self.classicPanel.addSubview(self.classicSeparator)
            self.addSubview(self.backgroundContainer)''')
    swap(tabs, 'let innerInset: CGFloat = 4.0', '''let classic = CurseClassic.active.tabs && component.axis == .horizontal
            let classicWidth = availableSize.width
            let innerInset: CGFloat = 4.0''')
    swap(tabs, 'var availableLength: CGFloat = availableSize.width', 'var availableLength: CGFloat = classic ? classicWidth : availableSize.width')
    swap(tabs, 'let tabsSize = itemsLayout.size', '''if classic && !component.items.isEmpty && search?.isActive != true {
                let height: CGFloat = component.isCompact ? 44.0 : 49.0
                let length = max(0.0, availableLength)
                let step = length / CGFloat(component.items.count)
                var frames: [CGRect] = []
                frames.reserveCapacity(component.items.count)
                for index in 0..<component.items.count {
                    let x = floorToScreenPixels(CGFloat(index) * step)
                    let end = floorToScreenPixels(CGFloat(index + 1) * step)
                    frames.append(CGRect(x: x, y: 0.0, width: end - x, height: height))
                }
                itemsLayout = TabBarItemsLayout(size: CGSize(width: length, height: height), itemFrames: frames)
            }
            let tabsSize = itemsLayout.size''')
    swap(tabs, 'isSelected: false,\n                        tintSelectedItem: component.tintSelectedItem,', '''isSelected: classic && isItemSelected,
                        tintSelectedItem: classic || component.tintSelectedItem,''')
    swap(tabs, 'self.liquidLensView.contentView.addSubview(itemComponentView)', '''let parent: UIView = classic ? self.contextGestureContainerView : self.liquidLensView.contentView
                    parent.addSubview(itemComponentView)''')
    swap(tabs, 'if itemComponentView.superview == nil {', '''if itemComponentView.superview == nil || previousComponent?.axis != component.axis {''')
    swap(tabs, 'transition.setFrame(view: self.backgroundContainer, frame: CGRect(origin: CGPoint(), size: size))', '''self.liquidLensView.isHidden = classic
            self.classicPanel.isHidden = !classic
            if classic {
                let dark = component.theme.overallDarkAppearance
                self.classicPanel.backgroundColor = UIColor(white: dark ? CurseClassic.darkPanel : 0.96, alpha: 1)
                self.classicSeparator.backgroundColor = UIColor(white: dark ? 1 : 0, alpha: 0.2)
                let bottom = min(60.0, max(0.0, component.outerInsets.bottom))
                self.classicPanel.frame = CGRect(x: 0, y: 0, width: size.width, height: size.height + bottom)
                self.classicSeparator.frame = CGRect(x: 0, y: 0, width: size.width, height: 1.0 / UIScreenScale)
            }
            transition.setFrame(view: self.backgroundContainer, frame: CGRect(origin: CGPoint(), size: size))''')
    swap(tabs, 'let titleBottomInset: CGFloat = component.isSystemLayout ? 7.0 : 8.0', 'let titleBottomInset: CGFloat = CurseClassic.active.tabs && availableSize.height <= 49.0 ? 2.0 : (component.isSystemLayout ? 7.0 : 8.0)')
    swap(tabs, 'floorToScreenPixels(20.0 - height * 0.5)', 'floorToScreenPixels((CurseClassic.active.tabs && availableSize.height <= 49.0 ? 17.0 : 20.0) - height * 0.5)')
    # The pinned row keeps the original accessibility labels, gestures, media and spoiler handling.
    pin = root / 'Sources/ChatPinnedMessageTitlePanelNode.swift'
    swap(pin, 'let panelHeight: CGFloat = 50.0', '''let panelHeight: CGFloat = CurseClassic.active.pins ? 44.0 : 50.0
        if CurseClassic.active.pins {
            self.backgroundColor = UIColor(white: interfaceState.theme.overallDarkAppearance ? CurseClassic.darkPanel : 0.96, alpha: 1.0)
        }''')
    swap(pin, 'contentLeftInset: CGFloat = leftInset + 18.0', 'contentLeftInset: CGFloat = leftInset + (CurseClassic.active.pins ? 10.0 : 18.0)', 2)
    swap(pin, 'textLineInset: CGFloat = 10.0', 'textLineInset: CGFloat = (CurseClassic.active.pins ? 9.0 : 10.0)', 2)
    swap(pin, 'rightInset: CGFloat = 14.0 + rightInset', 'rightInset: CGFloat = (CurseClassic.active.pins ? 38.0 : 14.0) + rightInset', 2)
    swap(pin, 'rightInset += self.actionButton.bounds.width - 14.0', 'rightInset += self.actionButton.bounds.width - (CurseClassic.active.pins ? 30.0 : 14.0)')
    swap(pin, 'rightInset: CGFloat = 18.0 + rightInset', 'rightInset: CGFloat = (CurseClassic.active.pins ? 13.0 : 18.0) + rightInset')
    swap(pin, 'var tapButtonRightInset: CGFloat = rightInset', 'var tapButtonRightInset: CGFloat = rightInset + (CurseClassic.active.pins ? 31.0 : 0.0)')
    swap(pin, 'y: 6.0), size: titleLayout.size', 'y: (CurseClassic.active.pins ? 3.0 : 6.0)), size: titleLayout.size', 2)
    swap(pin, 'y: 23.0), size: textLayout.size', 'y: (CurseClassic.active.pins ? 20.0 : 23.0)), size: textLayout.size')
    swap(pin, 'y: 29.0), size: barSize', 'y: (CurseClassic.active.pins ? 26.0 : 29.0)), size: barSize')
    swap(pin, 'contentLeftInset + 9.0, y: 7.0', 'contentLeftInset + 9.0, y: (CurseClassic.active.pins ? 4.0 : 7.0)')
    swap(pin, 'ImageCorners(radius: 8.0)', 'ImageCorners(radius: (CurseClassic.active.pins ? 4.0 : 8.0))')
    for y, name in [(19, 'closeButtonSize'), (13, 'listButtonSize'), (15, 'indicatorSize')]:
        swap(pin, f'y: {y}.0), size: {name}', f'y: CurseClassic.active.pins ? floor((panelHeight - {name}.height) * 0.5) : {y}.0), size: {name}')
    # Keep the original media/recording and edit actions. Only the ordinary attachment uses the clip.
    swap(field, 'PresentationResourcesChat.chatInputPanelAttachmentButtonImage(interfaceState.theme)',
         '(CurseClassic.active.input ? UIImage(systemName: "paperclip", withConfiguration: UIImage.SymbolConfiguration(pointSize: 22, weight: .regular)) : nil) ?? PresentationResourcesChat.chatInputPanelAttachmentButtonImage(interfaceState.theme)', 2)
    swap(field, 'var attachmentButtonX: CGFloat = hideOffset.x + leftInset + leftMenuInset + 8.0',
         'var attachmentButtonX: CGFloat = hideOffset.x + leftInset + leftMenuInset + (CurseClassic.active.input ? 2.0 : 8.0)')
    swap(field, 'var insets = UIEdgeInsets(top: 0.0, left: 8.0, bottom: 0.0, right: 8.0)', 'var insets = UIEdgeInsets(top: 0.0, left: !CurseClassic.active.input || self.isAgentLayout ? 8.0 : 2.0, bottom: 0.0, right: 8.0)')
    swap(field, 'UIEdgeInsets(top: 5.0, left: 12.0, bottom: 4.0, right: 11.0)', 'UIEdgeInsets(top: 5.0, left: CurseClassic.active.input ? 10.0 : 12.0, bottom: 4.0, right: CurseClassic.active.input ? 10.0 : 11.0)')
    buttons = root / 'Components/Chat/ChatTextInputActionButtonsNode/Sources/ChatTextInputActionButtonsNode.swift'
    swap(buttons, 'isInteractive: true, isVisible: !isRecording && !self.hidesMicBackground', 'isInteractive: !CurseClassic.active.input, isVisible: !CurseClassic.active.input && !isRecording && !self.hidesMicBackground')
    change(buttons, 'self.expandMediaInputButtonBackgroundView.update(size:', flat)
    title = root / 'Components/ChatTitleView/Sources/ChatTitleView.swift'
    swap(title, 'tintColor: .init(kind: .panel), isInteractive: false, transition: componentTransition)', 'tintColor: .init(kind: .panel), isInteractive: false, isVisible: !CurseClassic.active.header, transition: componentTransition)')
