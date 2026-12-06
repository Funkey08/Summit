import Foundation
import Testing
@testable import SummitBlockDaemonCore

@Suite("Hard-stop merge rules")
struct MergeTests {
    // Merging applies within one climb (climb-1, as `validated` sends); another
    // climb id replaces the plan (HelperContractTests).

    @Test func firstRequestStartsAPlan() throws {
        let r = PlanMerger.merge(current: nil, request: try validated(["youtube.com"], ends: t0 + 30 * minute), now: t0)
        guard case .started(let p) = r else { Issue.record("expected started, got \(r)"); return }
        #expect(p.domains == ["youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com"])
        #expect(p.endsAt == t0 + 30 * minute)
    }

    @Test func addingDomainsIsAllowed() throws {
        let current = ActivePlan(climbId: "climb-1", startsAt: t0, endsAt: t0 + 30 * minute, domains: ["etsy.com"])
        let r = PlanMerger.merge(current: current, request: try validated(["etsy.com", "x.com"], ends: t0 + 30 * minute), now: t0 + minute)
        guard case .merged(let p, let added, let extended) = r else { Issue.record("expected merged, got \(r)"); return }
        #expect(p.domains == ["etsy.com", "x.com", "twitter.com", "t.co"])
        #expect(added == ["x.com", "twitter.com", "t.co"])
        #expect(!extended)
        #expect(p.climbId == "climb-1")
    }

    @Test func removingDomainsIsRejected() throws {
        let current = ActivePlan(climbId: "climb-1", startsAt: t0, endsAt: t0 + 30 * minute, domains: ["etsy.com", "ebay.com"])
        // A request listing only one of the two: the other stays blocked.
        let r = PlanMerger.merge(current: current, request: try validated(["ebay.com"], ends: t0 + 30 * minute), now: t0 + minute)
        #expect(r == .unchanged(current))
        #expect(r.plan?.domains == ["etsy.com", "ebay.com"])
    }

    @Test func endTimeOnlyExtends() throws {
        let current = ActivePlan(climbId: "climb-1", startsAt: t0, endsAt: t0 + 30 * minute, domains: ["etsy.com"])
        let earlier = PlanMerger.merge(current: current, request: try validated(["etsy.com"], ends: t0 + 5 * minute), now: t0 + minute)
        #expect(earlier.plan?.endsAt == t0 + 30 * minute)
        #expect(earlier == .unchanged(current))
        // Earlier end plus a new domain: the domain is added, the end stays.
        let mixed = PlanMerger.merge(current: current, request: try validated(["tumblr.com"], ends: t0 + 5 * minute), now: t0 + minute)
        #expect(mixed.plan?.endsAt == t0 + 30 * minute)
        #expect(mixed.plan?.domains == ["etsy.com", "tumblr.com"])
        let later = PlanMerger.merge(current: current, request: try validated(["etsy.com"], ends: t0 + 50 * minute), now: t0 + minute)
        guard case .merged(let p, let added, let extended) = later else { Issue.record("expected merged"); return }
        #expect(p.endsAt == t0 + 50 * minute && added.isEmpty && extended)
    }

    @Test func pastEndTimeIsIgnored() throws {
        let current = ActivePlan(climbId: "c", startsAt: t0, endsAt: t0 + 30 * minute, domains: ["reddit.com"])
        let v = ValidatedRequest(requestId: "r", climbId: "c2", startsAt: t0 - 10 * minute, endsAt: t0 - minute, domains: ["x.com"])
        #expect(PlanMerger.merge(current: current, request: v, now: t0) == .ignoredExpired)
        #expect(RequestValidator.validate(request(["x.com"], ends: t0 - minute, starts: t0 - 10 * minute), now: t0) == .failure(.expired))
    }

    @Test func anExpiredPlanIsReplaced() throws {
        let old = ActivePlan(climbId: "old", startsAt: t0 - 60 * minute, endsAt: t0 - minute, domains: ["reddit.com"])
        let r = PlanMerger.merge(current: old, request: try validated(["x.com"], ends: t0 + 10 * minute), now: t0)
        guard case .started(let p) = r else { Issue.record("expected started"); return }
        #expect(p.climbId == "climb-1")
        #expect(!p.domains.contains("reddit.com"))
    }
}

