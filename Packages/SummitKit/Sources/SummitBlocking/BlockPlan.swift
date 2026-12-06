import Foundation
import SummitCore
import SummitBlockDaemonCore

/// What one climb blocks: websites (for the web blocker) and apps (for
/// ``AppBlocker``), until `endsAt`. Times are milliseconds since 1970, like ``Session``.
public struct BlockPlan: Codable, Sendable, Hashable {
    public var climbId: String
    public var startsAt: Double
    public var endsAt: Double
    /// Expanded host names: normalised, aliases added (``Blocklist/expand(_:)``)
    /// and each domain's `www.` variant.
    public var domains: [String]
    /// Bundle identifiers of blocked apps.
    public var appBundleIDs: [String]

    /// A plan from the user's site list (any form ``Blocklist/normalizeDomain(_:)``
    /// accepts) and app bundle ids. Invalid entries are dropped.
    public init(climbId: String, startsAt: Double, endsAt: Double, sites: [String], apps: [String]) {
        self.climbId = climbId
        self.startsAt = startsAt
        self.endsAt = endsAt
        self.domains = Self.expandDomains(sites)
        self.appBundleIDs = Self.cleanBundleIDs(apps)
    }

    /// The plan for a session.
    public init(session: Session, sites: [String], apps: [String]) {
        self.init(climbId: session.id, startsAt: session.startedAt, endsAt: session.endsAt, sites: sites, apps: apps)
    }

    /// Normalised, alias-expanded domains plus their `www.` variants.
    public static func expandDomains(_ sites: [String]) -> [String] {
        Hostnames.withWWW(Blocklist.expand(sites))
    }

    /// Bundle ids are reverse-DNS tokens: `[A-Za-z0-9.-]`, de-duplicated.
    public static func cleanBundleIDs(_ ids: [String]) -> [String] {
        var seen = Set<String>()
        return ids.map { $0.trimmingCharacters(in: .whitespaces) }.filter { id in
            !id.isEmpty && id.utf8.count <= 255
                && id.utf8.allSatisfy { b in
                    (b >= 0x30 && b <= 0x39) || (b >= 0x41 && b <= 0x5A) || (b >= 0x61 && b <= 0x7A) || b == 0x2E || b == 0x2D || b == 0x5F
                }
                && seen.insert(id).inserted
        }
    }

    public func isActive(at now: Double) -> Bool { now < endsAt }

    /// Milliseconds left at `now`, never negative.
    public func remainingMs(at now: Double) -> Double { Swift.max(0, endsAt - now) }

    public func blocks(bundleID: String?) -> Bool {
        guard let bundleID else { return false }
        return appBundleIDs.contains(bundleID)
    }

    /// The hard-stop merge: domains and apps may only be added, the end may
    /// only move later. The climb id stays this plan's.
    public func merged(with other: BlockPlan) -> BlockPlan {
        var p = self
        for d in other.domains where !p.domains.contains(d) { p.domains.append(d) }
        for a in other.appBundleIDs where !p.appBundleIDs.contains(a) { p.appBundleIDs.append(a) }
        p.endsAt = Swift.max(endsAt, other.endsAt)
        return p
    }

    /// The request the website helper understands. Sends bare domains only
    /// (the helper adds the `www.` variants), so the helper's domain limit
    /// counts sites, not sites twice.
    public func webRequest(requestId: String) -> BlockRequest {
        BlockRequest(requestId: requestId, climbId: climbId, startsAt: startsAt, endsAt: endsAt,
                     domains: Hostnames.withoutWWW(domains))
    }
}
