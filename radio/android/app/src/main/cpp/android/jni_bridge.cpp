// The engine on Android: its audio stream (AAudio, in power-saving mode, so the phone can fill big buffers rarely),
// its worker and loader threads, and the calls from and to Kotlin (com.mallsoft.radio.Engine).
// While the player's screen is showing, the stream keeps a short buffer, so a fader is heard as it moves and the
// spectrum keeps time with the speaker; with the screen off or away it goes back to the phone's own, long buffer.
#include <aaudio/AAudio.h>
#include <android/asset_manager_jni.h>
#include <jni.h>

#include <atomic>
#include <chrono>
#include <condition_variable>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <time.h>
#include <algorithm>

#include "codec_source.h"
#include "engine.h"

using namespace mc;

namespace {

constexpr double kStopAfterQuiet = 2;   // seconds of nothing to hear before the stream closes
constexpr int32_t kShortBuffer = 1920;  // frames (40 ms) at least, while the screen shows; two bursts if more

struct Host {
    JavaVM* vm = nullptr;
    jobject listener = nullptr;
    jmethodID onEvent = nullptr;
    jobject assetsRef = nullptr;
    AAssetManager* assets = nullptr;
    std::unique_ptr<Engine> engine;
    std::thread worker, loader;
    std::atomic<bool> stopping{false}, reopen{false};
    std::mutex mu;
    std::condition_variable cv;
    std::mutex streamMu;                // the stream, between the worker and the app's calls
    AAudioStream* stream = nullptr;
    int32_t longBuffer = 0;             // the stream's buffer as the phone opened it, in frames
    std::atomic<bool> showing{false};   // the player's screen is up

    JNIEnv* env() {
        JNIEnv* e = nullptr;
        vm->GetEnv((void**) &e, JNI_VERSION_1_6);
        return e;
    }
    void wake() { cv.notify_all(); }
};

aaudio_data_callback_result_t onAudio(AAudioStream*, void* user, void* data, int32_t frames) {
    static_cast<Host*>(user)->engine->render(static_cast<float*>(data), frames);
    return AAUDIO_CALLBACK_RESULT_CONTINUE;
}

// a lost device (headphones out, Bluetooth gone): the worker opens a new stream on what's there now
void onAudioError(AAudioStream*, void* user, aaudio_result_t) {
    auto* h = static_cast<Host*>(user);
    h->reopen = true;
    h->wake();
}

void openStream(Host& h) {
    std::lock_guard<std::mutex> lk(h.streamMu);
    AAudioStreamBuilder* b = nullptr;
    if (AAudio_createStreamBuilder(&b) != AAUDIO_OK) return;
    AAudioStreamBuilder_setFormat(b, AAUDIO_FORMAT_PCM_FLOAT);
    AAudioStreamBuilder_setChannelCount(b, 2);
    AAudioStreamBuilder_setSampleRate(b, kRate);
    AAudioStreamBuilder_setSharingMode(b, AAUDIO_SHARING_MODE_SHARED);
    AAudioStreamBuilder_setPerformanceMode(b, AAUDIO_PERFORMANCE_MODE_POWER_SAVING);
    if (__builtin_available(android 28, *)) {
        AAudioStreamBuilder_setUsage(b, AAUDIO_USAGE_MEDIA);
        AAudioStreamBuilder_setContentType(b, AAUDIO_CONTENT_TYPE_MUSIC);
    }
    AAudioStreamBuilder_setDataCallback(b, onAudio, &h);
    AAudioStreamBuilder_setErrorCallback(b, onAudioError, &h);
    if (AAudioStreamBuilder_openStream(b, &h.stream) == AAUDIO_OK) {
        h.longBuffer = AAudioStream_getBufferSizeInFrames(h.stream);
        if (AAudioStream_requestStart(h.stream) != AAUDIO_OK) { AAudioStream_close(h.stream); h.stream = nullptr; }
    } else {
        h.stream = nullptr;
    }
    AAudioStreamBuilder_delete(b);
}

void closeStream(Host& h) {
    std::lock_guard<std::mutex> lk(h.streamMu);
    if (!h.stream) return;
    AAudioStream_requestStop(h.stream);
    AAudioStream_close(h.stream);
    h.stream = nullptr;
}

// the buffer the stream should keep now: short while the screen shows, else the phone's own
void fitBuffer(Host& h) {
    std::lock_guard<std::mutex> lk(h.streamMu);
    if (!h.stream || h.longBuffer <= 0) return;
    int32_t want = h.longBuffer;
    if (h.showing) want = std::min(h.longBuffer, std::max(kShortBuffer, 2 * AAudioStream_getFramesPerBurst(h.stream)));
    if (AAudioStream_getBufferSizeInFrames(h.stream) != want) AAudioStream_setBufferSizeInFrames(h.stream, want);
}

// frames written to the stream that the speaker hasn't played yet
int64_t framesAhead(Host& h) {
    std::lock_guard<std::mutex> lk(h.streamMu);
    if (!h.stream) return 0;
    int64_t pos = 0, ns = 0;
    const int64_t written = AAudioStream_getFramesWritten(h.stream);
    if (AAudioStream_getTimestamp(h.stream, CLOCK_MONOTONIC, &pos, &ns) == AAUDIO_OK) {
        timespec ts;
        clock_gettime(CLOCK_MONOTONIC, &ts);
        const int64_t now = (int64_t) ts.tv_sec * 1000000000 + ts.tv_nsec;
        const int64_t played = pos + (now - ns) * kRate / 1000000000;
        return std::max<int64_t>(0, written - played);
    }
    return AAudioStream_getBufferSizeInFrames(h.stream);
}

void attach(Host& h) {
    JNIEnv* e = nullptr;
    h.vm->AttachCurrentThread(&e, nullptr);
}

// the worker: the engine's rounds, and the stream opened while there's something to hear, closed when there isn't
void workerLoop(Host* h) {
    attach(*h);
    double quietSince = -1;
    while (!h->stopping) {
        double wait = h->engine->work();
        bool quiet = h->engine->quiet();
        double now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
        if (h->reopen.exchange(false)) closeStream(*h);
        if (!quiet) {
            quietSince = -1;
            if (!h->stream) openStream(*h);
            fitBuffer(*h);
        } else if (h->stream) {
            if (quietSince < 0) quietSince = now;
            else if (now - quietSince >= kStopAfterQuiet) closeStream(*h);
        }
        std::unique_lock<std::mutex> lk(h->mu);
        h->cv.wait_for(lk, std::chrono::duration<double>(wait));
    }
    closeStream(*h);
    h->vm->DetachCurrentThread();
}

void loaderLoop(Host* h) {
    attach(*h);
    while (h->engine->load()) {}
    h->vm->DetachCurrentThread();
}

Host* host(jlong p) { return reinterpret_cast<Host*>(p); }

}  // namespace

