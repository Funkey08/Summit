import SummitCore
import SummitScene
import SwiftUI

/// Sketch: a custom mountain that lasts exactly as long as you choose
/// (SummitCore.Procedural for the shape, MountainNames for the name). The
/// preview is a postcard on the desk; the controls sit on a ruled notebook page.
/// Every control redraws the postcard at once (SceneHost crossfades).
struct SketchView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var scrub: Double = 0.92
    /// The window's size: below ~800 pt high the ruled page drops its blank lines and subtitle and
    /// a shorter trail profile, so the whole page fits (at 1100x720 it overflowed the window and
    /// pushed the top bar out); below ~1200 pt wide the season choices drop their icons.
    @State private var area: CGSize = CGSize(width: 1280, height: 820)

    var body: some View {
        let m = Procedural.generateMountain(model.sketch)
        let compact = area.height < 800
        HStack(alignment: .top, spacing: 26) {
            VStack(alignment: .leading, spacing: 12) {
                postcard(m)
                SketchDarkroom(mountain: m, scrub: $scrub, narrow: area.width < 1200)
                saved
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
            NotebookPage {
                SketchControls(compact: compact)
            }
            .frame(width: 430)
        }
        .padding(.top, TopBar.height + 6)
        .padding(.horizontal, 32)
        // At the 1100x720 minimum the strip and the page (plus their 6 pt offset shadows) touched
        // the window foot: a wider bottom margin there; 820 pt high keeps 22 (postcard art unchanged).
        .padding(.bottom, compact ? 34 : 22)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
        .background(Palette.kraft)
        .onGeometryChange(for: CGSize.self) { $0.size } action: { area = $0 }
    }

    private func postcard(_ m: Mountain) -> some View {
        let p = model.sketch
        let shape = Procedural.shapes.first { $0.id == p.shape }?.label ?? p.shape
        let land = Procedural.landscapes.first { $0.id == p.biome }?.label ?? p.biome
        let top = Procedural.summitTimes.first { $0.id == p.summitAt }?.label.lowercased() ?? p.summitAt
        let season = (model.sketchSeason ?? Season.typical(date: m.trail.date, latitude: m.lat)).lookLabel.lowercased()
        let f = PeakFacts(mountain: m)
        return Postcard(kicker: "Sketched · \(shape) · \(land)",
                        title: p.name.isEmpty ? "Unnamed peak" : p.name,
                        caption: "\(f.summit) · \(f.gain) climb · top at \(top) · \(season)",
                        stamp: "\(Int(p.minutes.rounded())) MIN",
                        titleSize: 38) {
            SceneHost(mountain: m, progress: scrub, season: model.sketchSeason)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .clipShape(RoundedRectangle(cornerRadius: 3, style: .continuous))
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: model.sketch)
    }

    @ViewBuilder private var saved: some View {
        if !model.savedSketches.isEmpty {
            HStack(spacing: 10) {
                Text("Your sketches").kickerStyle(Palette.ink.opacity(0.8), size: 10)
                    .fixedSize()
                ScrollView(.horizontal) {
                    HStack(spacing: 7) {
                        ForEach(model.savedSketches.prefix(12)) { s in
                            if let p = s.params {
                                RuledPill(label: "\(s.name) · \(Int(p.minutes)) min", selected: model.sketch == p, height: 28) {
                                    withAnimation(Motion.standard) { model.openSketch(s) }
                                }
                            }
                        }
                    }
                    .padding(.vertical, 2)
                }
                .scrollIndicators(.never)
            }
            .transition(.opacity)
        }
    }
}

