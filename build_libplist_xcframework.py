#!/usr/bin/env python3

import os
import sys
import subprocess
import shutil
import argparse
from pathlib import Path

class LibPlistXCFrameworkBuilder:
    def __init__(self):
        self.project_root = Path(__file__).parent.absolute()
        self.libplist_dir = self.project_root / "Depends" / "libplist"
        self.build_dir = self.project_root / "build" / "libplist"
        self.xcframework_dir = self.project_root / "xcframework"

        # Platform configurations
        self.platforms = {
            'iphoneos': {
                'sdk': 'iphoneos',
                'arch': ['arm64'],
                'min_version': '12.0',
                'platform_name': 'iOS'
            },
            'iphonesimulator': {
                'sdk': 'iphonesimulator',
                'arch': ['arm64', 'x86_64'],
                'min_version': '12.0',
                'platform_name': 'iOS Simulator'
            },
            'appletvos': {
                'sdk': 'appletvos',
                'arch': ['arm64'],
                'min_version': '12.0',
                'platform_name': 'tvOS'
            },
            'appletvsimulator': {
                'sdk': 'appletvsimulator',
                'arch': ['arm64', 'x86_64'],
                'min_version': '12.0',
                'platform_name': 'tvOS Simulator'
            }
        }

    def run_command(self, cmd, cwd=None, env=None):
        """Execute a shell command and return the result"""
        print(f"Running: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
        try:
            result = subprocess.run(
                cmd,
                shell=isinstance(cmd, str),
                cwd=cwd or self.libplist_dir,
                env=env,
                check=True,
                capture_output=True,
                text=True
            )
            return result
        except subprocess.CalledProcessError as e:
            print(f"Command failed: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            raise

    def get_sdk_path(self, sdk_name):
        """Get the SDK path for the given SDK"""
        result = self.run_command(['xcrun', '--sdk', sdk_name, '--show-sdk-path'])
        return result.stdout.strip()

    def get_toolchain_path(self):
        """Get the Xcode toolchain path"""
        result = self.run_command(['xcrun', '--find', 'clang'])
        clang_path = result.stdout.strip()
        return str(Path(clang_path).parent)

    def prepare_build_environment(self):
        """Prepare the build environment"""
        # Verify libplist directory exists
        if not self.libplist_dir.exists():
            raise FileNotFoundError(f"libplist directory not found at: {self.libplist_dir}")

        # Clean previous builds
        if self.build_dir.exists():
            shutil.rmtree(self.build_dir)

        # Only clean specific libplist XCFrameworks, not the entire xcframework directory
        self.xcframework_dir.mkdir(parents=True, exist_ok=True)
        libplist_xcframework = self.xcframework_dir / "libplist.xcframework"
        libplist_cpp_xcframework = self.xcframework_dir / "libplist++.xcframework"
        if libplist_xcframework.exists():
            shutil.rmtree(libplist_xcframework)
        if libplist_cpp_xcframework.exists():
            shutil.rmtree(libplist_cpp_xcframework)

        self.build_dir.mkdir(parents=True, exist_ok=True)

        # Clean the source directory if it was previously configured
        print("Cleaning libplist source directory...")
        try:
            self.run_command(['make', 'distclean'], cwd=self.libplist_dir)
        except subprocess.CalledProcessError:
            # If distclean fails, try to remove configure artifacts manually
            print("distclean failed, removing configure artifacts manually...")
            artifacts = ['config.log', 'config.status', 'Makefile', 'config.h']
            for artifact in artifacts:
                artifact_path = self.libplist_dir / artifact
                if artifact_path.exists():
                    if artifact_path.is_file():
                        artifact_path.unlink()
                    else:
                        shutil.rmtree(artifact_path)

        # Generate configure script if it doesn't exist
        if not (self.libplist_dir / "configure").exists():
            print("Generating configure script...")
            self.run_command("./autogen.sh", cwd=self.libplist_dir)

    def build_for_platform_arch(self, platform, arch):
        """Build libplist for a specific platform and architecture"""
        platform_config = self.platforms[platform]
        sdk_path = self.get_sdk_path(platform_config['sdk'])
        toolchain_path = self.get_toolchain_path()

        # Create build directory for this platform-arch combination
        build_subdir = self.build_dir / f"{platform}-{arch}"
        build_subdir.mkdir(parents=True, exist_ok=True)

        # Create a separate source directory for this build to avoid conflicts
        source_subdir = build_subdir / "src"
        if source_subdir.exists():
            shutil.rmtree(source_subdir)
        shutil.copytree(self.libplist_dir, source_subdir)

        # Set up environment variables for cross-compilation
        env = os.environ.copy()

        # Simplify PATH to avoid "File name too long" errors
        env['PATH'] = '/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin'

                # Compiler and linker settings
        # Determine the correct deployment target flag
        if platform in ['iphoneos', 'iphonesimulator']:
            if 'simulator' in platform:
                deployment_flag = f"-mios-simulator-version-min={platform_config['min_version']}"
            else:
                deployment_flag = f"-miphoneos-version-min={platform_config['min_version']}"
        else:  # tvOS
            if 'simulator' in platform:
                deployment_flag = f"-mtvos-simulator-version-min={platform_config['min_version']}"
            else:
                deployment_flag = f"-mtvos-version-min={platform_config['min_version']}"

        cc_flags = [
            f"-arch {arch}",
            f"-isysroot {sdk_path}",
            deployment_flag,
            "-fembed-bitcode" if platform in ['iphoneos', 'appletvos'] else "",
            "-O3",
            "-DNDEBUG"
        ]
        cc_flags = [f for f in cc_flags if f]  # Remove empty flags

        ld_flags = [
            f"-arch {arch}",
            f"-isysroot {sdk_path}",
            deployment_flag
        ]

        env.update({
            'CC': f"{toolchain_path}/clang",
            'CXX': f"{toolchain_path}/clang++",
            'CFLAGS': " ".join(cc_flags),
            'CXXFLAGS': " ".join(cc_flags),
            'LDFLAGS': " ".join(ld_flags),
            'AR': f"{toolchain_path}/ar",
            'RANLIB': f"{toolchain_path}/ranlib",
            'STRIP': f"{toolchain_path}/strip"
        })

        # Determine host triple for configure
        if arch == 'arm64':
            host_triple = "arm64-apple-darwin"
        else:  # x86_64
            host_triple = "x86_64-apple-darwin"

        # Configure
        configure_cmd = [
            str(source_subdir / "configure"),
            f"--host={host_triple}",
            f"--prefix={build_subdir / 'install'}",
            "--disable-shared",
            "--enable-static",
            "--without-cython"
        ]

        print(f"\n=== Configuring for {platform} ({arch}) ===")
        self.run_command(configure_cmd, cwd=source_subdir, env=env)

        # Build
        print(f"\n=== Building for {platform} ({arch}) ===")
        self.run_command(['make', '-j', str(os.cpu_count() or 4)], cwd=source_subdir, env=env)

        # Install
        print(f"\n=== Installing for {platform} ({arch}) ===")
        self.run_command(['make', 'install'], cwd=source_subdir, env=env)

        return build_subdir / "install"

    def create_fat_library(self, platform, install_paths):
        """Create a fat library for platforms with multiple architectures"""
        if len(install_paths) == 1:
            return install_paths[0]

        platform_config = self.platforms[platform]
        fat_dir = self.build_dir / f"{platform}-fat"
        fat_dir.mkdir(exist_ok=True)

        # Copy headers and other files from first install
        first_install = install_paths[0]
        shutil.copytree(first_install / "include", fat_dir / "include", dirs_exist_ok=True)
        if (first_install / "lib" / "pkgconfig").exists():
            (fat_dir / "lib").mkdir(exist_ok=True)
            shutil.copytree(first_install / "lib" / "pkgconfig", fat_dir / "lib" / "pkgconfig", dirs_exist_ok=True)

        # Create fat libraries
        (fat_dir / "lib").mkdir(exist_ok=True)

        for lib_name in ["libplist-2.0.a", "libplist++-2.0.a"]:
            lib_paths = []
            for install_path in install_paths:
                lib_path = install_path / "lib" / lib_name
                if lib_path.exists():
                    lib_paths.append(str(lib_path))

            if lib_paths:
                fat_lib_path = fat_dir / "lib" / lib_name
                lipo_cmd = ['lipo', '-create'] + lib_paths + ['-output', str(fat_lib_path)]
                self.run_command(lipo_cmd)
                print(f"Created fat library: {fat_lib_path}")

        return fat_dir

    def build_platform(self, platform):
        """Build libplist for a specific platform (all architectures)"""
        platform_config = self.platforms[platform]
        install_paths = []

        for arch in platform_config['arch']:
            install_path = self.build_for_platform_arch(platform, arch)
            install_paths.append(install_path)

        # Create fat library if multiple architectures
        return self.create_fat_library(platform, install_paths)

    def create_xcframework(self, platform_builds):
        """Create the final XCFramework"""
        xcframework_path = self.xcframework_dir / "libplist.xcframework"

        # Create separate XCFrameworks for each library, then we'll need to use them separately
        # For now, let's create one XCFramework with the main C library
        cmd = ['xcodebuild', '-create-xcframework']

        for platform, build_path in platform_builds.items():
            # Add the main C library for each platform
            lib_path = build_path / "lib" / "libplist-2.0.a"
            if lib_path.exists():
                cmd.extend(['-library', str(lib_path)])
                cmd.extend(['-headers', str(build_path / "include")])

        cmd.extend(['-output', str(xcframework_path)])

        print(f"\n=== Creating XCFramework ===")
        self.run_command(cmd, cwd=self.project_root)

        # Also create XCFramework for C++ library
        xcframework_cpp_path = self.xcframework_dir / "libplist++.xcframework"
        cmd_cpp = ['xcodebuild', '-create-xcframework']

        for platform, build_path in platform_builds.items():
            lib_path = build_path / "lib" / "libplist++-2.0.a"
            if lib_path.exists():
                cmd_cpp.extend(['-library', str(lib_path)])
                cmd_cpp.extend(['-headers', str(build_path / "include")])

        cmd_cpp.extend(['-output', str(xcframework_cpp_path)])

        print(f"\n=== Creating C++ XCFramework ===")
        self.run_command(cmd_cpp, cwd=self.project_root)

        print(f"\n✅ XCFrameworks created successfully:")
        print(f"   C Library: {xcframework_path}")
        print(f"   C++ Library: {xcframework_cpp_path}")
        return xcframework_path

    def build_all_platforms(self):
        """Build for all platforms"""
        platform_builds = {}

        for platform in self.platforms.keys():
            print(f"\n🚀 Building for {self.platforms[platform]['platform_name']} ({platform})")
            build_path = self.build_platform(platform)
            platform_builds[platform] = build_path

        return self.create_xcframework(platform_builds)

    def build_active_platform(self, sdk_name):
        """Build for the active platform based on Xcode environment"""
        # Map Xcode SDK names to our platform names
        sdk_mapping = {
            'iphoneos': 'iphoneos',
            'iphonesimulator': 'iphonesimulator',
            'appletvos': 'appletvos',
            'appletvsimulator': 'appletvsimulator'
        }

        platform = sdk_mapping.get(sdk_name.lower())
        if not platform:
            raise ValueError(f"Unsupported SDK: {sdk_name}")

        print(f"\n🚀 Building for active platform: {self.platforms[platform]['platform_name']} ({platform})")
        build_path = self.build_platform(platform)

        # For single platform, just copy the libraries to a convenient location
        output_dir = self.xcframework_dir / f"libplist-{platform}"
        if output_dir.exists():
            shutil.rmtree(output_dir)
        shutil.copytree(build_path, output_dir)

        print(f"✅ Platform build completed at: {output_dir}")
        return output_dir

def main():
    parser = argparse.ArgumentParser(description='Build libplist as XCFramework for iOS and tvOS')
    parser.add_argument('--platform',
                       help='Build for specific platform (from Xcode environment). If not specified, builds for all platforms.')

    args = parser.parse_args()

    builder = LibPlistXCFrameworkBuilder()

    try:
        print("🔧 Preparing build environment...")
        builder.prepare_build_environment()

        if args.platform:
            # Build for specific platform (typically called from Xcode)
            builder.build_active_platform(args.platform)
        else:
            # Build for all platforms
            builder.build_all_platforms()

    except Exception as e:
        print(f"❌ Build failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