@Suite("Request validation (untrusted input)")
struct RequestValidationTests {
    func reject(_ json: String, now: Double = t0) -> RequestRejection? {
        if case .failure(let e) = RequestValidator.validate(Data(json.utf8), now: now) { return e }
        return nil
    }

    let good = #"{"version":1,"requestId":"r1","climbId":"2026-11-30T10:00:00.000Z-fuji","startsAt":1800000000000,"endsAt":1800000600000,"domains":["reddit.com","www.reddit.com"]}"#

    @Test func acceptsAWellFormedRequest() throws {
        let v = try RequestValidator.validate(Data(good.utf8), now: t0).get()
        #expect(v.domains == ["reddit.com", "redd.it", "redditmedia.com"])
    }

    @Test func malformedJSON() {
        guard case .malformed = reject("{not json") else { Issue.record("expected malformed"); return }
        guard case .malformed = reject("[]") else { Issue.record("expected malformed"); return }
        guard case .malformed = reject("") else { Issue.record("expected malformed"); return }
        guard case .malformed = reject(good.replacingOccurrences(of: #""endsAt":1800000600000"#, with: #""endsAt":"soon""#)) else {
            Issue.record("expected malformed for wrong type"); return
        }
        guard case .malformed = reject(good.replacingOccurrences(of: #","domains":["reddit.com","www.reddit.com"]"#, with: "")) else {
            Issue.record("expected malformed for a missing key"); return
        }
    }

    @Test func unknownKeysRejected() {
        let extra = good.replacingOccurrences(of: #"{"version":1"#, with: #"{"version":1,"shrink":true"#)
        guard case .malformed = reject(extra) else { Issue.record("expected malformed"); return }
    }

    @Test func oversizeRejected() {
        let big = Data(repeating: 0x20, count: HelperConstants.maxRequestBytes + 1)
        #expect(RequestValidator.validate(big, now: t0) == .failure(.tooLarge(HelperConstants.maxRequestBytes + 1)))
    }

    @Test func hostileDomainsRejected() {
        for bad in [#"evil.com\n1.2.3.4 bank.com"#, "evil.com 1.2.3.4", "https://x.com/path", "x.com:443", "localhost", "-x.com",
                    "EVIL.com", "a..com", "x.com\\u0000", "*.x.com", "\\u00e9t\\u00e9.com", String(repeating: "a", count: 300) + ".com"] {
            let json = good.replacingOccurrences(of: #"["reddit.com","www.reddit.com"]"#, with: "[\"ok.com\",\"\(bad)\"]")
            #expect(reject(json) == .invalidDomain(index: 1), "\(bad)")
        }
    }

    @Test func badIdsAndTimes() {
        #expect(reject(good.replacingOccurrences(of: #""requestId":"r1""#, with: #""requestId":"../../etc""#)) == .badRequestId)
        #expect(reject(good.replacingOccurrences(of: #""requestId":"r1""#, with: #""requestId":"""#)) == .badRequestId)
        #expect(reject(good.replacingOccurrences(of: #""climbId":"2026-11-30T10:00:00.000Z-fuji""#, with: #""climbId":"a\nb""#)) == .badClimbId)
        #expect(reject(good.replacingOccurrences(of: #""version":1"#, with: #""version":2"#)) == .unsupportedVersion(2))
        #expect(reject(good.replacingOccurrences(of: #""startsAt":1800000000000"#, with: #""startsAt":1900000000000"#)) == .badTimes)
        #expect(reject(good, now: t0 + 11 * minute) == .expired)
        let tooLong = good.replacingOccurrences(of: #""endsAt":1800000600000"#, with: #""endsAt":\#(Int64(t0 + 13 * 60 * minute))"#)
        #expect(reject(tooLong) == .tooLong)
        #expect(reject(good.replacingOccurrences(of: #"["reddit.com","www.reddit.com"]"#, with: "[]")) == .noDomains)
    }

    @Test func tooManyDomains() {
        let many = (0...HelperConstants.maxDomains).map { "\"d\($0).com\"" }.joined(separator: ",")
        let json = good.replacingOccurrences(of: #"["reddit.com","www.reddit.com"]"#, with: "[\(many)]")
        #expect(reject(json) == .tooManyDomains(HelperConstants.maxDomains + 1))
    }
}
