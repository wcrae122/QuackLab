import SwiftUI

/// #225 主畫面：用 `@State` 記住小鴨的數值、目前動畫與對話文字，
/// 按下底部按鈕後，圖片（像素動畫）與文字（對話氣泡）一起改變。
struct ContentView: View {
    @State private var game = PetGame()
    @State private var reaction: Reaction?
    @State private var reactionID = 0
    @State private var showHelp = false

    private var animation: PetAnimation { reaction?.animation ?? .idle }

    private var bubble: Bubble {
        if let reaction {
            return Bubble(text: reaction.text, symbol: reaction.symbol, tint: reaction.tint)
        }
        return game.idleBubble
    }

    private var bubbleKey: String { bubble.text }

    /// 只有開心的反應會讓小鴨跳起來，散步與睡覺維持原位。
    private var lift: CGFloat {
        switch reaction?.animation {
        case .happy: -8
        case .walk: -4
        default: 0
        }
    }

    var body: some View {
        ZStack {
            BackgroundView()
            VStack(spacing: 14) {
                header
                StatusCard(game: game)
                Spacer(minLength: 0)
                stage
                Spacer(minLength: 0)
                actionBar
            }
            .padding(.horizontal, 20)
            .padding(.top, 6)
            .padding(.bottom, 10)
        }
        .sheet(isPresented: $showHelp) {
            HelpSheet(onReset: reset)
        }
        .task(id: reactionID) {
            guard let reaction else { return }
            try? await Task.sleep(for: .seconds(reaction.duration))
            guard !Task.isCancelled, self.reaction != nil else { return }
            withAnimation(.easeInOut(duration: 0.25)) { self.reaction = nil }
        }
        .sensoryFeedback(.impact(weight: .light, intensity: 0.7), trigger: reactionID)
    }

    // MARK: - 標題列

    private var header: some View {
        HStack(alignment: .center) {
            VStack(alignment: .leading, spacing: 1) {
                Text("QuackLab")
                    .font(.system(size: 28, weight: .heavy, design: .rounded))
                    .foregroundStyle(Color.cocoa)
                Text("小鴨養成所")
                    .font(.system(size: 13, weight: .bold, design: .rounded))
                    .foregroundStyle(Color.cocoa.opacity(0.5))
            }
            Spacer()
            Button {
                showHelp = true
            } label: {
                Image(systemName: "questionmark.circle.fill")
                    .font(.system(size: 28))
                    .foregroundStyle(Color.cocoa.opacity(0.55))
                    .frame(width: 44, height: 44)
                    .contentShape(Rectangle())
            }
            .accessibilityLabel("說明")
        }
    }

    // MARK: - 中央舞台

    private var stage: some View {
        VStack(spacing: 10) {
            ZStack {
                SpeechBubble(bubble: bubble)
                    .id(bubbleKey)
                    .transition(
                        .asymmetric(
                            insertion: .scale(scale: 0.8).combined(with: .opacity),
                            removal: .opacity
                        )
                    )
            }
            .frame(height: 46)
            .animation(.spring(response: 0.35, dampingFraction: 0.7), value: bubbleKey)

            ZStack(alignment: .bottom) {
                Ellipse()
                    .fill(Color(red: 0.55, green: 0.78, blue: 0.45).opacity(0.28))
                    .frame(width: 272, height: 58)
                    .offset(y: -2)
                Ellipse()
                    .fill(Color.cocoa.opacity(0.16))
                    .frame(width: 140, height: 20)
                    .blur(radius: 2)
                    .offset(y: -4)
                DuckSpriteView(animation: animation, scale: 3.8)
                    .saturation(game.isHungry && reaction == nil ? 0.35 : 1)
                    .offset(y: lift)
                    .animation(.spring(response: 0.35, dampingFraction: 0.6), value: reaction == nil)
            }
            .frame(height: 64 * 3.8 + 10)
        }
    }

    // MARK: - 動作按鈕

    private var actionBar: some View {
        HStack(spacing: 10) {
            ForEach(PetAction.allCases) { action in
                PetButton(action: action, isActive: reaction?.action == action) {
                    tap(action)
                }
            }
        }
    }

    private func tap(_ action: PetAction) {
        var updated = game
        let next = updated.perform(action)
        withAnimation(.spring(response: 0.4, dampingFraction: 0.8)) {
            game = updated
        }
        reaction = next
        reactionID += 1
    }

    private func reset() {
        reaction = nil
        reactionID += 1
        withAnimation(.spring(response: 0.4, dampingFraction: 0.8)) {
            game.reset()
        }
    }
}

#Preview {
    ContentView()
}
