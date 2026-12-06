import Foundation
import Testing
@testable import SummitBlocking

/// A fake browser: returns a canned address, records closed tabs. No Apple Events.
final class FakeTabScripting: BrowserTabScripting, @unchecked Sendable {
    var result: Result<String, BrowserScriptError> = .success("")
    var closed: [String] = []
    func frontURL(of browser: BrowserKind) -> Result<String, BrowserScriptError> { result }
    func closeFrontTab(of browser: BrowserKind, ifShowing host: String) { closed.append(browser.bundleID + " " + host) }
}

@MainActor
final class RecordingBrowserDelegate: BrowserWatcherDelegate {
    var found: [BlockedTabEvent] = []
    var left = 0
    var refused: [String] = []
    func browserWatcher(_ watcher: BrowserWatcher, didFind event: BlockedTabEvent) { found.append(event) }
    func browserWatcherDidLeaveBlockedTab(_ watcher: BrowserWatcher) { left += 1 }
    func browserWatcher(_ watcher: BrowserWatcher, notPermittedFor browser: BrowserKind) { refused.append(browser.bundleID) }
}

@Suite struct SiteMatcherTests {
    let m = SiteMatcher(sites: ["reddit.com", "x.com", "https://www.youtube.com/watch?v=1"])

    @Test func matchesTheSiteAndEverySubdomain() {
        #expect(m.site(forHost: "reddit.com") == "reddit.com")
        #expect(m.site(forHost: "www.reddit.com") == "reddit.com")
        #expect(m.site(forHost: "old.reddit.com") == "reddit.com")
        #expect(m.site(forHost: "i.redd.it") == "reddit.com")
        #expect(m.site(forHost: "m.youtube.com") == "youtube.com")
    }

    @Test func aliasesMapBackToTheListedSite() {
        #expect(m.site(forHost: "twitter.com") == "x.com")
        #expect(m.site(forHost: "t.co") == "x.com")
    }

    @Test func doesNotMatchLookalikes() {
        #expect(m.site(forHost: "notreddit.com") == nil)
        #expect(m.site(forHost: "reddit.com.example.org") == nil)
        #expect(m.site(forHost: "example.com") == nil)
    }

    @Test func readsOnlyWebAddresses() {
        #expect(m.site(forAddress: "https://old.reddit.com/r/swift") == "reddit.com")
        #expect(m.site(forAddress: "http://REDDIT.com.") == "reddit.com")
        #expect(m.site(forAddress: "favorites://") == nil)
        #expect(m.site(forAddress: "about:blank") == nil)
        #expect(m.site(forAddress: "") == nil)
    }
}

@Suite struct BrowserKindTests {
    @Test func scriptsUseEachBrowsersTabWord() {
        let safari = BrowserKind.forBundleID("com.apple.Safari")!
        let chrome = BrowserKind.forBundleID("com.google.Chrome")!
        #expect(safari.frontURLScript.contains("URL of current tab of front window"))
        #expect(chrome.frontURLScript.contains("URL of active tab of front window"))
        let close = chrome.closeFrontTabScript(ifShowing: "old.reddit.com")
        #expect(close.contains("close active tab of front window"))
        #expect(close.contains("u contains \"://old.reddit.com/\""))
        #expect(safari.frontURLScript.contains("with timeout of 3 seconds"))
        #expect(BrowserKind.forBundleID("org.mozilla.firefox") == nil)
    }
}

@MainActor
@Suite struct BrowserWatcherTests {
    let safariApp = RunningApp(bundleIdentifier: "com.apple.Safari", processIdentifier: 42, localizedName: "Safari")
    let safari = BrowserKind.forBundleID("com.apple.Safari")!

    func make() -> (BrowserWatcher, FakeWorkspace, FakeTabScripting, RecordingBrowserDelegate) {
        let ws = FakeWorkspace(), sc = FakeTabScripting(), d = RecordingBrowserDelegate()
        let w = BrowserWatcher(workspace: ws, scripting: sc)
        w.delegate = d
        return (w, ws, sc, d)
    }

    @Test func reportsABlockedTabOnceThenItsEnd() {
        let (w, _, _, d) = make()
        w.start(sites: ["reddit.com"], interval: 3600)
        w.finish(.success("https://old.reddit.com/"), browser: safari, app: safariApp)
        w.finish(.success("https://www.reddit.com/r/all"), browser: safari, app: safariApp)
        #expect(d.found.map(\.site) == ["reddit.com"])
        #expect(d.found.first?.windowFrame != nil)
        w.finish(.success("https://example.com/"), browser: safari, app: safariApp)
        #expect(d.left == 1)
        #expect(w.current == nil)
        w.stop()
    }

    @Test func leavingTheBrowserHidesThePanel() {
        let (w, ws, _, d) = make()
        w.start(sites: ["reddit.com"], interval: 3600)
        w.finish(.success("https://reddit.com/"), browser: safari, app: safariApp)
        ws.frontmostApp = RunningApp(bundleIdentifier: "com.apple.dt.Xcode", processIdentifier: 7)
        w.check()
        #expect(d.left == 1)
        w.stop()
    }

    @Test func aRefusedBrowserIsNotAskedAgainThisClimb() {
        let (w, ws, _, d) = make()
        ws.frontmostApp = safariApp
        w.start(sites: ["reddit.com"], interval: 3600)
        w.finish(.failure(.notPermitted), browser: safari, app: safariApp)
        #expect(d.refused == ["com.apple.Safari"])
        #expect(w.refused.contains("com.apple.Safari"))
        w.stop()
    }

    @Test func aReadThatFinishesAfterStopIsDropped() {
        let (w, _, _, d) = make()
        w.start(sites: ["reddit.com"], interval: 3600)
        let staleGeneration = 1 // the generation the read started under
        w.stop()
        w.finish(.success("https://reddit.com/"), browser: safari, app: safariApp, generation: staleGeneration)
        w.finish(.success("https://reddit.com/"), browser: safari, app: safariApp)
        #expect(d.found.isEmpty)
        #expect(w.current == nil)
    }

    @Test func forgettingTheTabReportsItAgain() {
        let (w, _, _, d) = make()
        w.start(sites: ["reddit.com"], interval: 3600)
        w.finish(.success("https://reddit.com/"), browser: safari, app: safariApp)
        w.forgetCurrent()
        w.finish(.success("https://reddit.com/"), browser: safari, app: safariApp)
        #expect(d.found.count == 2)
        w.stop()
    }

    @Test func closingTheTabGoesToTheBrowserItCameFrom() {
        let (w, _, sc, _) = make()
        w.start(sites: ["reddit.com"], interval: 3600)
        w.finish(.success("https://reddit.com/"), browser: safari, app: safariApp)
        w.closeCurrentTab()
        #expect(sc.closed == ["com.apple.Safari reddit.com"])
        #expect(w.current == nil)
        w.stop()
    }
}
