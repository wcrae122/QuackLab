# QuackLab｜小鴨養成所

> 對應「彼得潘的 999 道 SwiftUI / UIKit / Flutter / Jetpack Compose App 謎題」**#225 結合圖片、文字、button 的 SwiftUI State / UIKit IBAction / Flutter setState 練習題**。

![QuackLab 首頁](docs/screenshots/01-home.png)

用 SwiftUI 做的像素小鴨養成 App：按下方四顆按鈕，小鴨的**像素動畫（圖片）**與**對話氣泡（文字）**會跟著改變，上方三條數值也即時更新。

- 狀態全部放在 `ContentView` 的 `@State private var game = PetGame()`，按鈕行為集中在 `PetGame.perform(_:)`，適合當作 SwiftUI State 的練習範本。
- 純 SwiftUI、無第三方套件；小鴨動畫使用 CC BY 4.0 的免費像素素材（見下方「素材與授權」）。
- 畫面文字盡量精簡，完整規則、按鈕效果與素材出處都收在右上角的 **說明** 頁。

## 四顆按鈕

| 按鈕 | 飽足 | 心情 | 親密度 | 小鴨動畫 | 反應文字 |
| --- | --- | --- | --- | --- | --- |
| 餵食 | +15 | +3 | +1 | Happy（跳跳） | 啊姆啊姆～ ／ 已吃飽時「吃不下啦～」 |
| 摸摸 | — | +12 | +1 | Happy（跳跳） | 再摸摸我嘛～ ／ 心情已滿時「最喜歡你了！」 |
| 散步 | −8 | +12 | +1 | Walk（走路） | 搖搖搖～出發！ ／ 飽足太低時「走不動了…」 |
| 睡覺 | — | +8 | +1 | Sleep（閉眼打呼） | 晚安…Zzz |

## 狀態規則

- **自動狀態**（沒有按鈕反應時）：飽足 < 25 → 小鴨褪色並說「肚子餓了…」；心情 < 25 → 「陪我玩嘛…」；飽足與心情都 ≥ 70 → 「今天心情超好！」；其餘顯示「嘎嘎～」。
- **親密度**：每次互動 +1（上限 100），達 15 / 35 / 60 升等：見習鴨鴨 → 黏人小鴨 → 搖搖鴨 → 鴨群之光。升等當下的氣泡改為「升等！Lv.N 稱號」。
- 數值上限 100、下限 0；按鈕反應持續約 2–3 秒後回到自動狀態。
- 狀態只存在記憶體中，重新開啟 App 會回到初始值；可從「說明 → 重新開始」重置。

## 畫面截圖

| 首頁（iPhone 18 Pro 模擬器，iOS 27.3） |
| --- |
| <img src="docs/screenshots/01-home.png" width="260"> |

## 執行

- 需求：Xcode 16+、iOS 18+（本專案以 Xcode 27.3 建置）。
- 用 Xcode 開啟 `QuackLab.xcodeproj`，選擇 `QuackLab` scheme 與任一 iPhone 模擬器執行即可，不需要安裝額外套件。
- `QuackLab.xcodeproj` 由 `python3 Tools/gen_xcodeproj.py` 產生（不需要 XcodeGen）；若新增或刪除 Swift 檔，重新執行一次即可。
- 小鴨動畫橫條、App 圖示與啟動畫面由 `python3 Tools/prepare_assets.py` 從 `Assets/free_pets_pack_frakassets/` 產生（需要 Pillow），已附上產好的 `Assets.xcassets`。
- 測試：`QuackLabTests/PetGameTests.swift` 共 5 個測試（餵食上限、散步變餓、摸摸加值、升等文字、重置），可在 Xcode 按 ⌘U 執行。

## 專案結構

```
QuackLab/
├── QuackLab.xcodeproj/            Xcode 專案（由 Tools/gen_xcodeproj.py 產生）
├── QuackLab/
│   ├── QuackLabApp.swift          App 進入點
│   ├── Info.plist
│   ├── Models/PetGame.swift       狀態、按鈕規則、升等門檻（純邏輯，可測試）
│   ├── Views/ContentView.swift    主畫面：@State、按鈕、對話氣泡、計時器
│   ├── Views/DuckSpriteView.swift 播 64px 像素動畫橫條
│   ├── Views/HelpSheet.swift      說明頁：按鈕效果、規則、素材、重新開始
│   ├── Support/Theme.swift        背景、狀態卡、進度條、按鈕樣式
│   └── Resources/Assets.xcassets  小鴨動畫橫條、App 圖示、啟動畫面、顏色
├── QuackLabTests/PetGameTests.swift
├── Tools/gen_xcodeproj.py         無依賴的 Xcode 專案產生器
├── Tools/prepare_assets.py        從素材包產生動畫橫條與圖示
├── Assets/free_pets_pack_frakassets/  小鴨素材原檔、LICENSE.txt、README.txt
├── docs/screenshots/01-home.png
├── CREDITS.md                     素材授權與出處
└── README.md
```

## 素材與授權

- 小鴨精靈動畫：**Free Pets Pack — 10 Cute Animated Pixel Art Animals** by **Frakassets**，授權 **CC BY 4.0**（<https://frakassets.itch.io/free-pets-pack>）。本專案使用 `duckling-yellow` 的 64px scroller 版本，將 `outline_lit` 與 `outline_shine` 疊合、裁成四條 South 面向的動畫橫條，未重繪像素圖。
- 其餘圖示為 Apple SF Symbols，介面元素由 SwiftUI 原生繪製。
- 詳細出處與變更說明見 [CREDITS.md](CREDITS.md)。
