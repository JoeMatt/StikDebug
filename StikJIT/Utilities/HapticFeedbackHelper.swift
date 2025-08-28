//
//  HapticFeedbackHelper.swift
//  StikJIT
//
//  Created by Stephen on 3/27/25.
//

import SwiftUI

struct HapticFeedbackHelper {
    static func trigger() {
#if !os(tvOS)
        let generator = UIImpactFeedbackGenerator(style: .medium)
        generator.impactOccurred()
#endif
    }
}
