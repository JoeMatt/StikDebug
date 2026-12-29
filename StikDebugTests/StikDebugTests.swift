//
//  StikDebugTests.swift
//  StikDebugTests
//
//  Created by Stephen on 3/26/25.
//

import Foundation
import Testing
@testable import StikDebug

struct StikDebugTests {

    @Test func txmDetectionUsesClassicTXMBeforeIOS266() async throws {
        #expect(
            ProcessInfo.hasTXMSupport(
                isIOS266OrNewer: false,
                hasTXMClassic: false,
                hardwareIdentifier: "iPhone15,2"
            ) == false
        )
        #expect(
            ProcessInfo.hasTXMSupport(
                isIOS266OrNewer: false,
                hasTXMClassic: true,
                hardwareIdentifier: "iPhone1,1"
            ) == true
        )
    }

    @Test func txmDetectionUsesClassicTXMWhenAvailableOnIOS266() async throws {
        #expect(
            ProcessInfo.hasTXMSupport(
                isIOS266OrNewer: true,
                hasTXMClassic: true,
                hardwareIdentifier: "iPhone1,1"
            ) == true
        )
    }

    @Test func txmDetectionFallsBackToIPhoneThresholdOnIOS266() async throws {
        #expect(
            ProcessInfo.hasTXMSupport(
                isIOS266OrNewer: true,
                hasTXMClassic: false,
                hardwareIdentifier: "iPhone14,1"
            ) == false
        )
        #expect(
            ProcessInfo.hasTXMSupport(
                isIOS266OrNewer: true,
                hasTXMClassic: false,
                hardwareIdentifier: "iPhone14,2"
            ) == true
        )
    }

    @Test func txmDetectionFallsBackToIPadThresholdOnIOS266() async throws {
        #expect(
            ProcessInfo.hasTXMSupport(
                isIOS266OrNewer: true,
                hasTXMClassic: false,
                hardwareIdentifier: "iPad14,4"
            ) == false
        )
        #expect(
            ProcessInfo.hasTXMSupport(
                isIOS266OrNewer: true,
                hasTXMClassic: false,
                hardwareIdentifier: "iPad14,5"
            ) == true
        )
    }

    @Test func deviceVersionParsesSupportedIdentifiers() async throws {
        #expect(ProcessInfo.processInfo.deviceVersion(from: "iPhone14,2") == 14.2)
        #expect(ProcessInfo.processInfo.deviceVersion(from: "iPad14,5") == 14.5)
        #expect(ProcessInfo.processInfo.deviceVersion(from: "Mac14,2") == nil)
    }

}

struct ConsoleBufferTests {
    @Test func burstSchedulesOneDeliveryAndRetainsNewestLines() throws {
        var deliveries: [() -> Void] = []
        let buffer = ConsoleBuffer<Int> { deliveries.append($0) }
        var snapshots: [[Int]] = []
        for n in 0..<10000 {
            buffer.append([n], limit: 5) { snapshots.append($0) }
        }
        try #require(deliveries.count == 1)
        deliveries.removeFirst()()
        #expect(snapshots == [Array(9995...9999)])
    }

    @Test func replacementDiscardsPendingLinesAndAllowsReentry() throws {
        var deliveries: [() -> Void] = []
        let buffer = ConsoleBuffer<Int> { deliveries.append($0) }
        var snapshots: [[Int]] = []
        func record(_ values: [Int]) {
            snapshots.append(values)
            if values == [2] { buffer.append([3], limit: 0, publish: record) }
        }
        buffer.append([1], publish: record)
        buffer.replace([], publish: record)
        buffer.append([2], publish: record)
        try #require(deliveries.count == 1)
        deliveries.removeFirst()()
        try #require(deliveries.count == 1)
        deliveries.removeFirst()()
        #expect(snapshots == [[2], []])
    }

    @Test func oversizedReplacementAndShrinkingLimits() {
        let buffer = ConsoleBuffer<Int> { $0() }
        var snapshot: [Int] = []
        buffer.replace(Array(0...1000)) { snapshot = $0 }
        #expect(snapshot == Array(1...1000))
        buffer.append([1001], limit: 2) { snapshot = $0 }
        #expect(snapshot == [1000, 1001])
        buffer.append([1, 2, 3], limit: 2) { snapshot = $0 }
        #expect(snapshot == [2, 3])
        buffer.append([], limit: -1) { snapshot = $0 }
        #expect(snapshot.isEmpty)
    }
}
