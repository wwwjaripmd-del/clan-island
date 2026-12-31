# Anime Script Video (offline Android starter)

This is a small, offline Android prototype. It reads `app/src/main/assets/metadata.json`,
splits a pasted script into scenes, matches keywords to bundled background and character
vector art, and renders an anime-inspired slideshow to MP4 using Android's built-in H.264
encoder. Every metadata entry names its background and character drawable; export fails
clearly if a referenced asset is missing. It downloads no models or media and has no
third-party app dependencies.

## Build

Open this directory in Android Studio (Ladybug or newer) with JDK 17 and Android SDK 35
installed, then build/run the `app` configuration on Android 10 or later.

## Current limits

- Visuals are bundled, original vector illustrations selected by scene keywords, not
  AI-generated anime footage; there is no speech, music, or text-to-speech.
- Export is 640x360 at 8 fps. A 60-minute video means 28,800 encoded frames and can take a
  long time on a phone. Keep the app open during export.
- Video is written to Movies/AnimeScriptVideo using Android MediaStore. Required free
  storage depends on duration and encoder settings; the app checks an estimated free-space
  requirement before starting, and an hour may need around 275 MB.
- Rendering keeps one frame bitmap and a few reusable buffers in memory; the illustration
  assets are small vector resources, not a generative model.
- The APK should remain small because it bundles only the app and a tiny JSON metadata
  file. APK size is determined by the Android build and device ABI.

`metadata.json` is intentionally editable: style entries include `keywords`, `title`,
`background`, `accent`, `backgroundAsset`, and `characterAsset`. Asset names must match
Android drawable resource names; color values must be `#RRGGBB`.
