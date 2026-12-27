import AppKit
import SummitCore
import SwiftUI

/// Beginning a climb: tear the pack tag off the trail permit, then "Ready to go".
/// Pull the orange tag down (or up) and it rips along the perforation from that end, hinged at the
/// tear; once free it follows the pointer and drops when let go. Space (or the accessibility action)
/// plays the same rip from the top.
struct PermitView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var pending: PendingClimb
    var initiallyTorn = false
    /// Snapshot mode only: draw the tag this far torn (0...1), still attached.
    var initialTear: Double? = nil

    /// Torn share of the perforation, 0...1. Paper never heals, so it only grows.
    @State private var tear: CGFloat = 0
    /// How far the tag swings open on its hinge, 0...tear (follows the pull; relaxes when let go).
    @State private var swing: CGFloat = 0
    /// The rip runs from the top (pulled down) or from the bottom (pulled up).
    @State private var fromTop = true
    /// The tag is off the permit and moves freely (follows the pointer, then falls).
    @State private var detached = false
    @State private var free: CGSize = .zero
    @State private var spin: CGFloat = 0
    @State private var gone = false
    @State private var dragging = false
    @State private var detachTranslation: CGSize = .zero
    @State private var hapticStep = 0
    /// The permit is issued: it closes up, the stamp lands, "Ready to go" appears.
    @State private var torn = false
    @State private var stamped = false
    @FocusState private var focused: Bool

    private let permitW: CGFloat = 570
    private let tagW: CGFloat = 210
    private let cardH: CGFloat = 268
    /// Pull (points) that rips the whole perforation.
    private let pullToTear: CGFloat = 170

    var body: some View {
        let m = pending.mountain
        let facts = PeakFacts(mountain: m, look: pending.look)
        let number = PermitNumber.make(m.id + model.plan.task)
        let shift = tagW / 2
        ZStack {
            SceneHost(mountain: m, progress: 0, focusX: 0.6, look: pending.look)
                .ignoresSafeArea()
            Palette.ink.opacity(0.55).ignoresSafeArea()
                .onTapGesture { if !torn && tear == 0 { model.cancelPermit() } }

            VStack(spacing: 30) {
                Spacer()
                ZStack(alignment: .topLeading) {
                    // The tag sits under the permit's edge: while it hangs on the unripped
                    // perforation, the part that swings inward slides out of sight.
                    tag(m: m, number: number)
                        .offset(x: permitW - (torn ? shift : 0))
                        .frame(width: permitW + tagW, height: cardH, alignment: .topLeading)
                        // while it hangs on, the part that swings inward is hidden under the permit
                        // (and never shows through the ticket notches)
                        .mask { SeamMask(cut: detached ? -4000 : permitW - (torn ? shift : 0)) }
                    permitMain(m: m, facts: facts, number: number)
                        .frame(width: permitW, height: cardH)
                    Perforation(tear: tear, fromTop: fromTop)
                        .stroke(Palette.paper.opacity(0.55 + 0.45 * min(1, swing * 3)),
                                style: StrokeStyle(lineWidth: 2.5, dash: [6, 5]))
                        .frame(width: 4, height: cardH)
                        .offset(x: permitW + 1)
                        .opacity(detached ? 0 : 1)
                        .allowsHitTesting(false)
                }
                .frame(width: permitW + tagW, height: cardH, alignment: .topLeading)
                .offset(x: torn ? shift : 0)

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
            if !detached && !dragging { ripByKey() }
            return .handled
        }
        .onAppear {
            focused = true
            if initiallyTorn {
                tear = 1; swing = 1; detached = true; gone = true; torn = true; stamped = true
            } else if let t = initialTear {
                tear = CGFloat(t); swing = CGFloat(t)
            }
        }
    }

    // MARK: Parts

    private func permitMain(m: Mountain, facts: PeakFacts, number: String) -> some View {
        ZStack(alignment: .bottomTrailing) {
            VStack(alignment: .leading, spacing: 0) {
                Text("Trail permit · No. \(number)").kickerStyle(size: 11)
                Text(m.name)
                    .font(Typo.poster(42))
                    .tracking(Typo.posterTracking(42))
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
            PermitShape(tear: tear, fromTop: fromTop)
                .fill(Palette.shadow)
                .offset(y: 6)
            PermitShape(tear: tear, fromTop: fromTop)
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
                Image(systemName: "arrow.down").font(.system(size: 11, weight: .bold))
                Text("Pull to tear").font(Typo.body(12, .semibold))
            }
            .foregroundStyle(.white.opacity(0.85 - 0.5 * min(1, tear * 2)))
        }
        .padding(.horizontal, 24)
        .padding(.vertical, 28)
        .frame(width: tagW, height: cardH, alignment: .topLeading)
        .background {
            TagShape(tear: tear, fromTop: fromTop)
                .fill(Palette.shadow)
                .offset(y: 6)
            TagShape(tear: tear, fromTop: fromTop)
                .fill(Palette.accent)
        }
        .contentShape(TagShape(tear: tear, fromTop: fromTop))
        .modifier(TagPose(tear: tear, swing: swing, fromTop: fromTop, freeX: free.width, freeY: free.height, spin: spin))
        .opacity(gone ? 0 : 1)
        .gesture(
            DragGesture(minimumDistance: 1, coordinateSpace: .global)
                .onChanged { v in pull(v) }
                .onEnded { v in letGo(v) }
        )
        .onHover { inside in
            guard !dragging else { return }
            if inside, !detached { NSCursor.openHand.set() } else { NSCursor.arrow.set() }
        }
        .accessibilityElement(children: .combine)
        .accessibilityLabel("Pack tag. Tear it off to issue the permit.")
        .accessibilityAction(named: "Tear off the tag") { ripByKey() }
        .allowsHitTesting(!gone)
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
                Text("Pull the orange tag down to tear it off the permit.")
                    .font(Typo.body(15, .medium))
                    .foregroundStyle(.white.opacity(0.92))
                Text("or press Space")
                    .font(Typo.body(12.5))
                    .foregroundStyle(.white.opacity(0.6))
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: torn)
    }

    // MARK: Tearing

    /// Dragging: first along the perforation (the rip follows the pull, the tag hinges at the
    /// tear front), then, once free, the tag simply follows the pointer.
    private func pull(_ v: DragGesture.Value) {
        guard !gone else { return }
        if !dragging {
            dragging = true
            NSCursor.closedHand.set()
        }
        let d = v.translation
        if detached {
            free = CGSize(width: d.width - detachTranslation.width, height: d.height - detachTranslation.height)
            return
        }
        if tear == 0 {
            // the direction of the first real move picks the end the rip starts from
            guard hypot(d.width, d.height) > 5 else { return }
            fromTop = d.height > -3
        }
        let along = fromTop ? max(0, d.height) : max(0, -d.height)
        let p = min(1, (along + 0.5 * max(0, d.width)) / pullToTear)
        tear = max(tear, p)
        swing = min(tear, p)
        let step = Int(tear * 9)
        if step > hapticStep {
            hapticStep = step
            NSHapticFeedbackManager.defaultPerformer.perform(.generic, performanceTime: .now)
        }
        if tear >= 1 {
            detachTranslation = d
            detach()
        }
    }

    private func letGo(_ v: DragGesture.Value) {
        dragging = false
        NSCursor.arrow.set()
        guard !gone else { return }
        if detached {
            fall(throwBy: CGSize(width: v.predictedEndTranslation.width - v.translation.width,
                                 height: v.predictedEndTranslation.height - v.translation.height))
        } else if tear > 0 {
            // a half-torn tag drops back toward the permit, still hanging open a little
            withAnimation(Motion.respecting(reduceMotion, .spring(response: 0.35, dampingFraction: 0.55))) {
                swing = tear * 0.35
            }
        }
    }

    /// Space / accessibility: the same rip, played from the top.
    private func ripByKey() {
        guard !detached else { return }
        if reduceMotion {
            tear = 1; swing = 1; detached = true; gone = true
            issue()
            return
        }
        if tear == 0 { fromTop = true }
        withAnimation(.easeIn(duration: 0.5 * Double(1 - tear) + 0.12)) {
            tear = 1
            swing = 1
        } completion: {
            detach()
            fall(throwBy: CGSize(width: 40, height: 0))
        }
    }

    private func detach() {
        guard !detached else { return }
        detached = true
        NSHapticFeedbackManager.defaultPerformer.perform(.levelChange, performanceTime: .now)
        issue()
    }

    /// The tag drops out of the picture with the throw it was given.
    private func fall(throwBy t: CGSize) {
        let dx = max(-260, min(260, t.width * 0.6))
        let dy = max(0, min(200, t.height * 0.4))
        withAnimation(Motion.respecting(reduceMotion, .easeIn(duration: 0.6))) {
            free = CGSize(width: free.width + dx + 40, height: free.height + dy + 520)
            spin += (fromTop ? 1 : -1) * 0.5 + dx / 900
        } completion: {
            gone = true
        }
    }

    /// The permit closes up where the tag was, and the stamp lands.
    private func issue() {
        guard !torn else { return }
        withAnimation(Motion.respecting(reduceMotion, Motion.spring.delay(reduceMotion ? 0 : 0.1))) { torn = true }
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(reduceMotion ? 0 : 320))
            stamped = true
        }
    }
}

