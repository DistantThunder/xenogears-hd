"""The Linux mod folder for another PC, built from the development tree by one command:

    XENO_EXPORT=<export folder> python3 port/tools/make_dist_linux.py [out folder]
                                                        (default: dist/XenogearsHD-linux)

What goes in (nothing of it into git: dist/ is ignored):
  play.sh                     the launcher (POSIX sh), from mod/
  engine/                     XENO_EXPORT (a release build: the exported executable, its .pck and the
                              extension library beside it) and xeno_check (XENO_CHECK). Without
                              XENO_EXPORT the editor binary (XENO_ENGINE) goes in and the project in game/,
                              which is a development folder, not a release.
  game/                       only for a development folder: the Godot project with bin/libxeno_bridge.so
                              (XENO_BRIDGE)
  data/                       data/sprite_alias_table.csv (the pack's pictures found by content, hashes only)
  Games/                      notes only: the player's own disc images go here
  pack/                       left out by default; XENO_PACK=<folder> copies the player's HD pack in
  saves/, states/, reports/, logs/   empty; made on the first run
  README.txt, LICENSES/       what this is, and the licences of everything inside

The archive is XenogearsHD-linux-x86_64.tar.gz beside the folder, with a .sha256 file. Nothing of the
game (disc images, memory cards, saves, states, the alias index's original texels) is ever included.

A release export is made with the release target of godot-cpp (the engine loads its .release entry):

    cmake -S port/bridge -B build -DCMAKE_BUILD_TYPE=Release -DGODOTCPP_TARGET=template_release ...
    <godot editor> --headless --path port/game --export-release "Linux" <export>/XenogearsHD.x86_64
"""
import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME_FILES = ["project.godot", "main.gd", "main.gd.uid", "main.tscn", "xeno.gdextension", "xeno.gdextension.uid"]
FORBIDDEN = {".bin", ".cue", ".iso", ".img", ".chd", ".ecm", ".pbp", ".mdf", ".mds", ".nrg", ".cdi", ".srm", ".mcr", ".mcd",
             ".state", ".sav", ".7z", ".zip", ".rar", ".bc7", ".ogv", ".mp4"}
GODOT_DEFAULT = ROOT / "tools" / "godot" / "Godot_v4.7.2-stable_linux.x86_64"


def environment_path(name: str, fallback: Path) -> Path:
    value = os.environ.get(name)
    path = Path(value) if value else fallback
    if not path.exists():
        sys.exit(f"missing {name or 'file'}: {path}")
    return path


def copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def size_of(path: Path) -> tuple:
    if path.is_file():
        return path.stat().st_size, 1
    total = files = 0
    for folder, _, names in os.walk(path):
        for name in names:
            total += os.path.getsize(os.path.join(folder, name))
            files += 1
    return total, files