/// The paper strip under the postcard: Surprise me with its season, and the
/// preview clock (scrub along the climb to see the light change).
struct SketchDarkroom: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var mountain: Mountain
    @Binding var scrub: Double
    /// Narrow window (1100 pt): the season choices print words only, or "Summer" runs into the chosen pill.
    var narrow: Bool = false
    @State private var diceTurns: Double = 0

    var body: some View {
        let f = PeakFacts(mountain: mountain)
        PaperCard(padding: 14, radius: 12) {
            // The season kicker hangs above the choices as an overlay, so the row keeps the button's
            // 52 pt and the strip its height (the postcard above, and so the sketch art, stay the
            // same size): 6 top + 52 + 8 = the old row (kicker + choices, 54) + 12.
            VStack(alignment: .leading, spacing: 8) {
                HStack(alignment: .center, spacing: 18) {
                    surprise
                    // The season choices centre on the Surprise button; centring the block with its
                    // kicker put the choices 9 pt below the button's middle.
                    IconSegments(items: seasonItems, selection: model.sketchSeasonChoice, labelsAlways: true) { s in
                        withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { model.chooseSketchSeason(s) }
                    }
                    .overlay(alignment: .topLeading) {
                        Text("Season").kickerStyle(size: 10).fixedSize()
                            .alignmentGuide(.top) { d in d[.bottom] + 6 }
                    }
                    Spacer(minLength: 0)
                }
                .padding(.top, 6)
                HStack(spacing: 12) {
                    Text("Preview").kickerStyle(size: 10)
                    Slider(value: $scrub, in: 0...1)
                        .tint(Palette.accent)
                        .controlSize(.small)
                    Text(SummitFormat.clock(mountain.trail.hour(at: scrub)))
                        .font(Typo.body(14, .semibold))
                        .monospacedDigit()
                        .foregroundStyle(Palette.ink)
                        .frame(width: 46, alignment: .trailing)
                    Text("Set off \(f.setOff) · top \(f.top)")
                        .font(Typo.body(12))
                        .foregroundStyle(Palette.muted)
                        .fixedSize()
                }
            }
        }
    }

    /// Surprise: the distinctive control. With a season chosen it only draws
    /// landscapes that suit it.
    private var surprise: some View {
        Button {
            withAnimation(Motion.respecting(reduceMotion, .spring(response: 0.45, dampingFraction: 0.6))) {
                diceTurns += 1
                model.surpriseSketch()
            }
        } label: {
            HStack(spacing: 10) {
                Image(systemName: "dice.fill")
                    .font(.system(size: 20, weight: .semibold))
                    .foregroundStyle(Palette.accent)
                    .rotationEffect(.degrees(diceTurns * 180))
                VStack(alignment: .leading, spacing: 0) {
                    Text("Surprise me").font(Typo.body(14, .bold))
                    // Sized to its widest line, so the button (and the season choices beside it)
                    // never shift when the season changes.
                    ZStack(alignment: .leading) {
                        Text("any mountain, any season").hidden().accessibilityHidden(true)
                        Text(model.sketchSeasonChoice.map { "a mountain in \($0.lookLabel.lowercased())" } ?? "any mountain, any season")
                            .contentTransition(.opacity)
                    }
                    .font(Typo.body(11, .medium))
                    .foregroundStyle(Palette.ink.opacity(0.72))
                }
                .fixedSize()
            }
            .foregroundStyle(Palette.ink)
            .padding(.leading, 16)
            .padding(.trailing, 20)
            .frame(height: 52)
            // A quiet printed button (paper, hairline ink outline, offset kraft shadow, accent dice):
            // Begin the climb on the notebook page is the screen's one orange call.
            .background {
                let shape = RoundedRectangle(cornerRadius: 26, style: .circular)
                shape.fill(Palette.paper)
                    .overlay(shape.inset(by: 0.5).stroke(Palette.ink.opacity(0.28), lineWidth: 1))
                    .background(shape.fill(Palette.kraftDeep.opacity(0.55)).offset(y: 3))
            }
        }
        .buttonStyle(PressableStyle())
        .help("A random shape, landscape, height and name, in the chosen season")
    }

    private var seasonItems: [IconSegments<Season?>.Item] {
        [IconSegments<Season?>.Item(id: nil, label: "Any", symbol: nil, help: "Any season: Surprise me draws one")]
            + Season.allCases.map { s in
                IconSegments<Season?>.Item(id: s, label: s.lookLabel, symbol: narrow ? nil : s.lookSymbol, help: "Draw it in \(s.lookLabel.lowercased())")
            }
    }
}

