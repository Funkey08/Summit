import SummitCore
import SwiftUI

/// Sketch: a custom mountain that lasts exactly as long as you choose
/// (SummitCore.Procedural for the shape, MountainNames for the name).
struct SketchView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var scrub: Double = 0.92
    @State private var diceTurns: Double = 0

    var body: some View {
        let m = Procedural.generateMountain(model.sketch)
        HStack(alignment: .top, spacing: 28) {
            VStack(alignment: .leading, spacing: 14) {
                preview(m)
                scrubber(m)
                saved
            }
            .frame(maxWidth: .infinity)
            SketchControls()
                .frame(width: 420)
        }
        .padding(.top, TopBar.height + 10)
        .padding(.horizontal, 32)
        .padding(.bottom, 24)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
        .background(Palette.sand)
    }

    private func preview(_ m: Mountain) -> some View {
        ZStack(alignment: .bottomTrailing) {
            SceneHost(mountain: m, progress: scrub, posterLabel: true)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
                .background(RoundedRectangle(cornerRadius: 14, style: .continuous).fill(Palette.shadow).offset(y: 6))
                .id("\(model.sketch.seed)-\(model.sketch.shape)-\(model.sketch.biome)-\(model.sketch.water)-\(model.sketch.summitAt)")
                .transition(.opacity)
            // Surprise: the distinctive control, on the mountain it changes.
            Button {
                withAnimation(Motion.respecting(reduceMotion, .spring(response: 0.45, dampingFraction: 0.6))) {
                    diceTurns += 1
                    model.surpriseSketch()
                }
            } label: {
                HStack(spacing: 10) {
                    Image(systemName: "dice.fill")
                        .font(.system(size: 20, weight: .semibold))
                        .rotationEffect(.degrees(diceTurns * 180))
                    VStack(alignment: .leading, spacing: 0) {
                        Text("Surprise me").font(Typo.body(14, .bold))
                        Text("a new mountain").font(Typo.body(11, .medium)).opacity(0.85)
                    }
                }
                .foregroundStyle(.white)
                .padding(.leading, 16)
                .padding(.trailing, 20)
                .frame(height: 54)
                .background(
                    Capsule().fill(Palette.accent)
                        .background(Capsule().fill(Palette.accentDeep).offset(y: 4))
                )
            }
            .buttonStyle(PressableStyle())
            .padding(18)
            .help("A random shape, landscape, height and name")
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: model.sketch)
    }

    private func scrubber(_ m: Mountain) -> some View {
        let f = PeakFacts(mountain: m)
        return HStack(spacing: 14) {
            Text("Preview").kickerStyle(size: 10.5)
            Slider(value: $scrub, in: 0...1)
                .tint(Palette.accent)
                .controlSize(.small)
            Text(SummitFormat.clock(m.trail.hour(at: scrub)))
                .font(Typo.body(14, .semibold))
                .monospacedDigit()
                .frame(width: 48, alignment: .trailing)
            Text("Set off \(f.setOff) · top \(f.top)")
                .font(Typo.body(12.5))
                .foregroundStyle(Palette.muted)
                .fixedSize()
        }
        .padding(.horizontal, 4)
    }

    @ViewBuilder private var saved: some View {
        if !model.savedSketches.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                Text("Your sketches").kickerStyle(size: 10.5)
                ScrollView(.horizontal) {
                    HStack(spacing: 7) {
                        ForEach(model.savedSketches.prefix(12)) { s in
                            if let p = s.params {
                                ChoicePill(label: "\(s.name) · \(Int(p.minutes)) min", selected: model.sketch == p) {
                                    withAnimation(Motion.standard) { model.sketch = p }
                                }
                            }
                        }
                    }
                }
                .scrollIndicators(.never)
            }
        }
    }
}

