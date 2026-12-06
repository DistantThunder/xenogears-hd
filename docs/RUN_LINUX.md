# Xenogears HD on Linux

This is the native Linux build of the port: the same Godot shell, the same bridge and the same
patched Weltall core as the Windows release, compiled for 64-bit Linux (x86_64) with Vulkan.

You need:

- a 64-bit Linux distribution with a working Vulkan driver (AMD, NVIDIA or Intel; Mesa 23+ or the
  vendor driver), and
- an image of your own Xenogears disc 1 (BIN + CUE, or CHD). Put it in `Games/`. Disc 2 goes there
  too, now or once the game asks for it. No game data is included, ever.

## Start

1. Unpack the archive anywhere **you can write to** (the game keeps its save states, reports and
   import cache in the same folder — not in `/opt` or `/usr`).
2. Put your disc image into `Games/`.
3. Run `./play.sh` from a terminal (or make a desktop shortcut to it).

This is an exported release build: it starts straight away, with no import step and no debug engine.
(A development tree staged with the script instead runs Godot's editor binary over `game/` and imports
it once; on that first import the engine can end with a fault after writing its cache — the same quirk
the Windows release documents as exit code 139 — and `play.sh` recovers from it.)

Command line: `./play.sh ui=en` (or `ui=ru`) chooses the mod's own language for that run. Everything
after the script's name is passed to the game: `map=4`, `boot=1`, `hd=0` (no HD pack), `log=1`,
`quit_after=20`, `shot=<file>.png`, `script=<frames:buttons,...>`, and the rest listed at the top of
`game/main.gd`. `XENO_GODOT=<file>` picks another Godot 4.7.2 binary; `XENO_GODOT_ARGS` adds Godot
arguments (for example `--rendering-driver opengl3`).

## The HD pack (optional)

The game runs without it, with the original PlayStation textures. To use it, put the **contents** of
the pack into the `pack/` folder (the `.bc7` files and `prefetch.journal` directly inside `pack/`, not
`pack/pack/`). `play.sh` passes `pack=pack`; the game finds the pictures by name and by content, as on
Windows. The pack is not included: it is published separately by the mod's author.

## Keys

| Key | What it does |
|---|---|
| Arrows | move |
| X / Z / A / S | cross / circle / square / triangle |
| Enter / Backspace | Start / Select |
| Q, W / E, R | L1, R1 / L2, R2 |
| Tab (hold) | the game runs 4 times faster |
| F1 | cheat panel |
| F2 | light and shadows on / off |
| F3 | HD textures: all / scenery only / off |
| F4 | win the current battle |
| F5 / F9 | quick save / quick load |
| F6 | frame report (screenshot, frame data and state in `reports/`) |
| F7 | dark places brighter: off / weak / stronger |
| F8 | battle flashes: as in the game / weak / off |
| F11 | full screen / window |

A gamepad works: A / B / X / Y are cross / circle / square / triangle, LB / RB are L1 / R1, the
triggers are L2 / R2, Start / Back are Start / Select.

## Files this folder keeps

| Folder | What |
|---|---|
| `Games/` | your disc images (never shipped) |
| `pack/` | the HD texture pack (optional, never shipped) |
| `saves/` | the game's own saves (the File screen, Continue) |
| `states/` | F5 quick-save states |
| `reports/` | F6 frame reports |
| `logs/` | `godot.log` (the game); in a development folder also `import.log` |
| `engine/` | `XenogearsHD.x86_64` (release engine), `XenogearsHD.pck`, `libxeno_bridge.so`, `xeno_check` |

The mod's own lines (the F1 panel, notes, the title) are English or Russian: `ui=en` / `ui=ru` on the
command line, the F1 panel's Language button, or else chosen from your disc and your desktop's locale.

## If the game does not start

- `play.sh` prints the reason and the end of `logs/godot.log`. A window that says the game could not
  start means the disc was not recognised; putting the image into `Games/` and starting again is
  usually enough.
- "no Godot 4.7.2 binary found": the `engine/` folder must keep `Godot_v4.7.2-stable_linux.x86_64`,
  or set `XENO_GODOT` to a Godot 4.7.2 binary.
- No picture / a crash at startup on a Vulkan driver: check `vulkaninfo` (package `vulkan-tools`)
  and your driver; try `XENO_GODOT_ARGS=--rendering-driver opengl3 ./play.sh` to tell a graphics
  problem from anything else. The official renderer here is Forward+ on Vulkan.
- The game remembers F1/F3/F7/F8 choices in Godot's user data directory
  (`$XDG_DATA_HOME/godot/app_userdata/Xeno Port/settings.cfg`, usually `~/.local/share/...`).

## Building it yourself

See `docs/BUILD_LINUX.md` in the repository: the bridge is built with CMake against Weltall v1.0.3
(with `port/patches/weltall/`) and godot-cpp 4.5; `port/tools/make_dist_linux.py` assembles this folder.

---

## По-русски, коротко

Это Linux-сборка мода: тот же движок Godot, мост и ядро Weltall, собранные для 64-битного Linux с
Vulkan. Нужен свой образ диска Xenogears (BIN + CUE или CHD) в папке `Games/` и рабочий драйвер
Vulkan. Запуск: `./play.sh`. Папка должна быть доступна для записи (в ней игра хранит сохранения,
состояния F5 и отчёты F6). HD-пак не входит: положите его содержимое (файлы `.bc7` и
`prefetch.journal`) прямо в папку `pack/`. Язык собственных строк мода: `./play.sh ui=ru`.