//
//  JSSupport.h
//  StikJIT
//
//  Created by s s on 2025/4/24.
//
#if __has_include(<WebKit/WebKit.h>)
@import WebKit;
#endif
@import JavaScriptCore;
#include "../idevice/jit.h"

NSString* handleJSContextSendDebugCommand(JSContext* context, NSString* commandStr, DebugProxyHandle* debugProxy);
NSString* handleJITPageWrite(JSContext* context, uint64_t startAddr, uint64_t JITPagesSize, DebugProxyHandle* debugProxy);
