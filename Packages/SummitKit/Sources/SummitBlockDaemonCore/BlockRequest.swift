import Foundation
import SummitCore

/// What a request asks the helper to do.
public enum BlockAction: String, Codable, Sendable {
    /// Start a climb's block, or grow the running one (same climb id), or
    /// replace it (another climb id).
    case block
    /// The climb ended early (the user turned back): lift its block now.
    case end
}

/// A request file dropped into the helper's inbox. The daemon treats it as
/// untrusted input: unknown keys, wrong types and oversize files are rejected,
/// and every domain is normalised again on the root side.
public struct BlockRequest: Codable, Sendable, Equatable {
    public static let currentVersion = 1

    public var version: Int
    /// `block` (the default when the key is missing, so 1.0 clients keep working) or `end`.
    public var action: BlockAction
    /// Echoed in the status file so the client can tell its request was handled.
    public var requestId: String
    public var climbId: String
    /// Milliseconds since 1970.
    public var startsAt: Double
    /// Milliseconds since 1970; the helper lifts the block by itself at this time.
    public var endsAt: Double
    public var domains: [String]

    public init(version: Int = BlockRequest.currentVersion, action: BlockAction = .block, requestId: String, climbId: String,
                startsAt: Double, endsAt: Double, domains: [String]) {
        self.version = version; self.action = action; self.requestId = requestId; self.climbId = climbId
        self.startsAt = startsAt; self.endsAt = endsAt; self.domains = domains
    }

    /// The request that ends `climbId`'s block early.
    public static func end(requestId: String, climbId: String) -> BlockRequest {
        BlockRequest(action: .end, requestId: requestId, climbId: climbId, startsAt: 0, endsAt: 0, domains: [])
    }

    enum CodingKeys: String, CodingKey, CaseIterable {
        case version, action, requestId, climbId, startsAt, endsAt, domains
    }

    /// `action` is written only for `end`, so a block request stays readable
    /// by a 1.0 helper (which rejects unknown keys) until the user updates it.
    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(version, forKey: .version)
        if action != .block { try c.encode(action, forKey: .action) }
        try c.encode(requestId, forKey: .requestId)
        try c.encode(climbId, forKey: .climbId)
        try c.encode(startsAt, forKey: .startsAt)
        try c.encode(endsAt, forKey: .endsAt)
        try c.encode(domains, forKey: .domains)
    }

    private struct AnyKey: CodingKey {
        var stringValue: String
        var intValue: Int? { nil }
        init?(stringValue: String) { self.stringValue = stringValue }
        init?(intValue: Int) { nil }
    }

    /// Strict decoding: any key outside ``CodingKeys`` is an error.
    public init(from decoder: Decoder) throws {
        let raw = try decoder.container(keyedBy: AnyKey.self)
        let known = Set(CodingKeys.allCases.map(\.rawValue))
        for key in raw.allKeys where !known.contains(key.stringValue) {
            throw DecodingError.dataCorruptedError(forKey: key, in: raw, debugDescription: "unknown key")
        }
        let c = try decoder.container(keyedBy: CodingKeys.self)
        version = try c.decode(Int.self, forKey: .version)
        action = try c.decodeIfPresent(BlockAction.self, forKey: .action) ?? .block
        requestId = try c.decode(String.self, forKey: .requestId)
        climbId = try c.decode(String.self, forKey: .climbId)
        startsAt = try c.decode(Double.self, forKey: .startsAt)
        endsAt = try c.decode(Double.self, forKey: .endsAt)
        domains = try c.decode([String].self, forKey: .domains)
    }
}

/// A request that passed validation: domains are normalised bare domains
/// (aliases added, `www.` stripped; the www variants are added when rendering).
public struct ValidatedRequest: Sendable, Equatable {
    public var action: BlockAction
    public var requestId: String
    public var climbId: String
    public var startsAt: Double
    public var endsAt: Double
    /// Empty for `end`.
    public var domains: [String]
    /// Domains left out because the expanded list passed ``HelperConstants/maxDomains``.
    public var droppedDomains: Int

    public init(action: BlockAction = .block, requestId: String, climbId: String, startsAt: Double, endsAt: Double,
                domains: [String], droppedDomains: Int = 0) {
        self.action = action; self.requestId = requestId; self.climbId = climbId
        self.startsAt = startsAt; self.endsAt = endsAt; self.domains = domains; self.droppedDomains = droppedDomains
    }
}

/// Why a request was turned away.
public enum RequestRejection: Error, Sendable, Equatable, CustomStringConvertible {
    case tooLarge(Int)
    case malformed(String)
    case unsupportedVersion(Int)
    case badRequestId
    case badClimbId
    case badTimes
    case startsInFuture
    case expired
    case tooLong
    case tooManyDomains(Int)
    case invalidDomain(index: Int)
    case noDomains

    public var description: String {
        switch self {
        case .tooLarge(let n): return "request too large (\(n) bytes)"
        case .malformed(let why): return "malformed request: \(why)"
        case .unsupportedVersion(let v): return "unsupported request version \(v)"
        case .badRequestId: return "invalid requestId"
        case .badClimbId: return "invalid climbId"
        case .badTimes: return "invalid start or end time"
        case .startsInFuture: return "start time is in the future"
        case .expired: return "end time already passed; ignored"
        case .tooLong: return "plan longer than the 12 hour limit"
        case .tooManyDomains(let n): return "too many domains (\(n))"
        case .invalidDomain(let i): return "invalid domain at index \(i)"
        case .noDomains: return "no domains"
        }
    }
}

