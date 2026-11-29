// SPDX-License-Identifier: MPL-2.0
// Copyright (C) 2026 nullwave contributors
// fm1probe: reads a connected FM-1's diagnostics and render profile over USB MIDI, once a second, and prints them.
// It only reads (the companion's parameter GET, 0x62 op 3): no parameter set, no note, no CC, no file, no update.
//   swiftc -O -o tools/fm1probe/fm1probe tools/fm1probe/main.swift
//   tools/fm1probe/fm1probe [--port NAME] [--seconds N] [--csv FILE]
import CoreMIDI
import Foundation

let names = ["STALLS", "STALL MAX us", "FLASH STALLS", "RENDER PEAK", "LATE BLOCKS", "FLASH WRITES", "FLASH MAX ms",
             "IRQ STACK", "MAIN STACK", "UI DRAW us", "LFO FPS",
             "ANALOG", "FM6", "PHASE", "LOFI", "SAMPLE", "VOICE", "TRIO", "WHEEL", "GRAIN", "PHYS", "NOISE", "SLICE",
             "DRUM", "SUPER", "FILTER", "POST", "CHANNELS", "MASTER", "SYNTH", "PEAK", "CPU",
             "EVENTS", "MAX EVENTS", "MAX CHANNELS", "MAX MASTER", "MAX OUTSIDE",
             "BENCH", "BENCH PEAK", "BENCH LATE", "BENCH SECONDS", "FX LINES", "CHORUS", "PUNCH", "OUTPUT", "CH SETUP", "CH VOICES", "SU TRACK", "SU SLOTS", "SU LFOPAR", "SU LFOS", "WAIT", "MAX WAIT", "W ANALOG", "W FM6", "W PHASE", "W LOFI", "W SAMPLE", "W VOICE", "W TRIO", "W WHEEL", "W GRAIN", "W PHYS", "W NOISE", "W SLICE", "W DRUM", "W SUPER", "W VOICES", "W FADING", "W CHANNELS", "W MASTER", "W NOTES", "W CORE CH"]
let diag: UInt16 = 0xF030

func pack7(_ d: [UInt8]) -> [UInt8] {
    var out: [UInt8] = [], acc: UInt32 = 0, nb = 0
    for b in d { acc |= UInt32(b) << UInt32(nb); nb += 8
        while nb >= 7 { out.append(UInt8(acc & 0x7F)); acc >>= 7; nb -= 7 } }
    if nb > 0 { out.append(UInt8(acc & 0x7F)) }
    return out
}
func unpack7(_ s: ArraySlice<UInt8>) -> [UInt8] {
    var out: [UInt8] = [], acc: UInt32 = 0, nb = 0
    for b in s { acc |= UInt32(b & 0x7F) << UInt32(nb); nb += 7
        while nb >= 8 { out.append(UInt8(acc & 0xFF)); acc >>= 8; nb -= 8 } }
    return out
}
func frame(_ cmd: UInt8, _ p: [UInt8]) -> [UInt8] {
    let n = p.count
    let sum = p.reduce(0) { ($0 + Int($1)) & 0xFF }
    return [0xF0] + pack7([0, 0x59, cmd, UInt8(n & 0xFF), UInt8(n >> 8), 0] + p + [UInt8(~sum & 0xFF)]) + [0xF7]
}
func decode(_ pkt: [UInt8]) -> (UInt8, [UInt8])? {
    guard pkt.count >= 3, pkt.first == 0xF0, pkt.last == 0xF7 else { return nil }
    let u = unpack7(pkt[1..<(pkt.count - 1)])
    guard u.count >= 7, u[0] == 0, u[1] == 0x59 else { return nil }
    let n = Int(u[3]) | Int(u[4]) << 8 | Int(u[5]) << 16
    guard u.count >= n + 7 else { return nil }
    let sum = u[6..<(6 + n)].reduce(0) { ($0 + Int($1)) & 0xFF }
    guard (~sum & 0xFF) == Int(u[6 + n]) else { return nil }
    return (u[2], Array(u[6..<(6 + n)]))
}

var args = CommandLine.arguments.dropFirst()
var want = "FM-1", seconds = 0.0, csvPath: String? = nil
while let a = args.first { args = args.dropFirst()
    switch a {
    case "--port": want = args.first ?? want; args = args.dropFirst()
    case "--seconds": seconds = Double(args.first ?? "0") ?? 0; args = args.dropFirst()
    case "--csv": csvPath = args.first; args = args.dropFirst()
    default: print("usage: fm1probe [--port NAME] [--seconds N] [--csv FILE]"); exit(2)
    }
}

