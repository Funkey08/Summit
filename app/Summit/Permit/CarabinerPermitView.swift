import AppKit
import SummitCore
import SwiftUI

/// Beginning a climb, the default way: clip the carabiner onto the sling sewn to the trail permit,
/// then "Ready to go". Drag the carabiner to the sling (its gate opens as it nears), let go close
/// enough and it snaps over and the gate shuts with a small settle; let go short and it springs
/// back. Space, Return or the accessibility action "Clip in" play the same clip. With Reduce
/// Motion it jumps straight to clipped. Clipping issues the permit the same way the torn tag does
/// (Settings > Start a climb by keeps the tear as an option).
struct CarabinerPermitView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var pending: PendingClimb
    var initiallyClipped = false
    /// Snapshot only: the carabiner this far (0...1) along its way from rest to the sling.
    var initialClip: Double? = nil

    /// Where the carabiner's box sits (top-left, in the hardware stack's space).
    @State private var pos: CGPoint = CarabinerPermitView.rest
    @State private var gate: CGFloat = 0
    @State private var turn: Double = CarabinerPermitView.restTurn
    @State private var dragging = false
    @State private var dragStart: CGPoint = .zero
    @State private var clipped = false
    @State private var issued = false
    @State private var stamped = false
    @FocusState private var focused: Bool

    private static let permitW: CGFloat = 570
    private static let hardwareW: CGFloat = 190
    private static let cardH: CGFloat = 268
    /// The sling's centre line height and its bend's radius.
    private static let slingY: CGFloat = 150
    private static let slingR: CGFloat = 22
    /// The carabiner's box (it is drawn in a 64 x 120 design space).
    private static let size = CGSize(width: 80, height: 150)
    /// Clipped: the top bar inside the sling's bend.
    private static let clipPos = CGPoint(x: permitW, y: slingY - 14)
    /// At rest: hanging free beside the permit, turned a little.
    private static let rest = CGPoint(x: permitW + 98, y: 132)
    private static let restTurn: Double = -16
    /// Let go within this distance of the sling and it clips.
    private static let snapRadius: CGFloat = 40

    var body: some View {
        let m = pending.mountain
        let facts = PeakFacts(mountain: m, look: pending.look)
        let number = PermitNumber.make(m.id + model.plan.task)
        ZStack {
            SceneHost(mountain: m, progress: 0, focusX: 0.6, look: pending.look)
                .ignoresSafeArea()
            Palette.ink.opacity(0.55).ignoresSafeArea()
                .onTapGesture { if !clipped && !dragging { model.cancelPermit() } }

            VStack(spacing: 30) {
                Spacer()
                ZStack(alignment: .topLeading) {
                    // The sling comes out from under the permit's right edge.
                    Sling(left: Self.permitW - 60, right: Self.permitW + 52, y: Self.slingY, r: Self.slingR, part: .whole)
                        .allowsHitTesting(false)
                    permitMain(m: m, facts: facts, number: number)
                        .frame(width: Self.permitW, height: Self.cardH)
                    carabiner
                    if clipped {
                        // Once clipped, the sling's lower strand passes in front of the carabiner.
                        Sling(left: Self.permitW - 60, right: Self.permitW + 52, y: Self.slingY, r: Self.slingR, part: .lowerStrand)
                            .allowsHitTesting(false)
                    }
                }
                .frame(width: Self.permitW + Self.hardwareW, height: Self.cardH, alignment: .topLeading)
                // the permit card sits centred over the footer; the hardware hangs to its right
                .offset(x: (Self.hardwareW) / 2)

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
            if !clipped && !dragging { clipByKey() }
            return .handled
        }
        .onKeyPress(.return) {
            guard !clipped, !dragging else { return .ignored }
            clipByKey()
            return .handled
        }
        .onAppear {
            focused = true
            if initiallyClipped {
                pos = Self.clipPos; gate = 0; turn = 0; clipped = true; issued = true; stamped = true
            } else if let t = initialClip {
                let q = CGFloat(t)
                pos = CGPoint(x: Self.rest.x + (Self.clipPos.x - Self.rest.x) * q,
                              y: Self.rest.y + (Self.clipPos.y - Self.rest.y) * q)
                gate = gateOpening(at: pos)
                turn = turning(at: pos)
            } else if let s = model.snapshotClipSettle {
                // Snapshot frames of the snap-over: on the sling, the gate shutting with a small settle.
                pos = Self.clipPos; clipped = true
                gate = CGFloat(max(0, cos(s * .pi / 2)))
                turn = 7 * cos(s * 2.5 * .pi) * exp(-3 * s)
            }
        }
    }

    // MARK: Parts

    private var carabiner: some View {
        CarabinerMark(gate: gate, shadow: true)
            .frame(width: Self.size.width, height: Self.size.height)
            .rotationEffect(.degrees(turn), anchor: UnitPoint(x: 36.0 / 64, y: 6.0 / 120))
            .contentShape(Rectangle().inset(by: -10))
            .offset(x: pos.x, y: pos.y)
            .gesture(
                DragGesture(minimumDistance: 1, coordinateSpace: .global)
                    .onChanged { v in drag(v) }
                    .onEnded { _ in letGo() }
            )
            .onHover { inside in
                guard !dragging else { return }
                if inside, !clipped { NSCursor.openHand.set() } else { NSCursor.arrow.set() }
            }
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(clipped ? "Carabiner, clipped to the permit." : "Carabiner. Clip it onto the permit's sling to issue the permit.")
            .accessibilityAddTraits(.isButton)
            .accessibilityAction(named: "Clip in") { clipByKey() }
            .allowsHitTesting(!clipped)
    }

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

            // The stamp lands when the carabiner clicks shut.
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
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(Palette.shadow)
                .offset(y: 6)
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(Palette.paper)
        }
    }

    private func field(_ k: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(k).kickerStyle(size: 10)
            Text(v).font(Typo.body(17, .medium)).monospacedDigit().foregroundStyle(Palette.ink)
        }
    }

    private var footer: some View {
        VStack(spacing: 14) {
            if issued {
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
                Text("Clip the carabiner onto the permit's sling.")
                    .font(Typo.body(15, .medium))
                    .foregroundStyle(.white.opacity(0.92))
                Text("Drag it, or press Space")
                    .font(Typo.body(12.5))
                    .foregroundStyle(.white.opacity(0.84))
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: issued)
    }

    // MARK: Clipping

    private func distance(_ p: CGPoint) -> CGFloat { hypot(p.x - Self.clipPos.x, p.y - Self.clipPos.y) }

    /// The gate starts to open once the carabiner has moved a tenth of the way and is fully open inside the snap radius.
    private func gateOpening(at p: CGPoint) -> CGFloat {
        let start = 0.9 * distance(Self.rest)
        return min(1, max(0, (start - distance(p)) / (start - Self.snapRadius)))
    }

    /// The carabiner turns upright as it nears the sling.
    private func turning(at p: CGPoint) -> Double {
        let full = distance(Self.rest)
        let q = min(1, max(0, 1 - distance(p) / full))
        return Self.restTurn * Double(1 - q)
    }

    private func drag(_ v: DragGesture.Value) {
        guard !clipped else { return }
        if !dragging {
            dragging = true
            dragStart = pos
            NSCursor.closedHand.set()
        }
        let p = CGPoint(x: dragStart.x + v.translation.width, y: dragStart.y + v.translation.height)
        let wasOpen = gate >= 1
        pos = p
        gate = gateOpening(at: p)
        turn = turning(at: p)
        if !wasOpen && gate >= 1 {
            NSHapticFeedbackManager.defaultPerformer.perform(.alignment, performanceTime: .now)
        }
    }

    private func letGo() {
        dragging = false
        NSCursor.arrow.set()
        guard !clipped else { return }
        if distance(pos) <= Self.snapRadius {
            clip()
        } else {
            // released short: it springs back to where it hung
            withAnimation(Motion.respecting(reduceMotion, .spring(response: 0.38, dampingFraction: 0.62))) {
                pos = Self.rest
                gate = 0
                turn = Self.restTurn
            }
        }
    }

    /// Space / Return / accessibility: the carabiner travels to the sling, then clips.
    private func clipByKey() {
        guard !clipped else { return }
        if reduceMotion { clip(); return }
        withAnimation(.easeInOut(duration: 0.26)) {
            pos = CGPoint(x: Self.clipPos.x + 6, y: Self.clipPos.y + 10)
            gate = 1
            turn = 4
        } completion: {
            clip()
        }
    }

    /// Snap over the sling (gate open), then the gate shuts with a small settle (~0.4 s in all).
    private func clip() {
        guard !clipped else { return }
        clipped = true
        if reduceMotion {
            pos = Self.clipPos; gate = 0; turn = 0
            NSHapticFeedbackManager.defaultPerformer.perform(.levelChange, performanceTime: .now)
            issue()
            return
        }
        withAnimation(.easeOut(duration: 0.14)) {
            pos = Self.clipPos
            gate = 1
            turn = 7
        } completion: {
            NSHapticFeedbackManager.defaultPerformer.perform(.levelChange, performanceTime: .now)
            withAnimation(.spring(response: 0.26, dampingFraction: 0.5)) {
                gate = 0
                turn = 0
            }
            issue()
        }
    }

    /// The stamp lands and "Ready to go" appears: the same follow-up as the torn tag.
    private func issue() {
        guard !issued else { return }
        withAnimation(Motion.respecting(reduceMotion, Motion.spring.delay(reduceMotion ? 0 : 0.1))) { issued = true }
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(reduceMotion ? 0 : 320))
            stamped = true
        }
    }
}