extern "C" {

JNIEXPORT jlong JNICALL Java_com_mallsoft_radio_Engine_nativeCreate(JNIEnv* env, jobject self, jobject assets,
                                                                      jint seed) {
    auto* h = new Host();
    env->GetJavaVM(&h->vm);
    h->listener = env->NewGlobalRef(self);
    h->onEvent = env->GetMethodID(env->GetObjectClass(self), "onEngineEvent", "(ILjava/lang/String;)V");
    h->assetsRef = env->NewGlobalRef(assets);
    h->assets = AAssetManager_fromJava(env, h->assetsRef);

    AAssetManager* am = h->assets;
    h->engine.reset(new Engine(
        [am](const std::string& uri) { return makeCodecSource(am, uri); },
        [h](int ev, const std::string& id) {
            JNIEnv* e = h->env();
            if (!e) return;
            jstring js = e->NewStringUTF(id.c_str());
            e->CallVoidMethod(h->listener, h->onEvent, (jint) ev, js);
            if (e->ExceptionCheck()) e->ExceptionClear();
            e->DeleteLocalRef(js);
        },
        (uint32_t) seed));
    h->worker = std::thread(workerLoop, h);
    h->loader = std::thread(loaderLoop, h);
    return reinterpret_cast<jlong>(h);
}

JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeDestroy(JNIEnv* env, jobject, jlong p) {
    Host* h = host(p);
    h->stopping = true;
    h->engine->stop();
    h->wake();
    h->worker.join();
    h->loader.join();
    h->engine.reset();
    env->DeleteGlobalRef(h->listener);
    env->DeleteGlobalRef(h->assetsRef);
    delete h;
}

JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativePlay(JNIEnv*, jobject, jlong p) {
    host(p)->engine->play(); host(p)->wake();
}
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativePause(JNIEnv*, jobject, jlong p) {
    host(p)->engine->pause(); host(p)->wake();
}
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeSetLevel(JNIEnv*, jobject, jlong p, jint layer, jfloat level) {
    host(p)->engine->setLevel((Layer) layer, level); host(p)->wake();
}
// the player's screen up or not: the spectrum's ring and the short buffer follow
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeSetShowing(JNIEnv*, jobject, jlong p, jboolean on) {
    host(p)->showing = on; host(p)->engine->spectrum().setOn(on); host(p)->wake();
}
// the spectrum's bars (0 to 255) for what the speaker is playing now
JNIEXPORT jbyteArray JNICALL Java_com_mallsoft_radio_Engine_nativeSpectrum(JNIEnv* env, jobject, jlong p, jint bars) {
    uint8_t v[Spectrum::kMaxBars];
    int n = host(p)->engine->spectrum().bars(v, bars, framesAhead(*host(p)), kRate);
    jbyteArray a = env->NewByteArray(n);
    env->SetByteArrayRegion(a, 0, n, reinterpret_cast<jbyte*>(v));
    return a;
}
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeSetKey(JNIEnv*, jobject, jlong p, jint key) { host(p)->engine->setKey(key); }
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeSteer(JNIEnv*, jobject, jlong p, jboolean on, jfloat w) { host(p)->engine->steer(on, w); }
// the ambience's copy (Engine::ambienceTap), interleaved 16-bit stereo at half the engine's rate
JNIEXPORT jshortArray JNICALL Java_com_mallsoft_radio_Engine_nativeAmbience(JNIEnv* env, jobject, jlong p) {
    const int frames = Engine::kTapSecs * (kRate / 2);
    std::vector<int16_t> v((size_t) frames * 2);
    int n = host(p)->engine->ambienceTap(v.data(), frames);
    jshortArray a = env->NewShortArray(n * 2);
    env->SetShortArrayRegion(a, 0, n * 2, reinterpret_cast<jshort*>(v.data()));
    return a;
}
// the stream's buffer now, the phone's own, both in frames, and how many times it ran dry
JNIEXPORT jintArray JNICALL Java_com_mallsoft_radio_Engine_nativeBuffer(JNIEnv* env, jobject, jlong p) {
    Host* h = host(p);
    jint v[3] = {0, 0, 0};
    {
        std::lock_guard<std::mutex> lk(h->streamMu);
        if (h->stream) { v[0] = AAudioStream_getBufferSizeInFrames(h->stream); v[2] = AAudioStream_getXRunCount(h->stream); }
        v[1] = h->longBuffer;
    }
    jintArray a = env->NewIntArray(3);
    env->SetIntArrayRegion(a, 0, 3, v);
    return a;
}
JNIEXPORT jdouble JNICALL Java_com_mallsoft_radio_Engine_nativeSongDur(JNIEnv*, jobject, jlong p) { return host(p)->engine->songDur(); }
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeSkip(JNIEnv*, jobject, jlong p) { host(p)->engine->skip(); }
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeDuck(JNIEnv*, jobject, jlong p, jfloat g) { host(p)->engine->setDuck(g); }
// the render's costs: music, soundscape, rain, noise and mix nanoseconds, then the total, frames, callbacks, and the
// slowest callback's nanoseconds and frames
JNIEXPORT jlongArray JNICALL Java_com_mallsoft_radio_Engine_nativeStats(JNIEnv* env, jobject, jlong p) {
    Engine::Stats s = host(p)->engine->stats();
    jlong v[Engine::kParts + 5];
    for (int k = 0; k < Engine::kParts; k++) v[k] = s.ns[k];
    v[Engine::kParts] = s.total; v[Engine::kParts + 1] = s.frames; v[Engine::kParts + 2] = s.calls;
    v[Engine::kParts + 3] = s.maxNs; v[Engine::kParts + 4] = s.maxFrames;
    jlongArray a = env->NewLongArray(Engine::kParts + 5);
    env->SetLongArrayRegion(a, 0, Engine::kParts + 5, v);
    return a;
}
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeCue(JNIEnv* env, jobject, jlong p, jstring id, jstring uri, jfloat gain) {
    const char* a = env->GetStringUTFChars(id, nullptr);
    const char* b = env->GetStringUTFChars(uri, nullptr);
    host(p)->engine->cueMusic(a, b, gain);
    env->ReleaseStringUTFChars(id, a);
    env->ReleaseStringUTFChars(uri, b);
    host(p)->wake();
}
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeReplaceNext(JNIEnv* env, jobject, jlong p, jstring id, jstring uri, jfloat gain, jdouble at) {
    const char* a = env->GetStringUTFChars(id, nullptr);
    const char* b = env->GetStringUTFChars(uri, nullptr);
    host(p)->engine->replaceNext(a, b, gain, at);
    env->ReleaseStringUTFChars(id, a);
    env->ReleaseStringUTFChars(uri, b);
    host(p)->wake();
}
JNIEXPORT jdouble JNICALL Java_com_mallsoft_radio_Engine_nativeSongPos(JNIEnv*, jobject, jlong p) { return host(p)->engine->songPos(); }
JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeSetScapes(JNIEnv* env, jobject, jlong p, jstring text) {
    const char* a = env->GetStringUTFChars(text, nullptr);
    host(p)->engine->setScapes(a);
    env->ReleaseStringUTFChars(text, a);
}
JNIEXPORT jboolean JNICALL Java_com_mallsoft_radio_Engine_nativeSetScape(JNIEnv* env, jobject, jlong p, jstring id) {
    const char* a = env->GetStringUTFChars(id, nullptr);
    bool ok = host(p)->engine->setScape(a);
    env->ReleaseStringUTFChars(id, a);
    return ok;
}

JNIEXPORT void JNICALL Java_com_mallsoft_radio_Engine_nativeSetSpeech(JNIEnv* env, jobject, jlong p, jstring text, jstring atcBase, jstring paBase) {
    const char* a = env->GetStringUTFChars(text, nullptr);
    const char* b = env->GetStringUTFChars(atcBase, nullptr);
    const char* c = env->GetStringUTFChars(paBase, nullptr);
    host(p)->engine->setSpeech(a, b, c);
    env->ReleaseStringUTFChars(text, a);
    env->ReleaseStringUTFChars(atcBase, b);
    env->ReleaseStringUTFChars(paBase, c);
    host(p)->wake();
}

}  // extern "C"
