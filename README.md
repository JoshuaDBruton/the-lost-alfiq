# The Lost Alfiq

## Credits

Thank you to [Tamriel Rebuilt](https://www.tamriel-rebuilt.org/) and the contributors to `Tamriel_Data` for the original Alfiq model and animations. We adapt those assets for a playable Alfiq in OpenMW. `Tamriel_Data` is a shared asset library for Tamriel Rebuilt and [Project Tamriel](https://www.project-tamriel.com/).

The Lost Alfiq builds on the existing Dra'Vashai questline from Denis418's [Tamriel Rebuilt Introduction Quest: Help a Khajiit reach the City of Good People](https://www.nexusmods.com/morrowind/mods/50445).

## Play on Linux

Use OpenMW 0.51.0, Python 3 and Bash. For the graphical launcher, install Zenity and xdg-utils.

Configure your regular OpenMW installation with Morrowind, Tribunal, Bloodmoon, Patch for Purists, Tamriel_Data, Tamriel Rebuilt and `TR_Dra-Vashai-V3.esp`. See [play.sh](play.sh) for the exact content filenames. The launcher reads absolute `data=` paths from your `openmw.cfg` and needs loose Tamriel_Data meshes and animations. These dependencies are not included.

Clone or extract the project into a writable directory. From that directory:

```sh
chmod +x launcher.sh play.sh
./launcher.sh
```

Choose **New** to start aboard the ship or **Load** to resume. Without Zenity, use `./play.sh` or `./play.sh menu`. **Report** opens the walkthrough and development notes, including spoilers.

The launcher creates a separate profile here. Saves live in `profile/data/openmw/saves/`. Back them up before removing this directory. Keep `TheLostAlfiqStart.esp` out of your normal load order: it replaces the player record.

## Development

The plugins are included. To rebuild them, run `python3 build.py "/path/to/Data Files/Morrowind.esm"`. The launcher builds the rig in a temporary directory from your installed assets each time you play.
