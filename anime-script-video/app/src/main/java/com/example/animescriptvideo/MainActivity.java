package com.example.animescriptvideo;

import android.app.Activity;
import android.content.ContentValues;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaCodecList;
import android.media.MediaFormat;
import android.media.MediaMuxer;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int WIDTH = 640;
    private static final int HEIGHT = 360;
    private static final int FPS = 8;
    private static final int MAX_MINUTES = 60;

    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private EditText scriptInput;
    private EditText minutesInput;
    private Button exportButton;
    private TextView statusView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        buildUi();
    }

    private void buildUi() {
        int pad = dp(18);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(pad, pad, pad, pad);

        TextView heading = new TextView(this);
        heading.setText("Offline Anime Script Video");
        heading.setTextSize(23);
        content.addView(heading);

        TextView instructions = new TextView(this);
        instructions.setText("Paste a script. Separate scenes with a blank line. "
                + "metadata.json selects bundled background and character art by keyword.");
        instructions.setPadding(0, dp(8), 0, dp(10));
        content.addView(instructions);

        scriptInput = new EditText(this);
        scriptInput.setGravity(android.view.Gravity.TOP | android.view.Gravity.START);
        scriptInput.setHint("Scene 1: A student meets a new friend at school...");
        scriptInput.setMinLines(7);
        scriptInput.setMaxLines(12);
        scriptInput.setInputType(android.text.InputType.TYPE_CLASS_TEXT
                | android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE
                | android.text.InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        content.addView(scriptInput, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(190)));

        TextView durationLabel = new TextView(this);
        durationLabel.setText("Video duration (minutes, max 60)");
        durationLabel.setPadding(0, dp(12), 0, 0);
        content.addView(durationLabel);

        minutesInput = new EditText(this);
        minutesInput.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);
        minutesInput.setText("1");
        content.addView(minutesInput);

        exportButton = new Button(this);
        exportButton.setText("Generate offline MP4");
        exportButton.setOnClickListener(v -> beginExport());
        content.addView(exportButton);

        statusView = new TextView(this);
        statusView.setText("No internet or model download required.");
        statusView.setPadding(0, dp(10), 0, 0);
        content.addView(statusView);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(content);
        setContentView(scroll);
    }

    private void beginExport() {
        String script = scriptInput.getText().toString().trim();
        if (script.isEmpty()) {
            setStatus("Enter a script first.");
            return;
        }
        if (script.length() > 100_000) {
            setStatus("Script is too long. Keep it under 100,000 characters.");
            return;
        }

        int minutes;
        try {
            minutes = Integer.parseInt(minutesInput.getText().toString().trim());
        } catch (NumberFormatException e) {
            setStatus("Duration must be between 1 and 60 minutes.");
            return;
        }
        if (minutes < 1 || minutes > MAX_MINUTES) {
            setStatus("Duration must be between 1 and 60 minutes.");
            return;
        }

        final List<SceneStyle> styles;
        try {
            styles = loadStyles();
        } catch (Exception e) {
            setStatus("metadata.json could not be read: " + e.getMessage());
            return;
        }

        List<Scene> scenes = makeScenes(script, styles);
        int durationSeconds = minutes * 60;
        long estimatedBytes = durationSeconds * 500_000L / 8 + 50L * 1024 * 1024;
        java.io.File storageProbe = getExternalFilesDir(null);
        if (storageProbe == null) {
            recycleStyleAssets(styles);
            setStatus("External storage is unavailable.");
            return;
        }
        long availableBytes = new android.os.StatFs(storageProbe.getPath())
                .getAvailableBytes();
        if (availableBytes < estimatedBytes) {
            recycleStyleAssets(styles);
            setStatus(String.format(Locale.US, "Not enough free storage. Need about %d MB.",
                    estimatedBytes / (1024 * 1024)));
            return;
        }
        exportButton.setEnabled(false);
        setStatus(String.format(Locale.US,
                "Preparing %d scene(s), %d frames (~%d MB). Long exports may take a while.",
                scenes.size(), durationSeconds * FPS, estimatedBytes / (1024 * 1024)));
        worker.execute(() -> {
            try {
                renderVideo(scenes, durationSeconds);
                mainHandler.post(() -> {
                    exportButton.setEnabled(true);
                    setStatus("Video saved in Movies/AnimeScriptVideo.");
                });
            } catch (Exception e) {
                mainHandler.post(() -> {
                    exportButton.setEnabled(true);
                    setStatus("Export failed: " + e.getMessage());
                });
            } finally {
                recycleStyleAssets(styles);
            }
        });
    }

    private List<SceneStyle> loadStyles() throws Exception {
        byte[] bytes;
        try (java.io.InputStream input = getAssets().open("metadata.json")) {
            java.io.ByteArrayOutputStream output = new java.io.ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            int count;
            while ((count = input.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
            bytes = output.toByteArray();
        }
        JSONObject root = new JSONObject(new String(bytes, StandardCharsets.UTF_8));
        if (root.optInt("version", -1) != 1) {
            throw new IllegalArgumentException("unsupported metadata version");
        }
        JSONArray entries = root.getJSONArray("styles");
        List<SceneStyle> styles = new ArrayList<>();
        Set<String> referencedAssets = new HashSet<>();
        try {
            for (int i = 0; i < entries.length(); i++) {
                JSONObject item = entries.getJSONObject(i);
                JSONArray words = item.getJSONArray("keywords");
                List<String> keywords = new ArrayList<>();
                for (int j = 0; j < words.length(); j++) {
                    String keyword = words.getString(j).trim().toLowerCase(Locale.ROOT);
                    if (!keyword.isEmpty()) keywords.add(keyword);
                }
                String title = item.getString("title");
                if (keywords.isEmpty() || title.trim().isEmpty()) {
                    throw new IllegalArgumentException("each style needs keywords and a title");
                }
                int background = parseColor(item.getString("background"));
                int accent = parseColor(item.getString("accent"));
                String backgroundPath = item.getString("backgroundAsset");
                String characterPath = item.getString("characterAsset");
                Bitmap backgroundAsset = loadBitmapAsset(backgroundPath, WIDTH, HEIGHT);
                Bitmap characterAsset;
                try {
                    characterAsset = loadBitmapAsset(characterPath, 180, 220);
                } catch (Exception e) {
                    backgroundAsset.recycle();
                    throw e;
                }
                styles.add(new SceneStyle(keywords, title, background, accent,
                        backgroundAsset, characterAsset, new Rect(250, 67, 390, 287)));
                referencedAssets.add(backgroundPath);
                referencedAssets.add(characterPath);
            }
            if (styles.isEmpty()) throw new IllegalArgumentException("styles is empty");
            String[] bundledAssets = getAssets().list("visuals");
            if (bundledAssets == null) throw new IOException("visuals asset folder is missing");
            for (String fileName : bundledAssets) {
                String path = "visuals/" + fileName;
                if (!referencedAssets.contains(path)) {
                    throw new IllegalArgumentException(
                            "visual asset is not listed in metadata.json: " + path);
                }
            }
        } catch (Exception e) {
            recycleStyleAssets(styles);
            throw e;
        }
        return styles;
    }

    private Bitmap loadBitmapAsset(String path, int expectedWidth, int expectedHeight) throws IOException {
        if (!path.matches("visuals/[a-z][a-z0-9_]*\\.png")) {
            throw new IllegalArgumentException("invalid visual asset path: " + path);
        }
        Bitmap bitmap;
        try (InputStream input = getAssets().open(path)) {
            bitmap = BitmapFactory.decodeStream(input);
        }
        if (bitmap == null) throw new IOException("could not decode visual asset: " + path);
        if (bitmap.getWidth() != expectedWidth || bitmap.getHeight() != expectedHeight) {
            bitmap.recycle();
            throw new IOException("wrong dimensions for visual asset: " + path);
        }
        return bitmap;
    }

    private static void recycleStyleAssets(List<SceneStyle> styles) {
        for (SceneStyle style : styles) {
            if (!style.backgroundAsset.isRecycled()) style.backgroundAsset.recycle();
            if (!style.characterAsset.isRecycled()) style.characterAsset.recycle();
        }
    }

    private static int parseColor(String value) {
        if (value == null || !value.matches("#[0-9a-fA-F]{6}")) {
            throw new IllegalArgumentException("colors must use #RRGGBB");
        }
        return Color.parseColor(value);
    }

    private List<Scene> makeScenes(String script, List<SceneStyle> styles) {
        String[] blocks = script.split("(?:\\r?\\n\\s*\\r?\\n)+");
        List<Scene> scenes = new ArrayList<>();
        for (String block : blocks) {
            String text = block.trim();
            if (text.isEmpty()) continue;
            String normalized = text.toLowerCase(Locale.ROOT);
            SceneStyle selected = styles.get(0);
            int bestScore = 0;
            for (SceneStyle style : styles) {
                int score = 0;
                for (String keyword : style.keywords) {
                    if (normalized.contains(keyword)) score++;
                }
                if (score > bestScore) {
                    bestScore = score;
                    selected = style;
                }
            }
            scenes.add(new Scene(text, selected));
            if (scenes.size() == 100) break;
        }
        return scenes;
    }

    private Uri renderVideo(List<Scene> scenes, int durationSeconds) throws Exception {
        int frameCount = Math.multiplyExact(durationSeconds, FPS);
        String codecName;
        int colorFormat;
        MediaCodecInfo selected = null;
        int selectedColor = -1;
        for (MediaCodecInfo info : new MediaCodecList(MediaCodecList.REGULAR_CODECS).getCodecInfos()) {
            if (!info.isEncoder()) continue;
            boolean supportsAvc = false;
            for (String type : info.getSupportedTypes()) {
                if (MediaFormat.MIMETYPE_VIDEO_AVC.equalsIgnoreCase(type)) supportsAvc = true;
            }
            if (!supportsAvc) continue;
            for (int format : info.getCapabilitiesForType(MediaFormat.MIMETYPE_VIDEO_AVC).colorFormats) {
                if (format == MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420SemiPlanar
                        || format == MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Planar) {
                    selected = info;
                    selectedColor = format;
                    break;
                }
            }
            if (selected != null) break;
        }
        if (selected == null) throw new IOException("no compatible H.264 YUV420 encoder found");
        codecName = selected.getName();
        colorFormat = selectedColor;

        ContentValues values = new ContentValues();
        values.put(MediaStore.Video.Media.DISPLAY_NAME,
                "anime_script_" + System.currentTimeMillis() + ".mp4");
        values.put(MediaStore.Video.Media.MIME_TYPE, "video/mp4");
        values.put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/AnimeScriptVideo");
        Uri outputUri = getContentResolver().insert(
                MediaStore.Video.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), values);
        if (outputUri == null) throw new IOException("could not create output video");

        boolean success = false;
        try (android.os.ParcelFileDescriptor descriptor =
                     getContentResolver().openFileDescriptor(outputUri, "rw")) {
            if (descriptor == null) throw new IOException("could not open output video");
            encode(codecName, colorFormat, descriptor, scenes, frameCount);
            success = true;
            return outputUri;
        } finally {
            if (!success) getContentResolver().delete(outputUri, null, null);
        }
    }

    private void encode(String codecName, int colorFormat,
                        android.os.ParcelFileDescriptor descriptor,
                        List<Scene> scenes, int frameCount) throws Exception {
        MediaCodec codec = MediaCodec.createByCodecName(codecName);
        MediaMuxer muxer = null;
        Bitmap bitmap = Bitmap.createBitmap(WIDTH, HEIGHT, Bitmap.Config.ARGB_8888);
        int[] pixels = new int[WIDTH * HEIGHT];
        byte[] yuv = new byte[WIDTH * HEIGHT * 3 / 2];
        boolean codecStarted = false;
        EncoderState state = new EncoderState();
        try {
            MediaFormat format = MediaFormat.createVideoFormat(MediaFormat.MIMETYPE_VIDEO_AVC, WIDTH, HEIGHT);
            format.setInteger(MediaFormat.KEY_COLOR_FORMAT, colorFormat);
            format.setInteger(MediaFormat.KEY_BIT_RATE, 500_000);
            format.setInteger(MediaFormat.KEY_FRAME_RATE, FPS);
            format.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL, 2);
            codec.configure(format, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            codec.start();
            codecStarted = true;
            muxer = new MediaMuxer(descriptor.getFileDescriptor(), MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            for (int frame = 0; frame < frameCount; frame++) {
                int inputIndex = codec.dequeueInputBuffer(10_000);
                if (inputIndex < 0) throw new IOException("encoder input timed out");
                drawFrame(bitmap, scenes.get(Math.min(scenes.size() - 1,
                        (int) ((long) frame * scenes.size() / frameCount))), frame);
                bitmap.getPixels(pixels, 0, WIDTH, 0, 0, WIDTH, HEIGHT);
                convertToYuv420(pixels, yuv, colorFormat);
                ByteBuffer input = codec.getInputBuffer(inputIndex);
                if (input == null || input.capacity() < yuv.length) {
                    throw new IOException("encoder input buffer is too small");
                }
                input.clear();
                input.put(yuv);
                long presentationTimeUs = frame * 1_000_000L / FPS;
                codec.queueInputBuffer(inputIndex, 0, yuv.length, presentationTimeUs, 0);
                drainEncoder(codec, muxer, info, false, state);
                if (frame % (FPS * 5) == 0) {
                    int progress = (int) ((long) frame * 100 / frameCount);
                    mainHandler.post(() -> setStatus("Rendering video... " + progress + "%"));
                }
            }

            int inputIndex = codec.dequeueInputBuffer(10_000);
            if (inputIndex < 0) throw new IOException("encoder did not accept end-of-stream");
            codec.queueInputBuffer(inputIndex, 0, 0,
                    frameCount * 1_000_000L / FPS, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
            drainEncoder(codec, muxer, info, true, state);
        } finally {
            bitmap.recycle();
            if (codecStarted) codec.stop();
            codec.release();
            if (muxer != null) {
                if (state.muxerStarted) muxer.stop();
                muxer.release();
            }
        }
    }

    private void drainEncoder(MediaCodec codec, MediaMuxer muxer,
                              MediaCodec.BufferInfo info, boolean endOfStream,
                              EncoderState state) throws IOException {
        boolean done = false;
        while (!done) {
            int outputIndex = codec.dequeueOutputBuffer(info, endOfStream ? 10_000 : 0);
            if (outputIndex == MediaCodec.INFO_TRY_AGAIN_LATER) {
                if (!endOfStream) return;
            } else if (outputIndex == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                if (state.muxerStarted) throw new IOException("encoder changed format twice");
                state.trackIndex = muxer.addTrack(codec.getOutputFormat());
                muxer.start();
                state.muxerStarted = true;
            } else if (outputIndex >= 0) {
                ByteBuffer output = codec.getOutputBuffer(outputIndex);
                if (output == null) throw new IOException("encoder returned an empty output buffer");
                if (info.size > 0) {
                    if (!state.muxerStarted) throw new IOException("encoder produced data before its format");
                    output.position(info.offset);
                    output.limit(info.offset + info.size);
                    muxer.writeSampleData(state.trackIndex, output, info);
                }
                boolean eos = (info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0;
                codec.releaseOutputBuffer(outputIndex, false);
                if (eos) done = true;
            }
        }
    }

    private void drawFrame(Bitmap bitmap, Scene scene, int frame) {
        Canvas canvas = new Canvas(bitmap);
        canvas.drawColor(scene.style.background);
        Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        canvas.drawBitmap(scene.style.backgroundAsset, 0, 0, null);

        paint.setColor(Color.WHITE);
        paint.setAlpha(70);
        for (int i = 0; i < 22; i++) {
            float x = (i * 97 + frame * (i % 3 + 1)) % WIDTH;
            float y = (i * 53 + 20) % 180;
            canvas.drawCircle(x, y, i % 3 == 0 ? 2.5f : 1.4f, paint);
        }

        float bob = (float) Math.sin(frame * Math.PI * 2 / FPS) * 2;
        scene.style.characterBounds.offsetTo(250, (int) (67 + bob));
        canvas.drawBitmap(scene.style.characterAsset, null, scene.style.characterBounds, null);

        paint.setColor(Color.rgb(20, 20, 32));
        paint.setAlpha(190);
        canvas.drawRect(0, 270, WIDTH, HEIGHT, paint);
        paint.setColor(scene.style.accent);
        paint.setAlpha(255);
        canvas.drawRect(30, 277, 84, 281, paint);
        paint.setColor(Color.WHITE);
        paint.setAlpha(255);
        paint.setTextSize(24);
        paint.setFakeBoldText(true);
        canvas.drawText(scene.style.title, 30, 295, paint);
        paint.setTextSize(17);
        paint.setFakeBoldText(false);
        drawWrappedText(canvas, paint, scene.text, 30, 322, WIDTH - 60, 22, 2);
    }

    private void drawWrappedText(Canvas canvas, Paint paint, String text,
                                 float x, float y, float maxWidth,
                                 float lineHeight, int maxLines) {
        String[] words = text.replace('\n', ' ').split("\\s+");
        String line = "";
        int lines = 0;
        for (String word : words) {
            String candidate = line.isEmpty() ? word : line + " " + word;
            if (paint.measureText(candidate) > maxWidth && !line.isEmpty()) {
                canvas.drawText(line, x, y + lines * lineHeight, paint);
                line = word;
                lines++;
                if (lines >= maxLines) break;
            } else {
                line = candidate;
            }
        }
        if (lines < maxLines && !line.isEmpty()) {
            canvas.drawText(line, x, y + lines * lineHeight, paint);
        }
    }

    private static void convertToYuv420(int[] argb, byte[] output, int colorFormat) {
        int frameSize = WIDTH * HEIGHT;
        int yIndex = 0;
        int uIndex = frameSize;
        int vIndex = frameSize + frameSize / 4;
        int uvIndex = frameSize;
        boolean semiPlanar = colorFormat
                == MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420SemiPlanar;
        for (int row = 0; row < HEIGHT; row++) {
            for (int col = 0; col < WIDTH; col++) {
                int color = argb[row * WIDTH + col];
                int red = Color.red(color);
                int green = Color.green(color);
                int blue = Color.blue(color);
                int y = ((66 * red + 129 * green + 25 * blue + 128) >> 8) + 16;
                int u = ((-38 * red - 74 * green + 112 * blue + 128) >> 8) + 128;
                int v = ((112 * red - 94 * green - 18 * blue + 128) >> 8) + 128;
                output[yIndex++] = (byte) clamp(y);
                if ((row & 1) == 0 && (col & 1) == 0) {
                    if (semiPlanar) {
                        output[uvIndex++] = (byte) clamp(u);
                        output[uvIndex++] = (byte) clamp(v);
                    } else {
                        output[uIndex++] = (byte) clamp(u);
                        output[vIndex++] = (byte) clamp(v);
                    }
                }
            }
        }
    }

    private static int clamp(int value) {
        return Math.max(0, Math.min(255, value));
    }

    private void setStatus(String message) {
        statusView.setText(message);
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    @Override
    protected void onDestroy() {
        worker.shutdownNow();
        super.onDestroy();
    }

    private static final class SceneStyle {
        final List<String> keywords;
        final String title;
        final int background;
        final int accent;
        final Bitmap backgroundAsset;
        final Bitmap characterAsset;
        final Rect characterBounds;

        SceneStyle(List<String> keywords, String title, int background, int accent,
                   Bitmap backgroundAsset, Bitmap characterAsset, Rect characterBounds) {
            this.keywords = keywords;
            this.title = title;
            this.background = background;
            this.accent = accent;
            this.backgroundAsset = backgroundAsset;
            this.characterAsset = characterAsset;
            this.characterBounds = characterBounds;
        }
    }

    private static final class Scene {
        final String text;
        final SceneStyle style;

        Scene(String text, SceneStyle style) {
            this.text = text;
            this.style = style;
        }
    }

    private static final class EncoderState {
        int trackIndex = -1;
        boolean muxerStarted;
    }
}
