import Foundation
import Testing
@testable import SummitBlockDaemonCore

@Suite("Hosts file rendering")
struct HostsFileTests {
    static let originals: [Data] = [
        Data(),
        Data("a".utf8),
        Data("a\n".utf8),
        Data("\n\n".utf8),
        Data("127.0.0.1 localhost\r\n::1 localhost\r\n".utf8),
        Data("127.0.0.1 localhost\n# no final newline".utf8),
        Data([0x31, 0x32, 0x37, 0xFF, 0xFE, 0x0A, 0x00, 0x41]), // not UTF-8, embedded NUL
        Sandbox.hostsOriginal,
    ]

    @Test(arguments: originals)
    func roundTripPreservesForeignContent(_ original: Data) {
        let rendered = HostsFile.render(original, hostnames: ["youtube.com", "www.youtube.com"])
        #expect(rendered != original)
        #expect(HostsFile.strip(rendered) == original)
        // Idempotent: rendering twice gives the same bytes.
        #expect(HostsFile.render(rendered, hostnames: ["youtube.com", "www.youtube.com"]) == rendered)
        // Rendering with nothing to block removes the section exactly.
        #expect(HostsFile.render(rendered, hostnames: []) == original)
        // Everything before the section is the original byte for byte.
        #expect(rendered.prefix(original.count) == original)
    }

