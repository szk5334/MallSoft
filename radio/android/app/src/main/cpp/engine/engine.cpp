#include "engine.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>

namespace mc {

namespace {
// the game's levels (view/music.js, core/sound.js)
constexpr double kMusVol = 0.18;        // MUS_VOL: a song's gain at full, times its own
constexpr double kBase = 2;             // MUS_BASE: a layer's gain at 5; level ÷ 5 × it
constexpr double kMusTop = 9000;        // MUS_TOP: the low-pass on the music and the noise
constexpr double kAmbFade = 4;          // AMB_FADE: Rain's, Noise's and the fans' fade-in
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
// ATC and the PA (view/atc.js, view/pa.js): the first one this many s after sound starts, or soon after its volume is
// turned up from 0; then the gap after each; each plays at 5 as loud as the music at 5 (−30 LUFS)
constexpr double kAtcFirst[2] = {4, 12}, kPaFirst[2] = {30, 90}, kPaWait[2] = {120, 300}, kSpeakSoon = 0.6, kSpeakTo = -30;
constexpr double kSpeakFade = 0.05;    // a voice's layer coming on or off
}  // namespace

Engine::Engine(SourceMaker maker, EventSink sink, uint32_t seed)
    : maker_(std::move(maker)), sink_(std::move(sink)), rng_(seed), breath_(seed ^ 0x9E3779B9u) {
    for (auto& l : level_) l.store(0);
    t0_ = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    phase_[0] = rng_.in(0, 2 * kPi);
    phase_[1] = rng_.in(0, 2 * kPi);
    for (int i = 0; i < 2; i++) {
        music_.v.emplace_back(new Voice(1 << 19));   // about 11 s each
    }
    music_.fadeIn = kMusFade; music_.cross = kSongX;
    tap_.assign((size_t) kTapSecs * (kRate / 2) * 2, 0);
    padLp_.lowpass(900);
    master_.hold(0);
    musLp_[0].lowpass(kMusTop); musLp_[1].lowpass(kMusTop);
    nzHp_[0].highpass(20); nzHp_[1].highpass(20);
    nzLp_[0].lowpass(kMusTop); nzLp_[1].lowpass(kMusTop);
    rainLp_[0].lowpass(kMusTop); rainLp_[1].lowpass(kMusTop);
    scratch_.resize(2 * kChunk);
    for (auto* b : {&mus_, &amb_, &nz_, &atc_, &pa_}) b->resize(2 * 8192);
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
    cues_.emplace_back(id, uri, gain, 0.0);
}
void Engine::replaceNext(const std::string& id, const std::string& uri, float gain, double at) {
    // under the cue lock, which the worker holds while it hands a song to a voice
    std::lock_guard<std::mutex> lk(cueMu_);
    cues_.clear();
    cues_.emplace_back(id, uri, gain, at);
    for (auto& v : music_.v) {
        int st = v->st.load();
        if (st == Voice::Loading || st == Voice::Ready) v->drop = true;
    }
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
    return atcS_.v.st.load() == Voice::Loading || paS_.v.st.load() == Voice::Loading;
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
    // the next to play: loaded, still wanted, and taken from the worker (which may be freeing it) in one step
    auto take = [&](int i) { int r = Voice::Ready; return g.v[i]->st.compare_exchange_strong(r, Voice::Playing); };
    int next = -1;
    for (int i = 0; i < (int) g.v.size(); i++)
        if (i != g.cur && g.v[i]->st.load() == Voice::Ready && !g.v[i]->drop.load()) { next = i; break; }
    // a skip waits for the next song to be ready
    bool skip = &g == &music_ && next >= 0 && skip_.exchange(false);
    if (g.cur >= 0) {
        Voice& c = *g.v[g.cur];
        if (!c.fading && (c.pos >= c.stopAt || c.exhausted() || skip)) {
            if (next >= 0 && take(next)) {
                Voice& nv = *g.v[next];
                nv.env.cross(true, nv.gain, t0, (int64_t) (g.cross * fs));
                if (&g == &music_) nv.rate = musRate_;
                c.env.cross(false, c.gain, t0, (int64_t) (g.cross * fs));
                c.fading = true;
                g.cur = next; g.last = next; g.started++;
                next = -1;
            } else if (c.exhausted()) {
                c.st = Voice::Done; g.cur = -1;
            }
        }
    }
    if (g.cur < 0 && next >= 0 && take(next)) {
        Voice& nv = *g.v[next];
        nv.env.ramp(0, nv.gain, t0, (int64_t) (g.fadeIn * fs));
        if (&g == &music_) nv.rate = musRate_;
        g.cur = next; g.last = next; g.started++;
    }
    for (auto& v : g.v)
        if (v->st.load() == Voice::Playing) mixVoice(*v, bus, n, t0);
    if (&g == &music_ && g.cur >= 0) {
        songPos_.store(g.v[g.cur]->pos / (double) kRate, std::memory_order_relaxed);
        songDur_.store(g.v[g.cur]->dur, std::memory_order_relaxed);
    }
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
    if ((int) mus_.size() < 2 * n) {
        for (auto* b : {&mus_, &amb_, &nz_, &atc_, &pa_}) b->resize(2 * n);
    }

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

    const double fadeOf[kLayers] = {kMusFade, kAmbFade, kAmbFade, kSpeakFade, kSpeakFade, kAmbFade, kAmbFade};
    float from[kLayers], to[kLayers];
    bool any = false;
    for (int k = 0; k < kLayers; k++) {
        float target = level_[k].load();
        bool on = target > 0 && (k != kNoise || nzReady_.load()) && (k != kRain || rainReady_.load()) &&
                  (k != kFan || beds_[kBedBoxFan].ready.load()) && (k != kHvac || beds_[kBedHvac].ready.load()) &&
                  ((k != kAtc && k != kPa) || atcVol_.load() > 0);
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
    std::memset(atc_.data(), 0, sizeof(float) * 2 * n);
    std::memset(pa_.data(), 0, sizeof(float) * 2 * n);

    adoptScape();
    // the soundscapes still ringing out: how much of each this time
    int ring[2];
    for (int k = 0; k < 2; k++) ring[k] = ringing_[k] ? (int) std::min<int64_t>(n, ringLeft_[k]) : 0;
    if (wasOn_[kMusic]) {
        runGroup(music_, mus_.data(), n, t0);
        steerMusic(mus_.data(), n, t0);
        lap(kPartMusic);
        // through the soundscape, and the ones still ringing out
        for (int k = 0; k < 2; k++)
            for (int i = 0; i < ring[k]; i++) { float l = 0, r = 0; ringing_[k]->run(l, r); mus_[2 * i] += l; mus_[2 * i + 1] += r; }
        if (scape_)
            for (int i = 0; i < n; i++) scape_->run(mus_[2 * i], mus_[2 * i + 1]);
    } else skip_ = false;
    lap(kPartScape);
    if (wasOn_[kRain]) {
        // the rain, beside the soundscape as Noise and the fans are, through the same 9 kHz roll-off
        rain_->render(amb_.data(), n);
        for (int i = 0; i < n; i++) { amb_[2 * i] = rainLp_[0].run(amb_[2 * i]); amb_[2 * i + 1] = rainLp_[1].run(amb_[2 * i + 1]); }
    }
    for (int k = 0; k < 2; k++) {
        if (!ringing_[k]) continue;
        ringLeft_[k] -= ring[k];
        if (ringLeft_[k] <= 0) retire(ringing_[k]);
    }
    lap(kPartRain);
    speakRender(atcS_, kAtc, atc_.data(), n, t0);
    speakRender(paS_, kPa, pa_.data(), n, t0);
    lap(kPartSpeech);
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

    const float duck = duck_.load(), atcVol = atcVol_.load(), paVol = paVol_.load();
    const float br0 = breathGain_;
    if (wasOn_[kHvac]) breathGain_ = breath_.step(n);
    const float br1 = breathGain_;
    // a bed's next frame, each ear (its filters are in its loop)
    auto bed = [&](Bed b, float& l, float& r, float g) {
        BedLoops& B = beds_[b];
        l += B.ear[0][B.pos[0]] * g; r += B.ear[1][B.pos[1]] * g;
        if (++B.pos[0] == kBedFrames) B.pos[0] = 0;
        if (++B.pos[1] == kBedFrames) B.pos[1] = 0;
    };
    for (int i = 0; i < n; i++) {
        const int64_t t = t0 + i;
        const float u = (float) (i + 1) / n;
        float gm = (from[kMusic] + (to[kMusic] - from[kMusic]) * u) * bus_[kMusic].value(t);
        float gs = (from[kRain] + (to[kRain] - from[kRain]) * u) * bus_[kRain].value(t);
        float gn = (from[kNoise] + (to[kNoise] - from[kNoise]) * u) * bus_[kNoise].value(t);
        float ga = (from[kAtc] + (to[kAtc] - from[kAtc]) * u) * bus_[kAtc].value(t) * atcVol;
        float gp = (from[kPa] + (to[kPa] - from[kPa]) * u) * bus_[kPa].value(t) * paVol;
        float l = 0, r = 0;
        if (wasOn_[kMusic]) { l += musLp_[0].run(mus_[2 * i] * gm); r += musLp_[1].run(mus_[2 * i + 1] * gm); }
        const float ml = l, mr = r;
        if (wasOn_[kRain]) { l += amb_[2 * i] * gs; r += amb_[2 * i + 1] * gs; }
        if (wasOn_[kNoise]) {
            l += nzLp_[0].run(nzHp_[0].run(nz_[2 * i])) * gn;
            r += nzLp_[1].run(nzHp_[1].run(nz_[2 * i + 1])) * gn;
        }
        if (wasOn_[kFan]) bed(kBedBoxFan, l, r, (from[kFan] + (to[kFan] - from[kFan]) * u) * bus_[kFan].value(t));
        if (wasOn_[kHvac])
            bed(kBedHvac, l, r,
                (from[kHvac] + (to[kHvac] - from[kHvac]) * u) * bus_[kHvac].value(t) * (br0 + (br1 - br0) * u));
        // the ambience's copy: every other frame, the pair's average
        tapL_ += l - ml; tapR_ += r - mr;
        if ((tapOdd_ = !tapOdd_) == false) {
            const int64_t w = tapW_.load(std::memory_order_relaxed);
            const size_t k = (size_t) (w % (int64_t) (tap_.size() / 2)) * 2;
            tap_[k] = (int16_t) std::lrint(std::fmax(-1.f, std::fmin(1.f, tapL_ * 0.5f)) * 32767.f);
            tap_[k + 1] = (int16_t) std::lrint(std::fmax(-1.f, std::fmin(1.f, tapR_ * 0.5f)) * 32767.f);
            tapW_.store(w + 1, std::memory_order_release);
            tapL_ = tapR_ = 0;
        }
        if (wasOn_[kAtc]) { l += atc_[2 * i] * ga; r += atc_[2 * i + 1] * ga; }
        if (wasOn_[kPa]) { l += pa_[2 * i] * gp; r += pa_[2 * i + 1] * gp; }
        const float m = master_.value(t) * duck;
        out[2 * i] = std::fmax(-1.f, std::fmin(1.f, l * m));
        out[2 * i + 1] = std::fmax(-1.f, std::fmin(1.f, r * m));
    }
    spectrum_.write(out, n);
    lap(kPartMix);
    now_ += n;
}

// ---------- the worker ----------
void Engine::recycle(Voice& v) {
    v.src.reset();
    v.ring.clear();
    v.eof = false;
    v.drop = false;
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
    // songs no longer wanted next, once loaded: done with (the callback may have just started one, which then plays)
    for (auto& v : music_.v) {
        int r = Voice::Ready;
        if (v->drop.load()) v->st.compare_exchange_strong(r, Voice::Done);
    }
    // voices that finished: free again; a free music voice asks for the next song, unless one is already waiting
    for (auto& v : music_.v)
        if (v->st.load() == Voice::Done) {
            recycle(*v);
            bool waiting;
            { std::lock_guard<std::mutex> lk(cueMu_); waiting = !cues_.empty(); }
            if (!waiting) sink_(kMusicNeeded, "");
        }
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
        // taken and loading under the cue lock, so replaceNext sees it either waiting or in this voice
        std::lock_guard<std::mutex> lk(cueMu_);
        if (cues_.empty()) break;
        auto c = cues_.front(); cues_.pop_front();
        v->id = std::get<0>(c);
        v->gain = (float) (kMusVol * std::get<2>(c));
        v->stopAt = INT64_MAX;
        queueLoad(v.get(), std::get<1>(c), std::get<3>(c), kMusicFailed);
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
    fill(atcS_.v);
    fill(paS_.v);
    speakWork(atcS_, kAtc, now);
    speakWork(paS_, kPa, now);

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
    const Layer bedLayer[kBeds] = {kFan, kHvac};
    for (int b = 0; b < kBeds; b++) {
        if (level_[bedLayer[b]].load() <= 0 || beds_[b].ready.load()) continue;
        for (int e = 0; e < 2; e++) beds_[b].ear[e] = bedLoop((Bed) b, (uint32_t) (rng_() * 4294967295.0) | 1u);
        beds_[b].pos[1] = kBedFrames / 2;   // the ears' loops never turn over together
        beds_[b].ready = true;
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
    if (j.uri.compare(0, 4, "atc:") == 0 || j.uri.compare(0, 3, "pa:") == 0) {
        if (!speakLoad(v, j.uri)) recycle(v);
        return true;
    }
    std::unique_ptr<PcmSource> src = maker_(j.uri);
    bool ok = src && src->open() && (j.at <= 0 || src->seek(j.at));
    if (!ok) {
        std::string id = v.id;
        recycle(v);
        if (j.event) sink_(j.event, id);
        return true;
    }
    // a song started partway counts its place from the song's top
    if (j.at > 0) v.pos = (int64_t) (j.at * kRate);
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
    v.dur = src->duration();
    v.src = std::move(src);
    v.st = Voice::Ready;
    return true;
}

// ---------- ATC and the PA ----------
void Engine::setSpeech(const std::string& text, const std::string& atcBase, const std::string& paBase) {
    auto D = std::make_shared<SpeechData>(parseSpeech(text));
    {
        std::lock_guard<std::mutex> lk(speechMu_);
        speech_ = D;
        atcBase_ = atcBase; paBase_ = paBase;
    }
    paVol_ = (float) (kMusVol * std::pow(10.0, (kSpeakTo - D->paLufs) / 20));
    atcVol_ = (float) (kMusVol * std::pow(10.0, (kSpeakTo - D->atcLufs) / 20));
}

// the audio callback's part: a finished one let go, a ready one started, all of it at once (its own clicks and tails
// are in it); the layer turned off, it goes
void Engine::speakRender(Speaker& S, Layer layer, float* bus, int n, int64_t t0) {
    Voice& v = S.v;
    int st = v.st.load();
    if (!wasOn_[layer]) {
        if (st == Voice::Ready || st == Voice::Playing) v.st = Voice::Done;
        return;
    }
    if (st == Voice::Ready) { v.env.hold(1); v.st = Voice::Playing; st = Voice::Playing; S.started++; }
    if (st != Voice::Playing) return;
    if (v.exhausted()) { v.st = Voice::Done; return; }
    mixVoice(v, bus, n, t0);
}

// the worker's part: when the next is due (the first a while after sound starts, or soon after the volume comes up
// from 0; the next a gap after one ends), and the next from the bag, each once before any again
void Engine::speakWork(Speaker& S, Layer layer, double now) {
    std::shared_ptr<const SpeechData> D;
    { std::lock_guard<std::mutex> lk(speechMu_); D = speech_; }
    if (!D) return;
    const bool on = playing_.load() && level_[layer].load() > 0;
    const bool atc = layer == kAtc;
    if (S.v.st.load() == Voice::Done) {
        recycle(S.v);
        const double* w = atc ? D->wait : kPaWait;
        S.due = now + rng_.in(w[0], w[1]);
    }
    if (!on) {
        // off: the next comes soon once turned up again; paused: a while after the sound starts again
        if (S.due != -2) S.due = level_[layer].load() > 0 ? -1 : -3;
        S.wasOn = false;
        return;
    }
    if (S.due == -1 || S.due == -3) {
        const double* f = atc ? kAtcFirst : kPaFirst;
        S.due = S.due == -3 ? now + kSpeakSoon : now + rng_.in(f[0], f[1]);
    }
    S.wasOn = true;
    if (S.due < 0 || now < S.due || S.v.st.load() != Voice::Idle) return;
    const int N = atc ? (int) D->exchanges.size() : (int) D->paLive.size();
    if (N <= 0) return;
    if (S.bag.empty()) {
        for (int i = 0; i < N; i++) S.bag.push_back(i);
        for (int i = N - 1; i > 0; i--) { int j = (int) (rng_() * (i + 1)); std::swap(S.bag[i], S.bag[j]); }
        if (N > 1 && S.bag.back() == S.last) std::swap(S.bag.front(), S.bag.back());
    }
    S.last = S.bag.back(); S.bag.pop_back();
    const uint32_t seed = (uint32_t) (rng_() * 4294967295.0);
    S.due = -2;
    queueLoad(&S.v, (atc ? "atc:" : "pa:") + std::to_string(atc ? S.last : S.last + 1) + ":" + std::to_string(seed), 0, 0);
}

// the loader's part: the exchange or announcement made whole, its clips decoded here
bool Engine::speakLoad(Voice& v, const std::string& uri) {
    std::shared_ptr<const SpeechData> D;
    std::string atcBase, paBase;
    {
        std::lock_guard<std::mutex> lk(speechMu_);
        D = speech_; atcBase = atcBase_; paBase = paBase_;
    }
    if (!D) return false;
    const bool atc = uri[0] == 'a';
    const size_t c1 = uri.find(':'), c2 = uri.find(':', c1 + 1);
    const int which = std::atoi(uri.substr(c1 + 1, c2 - c1 - 1).c_str());
    Rng r((uint32_t) std::strtoul(uri.substr(c2 + 1).c_str(), nullptr, 10));
    Draws g([&] { return r(); });
    ClipLoader clip = [&](const std::string& u, std::vector<float>& out) {
        std::unique_ptr<PcmSource> s = maker_(u);
        if (!s || !s->open()) return false;
        std::vector<float> buf(2 * kChunk);
        out.clear();
        for (int got; (got = s->decode(buf.data(), kChunk)) > 0;)
            for (int i = 0; i < got; i++) out.push_back(buf[2 * i]);
        return !out.empty();
    };
    std::vector<float> pcm;
    bool ok = atc ? renderAtc(*D, which, g, clip, atcBase, pcm) : renderPa(*D, which, g, clip, paBase, pcm);
    if (!ok || pcm.empty()) return false;
    v.src.reset(new BufferSource(std::move(pcm), atc ? 1 : 2));
    // filled before it may play
    std::vector<float> buf(2 * kChunk);
    while (v.ring.writable() >= kChunk) {
        int got = v.src->decode(buf.data(), kChunk);
        if (got <= 0) { v.eof = true; break; }
        v.ring.write(buf.data(), got);
        v.decoded += got;
    }
    v.gain = 1;
    v.st = Voice::Ready;
    return true;
}

// ---------- the rain's mood (the game's storm, view/music.js) ----------
// 0 calm to 1 wild, drifting on waves 7 and 17 minutes long
double Engine::mood(double t) {
    double m = 0.5 + 0.3 * std::sin(2 * kPi * t / 420 + phase_[0]) + 0.25 * std::sin(2 * kPi * t / 1020 + phase_[1]);
    return std::fmin(1, std::fmax(0, m));
}

int Engine::ambienceTap(int16_t* out, int frames) const {
    const int64_t size = (int64_t) tap_.size() / 2, w = tapW_.load(std::memory_order_acquire);
    const int64_t n = std::min<int64_t>({(int64_t) frames, size, w});
    for (int64_t i = 0; i < n; i++) {
        const size_t k = (size_t) ((w - n + i) % size) * 2;
        out[2 * i] = tap_[k]; out[2 * i + 1] = tap_[k + 1];
    }
    return (int) n;
}

void Engine::setKey(int key) {
    if (key < 0) { padHz_ = 0; return; }
    padHz_ = (float) (130.81 * std::pow(2.0, (key % 12) / 12.0));   // the tonic between C3 and B3
}

// the music while MallSort steers it: the breathing swell, the warmth's brightening, and the pad (see steer())
void Engine::steerMusic(float* m, int n, int64_t t0) {
    const double fs = kRate, dt = n / fs;
    const double d0 = depth_, w0 = warm_;
    const bool on = steerOn_.load();
    depth_ = on ? std::fmin(1.0, depth_ + dt / kSteerIn) : std::fmax(0.0, depth_ - dt / kSteerOut);
    const double wt = on ? warmth_.load() : 0.0;
    warm_ += (wt - warm_) * std::fmin(1.0, on ? dt : dt / kSteerOut * 4);
    if (d0 == 0 && depth_ == 0 && w0 == 0 && warm_ == 0) return;
    // the pad changes key by fading out and back in over a second
    const double want = padHz_.load();
    const double shelf = std::pow(10.0, kWarmDb / 20) - 1;
    const double hpA = std::exp(-2 * kPi * kWarmHz / fs);
    // the pad's level against a song at its own gain: soft, well under the music
    constexpr double kPad = 0.0167;
    // the breath at the block's two ends (0 at its low, 1 at its top), and the swell's gain there; linear between
    auto breath = [&](int64_t f) { return 0.5 - 0.5 * std::cos(2 * kPi * (f / fs) / kBreathSecs); };
    const double b0 = breath(t0), b1 = breath(t0 + n);
    const double s0 = std::pow(10.0, kSwellDb * d0 * (2 * b0 - 1) / 20), s1 = std::pow(10.0, kSwellDb * depth_ * (2 * b1 - 1) / 20);
    for (int i = 0; i < n; i++) {
        const double u = (double) (i + 1) / n;
        const double warm = w0 + (warm_ - w0) * u, b = b0 + (b1 - b0) * u;
        const float swell = (float) (s0 + (s1 - s0) * u);
        if (padNow_ != want) { padFade_ -= 1 / fs; if (padFade_ <= 0) { padFade_ = 0; padNow_ = want; } }
        else if (padFade_ < 1) padFade_ = std::fmin(1.0, padFade_ + 1 / fs);
        float pad = 0;
        if (padNow_ > 0 && warm > 0) {
            static const double mul[3] = {1, 1.4983, 2}, lv[3] = {1, 0.6, 0.5};
            double s = 0;
            for (int k = 0; k < 3; k++) {
                padPh_[k] += padNow_ * mul[k] / fs; if (padPh_[k] >= 1) padPh_[k] -= 1;
                s += (4 * std::fabs(padPh_[k] - 0.5) - 1) * lv[k];
            }
            pad = (float) (padLp_.run((float) s) * kPad * warm * padFade_ * (0.08 + 0.92 * b * std::sqrt(b)));
        }
        for (int c = 0; c < 2; c++) {
            float x = m[2 * i + c] * swell;
            // one-pole high-pass for the brightening
            const float hp = (float) (hpA * (hpY_[c] + x - hpX_[c]));
            hpX_[c] = x; hpY_[c] = hp;
            m[2 * i + c] = x + hp * (float) (shelf * warm) + pad * (c ? 1.f : 0.9f);
        }
    }
}

}  // namespace mc