/// Where the tag is: hinged at the tear front on the perforation while it hangs on (swinging open by
/// `swing`), then moved freely by `free` and turned by `spin` once it is off. Animatable, so a played
/// rip keeps the hinge exact on every frame.
nonisolated struct TagPose: GeometryEffect {
    var tear: CGFloat
    var swing: CGFloat
    var fromTop: Bool
    var freeX: CGFloat
    var freeY: CGFloat
    var spin: CGFloat

    static let maxAngle: CGFloat = 20 * .pi / 180

    var animatableData: AnimatablePair<AnimatablePair<CGFloat, CGFloat>, AnimatablePair<AnimatablePair<CGFloat, CGFloat>, CGFloat>> {
        get { AnimatablePair(AnimatablePair(tear, swing), AnimatablePair(AnimatablePair(freeX, freeY), spin)) }
        set {
            tear = newValue.first.first
            swing = newValue.first.second
            freeX = newValue.second.first.first
            freeY = newValue.second.first.second
            spin = newValue.second.second
        }
    }

    func effectValue(size: CGSize) -> ProjectionTransform {
        let s: CGFloat = fromTop ? 1 : -1
        let theta = s * Self.maxAngle * swing + spin
        let front = fromTop ? tear * size.height : (1 - tear) * size.height
        let t = CGAffineTransform(translationX: 0, y: front)
            .rotated(by: theta)
            .translatedBy(x: 0, y: -front)
            .concatenating(CGAffineTransform(translationX: freeX, y: freeY))
        return ProjectionTransform(t)
    }
}