    @Test func sectionContent() throws {
        let out = String(decoding: HostsFile.render(Data("x\n".utf8), hostnames: ["reddit.com", "www.reddit.com"]), as: UTF8.self)
        #expect(out == """
        x
        # >>> summit-blockd begin: managed by Summit, removed automatically when the climb ends
        0.0.0.0 reddit.com
        :: reddit.com
        0.0.0.0 www.reddit.com
        :: www.reddit.com
        # <<< summit-blockd end

        """)
    }

    @Test func replacingASectionKeepsUserLinesAfterIt() {
        let base = Data("a\n".utf8)
        var file = HostsFile.render(base, hostnames: ["x.com"])
        file.append(Data("192.168.1.2 printer\n".utf8)) // the user added a line after our section
        let re = HostsFile.render(file, hostnames: ["y.com"])
        let text = String(decoding: re, as: UTF8.self)
        #expect(text.hasPrefix("a\n192.168.1.2 printer\n# >>> summit-blockd begin"))
        #expect(!text.contains("x.com"))
        #expect(text.contains("0.0.0.0 y.com"))
        #expect(HostsFile.strip(re) == Data("a\n192.168.1.2 printer\n".utf8))
    }

    @Test func joinedNewlineOnlyRemovedAtEndOfFile() {
        // Original without a final newline, then the user appends a line after our section.
        var file = HostsFile.render(Data("a".utf8), hostnames: ["x.com"])
        file.append(Data("b\n".utf8))
        // Removing the section must not glue "a" and "b" together.
        #expect(HostsFile.strip(file) == Data("a\nb\n".utf8))
    }

    @Test func orphanedBeginMarkerIsCleanedUpWithoutTouchingOtherLines() {
        let broken = Data("a\n# >>> summit-blockd begin: managed by Summit\n0.0.0.0 x.com\n:: x.com\n10.0.0.1 keep.me\n".utf8)
        #expect(HostsFile.strip(broken) == Data("a\n10.0.0.1 keep.me\n".utf8))
    }

    @Test func severalSectionsAllRemoved() {
        let one = HostsFile.render(Data("a\n".utf8), hostnames: ["x.com"])
        var two = one
        two.append(Data("b\n".utf8))
        two.append(HostsFile.section.replace(in: Data(), body: ["0.0.0.0 y.com"]))
        #expect(HostsFile.strip(two) == Data("a\nb\n".utf8))
    }

    @Test func hostileHostnamesAreNeverWritten() {
        let out = String(decoding: HostsFile.render(Data(), hostnames: ["ok.com", "evil.com\n1.2.3.4 bank.com", "UPPER.com", "a b.com"]), as: UTF8.self)
        #expect(out.contains("0.0.0.0 ok.com"))
        #expect(!out.contains("bank.com"))
        #expect(!out.contains("UPPER"))
        #expect(!out.contains("a b.com"))
    }

    @Test func wwwVariants() {
        #expect(Hostnames.withWWW(["youtube.com", "www.x.com", "youtube.com"]) == ["youtube.com", "www.youtube.com", "www.x.com"])
    }
}

@Suite("pf rules")
struct PFRulesTests {
    @Test func anchorRendering() {
        let rules = PFRules.anchorRules(addresses: ["142.250.1.1", "2a00:1450::1", "1.2.3.4", "1.2.3.4", "garbage", "evil; pass all"])
        #expect(rules == """
        # Managed by summit-blockd. Empty when no climb is active.
        table <summit_block> const { 1.2.3.4, 142.250.1.1, 2a00:1450::1 }
        block return out quick inet from any to <summit_block>
        block return out quick inet6 from any to <summit_block>

        """)
    }

    @Test func emptyAnchorHasNoRules() {
        #expect(PFRules.anchorRules(addresses: []) == "# Managed by summit-blockd. Empty when no climb is active.\n")
    }

    @Test func includeIsIdempotentAndRemovable() {
        let anchor = URL(fileURLWithPath: "/etc/pf.anchors/com.summit.block")
        let once = PFRules.installInclude(into: Sandbox.pfConfOriginal, anchorFile: anchor)
        let twice = PFRules.installInclude(into: once, anchorFile: anchor)
        #expect(once == twice)
        let text = String(decoding: once, as: UTF8.self)
        #expect(text.components(separatedBy: "anchor \"com.summit.block\"\n").count == 2)
        #expect(text.contains("load anchor \"com.summit.block\" from \"/etc/pf.anchors/com.summit.block\"\n"))
        #expect(PFRules.removeInclude(from: once) == Sandbox.pfConfOriginal)
        // Without a final newline too.
        let noNL = Data("anchor \"com.apple/*\"".utf8)
        #expect(PFRules.removeInclude(from: PFRules.installInclude(into: noNL, anchorFile: anchor)) == noNL)
    }

    @Test func commandsAreArgumentArrays() {
        #expect(SystemCommands.loadAnchor(file: URL(fileURLWithPath: "/etc/pf.anchors/com.summit.block"))
            == Command("/sbin/pfctl", ["-a", "com.summit.block", "-f", "/etc/pf.anchors/com.summit.block"]))
        #expect(SystemCommands.killStates(to: "1.2.3.4") == Command("/sbin/pfctl", ["-k", "0.0.0.0/0", "-k", "1.2.3.4"]))
        #expect(SystemCommands.killStates(to: "2a00::1") == Command("/sbin/pfctl", ["-k", "::/0", "-k", "2a00::1"]))
        #expect(SystemCommands.flushDNS.map(\.executable) == ["/usr/bin/dscacheutil", "/usr/bin/killall"])
    }

    @Test func tokenParsing() {
        #expect(SystemCommands.parseToken("No ALTQ support in kernel\npf enabled\nToken : 18446744073709551615\n") == "18446744073709551615")
        #expect(SystemCommands.parseToken("pf already enabled\n") == nil)
        #expect(SystemCommands.parseToken("Token : 12; rm -rf /") == nil)
    }

    @Test func digOutputParsing() {
        let out = "youtube-ui.l.google.com.\n142.250.80.46\n2607:f8b0:4006:80f::200e\n;; connection timed out\nbad\n"
        #expect(DigResolver.parse(out) == ["142.250.80.46", "2607:f8b0:4006:80f::200e"])
    }

    @Test func digBatchesNamesIntoOneCall() {
        let runner = FakeRunner()
        _ = DigResolver(runner: runner, batchSize: 2).addresses(for: ["a.com", "b.com", "c.com", "bad name"])
        #expect(runner.commands.count == 2)
        #expect(runner.commands[0] == Command("/usr/bin/dig", ["+short", "+time=2", "+tries=1", "a.com", "A", "a.com", "AAAA", "b.com", "A", "b.com", "AAAA"]))
    }

    @Test func sharedCDNRanges() {
        for ip in ["151.101.1.140", "146.75.29.140", "162.159.140.229", "172.66.0.227", "104.16.0.1", "2a04:4e42:200::396", "2a04:4e43::1", "2606:4700::1"] {
            #expect(SharedCDN.contains(ip), "\(ip)")
        }
        for ip in ["142.250.80.46", "31.13.71.36", "151.102.0.1", "2a04:4e45::1", "2607:f8b0::200e", "garbage"] {
            #expect(!SharedCDN.contains(ip), "\(ip)")
        }
    }

    @Test func blockableAddresses() {
        #expect(IPAddress.isBlockable("142.250.80.46"))
        #expect(IPAddress.isBlockable("2607:f8b0::200e"))
        for ip in ["0.0.0.0", "127.0.0.1", "10.1.2.3", "192.168.0.1", "172.16.5.4", "169.254.1.1", "::", "::1", "fe80::1", "fd00::1", "::ffff:1.2.3.4", "1.2.3", "x"] {
            #expect(!IPAddress.isBlockable(ip), "\(ip)")
        }
    }
}
