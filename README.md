# Clan Island

A small offline Android village-building prototype using Java, XML and HTML Canvas.

## Optional building artwork

The game can load these optional images and falls back to emoji if they are absent:

- `assets/buildings/townhall.webp`
- `assets/buildings/goldmine.webp`
- `assets/buildings/archertower.webp`
- `assets/buildings/barracks.webp`

To use images you have permission to use, copy the contents of the source `public/assets/` directory into this project's `app/src/main/assets/assets/` directory. For example, the final path for the Town Hall image should be `app/src/main/assets/assets/buildings/townhall.webp`.

This simple Canvas game does not automatically use every file in the source assets tree. Native atlases, catalog JSON, animations, audio and unrelated images need their own game-code integration. The game works without external assets and displays emoji fallbacks.

## Open in AIDE

1. Clone or download this repository.
2. Open the project folder in AIDE.
3. Let Gradle sync the project.
4. Tap Run to build and install.

The game runs locally from `app/src/main/assets/index.html` and saves progress on-device.