// MARK: - Drawing

/// A climbing carabiner in flat block art: an offset-D body in the accent with one shade face down
/// the spine, a nose with its notch, and an aluminium spring gate hinged at the bottom (it swings
/// inward by `gate`, 0 closed ... 1 open). Drawn in a 64 x 120 design space, scaled to its frame.
struct CarabinerMark: View {
    var gate: CGFloat
    var shadow = false

    static let body = Palette.accent
    static let shade = Color(hex: 0xC94A22)
    static let alloy = Color(hex: 0xD9DCE1)
    static let alloyDeep = Color(hex: 0x8A909A)

    var body: some View {
        GeometryReader { geo in
            let s = geo.size.width / 64
            ZStack {
                if shadow {
                    ZStack {
                        CarabinerBody().stroke(Palette.shadow, style: StrokeStyle(lineWidth: 9 * s, lineCap: .round, lineJoin: .round))
                        CarabinerGate(open: gate).stroke(Palette.shadow, style: StrokeStyle(lineWidth: 5.5 * s, lineCap: .round))
                    }
                    .offset(x: 3 * s, y: 5 * s)
                }
                CarabinerBody().stroke(Self.body, style: StrokeStyle(lineWidth: 9 * s, lineCap: .round, lineJoin: .round))
                CarabinerSpineShade().stroke(Self.shade, style: StrokeStyle(lineWidth: 4 * s, lineCap: .round))
                CarabinerNotch().stroke(Self.shade, style: StrokeStyle(lineWidth: 2.2 * s, lineCap: .round))
                CarabinerGate(open: gate).stroke(Self.alloy, style: StrokeStyle(lineWidth: 5.5 * s, lineCap: .round))
                CarabinerGate(open: gate, inner: true).stroke(Self.alloyDeep, style: StrokeStyle(lineWidth: 1.6 * s, lineCap: .round))
                // the gate's hinge rivet
                Circle().fill(Self.alloyDeep)
                    .frame(width: 5 * s, height: 5 * s)
                    .position(x: 50 * s, y: 90 * s)
            }
        }
        .aspectRatio(64.0 / 120, contentMode: .fit)
    }
}

