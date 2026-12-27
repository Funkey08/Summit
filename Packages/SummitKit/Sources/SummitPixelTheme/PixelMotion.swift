import Foundation

/// Time -> frame index at a fixed rate, with pause while the scene is hidden.
///
/// Pure value type with explicit timestamps (no wall clock inside), so snapshots and tests are deterministic:
/// the same calls give the same frames. Paused time does not advance the animation; on resume the frame
/// continues from where it stopped, never jumps.
public struct FrameClock: Sendable, Hashable {
    /// Frames per second (the craft guide asks for 12 or less).
    public let fps: Double
    /// Host time (seconds) at which animation time 0 began.
    public private(set) var origin: Double
    /// Host time at which the clock was paused, nil while running.
    public private(set) var pausedAt: Double?

    public init(fps: Double = 12, origin: Double = 0) {
        precondition(fps > 0)
        self.fps = fps
        self.origin = origin
    }

    public var isPaused: Bool { pausedAt != nil }

    /// Animation seconds at host time `now` (frozen while paused).
    public func seconds(at now: Double) -> Double { max(0, (pausedAt ?? now) - origin) }

    /// Frame index at host time `now`: floor(seconds x fps).
    public func frame(at now: Double) -> Int { Self.frame(seconds: seconds(at: now), fps: fps) }

    /// The animation time of a frame's start, the value every mover should be evaluated at, so a frame is
    /// the same whenever inside its 1/fps window it is drawn.
    public func time(ofFrame f: Int) -> Double { Double(f) / fps }

    /// Stops the clock (scene hidden, window minimised).
    public mutating func pause(at now: Double) { if pausedAt == nil { pausedAt = now } }

    /// Restarts it; the hidden interval is skipped.
    public mutating func resume(at now: Double) {
        guard let p = pausedAt else { return }
        origin += now - p
        pausedAt = nil
    }

    public static func frame(seconds: Double, fps: Double) -> Int { Int(floor(seconds * fps + 1e-9)) }
}

/// A palette range that rotates (Mark Ferrari's colour cycling): `length` entries from `start` shift by one
/// step `stepsPerSecond` times a second. Pixels never move; the colours walk through them.
public struct ColorCycle: Sendable, Hashable {
    public var start: Int
    public var length: Int
    public var stepsPerSecond: Double
    /// Rotate the other way.
    public var reverse: Bool
    /// Steps added before rotating (desynchronises ranges with the same rate).
    public var phase: Int

    public init(start: Int, length: Int, stepsPerSecond: Double, reverse: Bool = false, phase: Int = 0) {
        precondition(length >= 1)
        self.start = start
        self.length = length
        self.stepsPerSecond = stepsPerSecond
        self.reverse = reverse
        self.phase = phase
    }

    /// Whole steps taken by animation time `t` (frame-quantised by the caller's clock).
    public func step(at t: Double) -> Int { Int(floor(t * stepsPerSecond + 1e-9)) + phase }

    /// Applies the rotation to `p` in place.
    public func apply(to p: inout PixelPalette, at t: Double) {
        let n = length
        guard n > 1, start >= 0, start + n <= p.count else { return }
        let s = ((step(at: t) % n) + n) % n
        let src = Array(p.colors[start..<(start + n)])
        for i in 0..<n {
            p.colors[start + i] = reverse ? src[(i - s + n * 2) % n] : src[(i + s) % n]
        }
    }

    /// True when a loop of `seconds` returns this range to its starting state (steps per loop is a whole
    /// multiple of `length`), so the last frame flows into the first.
    public func isSeamless(loopSeconds seconds: Double) -> Bool {
        let steps = seconds * stepsPerSecond
        return abs(steps - steps.rounded()) < 1e-9 && Int(steps.rounded()) % length == 0
    }
}

/// Whole-pixel motion helpers. Every function returns integers (art pixels or sprite frames) from animation
/// seconds, so movers step in whole pixels on their own slow clocks (craft guide, rule 9). Functions taking
/// a `period` are periodic in it: choose periods that divide the loop length for seamless loops.
public enum PixelMotion {
    /// Deterministic per-object phase in 0..<1 from an integer seed (no global RNG).
    public static func hash01(_ seed: Int) -> Double {
        var h = UInt64(bitPattern: Int64(seed)) &* 0x9E37_79B9_7F4A_7C15
        h ^= h >> 29; h = h &* 0xBF58_476D_1CE4_E5B9; h ^= h >> 32
        return Double(h % 1_000_003) / 1_000_003
    }

    /// The fractional part of `x`, snapped to a 1e-9 grid, so `t` and `t + period` give the same phase
    /// despite floating-point error (seamless loops need exact equality, not near equality).
    public static func phase(_ x: Double) -> Double {
        let f = ((x - floor(x)) * 1e9).rounded() / 1e9
        return f >= 1 ? 0 : f
    }

    /// Grass or reed tip offset in whole pixels: steps through `poses` poses (3 or 4) of a sway
    /// -amplitude...amplitude over `period` seconds, offset by a per-tuft phase.
    /// Pose order is a ping-pong (0, 1, 2, 1 for 3 poses) so the tip swings and comes back.
    public static func sway(t: Double, period: Double, seed: Int, amplitude: Int = 1, poses: Int = 4) -> Int {
        let ph = phase(t / period + hash01(seed))
        let cycle = max(2, 2 * (poses - 1))           // ping-pong positions
        let k = Int(floor(ph * Double(cycle))) % cycle
        let pose = k < poses ? k : cycle - k           // 0...poses-1
        let x = Double(pose) / Double(max(1, poses - 1)) // 0...1
        return Int((Double(-amplitude) + x * Double(2 * amplitude)).rounded())
    }