/// A ruled notebook page: spiral rings along the top, faint blue rules, a red
/// margin line. Printed type only (handwriting stays in the logbook). Content in
/// a ``RuledColumn`` sits on the rules.
struct NotebookPage<Content: View>: View {
    @ViewBuilder var content: Content

    var body: some View {
        content
            .padding(.leading, 58)
            .padding(.trailing, 24)
            .padding(.top, Notebook.top)
            .padding(.bottom, 14)
            .frame(maxHeight: .infinity, alignment: .top)
            .background {
                ZStack {
                    UnevenRoundedRectangle(topLeadingRadius: 4, bottomLeadingRadius: 4, bottomTrailingRadius: 12, topTrailingRadius: 12)
                        .fill(Palette.kraftDeep)
                        .offset(y: 6)
                    UnevenRoundedRectangle(topLeadingRadius: 4, bottomLeadingRadius: 4, bottomTrailingRadius: 12, topTrailingRadius: 12)
                        .fill(Palette.paper)
                    Canvas { ctx, size in
                        var rules = Path()
                        var y: CGFloat = Notebook.top + Notebook.rule
                        while y < size.height - 6 {
                            rules.move(to: CGPoint(x: 0, y: y))
                            rules.addLine(to: CGPoint(x: size.width, y: y))
                            y += Notebook.rule
                        }
                        ctx.stroke(rules, with: .color(Color(hex: 0x9DB6D4).opacity(0.42)), lineWidth: 0.8)
                        var margin = Path()
                        margin.move(to: CGPoint(x: 42, y: 0))
                        margin.addLine(to: CGPoint(x: 42, y: size.height))
                        ctx.stroke(margin, with: .color(Palette.accent.opacity(0.42)), lineWidth: 1)
                    }
                    .clipShape(UnevenRoundedRectangle(topLeadingRadius: 4, bottomLeadingRadius: 4, bottomTrailingRadius: 12, topTrailingRadius: 12))
                }
            }
            .overlay(alignment: .top) { SpiralRings().padding(.horizontal, 26).offset(y: -9) }
    }
}

/// The notebook page's grid.
enum Notebook {
    /// Distance between rules.
    static let rule: CGFloat = 30
    /// Where the content (and the first rule) starts.
    static let top: CGFloat = 30
    /// Pill and small-control height on the page (a rule minus the row gap).
    static let pill: CGFloat = 24
}

/// Stacks rows on a ruled page: every row starts on a rule and takes whole
/// lines, and its content sits just above the lower rule, like writing on a line.
nonisolated struct RuledColumn: Layout {
    var rule: CGFloat
    /// Gap between a row's content and the rule under it: 0, so pills, the stepper, the switches
    /// and the buttons stand ON their line (a 3 pt lift left every control floating over it).
    var lift: CGFloat = 0

    private func slot(_ h: CGFloat) -> CGFloat { max(1, ((h + lift) / rule).rounded(.up)) * rule }

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let w = proposal.width ?? 340
        let h = subviews.reduce(CGFloat(0)) { $0 + slot($1.sizeThatFits(ProposedViewSize(width: w, height: nil)).height) }
        return CGSize(width: w, height: h)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        var y = bounds.minY
        for s in subviews {
            let sz = s.sizeThatFits(ProposedViewSize(width: bounds.width, height: nil))
            let h = slot(sz.height)
            // Text rows (marked `.onRule()`) put their baseline on the rule, like writing,
            // instead of their descender box: otherwise the words float a descender above it.
            var top = y + h - lift - sz.height
            if s[OnRule.self] {
                let base = s.dimensions(in: ProposedViewSize(width: bounds.width, height: sz.height))[.lastTextBaseline]
                top = y + h - Self.baselineLift - base
            }
            s.place(at: CGPoint(x: bounds.minX, y: top),
                    proposal: ProposedViewSize(width: bounds.width, height: sz.height))
            y += h
        }
    }

    /// Gap between a text row's baseline and its rule (pen writing sits just on the line).
    static let baselineLift: CGFloat = 1.5
}

