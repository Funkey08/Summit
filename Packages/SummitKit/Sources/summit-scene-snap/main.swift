// summit-scene-snap: renders Poster-theme scenes to PNG for visual checks.
//
//   summit-scene-snap --peaks fuji,everest --hours 5,12,19.2 --progress 0.4 --out DIR --size 1600x900
//   summit-scene-snap --sheet --hours 12 --out DIR [--size 480x270] [--cols 6]     # every catalog peak on one sheet
//   summit-scene-snap --compare --peaks fuji,kilimanjaro --out DIR [--hours 6,12,18,22] [--focus 0.66] [--card]
//                     # what Expedition shows: 1280x820 renders with the summit at 66 % across, one row per peak
//   options: --data DIR (extension/data), --assets DIR (assets/scenery), --season spring|summer|autumn|winter,
//            --seed N, --time T (animation seconds), --no-trail, --custom (adds a few generated custom mountains),
//            --focus F (summit position across the view, 0...1, as the app's SceneHost), --tile WxH (compare tile size),
//            --card (shade the area the Expedition plan card covers), --no-scenes (ignore data/scenes compositions)
import CoreGraphics
import CoreText
import Foundation
import ImageIO
import SummitCore
import SummitPixelTheme
import SummitPosterTheme
import SummitScene
import UniformTypeIdentifiers

struct Options {
    var peaks: [String] = []
    var hours: [Double?] = [nil]
    var progress = 0.4
    /// True when `--progress` was given (pixel layer folders then draw their `trail` item at it).
    var progressGiven = false
    var out = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
    var size = CGSize(width: 1600, height: 900)
    var sheet = false
    var cols = 6
    var data: URL?
    var assets: URL?
    var season: Season?
    var seed: UInt32 = 0
    var time = 0.0
    var trail = true
    var custom = false
    var dump = false
    var focus: CGFloat?
    var compare = false
    var tile = CGSize(width: 640, height: 410)
    var card = false
    var noScenes = false
    var audit: URL?
    /// Progress values for the trail audit (`--trail-stats 0.05,0.4,0.95`); empty = no audit.
    var trailStats: [Double] = []
    var pixel = false
    var pixelFrames = 0
    var fps = 12.0
    var loop: Double?
    /// Pixel art direction: `demo` (engine proof scene, default) or `craft` (CraftFujiScene, Fuji only).
    var direction = "demo"
    /// A layer folder (docs/pixel-layers.md) to render instead of a coded direction (`--layers DIR`).
    var layers: URL?
}

func parse() -> Options {
    var o = Options()
    var args = Array(CommandLine.arguments.dropFirst())
    func value() -> String { args.isEmpty ? "" : args.removeFirst() }
    while !args.isEmpty {
        let a = args.removeFirst()
        switch a {
        case "--peaks": o.peaks = value().split(separator: ",").map(String.init)
        case "--hours": o.hours = value().split(separator: ",").map { $0 == "auto" ? nil : Double($0) }
        case "--progress": o.progress = Double(value()) ?? 0.4; o.progressGiven = true
        case "--out": o.out = URL(fileURLWithPath: value())
        case "--size":
            let p = value().split(separator: "x").compactMap { Double($0) }
            if p.count == 2 { o.size = CGSize(width: p[0], height: p[1]) }
        case "--sheet": o.sheet = true
        case "--cols": o.cols = Int(value()) ?? 6
        case "--data": o.data = URL(fileURLWithPath: value())
        case "--assets": o.assets = URL(fileURLWithPath: value())
        case "--season": o.season = Season(rawValue: value())
        case "--seed": o.seed = UInt32(value()) ?? 0
        case "--time": o.time = Double(value()) ?? 0
        case "--no-trail": o.trail = false
        case "--custom": o.custom = true
        case "--dump": o.dump = true
        case "--focus": o.focus = Double(value()).map { CGFloat($0) }
        case "--compare": o.compare = true
        case "--card": o.card = true
        case "--no-scenes": o.noScenes = true
        case "--audit": o.audit = URL(fileURLWithPath: value())
        case "--trail-stats": o.trailStats = value().split(separator: ",").compactMap { Double($0) }
        case "--pixel": o.pixel = true
        case "--pixel-frames": o.pixelFrames = Int(value()) ?? 0; o.pixel = true
        case "--fps": o.fps = Double(value()) ?? 12
        case "--loop": o.loop = Double(value())
        case "--direction": o.direction = value()
        case "--layers": o.layers = URL(fileURLWithPath: value()); o.pixel = true; o.direction = "layers"
        case "--tile":
            let p = value().split(separator: "x").compactMap { Double($0) }
            if p.count == 2 { o.tile = CGSize(width: p[0], height: p[1]) }
        case "-h", "--help":
            print("usage: summit-scene-snap [--peaks a,b] [--hours 5,12] [--progress 0.4] [--size WxH] [--out DIR] [--sheet] [--cols N] [--season S] [--seed N] [--time T] [--no-trail] [--custom] [--focus F] [--compare [--tile WxH] [--card]] [--no-scenes] [--audit OUT.json] [--trail-stats 0.05,0.4,0.95]")
            exit(0)
        default:
            FileHandle.standardError.write(Data("unknown option \(a)\n".utf8))
            exit(2)
        }
    }
    return o
}

