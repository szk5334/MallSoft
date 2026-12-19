// The radio's sound engine: the music, Rain, Noise and the fan beds mixed in one audio callback, the way the game's
// Web Audio graph mixes them (Rain and the fans are the radio's own: made rain, rain.h; the beds, beds.h).
//
// Three kinds of thread meet here:
// - the audio callback (render): mixes whatever voices are playing; never blocks, never allocates;
// - the worker (work, called about five times a second): keeps every voice's ring topped up from its decoder, lets go
//   of voices that finished, sets the rain's weight and tells the app what changed;
// - the loader (load, its own thread): opens a file and fills a new voice before it may play, so a slow stream
//   never holds up the others.
// The app (any thread) sends commands: play, pause, the volumes, skip, the music's next songs.
//
// A voice moves Idle → Loading (loader) → Ready → Playing (audio) → Done (audio) → Idle (worker).
#pragma once
#include <atomic>
#include <condition_variable>
#include <cstdint>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <tuple>
#include <vector>

#include "beds.h"
#include "dsp.h"
#include "rain.h"
#include "ring.h"
#include "scape.h"
#include "speech.h"
#include "source.h"
#include "spectrum.h"

namespace mc {

// what the engine tells the app
enum Event {
    kMusicStarted = 1,  // a song started playing (id)
    kMusicNeeded = 2,   // a music voice is free: send the next song
    kMusicFailed = 3,   // a song couldn't be opened (id): send another
};
using EventSink = std::function<void(int event, const std::string& id)>;

enum Layer { kMusic = 0, kRain = 1, kNoise = 2, kAtc = 3, kPa = 4, kFan = 5, kHvac = 6, kLayers = 7 };

struct Voice {
    enum State { Idle, Loading, Ready, Playing, Done };
    explicit Voice(int ringFrames) : ring(ringFrames) {}
    Ring ring;
    std::atomic<int> st{Idle};
    std::atomic<bool> eof{false};
    std::atomic<bool> drop{false};  // a song no longer wanted next: never started, freed once it's loaded
    // set before it's Ready
    std::unique_ptr<PcmSource> src;
    std::string id;
    float gain = 1;                // its level at full
    int64_t stopAt = INT64_MAX;    // source frames from its start: where it hands over to the next song
    int64_t decodeTo = INT64_MAX;  // source frames worth decoding
    double rate = 1;               // source frames per frame (the soundscape's speed)
    double dur = 0;                // seconds, 0 if unknown
    // the worker's count of frames decoded
    int64_t decoded = 0;
    // the audio callback's
    int64_t pos = 0;               // source frames played
    double frac = 0;
    Env env;
    bool fading = false;
    bool exhausted() const { return eof.load(std::memory_order_acquire) && ring.readable() < 2; }
};

class Engine {
public:
    Engine(SourceMaker maker, EventSink sink, uint32_t seed);
    ~Engine();

    // the app's commands (any thread)
    void play();
    void pause();
    bool playing() const { return playing_.load(); }
    void setLevel(Layer layer, float level);   // 0 to 10, 5 the middle
    float level(Layer layer) const { return level_[layer].load(); }
    void cueMusic(const std::string& id, const std::string& uri, float gain);
    // this song next, in place of any sent and not yet started, from at seconds into it
    void replaceNext(const std::string& id, const std::string& uri, float gain, double at = 0);
    // hand over to the next song (with the crossfade) as soon as it's ready
    void skip();
    // how far into the song playing the music is, in seconds of the song
    double songPos() const { return songPos_.load(std::memory_order_relaxed); }
    // how long the song playing is, in seconds of the song (0 if unknown)
    double songDur() const { return songDur_.load(std::memory_order_relaxed); }
    // the mix as it goes out, for the player's spectrum (on only while the screen shows it)
    Spectrum& spectrum() { return spectrum_; }
    void setDuck(float gain);                  // another app speaking over it: the whole radio at this gain
    // the soundscapes the music can play through (tools/radio-data.mjs's text), then the one it plays through now:
    // the change is heard at once, the old one's room ringing out under the new; false if there's no such one
    void setScapes(const std::string& text);
    bool setScape(const std::string& id);
    // ATC and the PA: their data (tools/radio-data.mjs's lines) and where their clips are (a folder's uri, ending in /);
    // set once, before they play
    void setSpeech(const std::string& text, const std::string& atcBase, const std::string& paBase);