func endpointName(_ e: MIDIEndpointRef) -> String {
    var s: Unmanaged<CFString>?
    MIDIObjectGetStringProperty(e, kMIDIPropertyDisplayName, &s)
    return (s?.takeRetainedValue() as String?) ?? ""
}
var src: MIDIEndpointRef = 0, dst: MIDIEndpointRef = 0
for i in 0..<MIDIGetNumberOfSources() { let e = MIDIGetSource(i); if endpointName(e).contains(want) { src = e; break } }
for i in 0..<MIDIGetNumberOfDestinations() { let e = MIDIGetDestination(i); if endpointName(e).contains(want) { dst = e; break } }
if src == 0 || dst == 0 {
    print("no MIDI port named like \"\(want)\" (sources: \((0..<MIDIGetNumberOfSources()).map { endpointName(MIDIGetSource($0)) }))")
    exit(3)
}
print("FM-1: \(endpointName(src)) / \(endpointName(dst))")

let lock = NSLock()
var buf: [UInt8] = [], answers: [[UInt8]] = []
var client = MIDIClientRef(), inPort = MIDIPortRef(), outPort = MIDIPortRef()
MIDIClientCreateWithBlock("fm1probe" as CFString, &client, nil)
MIDIInputPortCreateWithBlock(client, "in" as CFString, &inPort) { list, _ in
    var p = list.pointee.packet
    for _ in 0..<list.pointee.numPackets {
        let n = Int(p.length)
        let bytes = withUnsafeBytes(of: p.data) { Array($0.prefix(n)) }
        lock.lock()
        for b in bytes {
            if b == 0xF0 { buf = [0xF0] } else if !buf.isEmpty { buf.append(b); if b == 0xF7 { answers.append(buf); buf = [] } }
        }
        lock.unlock()
        p = MIDIPacketNext(&p).pointee
    }
}
MIDIPortConnectSource(inPort, src, nil)
MIDIOutputPortCreate(client, "out" as CFString, &outPort)

func send(_ bytes: [UInt8]) {
    var list = MIDIPacketList()
    let pkt = MIDIPacketListInit(&list)
    _ = MIDIPacketListAdd(&list, MemoryLayout<MIDIPacketList>.size + 256, pkt, 0, bytes.count, bytes)
    MIDISend(outPort, dst, &list)
}
func getParams(_ ids: [UInt16]) -> [UInt16: Int32] {
    var body: [UInt8] = [3]                     // PQ_GET: read only
    for i in ids { body += [UInt8(i & 0xFF), UInt8(i >> 8)] }
    lock.lock(); answers = []; lock.unlock()
    send(frame(0x62, body))
    let end = Date().addingTimeInterval(1.0)
    while Date() < end {
        Thread.sleep(forTimeInterval: 0.005)
        lock.lock(); let got = answers; answers = []; lock.unlock()
        for a in got {
            guard let (cmd, b) = decode(a), cmd == 0x62, b.count >= 3, b[0] == 3 else { continue }
            let c = b[2...]
            var out: [UInt16: Int32] = [:]
            let cnt = Int(c.first!)
            for j in 0..<cnt {
                let o = c.startIndex + 1 + 6 * j
                guard o + 6 <= c.endIndex else { break }
                let pid = UInt16(c[o]) | UInt16(c[o + 1]) << 8
                let v = Int32(bitPattern: UInt32(c[o + 2]) | UInt32(c[o + 3]) << 8 | UInt32(c[o + 4]) << 16 | UInt32(c[o + 5]) << 24)
                out[pid] = v
            }
            return out
        }
    }
    return [:]
}
func pct(_ v: Int32?) -> String { v.map { String(format: "%.1f%%", Double($0) / 10) } ?? "-" }

