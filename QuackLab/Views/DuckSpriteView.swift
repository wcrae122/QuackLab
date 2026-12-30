import SwiftUI

/// 播放小鴨的像素動畫：Assets 裡每個動畫是一條 64px 的橫條，依 12 fps 輪播。
struct DuckSpriteView: View {
    let animation: PetAnimation
    let scale: CGFloat

    var body: some View {
        TimelineView(.periodic(from: .now, by: 1.0 / animation.fps)) { context in
            let elapsed = context.date.timeIntervalSinceReferenceDate
            let frame = Int(elapsed * animation.fps) % animation.frameCount
            Image(animation.imageName)
                .resizable()
                .interpolation(.none)
                .frame(
                    width: CGFloat(animation.frameCount) * 64 * scale,
                    height: 64 * scale,
                    alignment: .topLeading
                )
                .offset(x: -CGFloat(frame) * 64 * scale)
        }
        .frame(width: 64 * scale, height: 64 * scale, alignment: .topLeading)
        .clipped()
        .accessibilityHidden(true)
    }
}