/// Marks a ``RuledColumn`` row whose baseline should sit on the rule.
nonisolated struct OnRule: LayoutValueKey {
    static let defaultValue = false
}

extension View {
    /// A ``RuledColumn`` text row written on the rule (baseline on the line).
    func onRule() -> some View { layoutValue(key: OnRule.self, value: true) }
}

/// An empty line on the ruled page (a little air between groups).
struct BlankLine: View {
    var body: some View { Color.clear.frame(height: 1).accessibilityHidden(true) }
}

/// The spiral binding: wire rings through punched holes along the page's top edge.
struct SpiralRings: View {
    var body: some View {
        Canvas { ctx, size in
            let n = max(2, Int(size.width / 26))
            let step = size.width / CGFloat(n)
            for i in 0..<n {
                let x = step * (CGFloat(i) + 0.5)
                let hole = CGRect(x: x - 3.5, y: 16, width: 7, height: 7)
                ctx.fill(Path(ellipseIn: hole), with: .color(Palette.kraftDeep))
                let ring = Path(roundedRect: CGRect(x: x - 2.2, y: 0, width: 4.4, height: 21), cornerRadius: 2.2)
                ctx.fill(ring, with: .color(Palette.ink2.opacity(0.85)))
                ctx.fill(Path(roundedRect: CGRect(x: x - 1.1, y: 2, width: 1.2, height: 15), cornerRadius: 0.6),
                         with: .color(.white.opacity(0.35)))
            }
        }
        .frame(height: 24)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}

/// The form on the notebook page, one control per line.
struct SketchControls: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var savedFlash = false
    /// A short window: no subtitle or blank lines, a one-line trail profile (the page then fits 720 pt).
    var compact: Bool = false

    /// The page heading: classic keeps the interface face; the other pairings letter it in
    /// their poster title face, like the peak names. A poster face's line box (Bebas, Playfair
    /// at 24 pt: ~29 pt + lift) is taller than one rule, which pushed the whole form a rule down
    /// and the trail profile into the button row (review c6); the heading's box is held to one
    /// rule (the caps still sit on the same rule, nothing is clipped: Text does not clip).
    @ViewBuilder private var heading: some View {
        let s = "Sketch your own mountain"
        if FontPairing.current == .classic {
            Text(s).font(Typo.body(20, .semibold)).foregroundStyle(Palette.ink)
        } else {
            Text(s).font(Typo.poster(24)).tracking(Typo.posterTracking(24)).foregroundStyle(Palette.ink)
                .frame(height: Notebook.rule - 4, alignment: .bottomLeading)
        }
    }