/// Ragged paper fibres along a torn edge (deterministic, so the edge never flickers).
nonisolated enum TornEdge {
    static let step: CGFloat = 4
    static let fibres: [CGFloat] = [1.2, 3.4, 0.6, 2.8, 4.0, 1.6, 3.1, 0.4, 2.2, 3.8, 1.0, 2.6, 0.8, 3.6, 1.9]

    static func fibre(_ i: Int) -> CGFloat { fibres[((i % fibres.count) + fibres.count) % fibres.count] }

    /// Whether height `y` of an edge `h` tall is already torn.
    static func isTorn(_ y: CGFloat, h: CGFloat, tear: CGFloat, fromTop: Bool) -> Bool {
        tear > 0 && (fromTop ? y <= tear * h : y >= (1 - tear) * h)
    }

    /// A ticket notch: a quarter circle cut into the paper around `c`, from angle `a0` to `a1` (radians, y down).
    static func notch(_ p: inout Path, c: CGPoint, r: CGFloat, from a0: CGFloat, to a1: CGFloat) {
        for k in 1...8 {
            let a = a0 + (a1 - a0) * CGFloat(k) / 8
            p.addLine(to: CGPoint(x: c.x + r * cos(a), y: c.y + r * sin(a)))
        }
    }
}

/// Everything right of the seam (the tag's side), unbounded up, down and right.
nonisolated struct SeamMask: Shape {
    var cut: CGFloat
    var animatableData: CGFloat {
        get { cut }
        set { cut = newValue }
    }

    func path(in r: CGRect) -> Path {
        Path(CGRect(x: r.minX + cut, y: r.minY - 3000, width: 8000, height: r.height + 6000))
    }
}