private extension CGPoint {
    /// A point of the 64 x 120 design space in `r`.
    nonisolated static func pt(_ x: CGFloat, _ y: CGFloat, _ r: CGRect) -> CGPoint {
        CGPoint(x: r.minX + x * r.width / 64, y: r.minY + y * r.height / 120)
    }
}

/// The carabiner's body: from the gate's hinge round the basket, up the spine, over the top bar to the nose.
nonisolated struct CarabinerBody: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: .pt(50, 90, r))
        p.addCurve(to: .pt(27, 113, r), control1: .pt(50, 106, r), control2: .pt(41, 113, r))
        p.addCurve(to: .pt(11, 92, r), control1: .pt(16, 113, r), control2: .pt(11, 104, r))
        p.addLine(to: .pt(11, 30, r))
        p.addCurve(to: .pt(36, 6, r), control1: .pt(11, 14, r), control2: .pt(22, 6, r))
        p.addCurve(to: .pt(55, 21, r), control1: .pt(48, 6, r), control2: .pt(55, 12, r))
        p.addLine(to: .pt(55, 25, r))
        return p
    }
}

/// The shade face: the inner half of the spine, one step darker.
nonisolated struct CarabinerSpineShade: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: .pt(13.2, 33, r))
        p.addLine(to: .pt(13.2, 94, r))
        p.addCurve(to: .pt(24, 110.5, r), control1: .pt(13.2, 104, r), control2: .pt(17, 110, r))
        return p
    }
}