    var body: some View {
        @Bindable var model = model
        let m = Procedural.generateMountain(model.sketch)
        RuledColumn(rule: Notebook.rule) {
            heading.onRule()
            if !compact {
                Text("It lasts exactly as long as you choose.").font(Typo.body(12.5)).foregroundStyle(Palette.muted).onRule()
                BlankLine()
            }
            Text("Name").kickerStyle(size: 10).onRule()
            // The name is written on its line; the small redraw button stands on the same line.
            HStack(alignment: .lastTextBaseline, spacing: 8) {
                TextField("", text: $model.sketch.name)
                    .textFieldStyle(.plain)
                    .font(FontPairing.current == .classic ? Typo.body(16, .medium) : Typo.poster(19))
                Button {
                    withAnimation(Motion.quick) {
                        model.sketch.name = MountainNames.name(seed: Double(UInt32.random(in: 1...999_999)),
                                                               shape: model.sketch.shape, biome: model.sketch.biome)
                    }
                } label: {
                    Image(systemName: "arrow.triangle.2.circlepath").font(.system(size: 11.5, weight: .semibold))
                }
                .buttonStyle(OutlineButtonStyle(height: Notebook.pill))
                .background(RoundedRectangle(cornerRadius: 10).fill(Palette.paper))
                .alignmentGuide(.lastTextBaseline) { d in d[.bottom] - RuledColumn.baselineLift }
                .help("Another name")
            }
            .onRule()
            HStack(spacing: 20) {
                Text("Minutes").kickerStyle(size: 10).frame(width: 96, alignment: .leading)
                Text("Summit height").kickerStyle(size: 10)
                Spacer()
                Text(SummitFormat.elevation(model.sketch.height) + " m")
                    .font(Typo.body(13, .semibold))
                    .monospacedDigit()
                    .foregroundStyle(Palette.ink)
                    .contentTransition(.numericText(value: model.sketch.height))
            }
            .onRule()
            HStack(spacing: 20) {
                MinuteStepper(minutes: $model.sketch.minutes, height: Notebook.pill)
                    .frame(width: 96, alignment: .leading)
                Slider(value: Binding(get: { model.sketch.height },
                                      set: { model.sketch.height = ($0 / 50).rounded() * 50 }), in: 500...8849)
                    .tint(Palette.accent)
                    .controlSize(.small)
            }
            Text("Shape").kickerStyle(size: 10).onRule()
            pills(Procedural.shapes, \.shape)
            Text("Landscape").kickerStyle(size: 10).onRule()
            pills(Procedural.landscapes, \.biome)
            Text("Reach the top at").kickerStyle(size: 10).onRule()
            pills(Procedural.summitTimes, \.summitAt)
            HStack(spacing: 20) {
                Toggle("A lake in front", isOn: Binding(get: { model.sketch.water }, set: { v in
                    withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { model.sketch.water = v }
                }))
                Toggle("A village below", isOn: Binding(get: { model.sketch.village ?? false }, set: { v in
                    withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { model.sketch.village = v }
                }))
            }
            .toggleStyle(LabeledSwitchStyle())
            // A blank line before the chart at every size (the compact page has room for it).
            BlankLine()
            HStack {
                Text("Trail profile").kickerStyle(size: 10)
                Spacer()
                Text("\(PeakFacts(mountain: m).gain) in \(SummitFormat.minutes(Int(model.sketch.minutes.rounded())))")
                    .font(Typo.body(12))
                    .foregroundStyle(Palette.muted)
                    .contentTransition(.numericText())
            }
            .onRule()
            // The chart box runs from one rule to another (its lid is the rule the label is written on).
            let chart = (compact ? 1 : 2) * Notebook.rule
            // Inset inside its box so the summit dot at the right end is not cut in half.
            TrailProfile(mountain: m, inset: 12)
                .frame(height: chart)
                .background(Palette.paper)
                .overlay(Rectangle().strokeBorder(Palette.ink.opacity(0.14), lineWidth: 1))
            HStack(spacing: 10) {
                Button {
                    withAnimation(Motion.standard) { model.redrawRidges() }
                } label: {
                    Label("Redraw", systemImage: "scribble")
                }
                .buttonStyle(OutlineButtonStyle(height: 40))
                .background(RoundedRectangle(cornerRadius: 10).fill(Palette.paper))
                Button {
                    withAnimation(Motion.standard) { model.saveSketch() }
                    withAnimation(Motion.quick) { savedFlash = true }
                    Task { @MainActor in
                        try? await Task.sleep(for: .seconds(1.4))
                        withAnimation(Motion.quick) { savedFlash = false }
                    }
                } label: {
                    Label(savedFlash ? "Saved" : "Save", systemImage: savedFlash ? "checkmark" : "tray.and.arrow.down")
                        .contentTransition(.symbolEffect(.replace))
                }
                .buttonStyle(OutlineButtonStyle(height: 40))
                .background(RoundedRectangle(cornerRadius: 10).fill(Palette.paper))
                Button("Begin the climb") { model.openPermitForSketch() }
                    .buttonStyle(FilledButtonStyle(height: 40))
            }
        }
    }

