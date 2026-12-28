import SummitCore
import SwiftUI

/// The trail's elevation along the way: a flat filled profile with camps as
/// ticks; the walked part (up to `progress`) in accent.
struct TrailProfile: View {
    var mountain: Mountain
    var progress: Double = 0
    var ink: Color = Palette.ink2
    /// Side inset of the line (points), so the summit dot at the right end is not cut by the
    /// canvas edge (Sketch's boxed chart); 0 keeps the original drawing.
    var inset: CGFloat = 0

    var body: some View {
        Canvas { ctx, size in
            let pts = mountain.trail.points
            guard pts.count > 1 else { return }
            let lo = pts.map(\.elevation).min() ?? 0
            let hi = max(lo + 1, pts.map(\.elevation).max() ?? 1)
            // With an inset the summit is also held down from the box's lid, so the end dot sits
            // clear inside the corner (top 4 pt with no inset: the original drawing).
            let lid: CGFloat = inset > 0 ? max(4, inset * 0.75) : 4
            func p(_ t: Double, _ e: Double) -> CGPoint {
                CGPoint(x: inset + t * (size.width - 2 * inset), y: size.height - 2 - (e - lo) / (hi - lo) * (size.height - 2 - lid))
            }
            var area = Path()
            area.move(to: CGPoint(x: inset, y: size.height))
            for q in pts { area.addLine(to: p(q.t, q.elevation)) }
            area.addLine(to: CGPoint(x: size.width - inset, y: size.height))
            area.closeSubpath()
            ctx.fill(area, with: .color(ink.opacity(0.12)))
            var line = Path()
            for (i, q) in pts.enumerated() {
                if i == 0 { line.move(to: p(q.t, q.elevation)) } else { line.addLine(to: p(q.t, q.elevation)) }
            }
            ctx.stroke(line, with: .color(ink.opacity(0.7)), style: StrokeStyle(lineWidth: 1.4, lineJoin: .round))
            if progress > 0 {
                var walked = ctx
                walked.clip(to: Path(CGRect(x: 0, y: 0, width: size.width * progress, height: size.height)))
                walked.stroke(line, with: .color(Palette.accent), style: StrokeStyle(lineWidth: 2, lineJoin: .round))
            }
            for c in mountain.trail.camps {
                let x = inset + c.t * (size.width - 2 * inset)
                ctx.fill(Path(CGRect(x: x - 0.75, y: size.height - 5, width: 1.5, height: 5)), with: .color(ink.opacity(0.6)))
            }
            let top = p(1, mountain.trail.points.last?.elevation ?? hi)
            ctx.fill(Path(ellipseIn: CGRect(x: top.x - 3, y: top.y - 3, width: 6, height: 6)), with: .color(Palette.accent))
        }
        .accessibilityHidden(true)
    }
}
