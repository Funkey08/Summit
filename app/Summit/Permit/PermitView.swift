import AppKit
import SummitCore
import SwiftUI

/// Beginning a climb: tear the pack tag off the trail permit, then "Ready to go".
/// Drag the orange tag away (or press Space / use the accessibility action).
struct PermitView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var pending: PendingClimb
    var initiallyTorn = false

    @State private var drag: CGSize = .zero
    @State private var torn = false
    @State private var falling = false
    @State private var stamped = false
    @FocusState private var focused: Bool

    private let threshold: CGFloat = 90

    var body: some View {
        let m = pending.mountain
        let facts = PeakFacts(mountain: m, look: pending.look)
        let number = PermitNumber.make(m.id + model.plan.task)
        ZStack {
            SceneHost(mountain: m, progress: 0, focusX: 0.6, look: pending.look)
                .ignoresSafeArea()
            Palette.ink.opacity(0.55).ignoresSafeArea()
                .onTapGesture { if !torn { model.cancelPermit() } }

            VStack(spacing: 30) {
                Spacer()
                HStack(spacing: 0) {
                    permitMain(m: m, facts: facts, number: number)
                    tag(m: m, number: number)
                }
                .frame(width: torn ? 560 : 780, height: 268)
                .mask {
                    // Ticket notches at the perforation (even-odd cut-outs).
                    NotchMask(seamFromTrailing: 210, radius: 9, active: !torn && drag == .zero)
                        .fill(style: FillStyle(eoFill: true))
                }
                .animation(Motion.respecting(reduceMotion, Motion.spring), value: torn)

                footer
                    .frame(height: 110, alignment: .top)
                Spacer()
            }
            .padding(40)

            Button {
                model.cancelPermit()
            } label: {
                Image(systemName: "xmark")
                    .font(.system(size: 13, weight: .bold))
                    .foregroundStyle(.white)
                    .frame(width: 32, height: 32)
                    .background(Circle().fill(Palette.glass))
            }
            .buttonStyle(PressableStyle())
            .keyboardShortcut(.cancelAction)
            .accessibilityLabel("Not yet")
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topTrailing)
            .padding(.top, 18)
            .padding(.trailing, 22)
        }
        .focusable()
        .focused($focused)
        .focusEffectDisabled()
        .onKeyPress(.space) {
            if !torn { tear() }
            return .handled
        }
        .onAppear {
            focused = true
            if initiallyTorn {
                torn = true
                falling = true
                stamped = true
            }
        }
    }

    // MARK: Parts

    private func permitMain(m: Mountain, facts: PeakFacts, number: String) -> some View {
        ZStack(alignment: .bottomTrailing) {
            VStack(alignment: .leading, spacing: 0) {
                Text("Trail permit · No. \(number)").kickerStyle(size: 11)
                Text(m.name)
                    .font(Typo.display(42))
                    .foregroundStyle(Palette.ink)
                    .lineLimit(1)
                    .minimumScaleFactor(0.6)
                    .padding(.top, 6)
                Text("\(m.trail.name) · \(SummitFormat.minutes(pending.minutes)) of focus")
                    .font(Typo.body(14))
                    .foregroundStyle(Palette.muted)
                    .lineLimit(1)
                    .padding(.top, 2)
                HStack(alignment: .top, spacing: 28) {
                    field("Set off", facts.setOff)
                    field("Summit", facts.top)
                    if let s = pending.look.season(for: m) {
                        field("Season", s.lookLabel)
                    } else {
                        field("Valid", "until the top")
                    }
                }
                .padding(.top, 18)
                Spacer(minLength: 10)
                if !model.plan.task.isEmpty {
                    HStack(spacing: 8) {
                        Text("For").kickerStyle(size: 10)
                        Text(model.plan.task)
                            .font(Typo.body(13.5, .medium))
                            .foregroundStyle(Palette.ink)
                            .lineLimit(1)
                    }
                }
            }
            .padding(.horizontal, 32)
            .padding(.vertical, 26)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .overlay(alignment: .topTrailing) {
                VStack(alignment: .trailing, spacing: 6) {
                    Text("Trail profile").kickerStyle(size: 9.5)
                    TrailProfile(mountain: m)
                        .frame(width: 170, height: 58)
                    Text("\(facts.gain) · \(m.trail.camps.count) stops")
                        .font(Typo.body(11.5))
                        .foregroundStyle(Palette.muted)
                }
                .padding(.top, 28)
                .padding(.trailing, 30)
            }

            // The stamp lands when the tag comes off.
            Text("Issued")
                .font(Typo.body(15, .bold))
                .tracking(3.5)
                .textCase(.uppercase)
                .foregroundStyle(Palette.accentDeep)
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
                .overlay(RoundedRectangle(cornerRadius: 4).strokeBorder(Palette.accent, lineWidth: 2.5))
                .rotationEffect(.degrees(-8))
                .scaleEffect(stamped ? 1 : 1.6)
                .opacity(stamped ? 1 : 0)
                .padding(.trailing, 26)
                .padding(.bottom, 24)
                .animation(Motion.respecting(reduceMotion, .spring(response: 0.28, dampingFraction: 0.55)), value: stamped)
        }
        .background {
            PermitShape(tornEdge: torn)
                .fill(Palette.shadow)
                .offset(y: 6)
            PermitShape(tornEdge: torn)
                .fill(Palette.paper)
        }
    }

    private func field(_ k: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(k).kickerStyle(size: 10)
            Text(v).font(Typo.body(17, .medium)).monospacedDigit().foregroundStyle(Palette.ink)
        }
    }

    private func tag(m: Mountain, number: String) -> some View {
        let pull = hypot(drag.width, drag.height)
        let strain = min(1, pull / threshold)
        let date = Date().formatted(.dateTime.day().month(.abbreviated))
        return VStack(alignment: .leading, spacing: 0) {
            Text("Pack tag").kickerStyle(.white.opacity(0.9), size: 10.5)
            Text(number)
                .font(Typo.body(38, .bold))
                .monospacedDigit()
                .foregroundStyle(.white)
                .padding(.top, 10)
            Text("\(PeakFacts.shortName(m.name)) · \(date)")
                .font(Typo.body(13, .medium))
                .foregroundStyle(.white.opacity(0.92))
                .lineLimit(2)
            Spacer()
            HStack(spacing: 6) {
                Image(systemName: "hand.draw").font(.system(size: 12, weight: .semibold))
                Text("Tear off").font(Typo.body(12, .semibold))
            }
            .foregroundStyle(.white.opacity(0.85 - strain * 0.5))
        }
        .padding(.horizontal, 24)
        .padding(.vertical, 28)
        .frame(width: 210, height: 268, alignment: .topLeading)
        .background {
            UnevenRoundedRectangle(topLeadingRadius: 0, bottomLeadingRadius: 0, bottomTrailingRadius: 16, topTrailingRadius: 16)
                .fill(Palette.shadow)
                .offset(y: 6)
            UnevenRoundedRectangle(topLeadingRadius: 0, bottomLeadingRadius: 0, bottomTrailingRadius: 16, topTrailingRadius: 16)
                .fill(Palette.accent)
        }
        .overlay(alignment: .leading) {
            // Perforation: whiter as it strains.
            Rectangle()
                .stroke(style: StrokeStyle(lineWidth: 2.5, dash: [6, 5]))
                .foregroundStyle(Palette.paper.opacity(0.55 + strain * 0.45))
                .frame(width: 1)
                .padding(.vertical, 12)
        }
        .rotationEffect(.degrees(falling ? 28 : Double(drag.height * 0.08 + drag.width * 0.04)), anchor: .leading)
        .offset(x: falling ? 70 + drag.width * 0.55 : drag.width * 0.55,
                y: falling ? 340 : drag.height * 0.55)
        .opacity(falling ? 0 : 1)
        .frame(width: torn ? 0 : 210, alignment: .leading)
        .contentShape(Rectangle())
        .gesture(
            DragGesture(minimumDistance: 2)
                .onChanged { v in
                    guard !torn else { return }
                    drag = CGSize(width: max(0, v.translation.width), height: v.translation.height)
                    if hypot(drag.width, drag.height) > threshold { tear() }
                }
                .onEnded { _ in
                    guard !torn else { return }
                    withAnimation(Motion.respecting(reduceMotion, .spring(response: 0.25, dampingFraction: 0.5))) { drag = .zero }
                }
        )
        .onHover { inside in if inside, !torn { NSCursor.openHand.set() } else { NSCursor.arrow.set() } }
        .accessibilityElement(children: .combine)
        .accessibilityLabel("Pack tag. Tear it off to issue the permit.")
        .accessibilityAction(named: "Tear off the tag") { tear() }
        .zIndex(2)
    }

    private var footer: some View {
        VStack(spacing: 14) {
            if torn {
                Text("Permit issued. The trail is yours.")
                    .font(Typo.body(15, .medium))
                    .foregroundStyle(.white)
                    .transition(.opacity)
                Button {
                    model.startClimb()
                } label: {
                    HStack(spacing: 10) {
                        Text("Ready to go")
                        Image(systemName: "arrow.right").font(.system(size: 13, weight: .bold))
                    }
                }
                .buttonStyle(FilledButtonStyle(height: 52, font: Typo.body(16, .semibold)))
                .frame(width: 280)
                .keyboardShortcut(.defaultAction)
                .transition(.offset(y: 12).combined(with: .opacity))
            } else {
                Text("Drag the orange tag off the permit to set out.")
                    .font(Typo.body(15, .medium))
                    .foregroundStyle(.white.opacity(0.92))
                Text("or press Space")
                    .font(Typo.body(12.5))
                    .foregroundStyle(.white.opacity(0.6))
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: torn)
    }

    private func tear() {
        guard !torn else { return }
        NSHapticFeedbackManager.defaultPerformer.perform(.levelChange, performanceTime: .now)
        NSCursor.arrow.set()
        withAnimation(Motion.respecting(reduceMotion, .easeIn(duration: 0.6))) { falling = true }
        withAnimation(Motion.respecting(reduceMotion, (Motion.spring).delay(reduceMotion ? 0 : 0.18))) { torn = true }
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(reduceMotion ? 0 : 380))
            stamped = true
        }
    }
}