    /// One choice group; wrapped rows land on consecutive rules.
    private func pills(_ options: [Procedural.Option], _ key: WritableKeyPath<CustomMountainParams, String>) -> some View {
        FlowLayout(spacing: 6, rowSpacing: Notebook.rule - Notebook.pill) {
            ForEach(options) { o in
                RuledPill(label: o.label, selected: model.sketch[keyPath: key] == o.id) {
                    withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { model.sketch[keyPath: key] = o.id }
                }
            }
        }
    }
}

/// A choice on the ruled page: the shared ChoicePill's look (paper fill, hairline ink outline,
/// chosen in solid ink) drawn as a rounded rectangle with a half-height radius. The Capsule
/// outline left a short vertical tick past each end in snapshots ("( Volcano )|").
struct RuledPill: View {
    var label: String
    var selected: Bool
    var height: CGFloat = Notebook.pill
    var action: () -> Void

    var body: some View {
        let shape = RoundedRectangle(cornerRadius: height / 2, style: .circular)
        Button(action: action) {
            Text(label)
                .font(Typo.body(12.5, selected ? .semibold : .medium))
                .foregroundStyle(selected ? .white : Palette.ink)
                .padding(.horizontal, height < 26 ? 11 : 12)
                .frame(height: height)
                .background(shape.fill(selected ? Palette.ink : Palette.paper))
                .overlay(shape.inset(by: 0.5).stroke(selected ? Color.clear : Palette.ink.opacity(0.22), lineWidth: 1))
                .contentShape(shape)
        }
        .buttonStyle(PressableStyle())
        .animation(Motion.quick, value: selected)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}

/// Minus / plus in five-minute steps, the number rolling between values.
struct MinuteStepper: View {
    @Binding var minutes: Double
    var height: CGFloat = 32

    var body: some View {
        HStack(spacing: 0) {
            step(-5, "minus")
            Text("\(Int(minutes))")
                .font(Typo.body(height < 30 ? 15 : 17, .semibold))
                .monospacedDigit()
                .frame(width: height < 30 ? 34 : 46)
                .contentTransition(.numericText(value: minutes))
            step(5, "plus")
        }
        .frame(height: height)
        // Paper under, outline over: drawn the other way round the paper covered the stroke and
        // only the capsule's ends showed, as two loose brackets.
        .background(RoundedRectangle(cornerRadius: height / 2, style: .circular).fill(Palette.paper))
        .overlay(RoundedRectangle(cornerRadius: height / 2, style: .circular).inset(by: 0.5).stroke(Palette.ink.opacity(0.22), lineWidth: 1))
    }

    private func step(_ d: Double, _ icon: String) -> some View {
        Button {
            withAnimation(Motion.quick) { minutes = min(600, max(5, (minutes / 5).rounded() * 5 + d)) }
        } label: {
            Image(systemName: icon).font(.system(size: 10.5, weight: .bold)).frame(width: height < 30 ? 30 : 32, height: height).contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
        .foregroundStyle(Palette.ink)
        .buttonRepeatBehavior(.enabled)
    }
}

/// Switch with its label on the left (Sketch toggles).
struct LabeledSwitchStyle: ToggleStyle {
    func makeBody(configuration: Configuration) -> some View {
        HStack(spacing: 8) {
            Toggle("", isOn: configuration.$isOn).toggleStyle(TrailSwitchStyle()).labelsHidden()
            configuration.label.font(Typo.body(13, .medium)).foregroundStyle(Palette.ink)
        }
    }
}
