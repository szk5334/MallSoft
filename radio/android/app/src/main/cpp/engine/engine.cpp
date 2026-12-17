#include "engine.h"

#include <chrono>
#include <cmath>
#include <cstring>

namespace mc {

namespace {
// the game's levels (view/music.js, core/sound.js)
constexpr double kMusVol = 0.18;        // MUS_VOL: a song's gain at full, times its own
constexpr double kBase = 2;             // MUS_BASE: a layer's gain at 5; level ÷ 5 × it
constexpr double kMusTop = 9000;        // MUS_TOP: the low-pass on the music and the noise
constexpr double kAmbFade = 4;          // AMB_FADE: Rain's and Noise's fade-in
constexpr double kMusFade = 1.5;        // the music's fade-in
constexpr double kSongX = 0.5;          // MUS_SONG_X: song to song
constexpr double kHush = 0.3;           // pausing's fade-out
constexpr double kRainMmh[2] = {4, 16}; // the rain's weight, mm an hour, calm to wild
constexpr double kNoiseVol = 0.5403;    // NOISE_VOL
constexpr double kNoiseSecs[2] = {19.7, 23.3};
// The radio plays the game's mix 8 dB louder: a song at 5 comes out about as loud as its file (−16 LUFS), where the
// game sits under its own sound effects.
const double kMaster = std::pow(10.0, 8 / 20.0);
constexpr int kChunk = 4096;            // frames the worker decodes at a time

inline double layerGain(float level) { return level / 5.0 * kBase * kMaster; }
}  // namespace

Engine::Engine(SourceMaker maker, EventSink sink, uint32_t seed)
    : maker_(std::move(maker)), sink_(std::move(sink)), rng_(seed) {
    for (auto& l : level_) l.store(0);
    t0_ = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    phase_[0] = rng_.in(0, 2 * kPi);
    phase_[1] = rng_.in(0, 2 * kPi);
    for (int i = 0; i < 2; i++) {
        music_.v.emplace_back(new Voice(1 << 19));   // about 11 s each
    }
    music_.fadeIn = kMusFade; music_.cross = kSongX;
    master_.hold(0);
    musLp_[0].lowpass(kMusTop); musLp_[1].lowpass(kMusTop);
    nzHp_[0].highpass(20); nzHp_[1].highpass(20);
    nzLp_[0].lowpass(kMusTop); nzLp_[1].lowpass(kMusTop);
    scratch_.resize(2 * kChunk);
    mus_.resize(2 * 8192); amb_.resize(2 * 8192); nz_.resize(2 * 8192);
}

Engine::~Engine() {
    stop();
    delete nextScape_.exchange(nullptr);
    for (auto& c : spent_) delete c.exchange(nullptr);
}

double Engine::clock() const {
    if (clock_) return clock_();
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count() - t0_;
}

// ---------- commands ----------
void Engine::play() { playing_ = true; quiet_ = false; }
void Engine::pause() { playing_ = false; }
void Engine::setLevel(Layer layer, float level) { level_[layer] = std::fmax(0.f, std::fmin(10.f, level)); if (level > 0) quiet_ = false; }
void Engine::skip() { skip_ = true; }
void Engine::setDuck(float gain) { duck_ = gain; }

void Engine::cueMusic(const std::string& id, const std::string& uri, float gain) {
    std::lock_guard<std::mutex> lk(cueMu_);
    cues_.emplace_back(id, uri, gain);
}
void Engine::setScapes(const std::string& text) {
    std::lock_guard<std::mutex> lk(scapeMu_);
    scapes_ = parseScapes(text);
}
bool Engine::setScape(const std::string& id) {
    ScapeChain* c = nullptr;
    {
        std::lock_guard<std::mutex> lk(scapeMu_);
        for (auto& S : scapes_) if (S.id == id) { c = new ScapeChain(S); break; }
    }
    if (!c) return false;
    // a choice the callback never picked up is replaced outright
    delete nextScape_.exchange(c);
    return true;
}
bool Engine::loading() const {
    for (auto& v : music_.v) if (v->st.load() == Voice::Loading) return true;
    return false;
}
void Engine::stop() {
    { std::lock_guard<std::mutex> lk(jobMu_); stopping_ = true; }
    jobCv_.notify_all();
}

// ---------- the audio callback ----------
// a soundscape done with, to the worker to free (the callback never frees); with every place taken, it waits
void Engine::retire(std::unique_ptr<ScapeChain>& c) {
    if (!c) return;
    for (auto& slot : spent_) {
        ScapeChain* empty = nullptr;
        if (slot.compare_exchange_strong(empty, c.get())) { c.release(); return; }
    }
}
// the app's newest soundscape: the one playing now rings out (its room fed silence) while the new one starts, and the
// songs take its speed at once
void Engine::adoptScape() {
    ScapeChain* c = nextScape_.exchange(nullptr);
    if (!c) return;
    if (scape_) {
        // a free place to ring out, or the one nearest its end, cut short
        int k = !ringing_[0] ? 0 : !ringing_[1] ? 1 : (ringLeft_[0] < ringLeft_[1] ? 0 : 1);
        retire(ringing_[k]);
        ringing_[k].swap(scape_);
        ringLeft_[k] = ringing_[k]->ringFrames();
    }
    scape_.reset(c);
    musRate_ = c->spec().rate;
    for (auto& v : music_.v) if (v->st.load() == Voice::Playing) v->rate = musRate_;
}
void Engine::mixVoice(Voice& v, float* bus, int n, int64_t t0) {
    Ring& R = v.ring;
    for (int i = 0; i < n; i++) {
        float l, r;
        if (v.rate == 1) {
            if (R.readable() < 1) continue;
            R.peek(0, l, r); R.skip(1); v.pos++;
        } else {
            if (R.readable() < 2) continue;
            float l0, r0, l1, r1;
            R.peek(0, l0, r0); R.peek(1, l1, r1);
            float f = (float) v.frac;
            l = l0 + (l1 - l0) * f; r = r0 + (r1 - r0) * f;
            v.frac += v.rate;
            int adv = (int) v.frac;
            v.frac -= adv; R.skip(adv); v.pos += adv;
        }
        float g = v.env.value(t0 + i);
        bus[2 * i] += g * l; bus[2 * i + 1] += g * r;
    }
}

// the music's turn: let go of what faded out, hand over to the next song when one's due, start one if none plays,
// then mix them
void Engine::runGroup(Group& g, float* bus, int n, int64_t t0) {
    const int64_t fs = kRate;
    for (int i = 0; i < (int) g.v.size(); i++) {
        Voice& v = *g.v[i];
        if (v.st.load() == Voice::Playing && v.fading && v.env.done(t0)) {
            v.st = Voice::Done;
            if (g.cur == i) g.cur = -1;
        }
    }
    int next = -1;
    for (int i = 0; i < (int) g.v.size(); i++)
        if (i != g.cur && g.v[i]->st.load() == Voice::Ready) { next = i; break; }
    bool skip = &g == &music_ && skip_.exchange(false);
    if (g.cur >= 0) {
        Voice& c = *g.v[g.cur];
        if (!c.fading && (c.pos >= c.stopAt || c.exhausted() || skip)) {
            if (next >= 0) {
                Voice& nv = *g.v[next];
                nv.env.cross(true, nv.gain, t0, (int64_t) (g.cross * fs));
                if (&g == &music_) nv.rate = musRate_;
                nv.st = Voice::Playing;
                c.env.cross(false, c.gain, t0, (int64_t) (g.cross * fs));
                c.fading = true;
                g.cur = next; g.last = next; g.started++;
                next = -1;
            } else if (c.exhausted()) {
                c.st = Voice::Done; g.cur = -1;
            }
        }
    }
    if (g.cur < 0 && next >= 0) {
        Voice& nv = *g.v[next];
        nv.env.ramp(0, nv.gain, t0, (int64_t) (g.fadeIn * fs));
        if (&g == &music_) nv.rate = musRate_;
        nv.st = Voice::Playing;
        g.cur = next; g.last = next; g.started++;
    }
    for (auto& v : g.v)
        if (v->st.load() == Voice::Playing) mixVoice(*v, bus, n, t0);
}

Engine::Stats Engine::stats() const {
    Stats s;
    for (int k = 0; k < kParts; k++) s.ns[k] = costNs_[k].load(std::memory_order_relaxed);
    s.total = costTotal_.load(std::memory_order_relaxed);
    s.frames = costFrames_.load(std::memory_order_relaxed);
    s.calls = costCalls_.load(std::memory_order_relaxed);
    s.maxNs = costMaxNs_.load(std::memory_order_relaxed);
    s.maxFrames = costMaxFrames_.load(std::memory_order_relaxed);
    return s;
}

namespace {
inline int64_t nowNs() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
}  // namespace

void Engine::render(float* out, int n) {
    const int64_t c0 = nowNs();
    renderMix(out, n, c0);
    const int64_t c = nowNs() - c0;
    costTotal_.fetch_add(c, std::memory_order_relaxed);
    costFrames_.fetch_add(n, std::memory_order_relaxed);
    costCalls_.fetch_add(1, std::memory_order_relaxed);
    if (c > costMaxNs_.load(std::memory_order_relaxed)) { costMaxNs_.store(c, std::memory_order_relaxed); costMaxFrames_.store(n, std::memory_order_relaxed); }
}

void Engine::renderMix(float* out, int n, int64_t c0) {
    const int64_t t0 = now_.load(), fs = kRate;
    int64_t c = c0;
    auto lap = [&](int part) { int64_t t = nowNs(); costNs_[part].fetch_add(t - c, std::memory_order_relaxed); c = t; };
    std::memset(out, 0, sizeof(float) * 2 * n);
    if ((int) mus_.size() < 2 * n) { mus_.resize(2 * n); amb_.resize(2 * n); nz_.resize(2 * n); }

    const bool play = playing_.load();
    if (play && !wasPlaying_) master_.hold(1);
    if (!play && wasPlaying_) master_.ramp(master_.value(t0), 0, t0, (int64_t) (kHush * fs));
    wasPlaying_ = play;
    if (!play && master_.done(t0)) {
        for (bool& w : wasOn_) w = false;
        quiet_ = true;
        now_ += n;
        return;
    }

    const double fadeOf[kLayers] = {kMusFade, kAmbFade, kAmbFade};
    float from[kLayers], to[kLayers];
    bool any = false;
    for (int k = 0; k < kLayers; k++) {
        float target = level_[k].load();
        bool on = target > 0 && (k != kNoise || nzReady_.load()) && (k != kRain || rainReady_.load());
        if (on && !wasOn_[k]) bus_[k].ramp(0, 1, t0, (int64_t) (fadeOf[k] * fs));
        wasOn_[k] = on;
        from[k] = lvl_[k]; to[k] = on ? (float) layerGain(target) : 0.f;
        lvl_[k] = to[k];
        any |= on;
    }
    quiet_ = !any;

    std::memset(mus_.data(), 0, sizeof(float) * 2 * n);
    std::memset(amb_.data(), 0, sizeof(float) * 2 * n);
    std::memset(nz_.data(), 0, sizeof(float) * 2 * n);

    adoptScape();
    if (wasOn_[kMusic]) {
        runGroup(music_, mus_.data(), n, t0);
        lap(kPartMusic);
        // through the soundscape, and the ones still ringing out
        for (int k = 0; k < 2; k++) {
            if (!ringing_[k]) continue;
            int m = (int) std::min<int64_t>(n, ringLeft_[k]);
            for (int i = 0; i < m; i++) { float l = 0, r = 0; ringing_[k]->run(l, r); mus_[2 * i] += l; mus_[2 * i + 1] += r; }
            ringLeft_[k] -= m;
        }
        if (scape_)
            for (int i = 0; i < n; i++) scape_->run(mus_[2 * i], mus_[2 * i + 1]);
    } else skip_ = false;
    for (int k = 0; k < 2; k++) if (ringing_[k] && ringLeft_[k] <= 0) retire(ringing_[k]);
    lap(kPartScape);
    if (wasOn_[kRain]) rain_->render(amb_.data(), n);
    lap(kPartRain);
    if (wasOn_[kNoise]) {
        const int64_t nl = (int64_t) nzL_.size(), nr = (int64_t) nzR_.size();
        for (int i = 0; i < n; i++) {
            nz_[2 * i] = nzL_[nzPos_[0]] * (float) kNoiseVol;
            nz_[2 * i + 1] = nzR_[nzPos_[1]] * (float) kNoiseVol;
            if (++nzPos_[0] == nl) nzPos_[0] = 0;
            if (++nzPos_[1] == nr) nzPos_[1] = 0;
        }
    }
    lap(kPartNoise);

    const float duck = duck_.load();
    for (int i = 0; i < n; i++) {
        const int64_t t = t0 + i;
        const float u = (float) (i + 1) / n;
        float gm = (from[kMusic] + (to[kMusic] - from[kMusic]) * u) * bus_[kMusic].value(t);
        float gs = (from[kRain] + (to[kRain] - from[kRain]) * u) * bus_[kRain].value(t);
        float gn = (from[kNoise] + (to[kNoise] - from[kNoise]) * u) * bus_[kNoise].value(t);
        float l = 0, r = 0;
        if (wasOn_[kMusic]) { l += musLp_[0].run(mus_[2 * i] * gm); r += musLp_[1].run(mus_[2 * i + 1] * gm); }
        if (wasOn_[kRain]) { l += amb_[2 * i] * gs; r += amb_[2 * i + 1] * gs; }
        if (wasOn_[kNoise]) {
            l += nzLp_[0].run(nzHp_[0].run(nz_[2 * i])) * gn;
            r += nzLp_[1].run(nzHp_[1].run(nz_[2 * i + 1])) * gn;
        }
        const float m = master_.value(t) * duck;
        out[2 * i] = std::fmax(-1.f, std::fmin(1.f, l * m));
        out[2 * i + 1] = std::fmax(-1.f, std::fmin(1.f, r * m));
    }
    lap(kPartMix);
    now_ += n;
}

// ---------- the worker ----------
void Engine::recycle(Voice& v) {
    v.src.reset();
    v.ring.clear();
    v.eof = false;
    v.id.clear();
    v.pos = 0; v.frac = 0; v.decoded = 0;
    v.stopAt = INT64_MAX; v.decodeTo = INT64_MAX;
    v.rate = 1;
    v.fading = false;
    v.env.hold(0);
    v.st = Voice::Idle;
}

void Engine::queueLoad(Voice* v, std::string uri, double at, int event) {
    v->st = Voice::Loading;
    { std::lock_guard<std::mutex> lk(jobMu_); jobs_.push_back({v, std::move(uri), at, event}); }
    jobCv_.notify_one();
}

double Engine::work() {
    const double now = clock();
    // voices that finished: free again; a free music voice asks for the next song
    for (auto& v : music_.v)
        if (v->st.load() == Voice::Done) { recycle(*v); sink_(kMusicNeeded, ""); }
    for (auto& c : spent_) delete c.exchange(nullptr);

    // a song that started
    int s = music_.started.load();
    if (s != musicStartedSeen_) {
        musicStartedSeen_ = s;
        int i = music_.last.load();
        if (i >= 0) sink_(kMusicStarted, music_.v[i]->id);
    }

    // the songs the app sent, into free music voices
    for (auto& v : music_.v) {
        if (v->st.load() != Voice::Idle) continue;
        std::tuple<std::string, std::string, float> c;
        {
            std::lock_guard<std::mutex> lk(cueMu_);
            if (cues_.empty()) break;
            c = cues_.front(); cues_.pop_front();
        }
        v->id = std::get<0>(c);
        v->gain = (float) (kMusVol * std::get<2>(c));
        v->stopAt = INT64_MAX;
        queueLoad(v.get(), std::get<1>(c), 0, kMusicFailed);
    }

    // every voice that may play, topped up
    auto fill = [&](Voice& v) {
        int st = v.st.load();
        if ((st != Voice::Ready && st != Voice::Playing) || v.eof.load() || !v.src) return;
        while (v.ring.writable() >= kChunk && v.decoded < v.decodeTo) {
            int want = (int) std::min<int64_t>(kChunk, v.decodeTo - v.decoded);
            int got = v.src->decode(scratch_.data(), want);
            if (got <= 0) { v.eof = true; break; }
            v.ring.write(scratch_.data(), got);
            v.decoded += got;
        }
        if (v.decoded >= v.decodeTo) v.eof = true;
    };
    for (auto& v : music_.v) fill(*v);

    if (level_[kRain].load() > 0 && !rainReady_.load()) {
        rain_.reset(new Rain((uint32_t) (rng_() * 4294967295.0) | 1u));
        rainReady_ = true;
    }
    // the rain's weight follows the mood: heavier when it's wild
    if (rainReady_.load()) rain_->setRate(kRainMmh[0] * std::pow(kRainMmh[1] / kRainMmh[0], mood(now)));
    if (level_[kNoise].load() > 0 && !nzReady_.load()) {
        nzL_ = noiseLoop(kRate, kNoiseSecs[0], (uint32_t) (rng_() * 4294967295.0) | 1u);
        nzR_ = noiseLoop(kRate, kNoiseSecs[1], (uint32_t) (rng_() * 4294967295.0) | 1u);
        nzReady_ = true;
    }
    return 0.2;
}

bool Engine::load() {
    Job j;
    {
        std::unique_lock<std::mutex> lk(jobMu_);
        jobCv_.wait(lk, [&] { return stopping_ || !jobs_.empty(); });
        if (stopping_) return false;
        j = jobs_.front(); jobs_.pop_front();
    }
    Voice& v = *j.v;
    std::unique_ptr<PcmSource> src = maker_(j.uri);
    bool ok = src && src->open() && (j.at <= 0 || src->seek(j.at));
    if (!ok) {
        std::string id = v.id;
        recycle(v);
        if (j.event) sink_(j.event, id);
        return true;
    }
    // filled before it may play
    std::vector<float> buf(2 * kChunk);
    while (v.ring.writable() >= kChunk && v.decoded < v.decodeTo) {
        int want = (int) std::min<int64_t>(kChunk, v.decodeTo - v.decoded);
        int got = src->decode(buf.data(), want);
        if (got <= 0) { v.eof = true; break; }
        v.ring.write(buf.data(), got);
        v.decoded += got;
    }
    if (v.decoded == 0) {
        std::string id = v.id;
        recycle(v);
        if (j.event) sink_(j.event, id);
        return true;
    }
    // a song hands over to the next ½ s before its end
    if (v.stopAt == INT64_MAX && src->duration() > 2 * kSongX) v.stopAt = (int64_t) ((src->duration() - kSongX) * kRate);
    v.src = std::move(src);
    v.st = Voice::Ready;
    return true;
}

// ---------- the rain's mood (the game's storm, view/music.js) ----------
// 0 calm to 1 wild, drifting on waves 7 and 17 minutes long
double Engine::mood(double t) {
    double m = 0.5 + 0.3 * std::sin(2 * kPi * t / 420 + phase_[0]) + 0.25 * std::sin(2 * kPi * t / 1020 + phase_[1]);
    return std::fmin(1, std::fmax(0, m));
}

}  // namespace mc
