import SwiftUI

extension Color {
    /// 主文字色：可可棕。
    static let cocoa = Color(red: 0.36, green: 0.25, blue: 0.11)
    /// 背景：奶油色到蜂蜜色。
    static let cream = Color(red: 1.0, green: 0.965, blue: 0.86)
    static let honey = Color(red: 1.0, green: 0.88, blue: 0.62)
}

/// 柔和漸層背景，加上兩顆模糊光暈。
struct BackgroundView: View {
    var body: some View {
        ZStack {
            LinearGradient(colors: [.cream, .honey], startPoint: .top, endPoint: .bottom)
            Circle()
                .fill(.white.opacity(0.40))
                .frame(width: 300, height: 300)
                .blur(radius: 10)
                .offset(x: 130, y: -300)
            Circle()
                .fill(Color(red: 0.66, green: 0.86, blue: 0.92).opacity(0.35))
                .frame(width: 340, height: 340)
                .blur(radius: 12)
                .offset(x: -140, y: 340)
        }
        .ignoresSafeArea()
    }
}

/// 小鴨頭上的對話氣泡。
struct SpeechBubble: View {
    let bubble: Bubble

    var body: some View {
        HStack(spacing: 6) {
            if let symbol = bubble.symbol {
                Image(systemName: symbol)
                    .font(.system(size: 14, weight: .bold))
                    .foregroundStyle(bubble.tint)
            }
            Text(bubble.text)
                .font(.system(size: 17, weight: .bold, design: .rounded))
                .foregroundStyle(Color.cocoa)
        }
        .padding(.horizontal, 18)
        .padding(.vertical, 10)
        .background(Capsule().fill(.white.opacity(0.94)))
        .overlay(Capsule().strokeBorder(bubble.tint.opacity(0.30), lineWidth: 1.5))
        .shadow(color: Color.cocoa.opacity(0.08), radius: 6, y: 3)
    }
}

/// 上方狀態卡：飽足、心情、親密度三條進度條與等級稱號。
struct StatusCard: View {
    let game: PetGame

    var body: some View {
        VStack(spacing: 10) {
            StatRow(title: "飽足", value: game.fullness, symbol: "fork.knife", tint: PetAction.feed.tint)
            StatRow(title: "心情", value: game.mood, symbol: "heart.fill", tint: PetAction.pet.tint)
            StatRow(title: "親密度", value: game.bond, symbol: "sparkles", tint: PetAction.sleep.tint)

            HStack(spacing: 5) {
                Image(systemName: "star.fill")
                    .font(.system(size: 10, weight: .bold))
                Text("Lv.\(game.level) · \(game.levelTitle)")
                    .font(.system(size: 12, weight: .bold, design: .rounded))
            }
            .foregroundStyle(PetAction.sleep.tint)
            .padding(.horizontal, 12)
            .padding(.vertical, 5)
            .background(Capsule().fill(PetAction.sleep.tint.opacity(0.12)))
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 12)
        .background(
            RoundedRectangle(cornerRadius: 24, style: .continuous)
                .fill(.white.opacity(0.74))
        )
        .overlay(
            RoundedRectangle(cornerRadius: 24, style: .continuous)
                .strokeBorder(.white.opacity(0.9), lineWidth: 1)
        )
        .shadow(color: Color.cocoa.opacity(0.10), radius: 12, y: 6)
        .animation(.spring(response: 0.4, dampingFraction: 0.8), value: game)
    }
}

/// 單條數值列：圖示、名稱、進度條、數字。
struct StatRow: View {
    let title: String
    let value: Double
    let symbol: String
    let tint: Color

    var body: some View {
        HStack(spacing: 8) {
            Image(systemName: symbol)
                .font(.system(size: 12, weight: .bold))
                .frame(width: 18)
                .foregroundStyle(tint)
            Text(title)
                .font(.system(size: 13, weight: .bold, design: .rounded))
                .frame(width: 46, alignment: .leading)
            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    Capsule().fill(tint.opacity(0.15))
                    Capsule()
                        .fill(
                            LinearGradient(
                                colors: [tint.opacity(0.70), tint],
                                startPoint: .leading,
                                endPoint: .trailing
                            )
                        )
                        .frame(width: barWidth(value: value, total: geo.size.width, height: geo.size.height))
                }
            }
            .frame(height: 10)
            Text("\(Int(value.rounded()))")
                .font(.system(size: 13, weight: .heavy, design: .rounded))
                .monospacedDigit()
                .frame(width: 30, alignment: .trailing)
        }
        .foregroundStyle(Color.cocoa)
    }

    private func barWidth(value: Double, total: CGFloat, height: CGFloat) -> CGFloat {
        guard value > 0 else { return 0 }
        return max(height, total * min(max(value, 0), 100) / 100)
    }
}

/// 底部四顆動作按鈕的樣式：圖示在上、文字在下。
struct PetButton: View {
    let action: PetAction
    let isActive: Bool
    let perform: () -> Void

    var body: some View {
        Button(action: perform) {
            VStack(spacing: 5) {
                Image(systemName: action.symbol)
                    .font(.system(size: 21, weight: .bold))
                    .frame(height: 24)
                Text(action.title)
                    .font(.system(size: 14, weight: .heavy, design: .rounded))
            }
            .frame(maxWidth: .infinity)
            .frame(height: 66)
            .foregroundStyle(action.tint)
            .background(
                RoundedRectangle(cornerRadius: 20, style: .continuous)
                    .fill(.white.opacity(isActive ? 0.96 : 0.80))
            )
            .overlay(
                RoundedRectangle(cornerRadius: 20, style: .continuous)
                    .strokeBorder(action.tint.opacity(isActive ? 0.85 : 0.22), lineWidth: isActive ? 2.5 : 1.5)
            )
            .shadow(color: Color.cocoa.opacity(isActive ? 0.14 : 0.07), radius: isActive ? 9 : 5, y: isActive ? 5 : 3)
        }
        .buttonStyle(PressableButtonStyle())
        .accessibilityLabel(action.title)
    }
}

/// 按下時縮小的彈性回饋。
struct PressableButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.92 : 1)
            .animation(.spring(response: 0.25, dampingFraction: 0.6), value: configuration.isPressed)
    }
}
