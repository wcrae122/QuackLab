import SwiftUI

/// 說明頁：按鈕效果、規則與素材出處都放在這裡，主畫面只留必要資訊。
struct HelpSheet: View {
    @Environment(\.dismiss) private var dismiss
    let onReset: () -> Void

    @State private var confirmReset = false

    private let packURL = URL(string: "https://frakassets.itch.io/free-pets-pack")!

    var body: some View {
        NavigationStack {
            List {
                Section("按鈕效果") {
                    effectRow(.feed, "飽足 +15・心情 +3")
                    effectRow(.pet, "心情 +12")
                    effectRow(.walk, "飽足 −8・心情 +12")
                    effectRow(.sleep, "心情 +8")
                }

                Section("小提示") {
                    Text("每次互動親密度 +1，達 15 / 35 / 60 升等。")
                    Text("飽足低於 25 小鴨會餓肚子；心情低於 25 會討拍。")
                    Text("按鈕反應約 2–3 秒，之後回到依數值決定的狀態。")
                }

                Section("素材") {
                    Text("精靈動畫：Free Pets Pack by Frakassets（CC BY 4.0）")
                    Link("frakassets.itch.io/free-pets-pack", destination: packURL)
                }

                Section("狀態") {
                    Button("重新開始", role: .destructive) {
                        confirmReset = true
                    }
                }
            }
            .navigationTitle("說明")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("完成") { dismiss() }
                }
            }
            .confirmationDialog("要重新開始嗎？", isPresented: $confirmReset, titleVisibility: .visible) {
                Button("重新開始", role: .destructive) {
                    onReset()
                    dismiss()
                }
                Button("取消", role: .cancel) {}
            } message: {
                Text("飽足、心情與親密度都會回到初始值。")
            }
        }
    }

    private func effectRow(_ action: PetAction, _ detail: String) -> some View {
        HStack(spacing: 12) {
            Image(systemName: action.symbol)
                .font(.system(size: 15, weight: .bold))
                .foregroundStyle(action.tint)
                .frame(width: 24)
            Text(action.title)
                .font(.system(size: 15, weight: .bold, design: .rounded))
            Spacer()
            Text(detail)
                .font(.system(size: 14, design: .rounded))
                .foregroundStyle(.secondary)
        }
    }
}