    /// Cloud drift: x of a mover at `speed` px/s from `x0`, wrapped into `-margin..<width+margin`, floored
    /// to a whole pixel (an unbounded clock in the app: real drift, never reversing).
    public static func drift(t: Double, x0: Double, speed: Double, width: Int, margin: Int) -> Int {
        let span = Double(width + 2 * margin)
        var x = (x0 + speed * t + Double(margin)).truncatingRemainder(dividingBy: span)
        if x < 0 { x += span }
        return Int(floor(x)) - margin
    }

    /// Drift for a closed loop of `period` seconds: the mover goes `distance` px one way and back
    /// (triangle wave), whole pixels, seamless at the loop. Use for short marketing loops where a true
    /// drift cannot close; the app uses ``drift(t:x0:speed:width:margin:)``.
    public static func loopDrift(t: Double, period: Double, distance: Int, seed: Int = 0) -> Int {
        let ph = phase(t / period + hash01(seed))
        let tri = ph < 0.5 ? ph * 2 : 2 - ph * 2
        return Int(floor(tri * Double(distance) + 0.5))
    }

    /// Bird wing frame (0 up, 1 level, 2 down) for a flap cycle of `period` seconds, ping-pong 0-1-2-1.
    public static func flapFrame(t: Double, period: Double, seed: Int) -> Int {
        let ph = phase(t / period + hash01(seed))
        return [0, 1, 2, 1][min(3, Int(ph * 4))]
    }

    /// A soaring bird circling a centre (kites over a lake): whole-pixel position on an ellipse,
    /// one lap per `period` seconds, so it closes any loop the period divides.
    public static func circle(t: Double, period: Double, cx: Double, cy: Double, rx: Double, ry: Double, seed: Int) -> (x: Int, y: Int) {
        let a = 2 * Double.pi * phase(t / period + hash01(seed))
        return (Int(floor(cx + rx * cos(a) + 0.5)), Int(floor(cy + ry * sin(a) + 0.5)))
    }

    /// Water row offset: each row of a reflection shifts by -1, 0 or 1 px on a wave of `period` seconds,
    /// with a phase per row so rows do not move in lockstep.
    public static func ripple(t: Double, row: Int, period: Double) -> Int {
        let a = 2 * Double.pi * phase(t / period + Double(row) * 0.37)
        return Int((sin(a) * 1.2).rounded(.towardZero))
    }
}

/// Animation time for one frame of a scene.
public struct PixelTime: Sendable, Hashable {
    /// In-game hour (drives the palette keyframes).
    public var hour: Double
    /// Animation seconds (drives the motion), frame-quantised.
    public var seconds: Double
    /// The climb's progress 0...1 (drives a layer folder's `trail` item: walked route and hiker); nil = no trail.
    public var progress: Double?
    public init(hour: Double, seconds: Double, progress: Double? = nil) {
        self.hour = hour; self.seconds = seconds; self.progress = progress
    }
}

/// What a pixel art direction provides. The engine owns canvas, palette resolution, scaling, clock and checks;
/// a direction owns its index layout, keyframe palettes, static drawing and movers.
public protocol PixelScene: Sendable {
    /// The native canvas (320 x 205 for the 1280 x 820 window).
    var width: Int { get }
    var height: Int { get }
    /// The resolved palette for a frame: keyframes for the hour, then colour cycling for the seconds.
    func palette(at time: PixelTime) -> PixelPalette
    /// Draws one frame. Directions cache their static layers and copy them before drawing movers.
    func draw(into canvas: inout PixelCanvas, at time: PixelTime)
}

/// Deterministic checks of a rendered frame (craft guide, rule 10).
public struct PixelFrameStats: Sendable, Hashable {
    /// Distinct indices used on the canvas.
    public var indicesUsed: Int
    /// Distinct colours in the frame's resolved palette.
    public var paletteSize: Int
    /// Distinct colours in the output image.
    public var colorsInImage: Int
    /// Output pixels whose colour is not in the palette (must be 0).
    public var offPalettePixels: Int
    /// Art pixels whose `scale x scale` block is not one colour (must be 0).
    public var brokenBlocks: Int

    /// Measures an RGBA output (as from ``PixelCanvas/rgba(palette:scale:crop:)``) against its palette.
    public static func measure(canvas: PixelCanvas, palette: PixelPalette, rgba: [UInt32], width W: Int, height H: Int, scale: Int) -> PixelFrameStats {
        let allowed = Set(palette.colors.map(\.rgba))
        var seen = Set<UInt32>()
        var off = 0
        for v in rgba {
            seen.insert(v)
            if !allowed.contains(v) { off += 1 }
        }
        var broken = 0
        let bw = W / scale, bh = H / scale
        for by in 0..<bh {
            for bx in 0..<bw {
                let ref = rgba[(by * scale) * W + bx * scale]
                var ok = true
                outer: for y in (by * scale)..<(by * scale + scale) {
                    for x in (bx * scale)..<(bx * scale + scale) where rgba[y * W + x] != ref { ok = false; break outer }
                }
                if !ok { broken += 1 }
            }
        }
        return PixelFrameStats(indicesUsed: canvas.usedIndices.count, paletteSize: allowed.count, colorsInImage: seen.count,
                               offPalettePixels: off, brokenBlocks: broken)
    }
}
