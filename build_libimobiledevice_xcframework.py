#!/usr/bin/env python3

import os
import sys
import subprocess
import shutil
import argparse
from pathlib import Path

class LibImobileDeviceXCFrameworkBuilder:
    def __init__(self):
        self.project_root = Path(__file__).parent.absolute()
        self.libimobiledevice_dir = self.project_root / "Depends" / "libimobiledevice"
        self.build_dir = self.project_root / "build" / "libimobiledevice"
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
                cwd=cwd or self.libimobiledevice_dir,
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
        # Verify libimobiledevice directory exists
        if not self.libimobiledevice_dir.exists():
            raise FileNotFoundError(f"libimobiledevice directory not found at: {self.libimobiledevice_dir}")

        # Clean previous builds
        if self.build_dir.exists():
            shutil.rmtree(self.build_dir)

        # Only clean specific libimobiledevice XCFramework, not the entire xcframework directory
        self.xcframework_dir.mkdir(parents=True, exist_ok=True)
        libimobiledevice_xcframework = self.xcframework_dir / "libimobiledevice.xcframework"
        if libimobiledevice_xcframework.exists():
            shutil.rmtree(libimobiledevice_xcframework)

        self.build_dir.mkdir(parents=True, exist_ok=True)

        # Clean the source directory if it was previously configured
        print("Cleaning libimobiledevice source directory...")
        try:
            self.run_command(['make', 'distclean'], cwd=self.libimobiledevice_dir)
        except subprocess.CalledProcessError:
            # If distclean fails, try to remove configure artifacts manually
            print("distclean failed, removing configure artifacts manually...")
            artifacts = ['config.log', 'config.status', 'Makefile', 'config.h']
            for artifact in artifacts:
                artifact_path = self.libimobiledevice_dir / artifact
                if artifact_path.exists():
                    if artifact_path.is_file():
                        artifact_path.unlink()
                    else:
                        shutil.rmtree(artifact_path)

        # Generate configure script if it doesn't exist
        if not (self.libimobiledevice_dir / "configure").exists():
            print("Generating configure script...")
            # Set up environment with autotools path
            env = os.environ.copy()
            env['PATH'] = '/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin'
            self.run_command("./autogen.sh", cwd=self.libimobiledevice_dir, env=env)

    def setup_dependencies_env(self, platform, arch):
        """Set up environment variables for dependencies"""
        # Check if we have libplist XCFramework built
        libplist_xcframework = self.project_root / "xcframework" / "libplist.xcframework"
        if not libplist_xcframework.exists():
            raise FileNotFoundError(
                f"libplist XCFramework not found at {libplist_xcframework}. "
                "Please run ./build_libplist_xcframework.py first."
            )

        # Determine the correct platform directory in XCFramework
        if platform == 'iphoneos':
            platform_dir = "ios-arm64"
        elif platform == 'iphonesimulator':
            platform_dir = "ios-arm64_x86_64-simulator"
        elif platform == 'appletvos':
            platform_dir = "tvos-arm64"
        elif platform == 'appletvsimulator':
            platform_dir = "tvos-arm64_x86_64-simulator"

        libplist_path = libplist_xcframework / platform_dir
        if not libplist_path.exists():
            raise FileNotFoundError(f"libplist platform directory not found: {libplist_path}")

        # Use Homebrew paths for other dependencies
        homebrew_prefix = "/opt/homebrew"

        return {
            'LIBPLIST_CFLAGS': f"-I{libplist_path / 'Headers'}",
            'LIBPLIST_LIBS': f"-L{libplist_path} -lplist-2.0",
            'PKG_CONFIG_PATH': f"{homebrew_prefix}/lib/pkgconfig:{libplist_path}",
            # Add Homebrew paths for other dependencies
            'CPPFLAGS': f"-I{homebrew_prefix}/include",
            'LDFLAGS': f"-L{homebrew_prefix}/lib"
        }

    def build_for_platform_arch(self, platform, arch):
        """Build libimobiledevice for a specific platform and architecture"""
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
        shutil.copytree(self.libimobiledevice_dir, source_subdir)

        # Set up environment variables for cross-compilation
        env = os.environ.copy()

        # Simplify PATH to avoid "File name too long" errors but include homebrew for autotools
        env['PATH'] = '/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin'

        # Set up dependencies
        deps_env = self.setup_dependencies_env(platform, arch)
        env.update(deps_env)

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
            "-DNDEBUG",
            deps_env['LIBPLIST_CFLAGS'],
            deps_env['CPPFLAGS']
        ]
        cc_flags = [f for f in cc_flags if f]  # Remove empty flags

        ld_flags = [
            f"-arch {arch}",
            f"-isysroot {sdk_path}",
            deployment_flag,
            deps_env['LIBPLIST_LIBS'],
            deps_env['LDFLAGS']
        ]

        env.update({
            'CC': f"{toolchain_path}/clang",
            'CXX': f"{toolchain_path}/clang++",
            'CFLAGS': " ".join(cc_flags),
            'CXXFLAGS': " ".join(cc_flags),
            'LDFLAGS': " ".join(ld_flags),
            'AR': f"{toolchain_path}/ar",
            'RANLIB': f"{toolchain_path}/ranlib",
            'STRIP': f"{toolchain_path}/strip",
            'PKG_CONFIG_PATH': deps_env['PKG_CONFIG_PATH']
        })

        # Determine host triple for configure
        if arch == 'arm64':
            host_triple = "arm64-apple-darwin"
        else:  # x86_64
            host_triple = "x86_64-apple-darwin"

        # Configure - minimal build with only libplist dependency
        configure_cmd = [
            str(source_subdir / "configure"),
            f"--host={host_triple}",
            f"--prefix={build_subdir / 'install'}",
            "--disable-shared",
            "--enable-static",
            "--without-cython",
            "--disable-debug"
        ]

        print(f"\n=== Configuring for {platform} ({arch}) ===")
        self.run_command(configure_cmd, cwd=source_subdir, env=env)

        # Build only the library (not tools)
        print(f"\n=== Building for {platform} ({arch}) ===")
        # Build 3rd_party dependencies first
        self.run_command(['make', '-j', str(os.cpu_count() or 4), '-C', '3rd_party'], cwd=source_subdir, env=env)
        # Build common utilities
        self.run_command(['make', '-j', str(os.cpu_count() or 4), '-C', 'common'], cwd=source_subdir, env=env)
        # Build the main library
        self.run_command(['make', '-j', str(os.cpu_count() or 4), '-C', 'src'], cwd=source_subdir, env=env)
        # Build headers
        self.run_command(['make', '-j', str(os.cpu_count() or 4), '-C', 'include'], cwd=source_subdir, env=env)

        # Install only what we built
        print(f"\n=== Installing for {platform} ({arch}) ===")
        self.run_command(['make', 'install', '-C', '3rd_party'], cwd=source_subdir, env=env)
        self.run_command(['make', 'install', '-C', 'common'], cwd=source_subdir, env=env)
        self.run_command(['make', 'install', '-C', 'src'], cwd=source_subdir, env=env)
        self.run_command(['make', 'install', '-C', 'include'], cwd=source_subdir, env=env)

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

        for lib_name in ["libimobiledevice-1.0.a"]:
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
        """Build libimobiledevice for a specific platform (all architectures)"""
        platform_config = self.platforms[platform]
        install_paths = []

        for arch in platform_config['arch']:
            install_path = self.build_for_platform_arch(platform, arch)
            install_paths.append(install_path)

        # Create fat library if multiple architectures
        return self.create_fat_library(platform, install_paths)

    def create_xcframework(self, platform_builds):
        """Create the final XCFramework"""
        xcframework_path = self.xcframework_dir / "libimobiledevice.xcframework"

        # Create XCFramework with the main library
        cmd = ['xcodebuild', '-create-xcframework']

        for platform, build_path in platform_builds.items():
            # Add the main library for each platform
            lib_path = build_path / "lib" / "libimobiledevice-1.0.a"
            if lib_path.exists():
                cmd.extend(['-library', str(lib_path)])
                cmd.extend(['-headers', str(build_path / "include")])

        cmd.extend(['-output', str(xcframework_path)])

        print(f"\n=== Creating XCFramework ===")
        self.run_command(cmd, cwd=self.project_root)

        print(f"\n✅ XCFramework created successfully:")
        print(f"   libimobiledevice: {xcframework_path}")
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
        output_dir = self.xcframework_dir / f"libimobiledevice-{platform}"
        if output_dir.exists():
            shutil.rmtree(output_dir)
        shutil.copytree(build_path, output_dir)

        print(f"✅ Platform build completed at: {output_dir}")
        return output_dir

def main():
    parser = argparse.ArgumentParser(description='Build libimobiledevice as XCFramework for iOS and tvOS')
    parser.add_argument('--platform',
                       help='Build for specific platform (from Xcode environment). If not specified, builds for all platforms.')

    args = parser.parse_args()

    builder = LibImobileDeviceXCFrameworkBuilder()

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