/// The dashed perforation over the part of the seam that still holds.
nonisolated struct Perforation: Shape {
    var tear: CGFloat
    var fromTop: Bool
    var animatableData: CGFloat {
        get { tear }
        set { tear = newValue }
    }

    func path(in r: CGRect) -> Path {
        var p = Path()
        let inset: CGFloat = 12
        let a = fromTop ? max(r.minY + inset, r.minY + tear * r.height + 4) : r.minY + inset
        let b = fromTop ? r.maxY - inset : min(r.maxY - inset, r.maxY - tear * r.height - 4)
        guard b > a else { return p }
        p.move(to: CGPoint(x: r.midX, y: a))
        p.addLine(to: CGPoint(x: r.midX, y: b))
        return p
    }
}

/// The permit's paper: rounded on the left; on the right a ticket notch at each end of the
/// perforation, and a ragged edge wherever it has torn.
nonisolated struct PermitShape: Shape {
    var tear: CGFloat
    var fromTop: Bool
    var animatableData: CGFloat {
        get { tear }
        set { tear = newValue }
    }

    func path(in r: CGRect) -> Path {
        let rad: CGFloat = 16, nr: CGFloat = 9
        var p = Path()
        p.move(to: CGPoint(x: r.minX + rad, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX - nr, y: r.minY))
        TornEdge.notch(&p, c: CGPoint(x: r.maxX, y: r.minY), r: nr, from: .pi, to: .pi / 2)
        var y = r.minY + nr, i = 0
        while y < r.maxY - nr {
            let torn = TornEdge.isTorn(y - r.minY, h: r.height, tear: tear, fromTop: fromTop)
            p.addLine(to: CGPoint(x: r.maxX + (torn ? TornEdge.fibre(i) - 2 : 0), y: y))
            y += TornEdge.step; i += 1
        }
        p.addLine(to: CGPoint(x: r.maxX, y: r.maxY - nr))
        TornEdge.notch(&p, c: CGPoint(x: r.maxX, y: r.maxY), r: nr, from: -.pi / 2, to: -.pi)
        p.addLine(to: CGPoint(x: r.minX + rad, y: r.maxY))
        p.addArc(center: CGPoint(x: r.minX + rad, y: r.maxY - rad), radius: rad, startAngle: .degrees(90), endAngle: .degrees(180), clockwise: false)
        p.addLine(to: CGPoint(x: r.minX, y: r.minY + rad))
        p.addArc(center: CGPoint(x: r.minX + rad, y: r.minY + rad), radius: rad, startAngle: .degrees(180), endAngle: .degrees(270), clockwise: false)
        p.closeSubpath()
        return p
    }
}

/// The pack tag: rounded on the right, notched on the perforation, ragged where it has torn.
nonisolated struct TagShape: Shape {
    var tear: CGFloat
    var fromTop: Bool
    var animatableData: CGFloat {
        get { tear }
        set { tear = newValue }
    }

    func path(in r: CGRect) -> Path {
        let rad: CGFloat = 16, nr: CGFloat = 9
        var p = Path()
        p.move(to: CGPoint(x: r.minX + nr, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX - rad, y: r.minY))
        p.addArc(center: CGPoint(x: r.maxX - rad, y: r.minY + rad), radius: rad, startAngle: .degrees(270), endAngle: .degrees(360), clockwise: false)
        p.addLine(to: CGPoint(x: r.maxX, y: r.maxY - rad))
        p.addArc(center: CGPoint(x: r.maxX - rad, y: r.maxY - rad), radius: rad, startAngle: .degrees(0), endAngle: .degrees(90), clockwise: false)
        p.addLine(to: CGPoint(x: r.minX + nr, y: r.maxY))
        TornEdge.notch(&p, c: CGPoint(x: r.minX, y: r.maxY), r: nr, from: 0, to: -.pi / 2)
        var y = r.maxY - nr, i = 0
        while y > r.minY + nr {
            let torn = TornEdge.isTorn(y - r.minY, h: r.height, tear: tear, fromTop: fromTop)
            p.addLine(to: CGPoint(x: r.minX - (torn ? TornEdge.fibre(i + 5) - 2 : 0), y: y))
            y -= TornEdge.step; i += 1
        }
        p.addLine(to: CGPoint(x: r.minX, y: r.minY + nr))
        TornEdge.notch(&p, c: CGPoint(x: r.minX, y: r.minY), r: nr, from: .pi / 2, to: 0)
        p.closeSubpath()
        return p
    }
}