func repoRoot() -> URL? {
    var dir = URL(fileURLWithPath: #filePath)
    for _ in 0..<8 {
        dir = dir.deletingLastPathComponent()
        if FileManager.default.fileExists(atPath: dir.appendingPathComponent("extension/data/catalog.json").path) { return dir }
    }
    var cwd = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
    for _ in 0..<8 {
        if FileManager.default.fileExists(atPath: cwd.appendingPathComponent("extension/data/catalog.json").path) { return cwd }
        cwd = cwd.deletingLastPathComponent()
    }
    return nil
}

func writePNG(_ img: CGImage, _ url: URL) throws {
    guard let dest = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else {
        throw NSError(domain: "snap", code: 1, userInfo: [NSLocalizedDescriptionKey: "cannot write \(url.path)"])
    }
    CGImageDestinationAddImage(dest, img, nil)
    guard CGImageDestinationFinalize(dest) else { throw NSError(domain: "snap", code: 2) }
}

func hourLabel(_ h: Double?) -> String { h.map { String(format: "%05.2f", $0) } ?? "auto" }

let o = parse()
guard let root = repoRoot() ?? o.data?.deletingLastPathComponent().deletingLastPathComponent() else {
    FileHandle.standardError.write(Data("cannot find the repo (extension/data); pass --data and --assets\n".utf8))
    exit(1)
}
let dataDir = o.data ?? root.appendingPathComponent("extension/data")
let assetDir = o.assets ?? root.appendingPathComponent("assets/scenery")
let library = try MountainLibrary(directory: dataDir)
let assets = try AssetLibrary(directory: assetDir)
for (n, e) in assets.failures { FileHandle.standardError.write(Data("asset \(n) skipped: \(e)\n".utf8)) }
try FileManager.default.createDirectory(at: o.out, withIntermediateDirectories: true)
let builder = SceneBuilder(assets: assets, compositions: o.noScenes ? [:] : nil)
for (n, e) in assets.failures where n.hasPrefix("scenes/") { FileHandle.standardError.write(Data("\(n): \(e)\n".utf8)) }

/// Draws a small label (white on a dark tab) at the top-left of a rect in a y-up bitmap context.
func label(_ text: String, in cg: CGContext, at rect: CGRect) {
    let font = CTFontCreateWithName("Avenir Next Demi Bold" as CFString, 15, nil)
    let attrs: [NSAttributedString.Key: Any] = [NSAttributedString.Key(kCTFontAttributeName as String): font,
                                                NSAttributedString.Key(kCTForegroundColorAttributeName as String): CGColor(gray: 1, alpha: 1)]
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attrs))
    let w = CTLineGetTypographicBounds(line, nil, nil, nil)
    cg.setFillColor(CGColor(srgbRed: 0.1, green: 0.11, blue: 0.14, alpha: 0.78))
    cg.fill(CGRect(x: rect.minX + 6, y: rect.maxY - 28, width: CGFloat(w) + 14, height: 22))
    cg.textPosition = CGPoint(x: rect.minX + 13, y: rect.maxY - 22)
    CTLineDraw(line, cg)
}

var mountains: [Mountain] = []
let ids = o.peaks.isEmpty ? library.entries.map(\.id) : o.peaks
for id in ids {
    do { mountains.append(try library.mountainWithLandscape(id: id)) } catch { FileHandle.standardError.write(Data("\(id): \(error)\n".utf8)) }
}
if o.custom {
    for (i, biome) in ["alpine", "savanna", "conifer", "desert", "fynbos", "glacier"].enumerated() {
        var p = Procedural.randomParams(seed: Double(11 + i * 7))
        p.biome = biome
        p.water = i % 2 == 0
        p.village = i % 3 != 2
        mountains.append(Procedural.generateMountain(p))
    }
}

if let auditURL = o.audit {
    try Audit.run(mountains, builder: builder, assets: assets, out: auditURL)
    exit(0)
}

