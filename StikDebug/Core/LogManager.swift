//
//  LogManager.swift
//  StikDebug
//
//  Created by neoarz on 3/29/25.
//

import Foundation
import Combine

final class LogManager: ObservableObject {
    static let shared = LogManager()

    @Published private(set) var logs: [LogEntry] = []
    @Published private(set) var errorCount: Int = 0

    struct LogEntry: Identifiable, Sendable {
        let id: UUID
        let timestamp: Date
        let type: LogType
        let message: String

        enum LogType: String, Sendable {
            case info    = "INFO"
            case error   = "ERROR"
            case debug   = "DEBUG"
            case warning = "WARNING"
        }

        init(timestamp: Date, type: LogType, message: String) {
            self.id = UUID()
            self.timestamp = timestamp
            self.type = type
            self.message = message
        }
    }

    private static let redundantPrefixes: [String] = [
        "Info: ", "INFO: ", "Information: ",
        "Error: ", "ERROR: ", "ERR: ",
        "Debug: ", "DEBUG: ", "DBG: ",
        "Warning: ", "WARN: ", "WARNING: "
    ]

    private init() {
        addInfoLog("StikDebug starting up")
        addInfoLog("Initializing environment")
    }

    func addLog(message: String, type: LogEntry.LogType) {
        let clean = Self.redundantPrefixes
            .first(where: { message.hasPrefix($0) })
            .map { String(message.dropFirst($0.count)) } ?? message

        appendLogs([LogEntry(timestamp: Date(), type: type, message: clean)])
    }

    func addInfoLog(_ message: String)    { addLog(message: message, type: .info) }
    func addErrorLog(_ message: String)   { addLog(message: message, type: .error) }
    func addDebugLog(_ message: String)   { addLog(message: message, type: .debug) }
    func addWarningLog(_ message: String) { addLog(message: message, type: .warning) }

    private let buffer = ConsoleBuffer<LogEntry>()

    private func publish(_ snapshot: [LogEntry]) {
        logs = snapshot
        let errors = snapshot.reduce(0) { $0 + ($1.type == .error ? 1 : 0) }
        if errorCount != errors { errorCount = errors }
    }

    func setLogs(_ entries: [LogEntry]) {
        buffer.replace(entries, publish: publish)
    }

    func appendLogs(_ entries: [LogEntry], maxTotal: Int = 1000) {
        buffer.append(entries, limit: maxTotal, publish: publish)
    }

    func clearLogs() {
        setLogs([])
    }
}

/// Each console owns one buffer. A stalled UI can accumulate at most one delivery,
/// regardless of how many lines arrive during a scene transition.
final class ConsoleBuffer<Entry> {
    private let lock = NSLock()
    private var history: ArraySlice<Entry> = []
    private var deliveryPending = false

    private let scheduleDelivery: (@escaping () -> Void) -> Void

    init(scheduleDelivery: @escaping (@escaping () -> Void) -> Void = { work in
        DispatchQueue.main.asyncAfter(deadline: .now() + .milliseconds(100), execute: work)
    }) {
        self.scheduleDelivery = scheduleDelivery
    }

    func replace(_ entries: [Entry], publish: @escaping ([Entry]) -> Void) {
        update(publish) { $0 = Array(entries.suffix(1000))[...] }
    }

    func append(_ entries: [Entry], limit: Int = 1000, publish: @escaping ([Entry]) -> Void) {
        update(publish) { history in
            let capacity = max(0, limit)
            if entries.count >= capacity {
                history = Array(entries.suffix(capacity))[...]
            } else {
                let excess = history.count + entries.count - capacity
                if excess > 0 { history.removeFirst(excess) }
                // Periodically release the discarded prefix without shifting each line.
                if history.startIndex >= capacity { history = Array(history)[...] }
                history.append(contentsOf: entries)
            }
        }
    }

    private func update(_ publish: @escaping ([Entry]) -> Void, change: (inout ArraySlice<Entry>) -> Void) {
        lock.lock()
        change(&history)
        let schedule = !deliveryPending
        deliveryPending = true
        lock.unlock()
        guard schedule else { return }

        scheduleDelivery {
            self.lock.lock()
            let snapshot = self.history
            self.deliveryPending = false
            self.lock.unlock()
            // Subscribers may log synchronously.
            publish(Array(snapshot))
        }
    }
}
