#!/bin/sh
# Xenogears HD: the game in a Godot shell over WeltallCore, with an HD texture pack and an HD opening movie.
# Run ./play.sh from a terminal (or from a desktop launcher). The disc image is not included: put yours into
# the Games folder (see README.txt). Disc 2 goes there too, now or once the story asks for it; the game finds
# it there by itself, even while it runs.
#
# Our own line (its F1 panel, notes, title): ui=ru or ui=en after the command (./play.sh ui=en); else Russian
# with the Russian disc or a Russian desktop, English otherwise (in the game the F1 panel's Language button
# chooses too, and the game remembers it).
#
# Environment (all optional):
#   XENO_GODOT=<file>    the Godot 4.7.2 binary (default: engine/Godot_v4.7.2-stable_linux.x86_64)
#   XENO_GODOT_ARGS=...  extra Godot arguments, before "--"; e.g. "--verbose" or "--rendering-driver opengl3"
#
# The project is imported once (headless) on the first run and its cache kept under game/.godot; later runs
# start straight away. A stale cache from another engine build is rebuilt by removing game/.godot.
set -u

# The game folder is this script's own folder, whatever the caller's working directory is.
self=$0
case $self in
	*/*) ;;
	*) self=$(command -v -- "$self" 2>/dev/null) || { echo "play.sh: cannot find itself in PATH" >&2; exit 1; } ;;
esac
self=$(readlink -f -- "$self" 2>/dev/null || printf '%s' "$self")
ROOT=$(cd -- "$(dirname -- "$self")" && pwd -P) || exit 1
cd -- "$ROOT" || exit 1

ENGINE=$ROOT/engine
# A release is an exported build: the engine binary, its pack beside it, and the extension library beside
# those. A development tree has the project in game/ and the Godot editor binary in engine/ instead.
PCK=
for candidate in "$ENGINE"/*.pck; do
	[ -f "$candidate" ] && PCK=$candidate
done
exe=""
if [ -n "$PCK" ]; then
	exe=${PCK%.pck}
	# The exported executable is the pack's name without .pck (Godot finds the pack by itself).
	[ -x "$exe" ] || exe=$ENGINE/XenogearsHD.x86_64
else
	exe=$ENGINE/Godot_v4.7.2-stable_linux.x86_64
fi
GODOT=${XENO_GODOT:-$exe}
if [ ! -x "$GODOT" ]; then
	# A development tree can use the distro's godot; a release always carries its own engine.
	GODOT=$(command -v -- godot4 2>/dev/null || command -v -- godot 2>/dev/null || true)
fi
if [ -z "$GODOT" ] || [ ! -x "$GODOT" ]; then
	echo "play.sh: no Godot 4.7.2 binary found (expected $exe)." >&2
	echo "         Set XENO_GODOT=<file> or unpack the engine into $ENGINE/." >&2
	exit 1
fi

mkdir -p -- "$ROOT/logs" "$ROOT/saves" "$ROOT/states" "$ROOT/reports" || exit 1

# The disc images in Games, found by their content (a shell cannot look inside a disc image): 0 Russian,
# 1 English, 2 nothing to play, which stops the launch as the Windows batch does.
if [ -x "$ROOT/engine/xeno_check" ]; then
	"$ROOT/engine/xeno_check" check "$ROOT" "$@"
	CHECK=$?
	if [ "$CHECK" -ge 2 ]; then
		exit "$CHECK"
	fi
fi

if [ -z "$PCK" ]; then
	# A development tree only: the project is imported once (headless, no window). The engine's very first
	# import can end with a fault after writing the cache (the Windows release documents the same as exit
	# code 139); the cache it wrote is complete, and one clean import settles it.
	if [ ! -f "$ROOT/game/.godot/extension_list.cfg" ]; then
		echo "Xenogears HD: first run, importing the project (one moment)..."
		"$GODOT" --headless --import --path "$ROOT/game" >"$ROOT/logs/import.log" 2>&1
		IMPORT=$?
		if [ "$IMPORT" -ne 0 ] && [ -f "$ROOT/game/.godot/extension_list.cfg" ]; then
			echo "play.sh: the first import ended with code $IMPORT after writing its cache; finishing it..."
			"$GODOT" --headless --import --path "$ROOT/game" >>"$ROOT/logs/import.log" 2>&1 || true
		fi
		if [ ! -f "$ROOT/game/.godot/extension_list.cfg" ]; then
			echo "play.sh: the project's import failed; see $ROOT/logs/import.log" >&2
			tail -n 20 -- "$ROOT/logs/import.log" >&2
			exit 1
		fi
	fi
fi

# An exported build runs itself; a development tree runs the project folder. Both take the same arguments.
# shellcheck disable=SC2086 # XENO_GODOT_ARGS is deliberately word-split, as a list of arguments.
if [ -n "$PCK" ]; then
	"$GODOT" --log-file "$ROOT/logs/godot.log" ${XENO_GODOT_ARGS:-} -- \
		"root=$ROOT" games=Games lang=auto pack=pack \
		alias_table=data/sprite_alias_table.csv alias_index=data/sprite_alias_index.bin \
		movies=movies saves=saves states=states reports=reports boot=1 "$@"
else
	"$GODOT" --path "$ROOT/game" --log-file "$ROOT/logs/godot.log" ${XENO_GODOT_ARGS:-} -- \
		"root=$ROOT" games=Games lang=auto pack=pack \
		alias_table=data/sprite_alias_table.csv alias_index=data/sprite_alias_index.bin \
		movies=movies saves=saves states=states reports=reports boot=1 "$@"
fi
CODE=$?
# 0: the player closed the game; 2: it could not start and its window said why.
if [ "$CODE" -eq 0 ] || [ "$CODE" -eq 2 ]; then
	exit "$CODE"
fi
echo "play.sh: the game ended with code $CODE; the end of $ROOT/logs/godot.log:" >&2
tail -n 20 -- "$ROOT/logs/godot.log" >&2
exit "$CODE"