var skippedAll = Set<String>()
/// Art-direction notes from the builder's checks (`foreground.small` ...), once per peak.
var notesByPeak: [String: Set<String>] = [:]
@MainActor func collectNotes(_ scene: SceneModel) {
    if !scene.notes.isEmpty { notesByPeak[scene.mountainID, default: []].formUnion(scene.notes) }
}
let started = Date()
if !o.trailStats.isEmpty {
    // trail audit in the app's crop (1280x820, as render.sh): one line per peak and progress, no images
    let size = CGSize(width: 1280, height: 820)
    for m in mountains {
        for p in o.trailStats {
            let scene = builder.build(mountain: m, progress: p, hour: 12, season: o.season, seed: o.seed, size: size, focusX: o.focus ?? 0.5)
            let s = TrailShaping.stats(scene.trail, ridges: scene.ridges, view: scene.viewport)
            print("trailstats \(m.id) p\(p) runs \(s.runs) specks \(s.specks) midslope \(s.midSlopeEnds) strayhidden \(s.strayHidden)")
            if o.dump {
                let pts = scene.trail.points
                var a = 0
                for k in 1...pts.count where k == pts.count || pts[k].visible != pts[a].visible {
                    print(String(format: "  %@ %d-%d  %.0f,%.0f -> %.0f,%.0f  len %.0f", pts[a].visible ? "seen  " : "hidden", a, k - 1,
                                 Double(pts[a].point.x), Double(pts[a].point.y), Double(pts[k - 1].point.x), Double(pts[k - 1].point.y),
                                 TrailShaping.length(pts, max(0, a - 1), min(pts.count - 1, k))))
                    a = k
                }
                if ProcessInfo.processInfo.environment["SNAP_POINTS"] != nil {
                    let v = scene.viewport
                    print(String(format: "  viewport %.0f,%.0f %.0fx%.0f", Double(v.minX), Double(v.minY), Double(v.width), Double(v.height)))
                    for (k, q) in pts.enumerated() {
                        print(String(format: "  pt %d t %.4f  %.0f,%.0f %@", k, q.t, Double(q.point.x), Double(q.point.y), q.visible ? "seen" : "hidden"))
                    }
                }
                for r in scene.ridges where r.role != .far {
                    print("  ridge \(r.index) \(r.role.rawValue) " + stride(from: 0, to: 1601, by: 50).map { x in
                        TrailShaping.ridgeY(r.points.sorted { $0.x < $1.x }, Double(x)).map { "\(x):\(Int($0))" } ?? "\(x):-" }.joined(separator: " "))
                }
            }
        }
    }
} else if o.pixel {
    // The pixel engine's demo scene: 320x205 art pixels, x4 nearest neighbour -> 1280x820 (docs/pixel-engine.md).
    //   --pixel                      <peak>-h<hour>-app.png at animation time --time
    //   --pixel-frames N --fps F     <peak>-h<hour>-frames/0000.png ... (N frames; --loop S closes the movers in S s)
    let layout = PixelLayout.fit(windowWidth: 1280, windowHeight: 820)
    for m in mountains {
        let loop = o.loop ?? (o.pixelFrames > 0 ? Double(o.pixelFrames) / o.fps : nil)
        let scene: any PixelScene
        let entries: Int
        switch o.direction {
        case "demo":
            let d = PixelDemoScene(mountain: m, season: o.season, width: layout.canvasWidth, height: layout.canvasHeight, loopSeconds: loop)
            scene = d; entries = d.book.entryCount
        case "craft":
            // the craft prototype is drawn for Fuji at 320x205 (8 s loop on fixed clocks)
            guard m.id == "fuji" else { FileHandle.standardError.write(Data("craft: \(m.id) skipped (Fuji only)\n".utf8)); continue }
            let c = CraftFujiScene(mountain: m)
            scene = c; entries = c.book.entryCount
        case "layers":
            // pre-rendered layers (docs/pixel-layers.md): any peak whose folder loads
            let l = try PixelLayerScene(directory: o.layers!, mountain: m)
            scene = l; entries = l.keyframes.values.map(\.palette.count).max() ?? 0
        case "board":
            // the board prototype (b-dir-board, cycle 2) is drawn for Fuji at 320x205 (96-frame loop at 12 fps)
            guard m.id == "fuji" else { FileHandle.standardError.write(Data("board: \(m.id) skipped (Fuji only)\n".utf8)); continue }
            let c = BoardFujiScene(mountain: m)
            scene = c; entries = c.book.entryCount
        default:
            FileHandle.standardError.write(Data("unknown --direction \(o.direction) (demo, craft, board)\n".utf8))
            exit(2)
        }
        for h in o.hours {
            let hour = h ?? 12
            let tag = "\(m.id)-h\(hourLabel(hour))\(o.season.map { "-" + $0.rawValue } ?? "")"
            let clock = FrameClock(fps: o.fps)
            if o.pixelFrames > 0 {
                let dir = o.out.appendingPathComponent("\(tag)-frames")
                try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
                var worstOff = 0, worstBroken = 0, maxColours = 0, maxIdx = 0, ms = 0.0
                for f in 0..<o.pixelFrames {
                    let t0 = Date()
                    let fr = PixelRenderer.render(scene, at: PixelTime(hour: hour, seconds: clock.time(ofFrame: f), progress: o.progressGiven ? o.progress : nil), scale: layout.scale,
                                                  crop: (1280, 820), measure: true)
                    ms += Date().timeIntervalSince(t0) * 1000
                    guard let img = fr.image, let s = fr.stats else { continue }
                    try writePNG(img, dir.appendingPathComponent(String(format: "%04d.png", f)))
                    worstOff = max(worstOff, s.offPalettePixels); worstBroken = max(worstBroken, s.brokenBlocks)
                    maxColours = max(maxColours, s.colorsInImage); maxIdx = max(maxIdx, s.indicesUsed)
                }
                print(String(format: "%@: %d frames @ %.0f fps (%.2f s loop) palette %d, max colours/frame %d, max indices %d, off-palette %d, broken blocks %d, %.1f ms/frame (render+checks)",
                             tag, o.pixelFrames, o.fps, Double(o.pixelFrames) / o.fps, entries, maxColours, maxIdx, worstOff, worstBroken, ms / Double(max(1, o.pixelFrames))))
            } else {
                let t0 = Date()
                let fr = PixelRenderer.render(scene, at: PixelTime(hour: hour, seconds: o.time, progress: o.progressGiven ? o.progress : nil), scale: layout.scale, crop: (1280, 820), measure: true)
                let ms = Date().timeIntervalSince(t0) * 1000
                guard let img = fr.image, let s = fr.stats else { continue }
                try writePNG(img, o.out.appendingPathComponent("\(tag)-app.png"))
                print(String(format: "%@-app.png: canvas %dx%d x%d, palette %d, colours %d, indices %d, off-palette %d, broken blocks %d, %.1f ms",
                             tag, layout.canvasWidth, layout.canvasHeight, layout.scale, s.paletteSize, s.colorsInImage, s.indicesUsed, s.offPalettePixels, s.brokenBlocks, ms))
            }
        }
    }
} else if o.compare {
    // Expedition's crop: a 1280x820 window with the summit at `focus` across (default 0.66), one row per peak
    let hours: [Double?] = o.hours == [nil] ? [6, 12, 18, 22] : o.hours
    let size = CGSize(width: 1280, height: 820)
    let focus = o.focus ?? 0.66
    let tw = Int(o.tile.width), th = Int(o.tile.height), pad = 8
    let W = hours.count * tw + (hours.count + 1) * pad, H = mountains.count * th + (mountains.count + 1) * pad
    guard let cs = CGColorSpace(name: CGColorSpace.sRGB),
          let sheet = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: cs,
                                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { exit(1) }
    sheet.setFillColor(CGColor(srgbRed: 0.16, green: 0.17, blue: 0.2, alpha: 1))
    sheet.fill(CGRect(x: 0, y: 0, width: W, height: H))
    sheet.interpolationQuality = .high
    for (row, m) in mountains.enumerated() {
        for (col, h) in hours.enumerated() {
            let scene = builder.build(mountain: m, progress: o.progress, hour: h, season: o.season, seed: o.seed, size: size, focusX: focus)
            skippedAll.formUnion(scene.skipped); collectNotes(scene)
            guard let img = PosterRenderer(scene: scene, assets: assets, showsTrail: o.trail).image(pixelSize: size, time: o.time) else { continue }
            let tag = "\(m.id)-h\(hourLabel(h))\(o.season.map { "-" + $0.rawValue } ?? "")"
            try writePNG(img, o.out.appendingPathComponent("\(tag)-app.png"))
            let x = pad + col * (tw + pad), y = H - (pad + row * (th + pad)) - th
            let r = CGRect(x: x, y: y, width: tw, height: th)
            sheet.draw(img, in: r)
            if o.card {
                // the plan card of Expedition (left 4-38 % across, 41-87 % down)
                sheet.setFillColor(CGColor(srgbRed: 0.97, green: 0.95, blue: 0.91, alpha: 0.86))
                sheet.fill(CGRect(x: r.minX + r.width * 0.044, y: r.minY + r.height * 0.13, width: r.width * 0.336, height: r.height * 0.46))
            }
            label("\(m.id)  \(String(format: "%.1f", scene.hour)) h  \(scene.sky.from.rawValue)\(scene.composed ? "  composed" : "")", in: sheet, at: r)
            print("\(tag): phase \(scene.sky.from.rawValue)->\(scene.sky.to.rawValue) instances \(scene.instances.count) composed \(scene.composed) unsupported \(scene.unsupportedFlagEnds(assets: assets))")
        }
    }
    if let img = sheet.makeImage() {
        let url = o.out.appendingPathComponent("compare\(o.season.map { "-" + $0.rawValue } ?? "").png")
        try writePNG(img, url)
        print("wrote \(url.path)")
    }
} else if o.sheet {
    for h in o.hours {
        let cols = max(1, o.cols)
        let rows = (mountains.count + cols - 1) / cols
        let cw = Int(o.size.width), ch = Int(o.size.height), pad = 6
        let W = cols * cw + (cols + 1) * pad, H = rows * ch + (rows + 1) * pad
        guard let cs = CGColorSpace(name: CGColorSpace.sRGB),
              let sheet = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: cs,
                                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { exit(1) }
        sheet.setFillColor(CGColor(srgbRed: 0.16, green: 0.17, blue: 0.2, alpha: 1))
        sheet.fill(CGRect(x: 0, y: 0, width: W, height: H))
        for (i, m) in mountains.enumerated() {
            let scene = builder.build(mountain: m, progress: o.progress, hour: h, season: o.season, seed: o.seed, size: o.size, focusX: o.focus)
            skippedAll.formUnion(scene.skipped); collectNotes(scene)
            let r = PosterRenderer(scene: scene, assets: assets, showsTrail: o.trail)
            guard let img = r.image(pixelSize: o.size, time: o.time) else { continue }
            let c = i % cols, row = i / cols
            let x = pad + c * (cw + pad), y = H - (pad + row * (ch + pad)) - ch
            sheet.draw(img, in: CGRect(x: x, y: y, width: cw, height: ch))
        }
        if let img = sheet.makeImage() {
            let url = o.out.appendingPathComponent("sheet-h\(hourLabel(h))-p\(o.progress).png")
            try writePNG(img, url)
            print("wrote \(url.path)  (\(mountains.count) peaks, order: \(mountains.map(\.id).joined(separator: ",")))")
        }
    }
} else {
    for m in mountains {
        for h in o.hours {
            let scene = builder.build(mountain: m, progress: o.progress, hour: h, season: o.season, seed: o.seed, size: o.size, focusX: o.focus)
            skippedAll.formUnion(scene.skipped); collectNotes(scene)
            let r = PosterRenderer(scene: scene, assets: assets, showsTrail: o.trail)
            guard let img = r.image(pixelSize: o.size, time: o.time) else { continue }
            let url = o.out.appendingPathComponent("\(m.id)-h\(hourLabel(h))-p\(o.progress)\(o.season.map { "-" + $0.rawValue } ?? "").png")
            try writePNG(img, url)
            if o.dump {
                for i in scene.instances {
                    print(String(format: "  %@ at %.0f,%.0f  h=%.1f  haze %.2f  %@ %@", i.asset, Double(i.anchor.x), Double(i.anchor.y),
                                 (assets[i.asset]?.heightM ?? 0) * i.pxPerMetre, i.haze, "\(i.support)", i.tints.description))
                }
                for c in scene.backClouds + scene.frontClouds { print("  cloud \(c.asset) at \(Int(c.anchor.x)),\(Int(c.anchor.y)) alt \(Int(c.altitude)) f \(c.distance)") }
                for f in scene.flagStrings { print("  flags \(f.from) -> \(f.to) \(f.fromSupport) / \(f.toSupport) n=\(f.flags.count)") }
            }
            print("wrote \(url.lastPathComponent)  hour \(String(format: "%.2f", scene.hour)) phase \(scene.sky.from.rawValue)->\(scene.sky.to.rawValue) \(String(format: "%.2f", scene.sky.blend)) instances \(scene.instances.count) flags \(scene.flagStrings.count) unsupported \(scene.unsupportedFlagEnds(assets: assets))")
        }
    }
}
for id in notesByPeak.keys.sorted() {
    for n in notesByPeak[id]!.sorted() { print("note \(id): \(n)") }
}
if !skippedAll.isEmpty { print("skipped (no asset/handler): \(skippedAll.sorted().joined(separator: ", "))") }
print(String(format: "done in %.1fs", Date().timeIntervalSince(started)))
