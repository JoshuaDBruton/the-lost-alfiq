#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
source_cfg="${XDG_CONFIG_HOME:-$HOME/.config}/openmw/openmw.cfg"
export XDG_CONFIG_HOME="$PWD/profile/config"
export XDG_DATA_HOME="$PWD/profile/data"
export XDG_CACHE_HOME="$PWD/profile/cache"
cfg="$XDG_CONFIG_HOME/openmw"
mkdir -p "$cfg" "$XDG_DATA_HOME/openmw/data" "$XDG_CACHE_HOME"
rig=$(mktemp -d "$XDG_CACHE_HOME/miri.XXXXXXXX")
trap 'rm -rf -- "$rig"' EXIT
python3 rig.py "$source_cfg" "$rig" "$cfg/settings.cfg"
# Use the installed resource paths but only the masters and scripts this story needs.
{
    grep -E '^(fallback(-archive)?=|data=|encoding=)' "$source_cfg"
    echo "data=\"$PWD\""
    echo "data=\"$PWD/start\""
    echo "data=\"$rig\""
    for file in Morrowind.esm Tribunal.esm Bloodmoon.esm 'Patch for Purists.esm' \
        Tamriel_Data.esm TR_Mainland.esm TR_Dra-Vashai-V3.esp Alfiq.esp TheLostAlfiqStart.esp Tamriel_Data.omwscripts \
        tamrielrebuilt.omwscripts Alfiq.omwscripts; do
        echo "content=$file"
    done
} > "$cfg/openmw.cfg"
if [[ ${1:-} == menu ]]; then
    shift
    openmw --user-data "$XDG_DATA_HOME/openmw" "$@"
else
    openmw --user-data "$XDG_DATA_HOME/openmw" --skip-menu --start "Seyda Neen" "$@"
fi
