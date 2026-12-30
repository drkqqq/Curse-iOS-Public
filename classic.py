"""First pass at flat navigation and chat input. Preserve native controls and gestures."""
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
        return line.replace('isInteractive: true, transition:', 'isInteractive: false, isVisible: false, transition:')

    # Keep custom cover tint on profile screens. Use a solid bar for ordinary navigation.
    change(nav, 'func update(component: NavigationBarComponent,', lambda line: line + """
            self.backgroundColor = component.theme.glassTintColor == nil
                ? (component.theme.overallDarkAppearance ? UIColor(white: 0.11, alpha: 1.0) : UIColor(white: 0.96, alpha: 1.0))
                : UIColor.clear""")
    for prefix in ['leftButtonsBackgroundContainer.update(size:', 'background.update(size: frame.size,']:
        change(nav, prefix, lambda line: line.replace('isInteractive: true, transition:', 'isInteractive: false, isVisible: component.theme.glassTintColor != nil, transition:'))

    change(chat, 'transition.updateFrame(node: self.inputPanelBackgroundNode,', lambda line: line + """
        self.inputPanelBackgroundNode.backgroundColor = self.chatPresentationInterfaceState.theme.overallDarkAppearance
            ? UIColor(white: 0.11, alpha: 1.0) : UIColor(white: 0.96, alpha: 1.0)""")
    change(field, 'self.attachmentButtonBackground.update(size:', flat)
    change(field, 'self.textInputContainerBackgroundView.update(size:', lambda line: line.replace(
        'isInteractive: isTextInputGlassInteractive, transition:',
        'isInteractive: isTextInputGlassInteractive, isVisible: isAgentLayout, transition:') + """
        self.textInputContainerBackgroundView.backgroundColor = isAgentLayout
            ? UIColor.clear : (interfaceState.theme.overallDarkAppearance ? UIColor(white: 0.20, alpha: 1.0) : UIColor.white)
        self.textInputContainerBackgroundView.layer.cornerRadius = isAgentLayout ? 0.0 : floor(minimalInputHeight * 0.5)""")