/// The nose notch the gate closes into.
nonisolated struct CarabinerNotch: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: .pt(51.5, 24, r))
        p.addLine(to: .pt(55.5, 27.5, r))
        return p
    }
}

/// The spring gate: a straight bar from the hinge (50, 90) to just under the nose, swung inward by `open`.
nonisolated struct CarabinerGate: Shape {
    var open: CGFloat
    var inner = false
    var animatableData: CGFloat {
        get { open }
        set { open = newValue }
    }

    func path(in r: CGRect) -> Path {
        let a = -0.5 * open   // up to ~29 degrees inward
        let h = CGPoint.pt(50, 90, r)
        func turned(_ q: CGPoint) -> CGPoint {
            let dx = q.x - h.x, dy = q.y - h.y
            return CGPoint(x: h.x + dx * cos(a) - dy * sin(a), y: h.y + dx * sin(a) + dy * cos(a))
        }
        var p = Path()
        if inner {
            // the gate's wire spring, a fine line down its middle
            p.move(to: turned(.pt(51.3, 82, r)))
            p.addLine(to: turned(.pt(53.2, 40, r)))
        } else {
            p.move(to: h)
            p.addLine(to: turned(.pt(53.8, 31, r)))
        }
        return p
    }
}

/// The webbing sling sewn under the permit's edge: a flat loop (sand with a pen-blue centre weave)
/// whose bend sticks out on the right. `.lowerStrand` draws only the strand that passes in front
/// of a clipped carabiner.
struct Sling: View {

    var left: CGFloat
    var right: CGFloat
    var y: CGFloat
    var r: CGFloat
    var part: SlingPart

    var body: some View {
        ZStack(alignment: .topLeading) {
            SlingPath(left: left, right: right, y: y, r: r, part: part)
                .stroke(Palette.shadow, style: StrokeStyle(lineWidth: 10, lineCap: .butt, lineJoin: .round))
                .offset(x: 2, y: 4)
            SlingPath(left: left, right: right, y: y, r: r, part: part)
                .stroke(Palette.sand, style: StrokeStyle(lineWidth: 10, lineCap: .butt, lineJoin: .round))
            SlingPath(left: left, right: right, y: y, r: r, part: part)
                .stroke(Palette.pen, style: StrokeStyle(lineWidth: 3, lineCap: .butt, lineJoin: .round))
        }
    }
}

nonisolated enum SlingPart: Sendable { case whole, lowerStrand }

nonisolated struct SlingPath: Shape {
    var left: CGFloat
    var right: CGFloat
    var y: CGFloat
    var r: CGFloat
    var part: SlingPart

    func path(in rect: CGRect) -> Path {
        var p = Path()
        switch part {
        case .whole:
            p.move(to: CGPoint(x: left, y: y - r))
            p.addLine(to: CGPoint(x: right, y: y - r))
            p.addArc(center: CGPoint(x: right, y: y), radius: r, startAngle: .degrees(-90), endAngle: .degrees(90), clockwise: false)
            p.addLine(to: CGPoint(x: left, y: y + r))
        case .lowerStrand:
            p.move(to: CGPoint(x: right + r * cos(.pi / 3), y: y + r * sin(.pi / 3)))
            p.addArc(center: CGPoint(x: right, y: y), radius: r, startAngle: .degrees(60), endAngle: .degrees(90), clockwise: false)
            p.addLine(to: CGPoint(x: left + 60, y: y + r))
        }
        return p
    }
}
