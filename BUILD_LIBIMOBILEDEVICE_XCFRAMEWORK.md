# libimobiledevice XCFramework Builder

This script builds libimobiledevice as an XCFramework for iOS and tvOS platforms including their simulators.

## Prerequisites

- Xcode with command line tools installed
- macOS with autotools (automake, autoconf, libtool)
- **libplist XCFramework** (built using `./build_libplist_xcframework.py`)

Install autotools via Homebrew:
```bash
brew install autoconf automake libtool
```

## Dependencies

This script requires the libplist XCFramework to be built first:
```bash
./build_libplist_xcframework.py
```

The script automatically locates and uses the libplist XCFramework from `xcframework/libplist.xcframework`.

## Usage

### Build for All Platforms (Complete XCFramework)

From the project root directory:

```bash
./build_libimobiledevice_xcframework.py
```

This will create an XCFramework in the `xcframework/` directory:
- `libimobiledevice.xcframework` - Main library supporting:
  - iOS (arm64)
  - iOS Simulator (arm64, x86_64)
  - tvOS (arm64)
  - tvOS Simulator (arm64, x86_64)

### Build for Specific Platform (Xcode Integration)

To build for a specific platform (typically called from Xcode build phases):

```bash
./build_libimobiledevice_xcframework.py --platform iphoneos
./build_libimobiledevice_xcframework.py --platform iphonesimulator
./build_libimobiledevice_xcframework.py --platform appletvos
./build_libimobiledevice_xcframework.py --platform appletvsimulator
```

### Xcode Integration

You can integrate this into your Xcode project by adding a "Run Script" build phase:

```bash
cd "${PROJECT_DIR}"
./build_libimobiledevice_xcframework.py --platform "${SDK_NAME}"
```

This will build only for the active platform/SDK that Xcode is currently building for.

## Project Structure

The script expects the following structure:
```
StikDebug-Legacy/                           # Project root
├── build_libimobiledevice_xcframework.py   # Build script
├── Depends/
│   ├── libplist/                           # libplist source (dependency)
│   └── libimobiledevice/                   # libimobiledevice source code
├── build/                                  # Build artifacts (created)
│   └── libimobiledevice/
└── xcframework/                            # Output XCFrameworks (created)
    ├── libplist.xcframework                # Required dependency
    └── libimobiledevice.xcframework        # Output
```

## Output

- **Complete build**: `xcframework/libimobiledevice.xcframework`
- **Platform-specific build**: `xcframework/libimobiledevice-{platform}/`

## Library Built

The script builds the main libimobiledevice library:
- `libimobiledevice.xcframework` - Core library for iOS device communication

## Build Configuration

- Static libraries only (no shared libraries)
- Optimized for release (-O3, -DNDEBUG)
- Bitcode enabled for device targets
- Minimum deployment target: iOS 12.0, tvOS 12.0
- Tools and Python bindings disabled for smaller build
- Uses system OpenSSL for SSL support
- Minimal dependencies (only libplist required)

## Features Included

The built library includes core libimobiledevice functionality:
- Device communication protocols
- File system access (AFC)
- Property list services
- Device information retrieval
- Installation proxy services
- And many other iOS device services

## Dependencies Disabled

To simplify the build, the following optional dependencies are disabled:
- libusbmuxd (USB multiplexing)
- libimobiledevice-glue (additional utilities)
- libtatsu (signing services)
- readline (command line utilities)
- Tools and utilities

This creates a minimal but functional libimobiledevice library suitable for embedding in iOS/tvOS applications.

## Troubleshooting

1. **libplist XCFramework not found**: Run `./build_libplist_xcframework.py` first
2. **Configure script not found**: The script will automatically run `./autogen.sh` to generate it
3. **Build failures**: Check that you have the required autotools installed
4. **Xcode toolchain issues**: Ensure Xcode command line tools are properly installed with `xcode-select --install`
5. **libimobiledevice directory not found**: Ensure the libimobiledevice submodule is properly initialized

## Clean Build

The script automatically cleans previous builds. To manually clean:

```bash
rm -rf build/ xcframework/
```

## Using in Xcode

After building, you can add the XCFramework to your Xcode project:

1. Drag `xcframework/libimobiledevice.xcframework` into your project
2. Also ensure `xcframework/libplist.xcframework` is added (dependency)
3. The headers will be automatically available for import:
   ```c
   #include <libimobiledevice/libimobiledevice.h>
   #include <libimobiledevice/lockdown.h>
   #include <libimobiledevice/afc.h>
   // ... other services
   ```

## FFI Support

The built library includes full C API support suitable for use with Foreign Function Interface (FFI) systems, making it compatible with:
- Swift C interop
- Objective-C bridging
- Other language bindings that support C libraries

The static library format ensures all symbols are properly included for FFI usage.