/// A huge rectangle with two round cut-outs on the perforation line.
nonisolated struct NotchMask: Shape {
    var seamFromTrailing: CGFloat
    var radius: CGFloat
    var active: Bool

    func path(in r: CGRect) -> Path {
        var p = Path(r.insetBy(dx: -2000, dy: -2000))
        guard active else { return p }
        let x = r.maxX - seamFromTrailing
        p.addEllipse(in: CGRect(x: x - radius, y: r.minY - radius, width: radius * 2, height: radius * 2))
        p.addEllipse(in: CGRect(x: x - radius, y: r.maxY - radius, width: radius * 2, height: radius * 2))
        return p
    }
}

/// The permit's paper: rounded on the left; on the right, straight while the tag
/// is attached, a torn zig-zag once it is off.
nonisolated struct PermitShape: Shape {
    var tornEdge: Bool

    func path(in r: CGRect) -> Path {
        let rad: CGFloat = 16
        var p = Path()
        p.move(to: CGPoint(x: r.minX + rad, y: r.minY))
        if tornEdge {
            p.addLine(to: CGPoint(x: r.maxX - 3, y: r.minY))
            let teeth = 54
            let depth: [CGFloat] = [2.5, 4.5, 1.5, 3.5, 5, 2, 4, 3]
            for i in 0...teeth {
                let y = r.minY + r.height * CGFloat(i) / CGFloat(teeth)
                let d = depth[i % depth.count]
                p.addLine(to: CGPoint(x: i % 2 == 0 ? r.maxX - 3 : r.maxX - 3 + d, y: y))
            }
            p.addLine(to: CGPoint(x: r.minX + rad, y: r.maxY))
        } else {
            p.addLine(to: CGPoint(x: r.maxX, y: r.minY))
            p.addLine(to: CGPoint(x: r.maxX, y: r.maxY))
            p.addLine(to: CGPoint(x: r.minX + rad, y: r.maxY))
        }
        p.addArc(center: CGPoint(x: r.minX + rad, y: r.maxY - rad), radius: rad, startAngle: .degrees(90), endAngle: .degrees(180), clockwise: false)
        p.addLine(to: CGPoint(x: r.minX, y: r.minY + rad))
        p.addArc(center: CGPoint(x: r.minX + rad, y: r.minY + rad), radius: rad, startAngle: .degrees(180), endAngle: .degrees(270), clockwise: false)
        p.closeSubpath()
        return p
    }
}