public enum RequestValidator {
    /// Decodes and checks a request file's bytes at `now` (ms).
    public static func validate(_ data: Data, now: Double) -> Result<ValidatedRequest, RequestRejection> {
        guard data.count <= HelperConstants.maxRequestBytes else { return .failure(.tooLarge(data.count)) }
        let req: BlockRequest
        do {
            req = try JSONDecoder().decode(BlockRequest.self, from: data)
        } catch {
            return .failure(.malformed(shortReason(error)))
        }
        return validate(req, now: now)
    }

    /// How far in the future a block request's start may lie (clock skew between app and helper).
    public static let startSkewMs: Double = 60_000

    public static func validate(_ req: BlockRequest, now: Double) -> Result<ValidatedRequest, RequestRejection> {
        guard req.version == BlockRequest.currentVersion else { return .failure(.unsupportedVersion(req.version)) }
        guard isSafeToken(req.requestId, maxLength: 64) else { return .failure(.badRequestId) }
        guard isSafeLabel(req.climbId, maxLength: 200) else { return .failure(.badClimbId) }
        if req.action == .end {
            // Only the climb id matters; the client may send 0/0 or the session's times.
            guard req.startsAt.isFinite, req.endsAt.isFinite else { return .failure(.badTimes) }
            return .success(ValidatedRequest(action: .end, requestId: req.requestId, climbId: req.climbId,
                                             startsAt: req.startsAt, endsAt: req.endsAt, domains: []))
        }
        guard req.startsAt.isFinite, req.endsAt.isFinite, req.startsAt >= 0, req.endsAt > req.startsAt
        else { return .failure(.badTimes) }
        guard req.startsAt <= now + startSkewMs else { return .failure(.startsInFuture) }
        guard req.endsAt > now else { return .failure(.expired) }
        guard req.endsAt - now <= HelperConstants.maxPlanDurationMs else { return .failure(.tooLong) }
        // Raw entries may carry www. duplicates (a 1.0 client sends both forms),
        // so the hard limit on the raw list is twice the plan limit.
        guard req.domains.count <= 2 * HelperConstants.maxDomains else { return .failure(.tooManyDomains(req.domains.count)) }
        var bare: [String] = []
        for (i, raw) in req.domains.enumerated() {
            // Bare, already-normalised names only: anything a browser would not
            // send as a host (spaces, newlines, paths, ports, schemes) is hostile.
            guard raw.utf8.count <= 253, isHostCharset(raw), Blocklist.normalizeDomain(raw) != nil
            else { return .failure(.invalidDomain(index: i)) }
            bare.append(raw)
        }
        var expanded = Blocklist.expand(bare)
        guard !expanded.isEmpty else { return .failure(.noDomains) }
        // Counted after normalisation; a list that grew past the limit through
        // aliases is trimmed (in list order) rather than refused.
        let unique = Set(bare.compactMap(Blocklist.normalizeDomain)).count
        guard unique <= HelperConstants.maxDomains else { return .failure(.tooManyDomains(unique)) }
        var dropped = 0
        if expanded.count > HelperConstants.maxDomains {
            dropped = expanded.count - HelperConstants.maxDomains
            expanded = Array(expanded.prefix(HelperConstants.maxDomains))
        }
        return .success(ValidatedRequest(requestId: req.requestId, climbId: req.climbId, startsAt: req.startsAt,
                                         endsAt: req.endsAt, domains: expanded, droppedDomains: dropped))
    }

    /// `[A-Za-z0-9._-]{1,maxLength}`.
    static func isSafeToken(_ s: String, maxLength: Int) -> Bool {
        !s.isEmpty && s.utf8.count <= maxLength && s.utf8.allSatisfy { b in
            (b >= 0x30 && b <= 0x39) || (b >= 0x41 && b <= 0x5A) || (b >= 0x61 && b <= 0x7A) || b == 0x2E || b == 0x5F || b == 0x2D
        }
    }

    /// Printable text without control characters (climb ids are ISO time + mountain id).
    public static func isSafeLabel(_ s: String, maxLength: Int) -> Bool {
        !s.isEmpty && s.utf8.count <= maxLength && s.unicodeScalars.allSatisfy { u in
            u.value >= 0x20 && u.value != 0x7F && !(u.value >= 0x80 && u.value < 0xA0) && u.properties.generalCategory != .lineSeparator
                && u.properties.generalCategory != .paragraphSeparator
        }
    }

    /// Lower-case host characters only: `[a-z0-9.-]`.
    public static func isHostCharset(_ s: String) -> Bool {
        !s.isEmpty && s.utf8.allSatisfy { b in (b >= 0x61 && b <= 0x7A) || (b >= 0x30 && b <= 0x39) || b == 0x2E || b == 0x2D }
    }

    private static func shortReason(_ error: Error) -> String {
        switch error {
        case DecodingError.keyNotFound(let key, _): return "missing key \(key.stringValue)"
        case DecodingError.typeMismatch(_, let ctx): return "wrong type at \(ctx.codingPath.map(\.stringValue).joined(separator: "."))"
        case DecodingError.valueNotFound(_, let ctx): return "null at \(ctx.codingPath.map(\.stringValue).joined(separator: "."))"
        case DecodingError.dataCorrupted(let ctx):
            if let last = ctx.codingPath.last { return "unexpected key \(last.stringValue)" }
            return "not JSON"
        default: return "undecodable"
        }
    }
}