    // the audio callback: n frames of stereo into out
    void render(float* out, int n);
    // nothing to hear (paused and faded out, or every layer at 0): the audio stream may stop
    bool quiet() const { return quiet_.load(); }

    // the worker: one round; the seconds until the next
    double work();
    // the loader: blocks until a job comes or stop() is called; false once stopped
    bool load();
    void stop();
    // how many frames the callback has rendered
    int64_t frames() const { return now_.load(); }
    // what rendering has cost since the engine started: nanoseconds in each part, the frames and callbacks, and the
    // slowest callback (its nanoseconds and frames), for the Stats panel
    enum Part { kPartMusic = 0, kPartScape, kPartRain, kPartNoise, kPartSpeech, kPartMix, kParts };
    struct Stats { int64_t ns[kParts] = {}, total = 0, frames = 0, calls = 0, maxNs = 0, maxFrames = 0; };
    Stats stats() const;
    // any voice still loading, and how many exchanges (kAtc) or announcements (kPa) have started (for the tests)
    bool loading() const;
    int spoken(Layer layer) const { return (layer == kAtc ? atcS_ : paS_).started.load(); }
    // MallSort steering the music while it's played (the game's relaxed engagement): on, the music breathes, a swell
    // of kSwellDb every kBreathSecs that eases in over kSteerIn s; warmth (0 to 1, eased over a second) brightens it by
    // up to kWarmDb above kWarmHz and brings in a soft pad of the song's key (root, fifth, octave, low in the third
    // octave) that breathes with the swell. Off, the swell and warmth ease away over kSteerOut s.
    static constexpr double kSwellDb = 1.2, kBreathSecs = 11, kSteerIn = 5, kSteerOut = 20, kWarmDb = 2.5, kWarmHz = 3000;
    void steer(bool on, float warmth) { steerOn_ = on; warmth_ = std::fmin(1.f, std::fmax(0.f, warmth)); }
    void setKey(int key);   // 0–11 major tonic, 12–23 minor tonic + 12, −1 none
    // The ambience (Rain, Noise and the fans at their volumes, before the pause fade) of the last kTapSecs, at half the
    // engine's rate, 16-bit stereo, oldest first: the copy MallSort fades out on its own if the radio stops while the
    // game plays. Returns the frames written (fewer until the engine has run that long).
    static constexpr int kTapSecs = 15;
    int ambienceTap(int16_t* out, int frames) const;
    // the rain's clock, in seconds (the tests run it on rendered frames instead of the wall)
    void setClock(std::function<double()> clock) { clock_ = std::move(clock); }

private:
    struct Group;
    void renderMix(float* out, int n, int64_t c0);
    void mixVoice(Voice& v, float* bus, int n, int64_t t0);
    void runGroup(Group& g, float* bus, int n, int64_t t0);
    void recycle(Voice& v);
    void queueLoad(Voice* v, std::string uri, double at, int event);
    double mood(double t);
    double clock() const;

    SourceMaker maker_;
    EventSink sink_;
    Rng rng_;
    double t0_;
    std::function<double()> clock_;

    // the layers
    std::atomic<bool> playing_{false}, quiet_{true}, skip_{false};
    std::atomic<float> level_[kLayers];
    std::atomic<float> duck_{1};
    std::atomic<int64_t> now_{0};

