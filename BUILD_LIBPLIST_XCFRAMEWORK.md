# libplist XCFramework Builder

This script builds libplist as an XCFramework for iOS and tvOS platforms including their simulators.

## Prerequisites

- Xcode with command line tools installed
- macOS with autotools (automake, autoconf, libtool)

Install autotools via Homebrew:
```bash
brew install autoconf automake libtool
```

## Usage

### Build for All Platforms (Complete XCFramework)

From the project root directory:

```bash
./build_libplist_xcframework.py
```

This will create two XCFrameworks in the `xcframework/` directory:
- `libplist.xcframework` - C library supporting:
  - iOS (arm64)
  - iOS Simulator (arm64, x86_64)
  - tvOS (arm64)
  - tvOS Simulator (arm64, x86_64)
- `libplist++.xcframework` - C++ library with same platform support

### Build for Specific Platform (Xcode Integration)

To build for a specific platform (typically called from Xcode build phases):

```bash
./build_libplist_xcframework.py --platform iphoneos
./build_libplist_xcframework.py --platform iphonesimulator
./build_libplist_xcframework.py --platform appletvos
./build_libplist_xcframework.py --platform appletvsimulator
```

### Xcode Integration

You can integrate this into your Xcode project by adding a "Run Script" build phase:

```bash
cd "${PROJECT_DIR}"
./build_libplist_xcframework.py --platform "${SDK_NAME}"
```

This will build only for the active platform/SDK that Xcode is currently building for.

## Project Structure

The script expects the following structure:
```
StikDebug-Legacy/                    # Project root
├── build_libplist_xcframework.py    # Build script
├── Depends/
│   └── libplist/                    # libplist source code
├── build/                           # Build artifacts (created)
│   └── libplist/
└── xcframework/                     # Output XCFrameworks (created)
    ├── libplist.xcframework
    └── libplist++.xcframework
```

## Output

- **Complete build**:
  - `xcframework/libplist.xcframework` (C library)
  - `xcframework/libplist++.xcframework` (C++ library)
- **Platform-specific build**: `xcframework/libplist-{platform}/`

## Libraries Built

The script builds both C and C++ libraries as separate XCFrameworks:
- `libplist.xcframework` - Main C library for plist handling
- `libplist++.xcframework` - C++ wrapper library

## Build Configuration

- Static libraries only (no shared libraries)
- Optimized for release (-O3, -DNDEBUG)
- Bitcode enabled for device targets
- Minimum deployment target: iOS 12.0, tvOS 12.0
- Tools and Python bindings disabled for smaller build

## Troubleshooting

1. **Configure script not found**: The script will automatically run `./autogen.sh` to generate it
2. **Build failures**: Check that you have the required autotools installed
3. **Xcode toolchain issues**: Ensure Xcode command line tools are properly installed with `xcode-select --install`
4. **libplist directory not found**: Ensure the libplist submodule is properly initialized

## Clean Build

The script automatically cleans previous builds. To manually clean:

```bash
rm -rf build/ xcframework/
```

## Using in Xcode

After building, you can add the XCFrameworks to your Xcode project:

1. Drag `xcframework/libplist.xcframework` into your project
2. If you need C++ support, also add `xcframework/libplist++.xcframework`
3. The headers will be automatically available for import:
   ```c
   #include <plist/plist.h>        // C API
   ```
   ```cpp
   #include <plist/plist++.h>      // C++ API (if using C++ framework)
   ```