let ids = (0..<UInt16(names.count)).map { diag + $0 }
var rows: [[Int32?]] = []
let t0 = Date()
var csv: FileHandle? = nil
if let path = csvPath {
    FileManager.default.createFile(atPath: path, contents: nil)
    csv = FileHandle(forWritingAtPath: path)
}
csv?.write(("t," + names.joined(separator: ",") + "\n").data(using: .utf8)!)
var stop = false
signal(SIGINT) { _ in stop = true }
print("reading (only reading) once a second; Ctrl-C to stop")
while !stop && (seconds == 0 || Date().timeIntervalSince(t0) < seconds) {
    var v: [UInt16: Int32] = [:]
    for k in stride(from: 0, to: ids.count, by: 8) {     // (eight at a time: a short answer each)
        v.merge(getParams(Array(ids[k..<min(k + 8, ids.count)])), uniquingKeysWith: { a, _ in a })
    }
    if v.isEmpty {                       // (no answer: the FM-1 restarting, an update: find its port again)
        print("no answer (restarting? looking for the FM-1 again)"); fflush(stdout)
        Thread.sleep(forTimeInterval: 1)
        var s2: MIDIEndpointRef = 0, d2: MIDIEndpointRef = 0
        for i in 0..<MIDIGetNumberOfSources() { let e = MIDIGetSource(i); if endpointName(e).contains(want) { s2 = e; break } }
        for i in 0..<MIDIGetNumberOfDestinations() { let e = MIDIGetDestination(i); if endpointName(e).contains(want) { d2 = e; break } }
        if s2 != 0 && d2 != 0 && (s2 != src || d2 != dst) {
            MIDIPortDisconnectSource(inPort, src)
            src = s2; dst = d2
            MIDIPortConnectSource(inPort, src, nil)
        }
        continue
    }
    let row = ids.map { v[$0] }
    rows.append(row)
    let t = Date().timeIntervalSince(t0)
    csv?.write((String(format: "%.1f", t) + "," + row.map { $0.map(String.init) ?? "" }.joined(separator: ",") + "\n").data(using: .utf8)!)
    var line = String(format: "%5.1fs ", t) + "CPU \(pct(row[31]))  PEAK \(pct(row[3]))  late \(row[4].map(String.init) ?? "-")  stalls \(row[0].map(String.init) ?? "-")  draw \(row[9].map { String(format: "%.1fms", Double($0) / 1000) } ?? "-")"
    if row[11] != nil {
        let voices = row[11...24].compactMap { $0 }.reduce(0, +)
        let ctl = (row[27] ?? 0) - voices - (row[25] ?? 0) - (row[26] ?? 0)
        line += " | synth \(pct(row[29])): voices \(pct(voices)) filter \(pct(row[25])) post \(pct(row[26])) control \(pct(ctl)) master \(pct(row[28])) events \(pct(row[32])); worst block \(pct(row[30])) (most in: events \(pct(row[33])) channels \(pct(row[34])) master \(pct(row[35])) outside \(pct(row[36])))"
        for (k, n) in names[11...24].enumerated() where (row[11 + k] ?? 0) > 0 { line += "  \(n) \(pct(row[11 + k]))" }
    } else {
        line += " | (no profile in this firmware: from 0.1.4-dev18)"
    }
    if row[41] != nil { line += " | master: lines \(pct(row[41])) chorus \(pct(row[42])) punch \(pct(row[43])) output \(pct(row[44]))" }
    if row[45] != nil { line += " | channels: set-up \(pct(row[45])) voices' loop \(pct(row[46]))" }
    if row[47] != nil { line += " | set-up: track \(pct(row[47])) slots \(pct(row[48])) LFO params \(pct(row[49])) LFOs \(pct(row[50]))" }
    if row.count > 52, row[51] != nil { line += " | first core waiting: \(pct(row[51])), most \(pct(row[52]))" }
    if row.count > 72, row[53] != nil {
        line += " | slowest render: voices \(row[67].map(String.init) ?? "-") fading \(row[68].map(String.init) ?? "-") notes \(row[71].map(String.init) ?? "-") channels \(pct(row[69])) (one core \(pct(row[72]))) master \(pct(row[70]))"
        for (k, n) in names[53...66].enumerated() where (row[53 + k] ?? 0) > 0 { line += "  \(n.dropFirst(2)) \(pct(row[53 + k]))" }
    }
    if let st = row[37], st > 0 {         // (the benchmark, SETTINGS SYSTEM 3 BENCH)
        let what = st == 1 ? "running \(row[40] ?? 0) s" : st == 2 ? "PASS" : "FAIL"
        line += " | BENCH \(what): slowest block \(pct(row[38])), late \(row[39].map(String.init) ?? "-")"
    }
    print(line); fflush(stdout)
    let spent = Date().timeIntervalSince(t0) - t
    if spent < 1 { Thread.sleep(forTimeInterval: 1 - spent) }
}
csv?.closeFile()
if !rows.isEmpty {
    print("\nover the run (average / most), % of real time:")
    for (k, n) in names.enumerated() where k == 3 || k >= 11 {   // (all per mille of real time, or of a block for PEAK and MAX)
        let xs = rows.compactMap { $0[k] }
        if !xs.isEmpty { print(String(format: "  %-12@ %6.1f / %6.1f", n as NSString, Double(xs.reduce(0, +)) / Double(xs.count) / 10, Double(xs.max()!) / 10)) }
    }
}