    // the audio callback's own
    std::vector<float> mus_, amb_, nz_, atc_, pa_;
    // its costs (stats())
    std::atomic<int64_t> costNs_[kParts] = {}, costTotal_{0}, costFrames_{0}, costCalls_{0}, costMaxNs_{0}, costMaxFrames_{0};
    float lvl_[kLayers] = {};              // the volumes, eased toward level_
    Env master_;                            // pausing: down over ⅓ s
    bool wasPlaying_ = false, wasOn_[kLayers] = {};
    Env bus_[kLayers];                      // each layer's fade-in after a pause or from 0
    Biquad musLp_[2], nzHp_[2], nzLp_[2];
    // the soundscape the music plays through, and up to two it left still ringing out (frames left in each)
    std::unique_ptr<ScapeChain> scape_, ringing_[2];
    int64_t ringLeft_[2] = {0, 0};
    double musRate_ = 1;                    // the songs' speed under it
    void adoptScape();
    void retire(std::unique_ptr<ScapeChain>& c);
    // a group of voices taking turns: the music's two
    struct Group {
        std::vector<std::unique_ptr<Voice>> v;
        int cur = -1;                       // the one playing, −1 none
        double fadeIn = 1.5, cross = 0.5;   // seconds
        std::atomic<int> started{0};        // counts the voices it started, for the worker's events
        std::atomic<int> last{-1};          // the one it started last
    } music_;
    std::atomic<double> songPos_{0}, songDur_{0};
    // the steering: wanted (any thread) and where the callback has it
    std::atomic<bool> steerOn_{false};
    std::atomic<float> warmth_{0}, padHz_{0};
    void steerMusic(float* m, int n, int64_t t0);
    double depth_ = 0, warm_ = 0;
    float hpX_[2] = {0, 0}, hpY_[2] = {0, 0};
    double padPh_[3] = {0, 0, 0}, padNow_ = 0, padFade_ = 0;
    Biquad padLp_;
    // the ambience's copy: a ring the audio callback writes at half rate (two frames averaged), read by ambienceTap
    std::vector<int16_t> tap_;
    std::atomic<int64_t> tapW_{0};
    float tapL_ = 0, tapR_ = 0;
    bool tapOdd_ = false;
    Spectrum spectrum_;

    // Rain: made by the worker the first time it's wanted
    std::unique_ptr<Rain> rain_;
    Biquad rainLp_[2];   // the 9 kHz roll-off Noise and the music play through
    std::atomic<bool> rainReady_{false};

    // ATC and the PA: a voice each, playing one exchange or announcement made whole by the loader; the worker's timing
    // (clock seconds when the next is due: −1 none yet, −2 one on its way) and its shuffled bags
    struct Speaker {
        Voice v{1 << 19};
        double due = -1;
        bool wasOn = false;
        std::vector<int> bag;
        int last = -1;
        std::atomic<int> started{0};
    } atcS_, paS_;
    std::mutex speechMu_;
    std::shared_ptr<const SpeechData> speech_;
    std::string atcBase_, paBase_;
    std::atomic<float> atcVol_{0}, paVol_{0};   // each one's gain at full (0 until its data is in)
    void speakWork(Speaker& S, Layer layer, double now);
    void speakRender(Speaker& S, Layer layer, float* bus, int n, int64_t t0);
    bool speakLoad(Voice& v, const std::string& uri);

    // Noise: each ear's loop, made by the worker the first time it's wanted
    std::vector<float> nzL_, nzR_;
    std::atomic<bool> nzReady_{false};
    int64_t nzPos_[2] = {0, 0};
    Env nzFade_;

    // Box Fan and HVAC: each ear's loop, made by the worker the first time it's wanted; the HVAC's slow swell
    struct BedLoops {
        std::vector<float> ear[2];
        std::atomic<bool> ready{false};
        int64_t pos[2] = {0, 0};
    } beds_[kBeds];
    Breath breath_;
    float breathGain_ = 1;

    // the worker's
    int musicStartedSeen_ = 0;
    std::mutex cueMu_;
    std::deque<std::tuple<std::string, std::string, float, double>> cues_;   // id, uri, gain, start (s)
    std::vector<float> scratch_;
    double phase_[2];

    // soundscapes between threads: the app's newest choice for the audio callback, and the ones the callback is done
    // with, for the worker to free
    std::mutex scapeMu_;
    std::vector<ScapeSpec> scapes_;
    std::atomic<ScapeChain*> nextScape_{nullptr};
    std::atomic<ScapeChain*> spent_[8] = {};

    // the loader's jobs
    struct Job { Voice* v; std::string uri; double at; int event; };
    std::mutex jobMu_;
    std::condition_variable jobCv_;
    std::deque<Job> jobs_;
    bool stopping_ = false;
};

}  // namespace mc