/// The form on the right of the Sketch page.
struct SketchControls: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var savedFlash = false

    var body: some View {
        @Bindable var model = model
        PaperCard(padding: 24) {
            VStack(alignment: .leading, spacing: 16) {
                VStack(alignment: .leading, spacing: 3) {
                    Text("Sketch your own mountain").font(Typo.body(21, .semibold)).foregroundStyle(Palette.ink)
                    Text("It lasts exactly as long as you choose.").font(Typo.body(13)).foregroundStyle(Palette.muted)
                }
                VStack(alignment: .leading, spacing: 6) {
                    Text("Name").kickerStyle(size: 10)
                    HStack(spacing: 8) {
                        TextField("", text: $model.sketch.name)
                            .textFieldStyle(.plain)
                            .font(Typo.body(16, .medium))
                            .padding(.vertical, 6)
                            .overlay(alignment: .bottom) { Rectangle().fill(Palette.rule).frame(height: 1.2) }
                        Button {
                            withAnimation(Motion.quick) {
                                model.sketch.name = MountainNames.name(seed: Double(UInt32.random(in: 1...999_999)),
                                                                       shape: model.sketch.shape, biome: model.sketch.biome)
                            }
                        } label: {
                            Image(systemName: "arrow.triangle.2.circlepath").font(.system(size: 12, weight: .semibold))
                        }
                        .buttonStyle(OutlineButtonStyle(height: 28))
                        .help("Another name")
                    }
                }
                HStack(alignment: .top, spacing: 22) {
                    VStack(alignment: .leading, spacing: 6) {
                        Text("Minutes").kickerStyle(size: 10)
                        MinuteStepper(minutes: $model.sketch.minutes)
                    }
                    VStack(alignment: .leading, spacing: 6) {
                        HStack {
                            Text("Summit height").kickerStyle(size: 10)
                            Spacer()
                            Text(SummitFormat.elevation(model.sketch.height) + " m")
                                .font(Typo.body(13, .semibold))
                                .monospacedDigit()
                                .contentTransition(.numericText(value: model.sketch.height))
                        }
                        Slider(value: Binding(get: { model.sketch.height },
                                              set: { model.sketch.height = ($0 / 10).rounded() * 10 }), in: 500...8849)
                            .tint(Palette.accent)
                            .controlSize(.small)
                    }
                }
                choices("Shape", Procedural.shapes, \.shape)
                choices("Landscape", Procedural.landscapes, \.biome)
                choices("Reach the top at", Procedural.summitTimes, \.summitAt)
                HStack(spacing: 20) {
                    Toggle("A lake in front", isOn: $model.sketch.water)
                    Toggle("A village below", isOn: Binding(get: { model.sketch.village ?? false }, set: { model.sketch.village = $0 }))
                }
                .toggleStyle(LabeledSwitchStyle())
                Spacer(minLength: 0)
                let m = Procedural.generateMountain(model.sketch)
                VStack(alignment: .leading, spacing: 6) {
                    HStack {
                        Text("Trail profile").kickerStyle(size: 10)
                        Spacer()
                        Text("\(PeakFacts(mountain: m).gain) in \(SummitFormat.minutes(Int(model.sketch.minutes.rounded())))")
                            .font(Typo.body(12))
                            .foregroundStyle(Palette.muted)
                            .contentTransition(.numericText())
                    }
                    TrailProfile(mountain: m)
                        .frame(height: 52)
                }
                .padding(.bottom, 6)
                HStack(spacing: 10) {
                    Button {
                        withAnimation(Motion.standard) { model.redrawRidges() }
                    } label: {
                        Label("Redraw", systemImage: "scribble")
                    }
                    .buttonStyle(OutlineButtonStyle(height: 42))
                    Button {
                        model.saveSketch()
                        withAnimation(Motion.quick) { savedFlash = true }
                        Task { @MainActor in
                            try? await Task.sleep(for: .seconds(1.4))
                            withAnimation(Motion.quick) { savedFlash = false }
                        }
                    } label: {
                        Label(savedFlash ? "Saved" : "Save", systemImage: savedFlash ? "checkmark" : "tray.and.arrow.down")
                            .contentTransition(.symbolEffect(.replace))
                    }
                    .buttonStyle(OutlineButtonStyle(height: 42))
                    Button("Begin the climb") { model.openPermitForSketch() }
                        .buttonStyle(FilledButtonStyle(height: 42))
                }
            }
        }
        .frame(maxHeight: .infinity, alignment: .top)
    }

    private func choices(_ title: String, _ options: [Procedural.Option], _ key: WritableKeyPath<CustomMountainParams, String>) -> some View {
        VStack(alignment: .leading, spacing: 7) {
            Text(title).kickerStyle(size: 10)
            FlowLayout(spacing: 6, rowSpacing: 6) {
                ForEach(options) { o in
                    ChoicePill(label: o.label, selected: model.sketch[keyPath: key] == o.id) {
                        withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { model.sketch[keyPath: key] = o.id }
                    }
                }
            }
        }
    }
}

/// Minus / plus in five-minute steps, the number rolling between values.
struct MinuteStepper: View {
    @Binding var minutes: Double

    var body: some View {
        HStack(spacing: 0) {
            step(-5, "minus")
            Text("\(Int(minutes))")
                .font(Typo.body(17, .semibold))
                .monospacedDigit()
                .frame(width: 46)
                .contentTransition(.numericText(value: minutes))
            step(5, "plus")
        }
        .frame(height: 32)
        .background(Capsule().strokeBorder(Palette.ink.opacity(0.22), lineWidth: 1))
    }

    private func step(_ d: Double, _ icon: String) -> some View {
        Button {
            withAnimation(Motion.quick) { minutes = min(600, max(5, (minutes / 5).rounded() * 5 + d)) }
        } label: {
            Image(systemName: icon).font(.system(size: 11, weight: .bold)).frame(width: 32, height: 32).contentShape(Rectangle())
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
