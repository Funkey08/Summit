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
    /// The summit's point in the view (SceneHost publishes it), to keep the permit off the peak.
    @State private var summit: CGPoint?

    private static let permitW: CGFloat = 570
    private static let hardwareW: CGFloat = 190
    private static let cardH: CGFloat = 268
    /// The sling's centre line height and its bend's radius.
    private static let slingY: CGFloat = 160
    private static let slingR: CGFloat = 22
    /// The carabiner's box (it is drawn in a 64 x 120 design space).
    private static let size = CGSize(width: 80, height: 150)
    /// The sling's sewn ends (on the paper) and its bend's centre.
    private static let slingEnd: CGFloat = permitW - 34
    private static let slingBend: CGFloat = permitW + 66
    /// Clipped: hanging through the loop, the top bar resting on the lower strand where it sags
    /// (about 3 pt below the sewn end under the top bar's apex).
    private static let clipPos = CGPoint(x: permitW + 2, y: slingY + slingR - Sling.w / 2 - 13 + 3)
    /// The piece of the lower strand in front of the clipped carabiner: over its spine and across the
    /// basket; its end hides under the nose, which is drawn over the tape again from `noseSide` on.
    private static let frontStrand = (permitW + 8, permitW + 66)
    private static let noseSide: CGFloat = 45   // the top bar's apex (design x 36)
    /// At rest: hanging free beside the permit, turned a little.
    private static let rest = CGPoint(x: permitW + 106, y: 132)
    private static let restTurn: Double = -16
    /// Let go within this distance of the sling and it clips.
    private static let snapRadius: CGFloat = 40

    var body: some View {
        let m = pending.mountain
        let facts = PeakFacts(mountain: m, look: pending.look)
        let number = PermitNumber.make(m.id + model.plan.task)
        ZStack {
            SceneHost(mountain: m, progress: 0, focusX: 0.6, look: pending.look)
                .onPreferenceChange(SceneSummitKey.self) { value in
                    MainActor.assumeIsolated { if value != summit { summit = value } }
                }
                .ignoresSafeArea()
            Palette.ink.opacity(0.55).ignoresSafeArea()
                .onTapGesture { if !clipped && !dragging { model.cancelPermit() } }

            // The permit sits low on the side away from the summit, so the peak and the upper
            // trail stay in view above and beside it (the footer under the card).
            GeometryReader { geo in
                let left = (summit?.x ?? geo.size.width * 0.6) >= geo.size.width / 2
                VStack(alignment: .leading, spacing: 10) {
                    permitStack(m: m, facts: facts, number: number)
                    footer
                        .frame(width: Self.permitW, height: 72, alignment: .top)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: left ? .bottomLeading : .bottomTrailing)
                .padding(.leading, left ? 44 : 0)
                .padding(.trailing, left ? 0 : 44)
                .padding(.bottom, 14)
            }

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

    /// The paper permit with the sling sewn to its right edge and the carabiner hanging beside it.
    private func permitStack(m: Mountain, facts: PeakFacts, number: String) -> some View {
        ZStack(alignment: .topLeading) {
            permitMain(m: m, facts: facts, number: number)
                .frame(width: Self.permitW, height: Self.cardH)
            // The sling is sewn onto the permit's right edge.
            Sling(end: Self.slingEnd, right: Self.slingBend, y: Self.slingY, r: Self.slingR, part: .whole)
                .allowsHitTesting(false)
            carabiner
            if clipped {
                // The front strand's shadow falls on the carabiner beneath it (on it only).
                Sling(end: Self.slingEnd, right: Self.slingBend, y: Self.slingY, r: Self.slingR,
                      part: .frontShadow(Self.frontStrand.0, Self.frontStrand.1))
                    .mask(alignment: .topLeading) {
                        CarabinerMark(gate: gate)
                            .frame(width: Self.size.width, height: Self.size.height)
                            .rotationEffect(.degrees(turn), anchor: UnitPoint(x: 36.0 / 64, y: 6.0 / 120))
                            .offset(x: pos.x, y: pos.y)
                    }
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                // Once clipped, the lower strand passes in front of the carabiner's spine
                // (and behind its nose), so the carabiner hangs through the loop.
                Sling(end: Self.slingEnd, right: Self.slingBend, y: Self.slingY, r: Self.slingR,
                      part: .front(Self.frontStrand.0, Self.frontStrand.1))
                    .allowsHitTesting(false)
                // ...and the nose side of the carabiner lies over the tape again.
                CarabinerMark(gate: gate)
                    .frame(width: Self.size.width, height: Self.size.height)
                    .mask(alignment: .topLeading) {
                        Rectangle().padding(.leading, Self.noseSide)
                    }
                    .rotationEffect(.degrees(turn), anchor: UnitPoint(x: 36.0 / 64, y: 6.0 / 120))
                    .offset(x: pos.x, y: pos.y)
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
            }
        }
        .frame(width: Self.permitW + Self.hardwareW, height: Self.cardH, alignment: .topLeading)
    }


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

    /// The permit printed as the plan's paper form (PlanForm): a condensed capitals heading over an
    /// ink rule, small tracked labels in pencil, the task on a ruled line, flat paper with an offset
    /// print shadow (no blur) and square corners, so the start screen and the plan sheet read as one
    /// family. The sling is sewn onto this paper; the Issued stamp lands on the form.
    private func permitMain(m: Mountain, facts: PeakFacts, number: String) -> some View {
        ZStack(alignment: .bottomTrailing) {
            VStack(alignment: .leading, spacing: 0) {
                HStack(alignment: .firstTextBaseline, spacing: 16) {
                    Text("Trail permit")
                        .font(.custom(PosterTitle.titleFace, size: 19))
                        .textCase(.uppercase)
                        .tracking(1.6)
                        .foregroundStyle(PlanForm.ink)
                        .accessibilityAddTraits(.isHeader)
                    Spacer(minLength: 12)
                    Text("No. \(number)")
                        .formLabel(size: PlanForm.labelSize)
                        .monospacedDigit()
                }
                .padding(.bottom, 9)
                Rectangle().fill(PlanForm.ink).frame(height: 1).accessibilityHidden(true)
                Text(m.name)
                    .font(Typo.poster(38))
                    .tracking(Typo.posterTracking(38))
                    .foregroundStyle(PlanForm.ink)
                    .lineLimit(1)
                    .minimumScaleFactor(0.6)
                    .frame(maxWidth: Self.permitW - 2 * PlanForm.margin - 200, alignment: .leading)
                    .padding(.top, 14)
                Text("\(m.trail.name) · \(SummitFormat.minutes(pending.minutes)) of focus")
                    .font(Typo.body(13.5))
                    .foregroundStyle(PlanForm.pencil)
                    .lineLimit(1)
                    .padding(.top, 1)
                HStack(alignment: .top, spacing: 30) {
                    field("Set off", facts.setOff)
                    field("Summit", facts.top)
                    if let s = pending.look.season(for: m) {
                        field("Season", s.lookLabel)
                    } else {
                        field("Valid", "until the top")
                    }
                }
                .padding(.top, 14)
                Spacer(minLength: 6)
                FormRow(label: "For") {
                    // a long task wraps to two smaller lines instead of losing its end
                    ViewThatFits(in: .horizontal) {
                        Text(model.plan.task)
                            .font(Typo.body(13.5, .semibold))
                            .lineLimit(1)
                        Text(model.plan.task)
                            .font(Typo.body(12, .semibold))
                            .lineSpacing(-1)
                            .lineLimit(2)
                            .truncationMode(.tail)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                        .foregroundStyle(PlanForm.ink)
                        // the stamp lands at the line's right end: the task stops short of it
                        .padding(.trailing, Self.stampRoom)
                        .accessibilityLabel(model.plan.task.isEmpty ? "No task" : "For \(model.plan.task)")
                }
            }
            .padding(.horizontal, PlanForm.margin)
            .padding(.top, 20)
            .padding(.bottom, 16)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .overlay(alignment: .topTrailing) {
                VStack(alignment: .trailing, spacing: 5) {
                    Text("Trail profile").formLabel(size: 10.5)
                    TrailProfile(mountain: m)
                        .frame(width: 164, height: 50)
                    Text("\(facts.gain) · \(m.trail.camps.count) stops")
                        .font(Typo.body(11.5))
                        .foregroundStyle(PlanForm.pencil)
                        .padding(.trailing, 20)
                }
                .padding(.top, 58)
                // the chart runs to the heading rule's end; its caption stays clear of the sling's sewn end
                .padding(.trailing, PlanForm.margin)
            }

            // The stamp lands on the form's last line when the carabiner clicks shut.
            Text("Issued")
                .font(Typo.body(15, .bold))
                .tracking(3.5)
                .textCase(.uppercase)
                .foregroundStyle(Palette.accentDeep)
                .padding(.horizontal, 12)
                .padding(.vertical, 5)
                .overlay(RoundedRectangle(cornerRadius: 2).strokeBorder(Palette.accent, lineWidth: 2.5))
                .rotationEffect(.degrees(-6))
                .scaleEffect(stamped ? 1 : 1.6)
                .opacity(stamped ? 1 : 0)
                .padding(.trailing, PlanForm.margin + 4)
                // above the For rule (the tilt adds ~6 pt below the box), over the line's blank end
                .padding(.bottom, 26)
                .animation(Motion.respecting(reduceMotion, .spring(response: 0.28, dampingFraction: 0.55)), value: stamped)
                .accessibilityHidden(!stamped)
        }
        .background { FormPaper() }
    }

    /// Room kept clear at the end of the For line for the Issued stamp.
    private static let stampRoom: CGFloat = 150

    private func field(_ k: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(k).formLabel(size: PlanForm.labelSize)
            Text(v).font(Typo.body(17, .medium)).monospacedDigit().foregroundStyle(PlanForm.ink)
        }
    }

    private var footer: some View {
        VStack(spacing: 10) {
            if issued {
                Text("Permit issued. The trail is yours.")
                    .font(Typo.body(15, .medium))
                    .foregroundStyle(.white)
                    .transition(.opacity)
                // the paper form's Begin: a square accent block with ink type (4.7:1)
                Button {
                    model.startClimb()
                } label: {
                    HStack(spacing: 8) {
                        Text("Ready to go").font(Typo.body(15, .bold))
                        Image(systemName: "arrow.right").font(.system(size: 12, weight: .heavy))
                    }
                    .foregroundStyle(PlanForm.ink)
                    .padding(.horizontal, 24)
                    .frame(height: 42)
                    .background(Rectangle().fill(Palette.accent))
                    .fixedSize()
                    .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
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
    /// On pale paper (the Settings glyph) the aluminium gate is printed a step darker, or it vanishes.
    var onPaper = false

    static let body = Palette.accent
    static let shade = Color(hex: 0xC94A22)
    static let alloy = Color(hex: 0xD9DCE1)
    static let alloyDeep = Color(hex: 0x8A909A)
    static let alloyInk = Color(hex: 0x5F6570)
    /// The gate on paper: 3.2:1 against the cream card.
    static let alloyPrint = Color(hex: 0x80868F)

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
                CarabinerGate(open: gate).stroke(onPaper ? Self.alloyPrint : Self.alloy, style: StrokeStyle(lineWidth: 5.5 * s, lineCap: .round))
                CarabinerGate(open: gate, inner: true).stroke(onPaper ? Self.alloy : Self.alloyDeep, style: StrokeStyle(lineWidth: 1.6 * s, lineCap: .round))
                // the gate's hinge rivet
                Circle().fill(onPaper ? Self.alloyInk : Self.alloyDeep)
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

/// The webbing sling sewn onto the permit's right edge: one flat tape loop in a dusty blue, its two
/// ends stitched down on the paper with a bartack each, the loop sagging a little under its own
/// weight to a bend whose inner face shows a step darker where the tape turns. Crisp edges, an
/// offset shadow, no blur. `.front(x0, x1)` draws only the stretch of the lower strand between x0
/// and x1, laid over a clipped carabiner's spine (its nose stays in front of the tape).
struct Sling: View {
    var end: CGFloat
    var right: CGFloat
    var y: CGFloat
    var r: CGFloat
    var part: SlingPart

    /// Tape width, and how far the bend sags below the sewn ends.
    static let w: CGFloat = 11
    static let drop: CGFloat = 9
    /// Pale enough to hold 3:1 against the dimmed day sky behind the permit (the night sky is far darker).
    static let tape = Color(hex: 0xBFCFE2)
    /// The woven edge stripes along both selvedges, and the inner face where the tape turns.
    static let stripe = Color(hex: 0x6F86A8)
    static let face = Color(hex: 0x8499B6)
    static let thread = Palette.pen

    var body: some View {
        let shape = SlingPath(end: end, right: right, y: y, r: r, drop: Self.drop)
        switch part {
        case .whole:
            ZStack(alignment: .topLeading) {
                shape.stroke(Palette.shadow, style: Self.style(Self.w))
                    .offset(x: 1.5, y: 3)
                tape(shape)
                // where the loop turns, the tape's inner face shows a step darker
                SlingTurnFace(right: right, y: y + Self.drop, inner: r - Self.w / 2, depth: Self.w * 0.6)
                    .fill(Self.face)
                // the two sewn ends: a bartack across each strand just inside the paper's edge
                SlingBartacks(end: end, y: y, r: r, w: Self.w)
                    .stroke(Self.thread, style: StrokeStyle(lineWidth: 1.1, lineCap: .round))
            }
        case let .front(x0, x1):
            tape(shape)
                .mask(alignment: .topLeading) { strandBox(x0, x1) }
        case let .frontShadow(x0, x1):
            // the front strand's offset shadow, laid on the carabiner beneath it (masked to it by the caller)
            shape.stroke(Palette.shadow, style: Self.style(Self.w))
                .offset(x: 1.5, y: 3)
                .mask(alignment: .topLeading) { strandBox(x0, x1 + 1.5, extra: 4) }
        }
    }

    /// The tape: a solid band with a thin woven stripe inset along each edge, as on sewn slings.
    private func tape(_ shape: SlingPath) -> some View {
        ZStack(alignment: .topLeading) {
            shape.stroke(Self.tape, style: Self.style(Self.w))
            shape.stroke(Self.stripe, style: Self.style(Self.w - 3))
            shape.stroke(Self.tape, style: Self.style(Self.w - 4.6))
        }
    }

    private func strandBox(_ x0: CGFloat, _ x1: CGFloat, extra: CGFloat = 0) -> some View {
        Rectangle()
            .frame(width: x1 - x0, height: Self.w + Self.drop + 2 + extra)
            .offset(x: x0, y: y + r - Self.w / 2 - 1)
    }

    private static func style(_ w: CGFloat) -> StrokeStyle {
        StrokeStyle(lineWidth: w, lineCap: .butt, lineJoin: .round)
    }
}

nonisolated enum SlingPart: Sendable {
    case whole
    case front(CGFloat, CGFloat)
    case frontShadow(CGFloat, CGFloat)
}

/// The loop's centre line: straight where it is sewn on the paper, then each strand eases down to
/// the bend (a half circle `drop` below the sewn ends).
nonisolated struct SlingPath: Shape {
    var end: CGFloat
    var right: CGFloat
    var y: CGFloat
    var r: CGFloat
    var drop: CGFloat

    func path(in rect: CGRect) -> Path {
        let sewn = end + 32
        let k = (right - sewn) * 0.5
        var p = Path()
        p.move(to: CGPoint(x: end, y: y - r))
        p.addLine(to: CGPoint(x: sewn, y: y - r))
        p.addCurve(to: CGPoint(x: right, y: y - r + drop),
                   control1: CGPoint(x: sewn + k, y: y - r), control2: CGPoint(x: right - k * 0.6, y: y - r + drop))
        p.addArc(center: CGPoint(x: right, y: y + drop), radius: r, startAngle: .degrees(-90), endAngle: .degrees(90), clockwise: false)
        p.addCurve(to: CGPoint(x: sewn, y: y + r),
                   control1: CGPoint(x: right - k * 0.6, y: y + r + drop), control2: CGPoint(x: sewn + k, y: y + r))
        p.addLine(to: CGPoint(x: end, y: y + r))
        return p
    }
}

/// The tape's inner face where the loop turns: a crescent against the bend's inner edge, widest at
/// the turn's apex and tapering to nothing where the strands run straight.
nonisolated struct SlingTurnFace: Shape {
    var right: CGFloat
    var y: CGFloat
    /// The bend's inner edge radius and the crescent's widest point.
    var inner: CGFloat
    var depth: CGFloat

    func path(in rect: CGRect) -> Path {
        let span = 78.0 * .pi / 180
        let n = 28
        var p = Path()
        for i in 0...n {
            let a = -span + 2 * span * Double(i) / Double(n)
            if i == 0 { p.move(to: point(a, inner)) } else { p.addLine(to: point(a, inner)) }
        }
        for i in stride(from: n, through: 0, by: -1) {
            let a = -span + 2 * span * Double(i) / Double(n)
            let t = cos(a / span * .pi / 2)
            p.addLine(to: point(a, inner + depth * CGFloat(t * t)))
        }
        p.closeSubpath()
        return p
    }

    private func point(_ a: Double, _ rad: CGFloat) -> CGPoint {
        CGPoint(x: right + rad * CGFloat(cos(a)), y: y + rad * CGFloat(sin(a)))
    }
}

/// A bartack per strand: a short run of tight stitches straight across the tape, sewing it to the
/// permit a few points in from the tape's cut end.
nonisolated struct SlingBartacks: Shape {
    var end: CGFloat
    var y: CGFloat
    var r: CGFloat
    var w: CGFloat

    func path(in rect: CGRect) -> Path {
        var p = Path()
        let half = w / 2 - 2
        for cy in [y - r, y + r] {
            for i in 0..<5 {
                let x = end + 6 + CGFloat(i) * 2
                p.move(to: CGPoint(x: x, y: cy - half))
                p.addLine(to: CGPoint(x: x + 0.6, y: cy + half))
            }
            // a box-X stitch beside the bartack, holding the tape flat on the paper to its edge,
            // the way a sling is sewn down
            let box = CGRect(x: end + 18, y: cy - half, width: 12, height: half * 2)
            p.addRect(box)
            p.move(to: CGPoint(x: box.minX, y: box.minY)); p.addLine(to: CGPoint(x: box.maxX, y: box.maxY))
            p.move(to: CGPoint(x: box.minX, y: box.maxY)); p.addLine(to: CGPoint(x: box.maxX, y: box.minY))
        }
        return p
    }
}
