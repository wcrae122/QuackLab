import SwiftUI

/// 四顆按鈕：每一顆都會改變數值、小鴨動畫與對話文字。
enum PetAction: String, CaseIterable, Identifiable {
    case feed, pet, walk, sleep

    var id: String { rawValue }

    var title: String {
        switch self {
        case .feed: "餵食"
        case .pet: "摸摸"
        case .walk: "散步"
        case .sleep: "睡覺"
        }
    }

    var symbol: String {
        switch self {
        case .feed: "fork.knife"
        case .pet: "hand.raised.fill"
        case .walk: "figure.walk"
        case .sleep: "moon.zzz.fill"
        }
    }

    var tint: Color {
        switch self {
        case .feed: Color(red: 0.95, green: 0.60, blue: 0.15)
        case .pet: Color(red: 0.94, green: 0.40, blue: 0.53)
        case .walk: Color(red: 0.24, green: 0.66, blue: 0.50)
        case .sleep: Color(red: 0.43, green: 0.46, blue: 0.86)
        }
    }
}

/// 小鴨的四種動畫，各自對應 Assets 裡的一條 64px 影格橫條。
enum PetAnimation: String {
    case idle, happy, walk, sleep

    var imageName: String { "duck_\(rawValue)" }

    var frameCount: Int {
        switch self {
        case .idle, .happy, .walk: 8
        case .sleep: 12
        }
    }

    var fps: Double { 12 }
}

/// 按下按鈕後的即時反應：動畫、持續時間、對話與圖示。
struct Reaction {
    let action: PetAction
    let animation: PetAnimation
    let duration: Double
    let text: String
    let symbol: String
    let tint: Color
}

/// 對話氣泡的內容。
struct Bubble {
    let text: String
    let symbol: String?
    let tint: Color
}

/// 小鴨的數值狀態。#225 的主角：ContentView 用 `@State` 持有它，
/// 每次按下按鈕都透過 `perform(_:)` 產生新的狀態、動畫與文字。
struct PetGame: Equatable {
    static let levels: [(threshold: Double, title: String)] = [
        (0, "見習鴨鴨"),
        (15, "黏人小鴨"),
        (35, "搖搖鴨"),
        (60, "鴨群之光"),
    ]

    var fullness: Double = 55
    var mood: Double = 80
    var bond: Double = 0

    /// 1-based 等級，依親密度門檻換算。
    var level: Int {
        (Self.levels.lastIndex { bond >= $0.threshold } ?? 0) + 1
    }

    var levelTitle: String { Self.levels[level - 1].title }

    var isHungry: Bool { fullness < 25 }
    var isLonely: Bool { mood < 25 }

    /// 沒有即時反應時，依數值顯示的狀態對話。
    var idleBubble: Bubble {
        if isHungry {
            return Bubble(text: "肚子餓了…", symbol: "fork.knife", tint: PetAction.feed.tint)
        }
        if isLonely {
            return Bubble(text: "陪我玩嘛…", symbol: "heart.fill", tint: PetAction.pet.tint)
        }
        if fullness >= 70 && mood >= 70 {
            return Bubble(text: "今天心情超好！", symbol: "sparkles", tint: PetAction.feed.tint)
        }
        return Bubble(text: "嘎嘎～", symbol: nil, tint: Color(red: 0.42, green: 0.30, blue: 0.14))
    }

    /// 按下按鈕：更新數值並回傳這次要顯示的反應。
    mutating func perform(_ action: PetAction) -> Reaction {
        let previousLevel = level
        bond = min(100, bond + 1)

        var reaction: Reaction
        switch action {
        case .feed:
            let wasFull = fullness >= 99
            fullness = min(100, fullness + 15)
            mood = min(100, mood + 3)
            reaction = Reaction(
                action: action, animation: .happy, duration: 2.4,
                text: wasFull ? "吃不下啦～" : "啊姆啊姆～",
                symbol: "fork.knife", tint: action.tint
            )
        case .pet:
            let wasMax = mood >= 99
            mood = min(100, mood + 12)
            reaction = Reaction(
                action: action, animation: .happy, duration: 2.2,
                text: wasMax ? "最喜歡你了！" : "再摸摸我嘛～",
                symbol: "heart.fill", tint: action.tint
            )
        case .walk:
            let wasTired = fullness <= 8
            fullness = max(0, fullness - 8)
            mood = min(100, mood + 12)
            reaction = Reaction(
                action: action, animation: .walk, duration: 2.6,
                text: wasTired ? "走不動了…" : "搖搖搖～出發！",
                symbol: "music.note", tint: action.tint
            )
        case .sleep:
            mood = min(100, mood + 8)
            reaction = Reaction(
                action: action, animation: .sleep, duration: 3.0,
                text: "晚安…Zzz",
                symbol: "moon.zzz.fill", tint: action.tint
            )
        }

        if level > previousLevel {
            reaction = Reaction(
                action: action, animation: reaction.animation, duration: reaction.duration,
                text: "升等！Lv.\(level) \(levelTitle)",
                symbol: "sparkles", tint: action.tint
            )
        }
        return reaction
    }

    mutating func reset() {
        self = PetGame()
    }
}
