# Building the port on Linux

The Linux bridge is the same code as the Windows one: `port/bridge/CMakeLists.txt` picks the
compiler's own rules (no exceptions and no RTTI inside WeltallCore and the session, RTTI left on for
godot-cpp, which needs it), and writes `libxeno_bridge.so` for the ELF platforms instead of a DLL.
Only the launcher and the start-up check differ (POSIX `play.sh`, `xeno_check` with a `main` instead
of `wmain`).

Requirements, on a 64-bit Linux distribution with Vulkan drivers:

| Tool | Version used | Notes |
|---|---|---|
| GCC or Clang | GCC 13.3 (Ubuntu 24.04) and GCC 16.2 (Arch) | C++20; the release is built on Ubuntu 24.04, glibc 2.39, so it runs on 24.04 and newer |
| CMake | 3.28 (Ubuntu 24.04) / 4.5 (Arch) | 3.25 or newer |
| Ninja | any | `-G Ninja`; the Visual Studio generator stays the Windows path |
| Python 3 | 3.12 | godot-cpp's binding generator needs it at configure time |
| git | any | the two clones and `git am` |
| Godot | 4.7.2 stable, `linux.x86_64` | the editor/runtime binary is not in the repository |

## Sources that are not in this repository

Inside `port/`, both git-ignored, exactly as on Windows:

1. **Weltall** - <https://github.com/Roman215/Weltall>, tag `v1.0.3`
   (`03452af61707b574c310cad2ba057d3577d10a30`), cloned into `port/weltall/`, then the four patches:

   ```
   cd port
   git clone https://github.com/Roman215/Weltall.git weltall
   cd weltall
   git checkout -b xeno-local v1.0.3
   git am ../patches/weltall/*.patch
   ```

2. **godot-cpp** - tag `godot-4.5-stable`
   (`e83fd0904c13356ed1d4c3d09f8bb9132bdc6b77`), cloned into `port/bridge/godot-cpp/`:

   ```
   git clone --depth 1 --branch godot-4.5-stable https://github.com/godotengine/godot-cpp.git port/bridge/godot-cpp
   ```

## Building

```
cd port/bridge
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DXENO_BIN="$PWD/../game/bin"
cmake --build build -j"$(nproc)"
```

Outputs:

- `port/game/bin/libxeno_bridge.so` - the GDExtension `game/xeno.gdextension` loads on Linux.
- `port/bridge/build/session_smoke` and the other headless tools (`pack_sweep`, `sound_smoke`,
  `xeno_check`, ...), which need no Godot at all: `-DXENO_BUILD_BRIDGE=OFF` builds only those
  (`cmake --build build --target session_smoke`).

`session_smoke` opens a disc image without a window, and is the quickest check that the core runs:

```
./build/session_smoke /path/to/Games 1 60          # enter map 1, 60 frames
XENO_PACK=/path/to/pack ./build/pack_sweep /path/to/Games /path/to/pack out.csv 1 3
```

## Godot and the project

Put the official engine beside the project (or point `XENO_GODOT` at it):

```
port/tools/godot/Godot_v4.7.2-stable_linux.x86_64
"port/tools/godot/Godot_v4.7.2-stable_linux.x86_64" --headless --import --path port/game
port/mod/play.sh
```

The first import writes `game/.godot/extension_list.cfg` and can then end with a segmentation fault
(the Windows release documents the same behaviour as exit code 139); the cache is complete and the
next start loads normally. `play.sh` treats a written cache as a successful import.

## The release folder

```
XENO_ENGINE=<Godot binary> XENO_BRIDGE=port/bridge/build/libxeno_bridge.so \
XENO_CHECK=port/bridge/build/xeno_check \
python3 port/tools/make_dist_linux.py dist/XenogearsHD-linux
```

stages the Linux folder and writes `XenogearsHD-linux-x86_64.tar.gz` plus its `.sha256` beside it.
`XENO_PACK=<pack folder>` copies a player's HD pack in; the default release has none (the game runs
with the original textures, and the pack can be dropped into `pack/` later).

## Reproducible builds in a container

`docs`-free recipe used for the release (rootless podman, no host packages):

```dockerfile
FROM docker.io/library/ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake ninja-build ca-certificates git file python3 \
    && rm -rf /var/lib/apt/lists/* && useradd -o -u 1000 -m builder
USER builder
```

```sh
podman build -t xeno-builder-2404 .
podman run --rm --network=none --userns=keep-id -v "$PWD:/src:ro" -v "$PWD/out:/stage:rw" \
    xeno-builder-2404 sh -c 'cmake -G Ninja -S /src/port/bridge -B /tmp/b -DCMAKE_BUILD_TYPE=Release \
    -DXENO_BIN=/stage && cmake --build /tmp/b -j"$(nproc)"'
```

Check the result with `readelf --version-info` (the release built this way needs at most
`GLIBC_2.39`) and `nm -D` (it exports `xeno_library_init`).
## Continuous integration

`.github/workflows/build.yml` builds this port on GitHub's runners. A push or pull request builds
**Linux x86_64** (Ubuntu 24.04, GCC 13, the same ABI floor as the release) and uploads the bridge and
headless tools as an artifact. The Windows build is run by hand from **Actions → build → Run
workflow**, with `targets`:

- `linux` - Linux only (the same as a push);
- `windows` - the MSVC build only;
- `both` - the two jobs.

Both jobs clone and patch the same pinned sources and check the patched Weltall tree
(`e9ca8c6f…`) before compiling, so a workflow run never drifts from what was tested. Locally, "Linux
only" is the default build; `-DXENO_BUILD_BRIDGE=OFF` instead builds just the Godot-free headless
tools.
