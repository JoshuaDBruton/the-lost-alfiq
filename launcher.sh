#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
choice=$(zenity --list --title='The Lost Alfiq' --width=440 --height=310 \
    --text="Miri's journey home" \
    --column='Adventure' --column='Destination' --ok-label='Open' \
    New 'Begin aboard the ship in Seyda Neen' \
    Load 'Open The Lost Alfiq save menu' \
    Report 'Story, dialogue and testing notes') || exit 0
case "$choice" in
    New) exec ./play.sh ;;
    Load) exec ./play.sh menu ;;
    Report) python3 report.py; exec xdg-open "$PWD/alfiq_report.html" ;;
esac
