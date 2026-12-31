# Anime Script Video (offline Android starter)

This is a small, offline Android prototype. It reads `app/src/main/assets/metadata.json`,
splits a pasted script into scenes, matches scene keywords to the bundled metadata, and
renders an original, simple anime-inspired slideshow to MP4 using Android's built-in H.264
encoder. It downloads no models or media. The project has no third-party app dependencies.

## Build

Open this directory in Android Studio (Ladybug or newer) with JDK 17 and Android SDK 35
installed, then build/run the `app` configuration on Android 10 or later.

## Current limits

- Visuals are lightweight procedural illustrations and captions, not generated anime
  footage; there is no speech, music, or text-to-speech.
- Export is 640x360 at 8 fps. A 60-minute video means 28,800 encoded frames and can take a
  long time on a phone. Keep the app open during export.
- Video is written to Movies/AnimeScriptVideo using Android MediaStore. Required free
  storage depends on duration and encoder settings; the app checks an estimated free-space
  requirement before starting, and an hour may need around 275 MB.
- Rendering keeps one frame bitmap and a few reusable buffers in memory; it does not load a
  generative model or a large asset pack.
- The APK should remain small because it bundles only the app and a tiny JSON metadata
  file. APK size is determined by the Android build and device ABI.

`metadata.json` is intentionally editable: add style entries with `keywords`, `title`,
`background`, and `accent`. Color values must be `#RRGGBB`.