def main() -> None:
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "dist" / "XenogearsHD-linux"
    if out.exists():
        # A release is staged into a fresh folder; never mirror over an old one (it may hold a player's saves).
        sys.exit(f"{out} exists: remove it first (a release is staged into an empty folder)")
    engine = environment_path("XENO_ENGINE", GODOT_DEFAULT)
    export = Path(os.environ["XENO_EXPORT"]).resolve() if os.environ.get("XENO_EXPORT") else None
    if export is not None:
        if not export.is_dir():
            sys.exit(f"no export folder at {export}")
        exported = sorted(export.glob("*.pck"))
        if len(exported) != 1 or not exported[0].with_suffix(".x86_64").exists():
            sys.exit(f"{export} must hold one exported game: <name>.pck and <name>.x86_64 beside it")
    check = environment_path("XENO_CHECK", ROOT / "bridge" / "build" / "Release" / "xeno_check"
                             if (ROOT / "bridge" / "build" / "Release" / "xeno_check").exists()
                             else ROOT / "bridge" / "build" / "xeno_check")
    pack = Path(os.environ["XENO_PACK"]).resolve() if os.environ.get("XENO_PACK") else None
    if pack is not None and not pack.is_dir():
        sys.exit(f"no HD pack at {pack}")

    for made in (out / "game" / ".godot", out / "logs", out / "saves", out / "states", out / "reports"):
        if made.exists() and any(made.iterdir()):
            sys.exit(f"{made} holds files: a release folder never ships a player's runs")

    out.mkdir(parents=True)
    text = (ROOT / "mod" / "play.sh").read_text(encoding="utf-8").replace("\r\n", "\n")
    (out / "play.sh").write_text(text, encoding="utf-8", newline="\n")
    os.chmod(out / "play.sh", 0o755)

    engine_dir = out / "engine"
    engine_dir.mkdir()
    if export is not None:
        # The exported release: executable, its pack, and the extension library the export placed beside it.
        for item in sorted(export.iterdir()):
            if item.is_file() and item.suffix in (".x86_64", ".pck", ".so"):
                copy(item, engine_dir / item.name)
                if item.suffix == ".x86_64":
                    os.chmod(engine_dir / item.name, 0o755)
        if not any(engine_dir.glob("*.so")):
            sys.exit(f"{export} holds no extension library: export with the .gdextension inside the project")
    else:
        copy(engine, engine_dir / engine.name)
        os.chmod(engine_dir / engine.name, 0o755)
        bridge = environment_path("XENO_BRIDGE", ROOT / "bridge" / "build" / "libxeno_bridge.so")
        game = out / "game"
        game.mkdir()
        for name in GAME_FILES:
            copy(ROOT / "game" / name, game / name)
        shutil.copytree(ROOT / "game" / "shaders", game / "shaders")
        copy(bridge, game / "bin" / "libxeno_bridge.so")
    copy(check, engine_dir / "xeno_check")
    os.chmod(engine_dir / "xeno_check", 0o755)

    copy(ROOT / "data" / "sprite_alias_table.csv", out / "data" / "sprite_alias_table.csv")
    (out / "Games").mkdir()
    copy(ROOT / "mod" / "Games" / "PUT DISC 1 IMAGE HERE.txt", out / "Games" / "PUT DISC 1 IMAGE HERE.txt")
    for made in ("saves", "states", "reports", "logs"):
        (out / made).mkdir()

    if pack is not None:
        shutil.copytree(pack, out / "pack", symlinks=False, copy_function=shutil.copy2)
    copy(ROOT.parent / "docs" / "RUN_LINUX.md", out / "README.txt")

    licenses = out / "LICENSES"
    licenses.mkdir()
    copy(ROOT.parent / "LICENSE", licenses / "XenogearsHD_LICENSE.txt")
    copy(ROOT / "weltall" / "LICENSE", licenses / "Weltall_LICENSE.txt")
    copy(ROOT / "bridge" / "godot-cpp" / "LICENSE.md", licenses / "godot-cpp_LICENSE.txt")
    source = (ROOT / "bridge" / "third_party" / "bc7decomp" / "bc7decomp.cpp").read_text(encoding="utf-8")
    notice = (ROOT / "bridge" / "third_party" / "bc7decomp" / "SOURCE.txt").read_text(encoding="utf-8")
    tail = source[source.rfind("/*", 0, source.index("This software is available under 2 licenses")):].strip()
    (licenses / "bc7decomp_LICENSE.txt").write_text(notice + "\n" + tail + "\n", encoding="utf-8")
    # Godot's own licence and its third-party list, from the engine binary itself.
    subprocess.run([str(engine), "--headless", "--script", str(ROOT / "tools" / "godot_licenses.gd"), "--", str(licenses)],
                   check=True, capture_output=True)

    bad = []
    for folder, _, names in os.walk(out):
        for name in names:
            path = os.path.join(folder, name)
            if Path(name).suffix.lower() in FORBIDDEN:
                with open(path, "rb") as handle:
                    if handle.read(4) == b"XALI":
                        continue
                bad.append(path)
    if bad:
        sys.exit("disc images, saves, states or pack files in the folder: " + ", ".join(bad[:10]))

    archive = out.parent / (out.name + "-x86_64.tar.gz")
    if archive.exists():
        archive.unlink()
    with tarfile.open(archive, "w:gz") as tar:
        for path in sorted(out.rglob("*")):
            tar.add(path, arcname=str(Path(out.name) / path.relative_to(out)), recursive=False)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (archive.with_name(archive.name + ".sha256")).write_text(f"{digest}  {archive.name}\n", encoding="utf-8")

    total = 0
    print(out)
    for entry in sorted(out.iterdir(), key=lambda p: (p.is_file(), p.name)):
        size, files = size_of(entry)
        total += size
        print(f"  {entry.name}{'' if entry.is_file() else '/'}  {size:,} bytes" + ("" if entry.is_file() else f", {files} files"))
    print(f"total {total / 2**20:.1f} MiB; archive {archive} ({archive.stat().st_size / 2**20:.1f} MiB), sha256 {digest}")


if __name__ == "__main__":
    main()