// The radio's sound engine: the music, Storm and Noise mixed in one audio callback, the way the game's Web Audio
// graph mixes them.
//
// Three kinds of thread meet here:
// - the audio callback (render): mixes whatever voices are playing; never blocks, never allocates;
// - the worker (work, called about five times a second): keeps every voice's ring topped up from its decoder, lets go
//   of voices that finished, times the storm and tells the app what changed;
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

#include "dsp.h"
#include "ring.h"
#include "scape.h"
#include "source.h"

namespace mc {

// what the engine tells the app
enum Event {
    kMusicStarted = 1,  // a song started playing (id)
    kMusicNeeded = 2,   // a music voice is free: send the next song
    kMusicFailed = 3,   // a song couldn't be opened (id): send another
};
using EventSink = std::function<void(int event, const std::string& id)>;

enum Layer { kMusic = 0, kStorm = 1, kNoise = 2, kLayers = 3 };

// The storm's recordings (data/storm.js, made by tools/storm.py): the bed's file and length, and the claps' file,
// their gain over the bed and each one's [start, length] in seconds.
struct StormData {
    std::string bedUri, thunderUri;
    double bedSecs = 0, lufs = -28.7, clapGain = 1;
    std::vector<std::pair<double, double>> claps;
};

struct Voice {
    enum State { Idle, Loading, Ready, Playing, Done };
    explicit Voice(int ringFrames) : ring(ringFrames) {}
    Ring ring;
    std::atomic<int> st{Idle};
    std::atomic<bool> eof{false};
    // set before it's Ready
    std::unique_ptr<PcmSource> src;
    std::string id;
    float gain = 1;                // its level at full
    int64_t stopAt = INT64_MAX;    // source frames from its start: where it hands over (music, bed) or ends (a clap)
    int64_t decodeTo = INT64_MAX;  // source frames worth decoding
    double rate = 1;               // source frames per frame (a clap's speed)
    float lpHz = 0, pan = 0;       // a clap's dulling and side; 0 Hz: no filter
    // the worker's count of frames decoded
    int64_t decoded = 0;
    // the audio callback's
    int64_t pos = 0;               // source frames played
    double frac = 0;
    Env env;
    bool fading = false;
    Biquad lp[2];
    bool exhausted() const { return eof.load(std::memory_order_acquire) && ring.readable() < 2; }
};

class Engine {
public:
    Engine(SourceMaker maker, EventSink sink, StormData storm, uint32_t seed);
    ~Engine();

    // the app's commands (any thread)
    void play();
    void pause();
    bool playing() const { return playing_.load(); }
    void setLevel(Layer layer, float level);   // 0 to 10, 5 the middle
    float level(Layer layer) const { return level_[layer].load(); }
    void cueMusic(const std::string& id, const std::string& uri, float gain);
    void skip();
    void setDuck(float gain);                  // another app speaking over it: the whole radio at this gain
    // the soundscapes the music can play through (tools/radio-data.mjs's text), then the one it plays through now:
    // the change is heard at once, the old one's room ringing out under the new; false if there's no such one
    void setScapes(const std::string& text);
    bool setScape(const std::string& id);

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
    // any voice still loading, and how many claps have played (for the tests)
    bool loading() const;
    int clapsStarted() const { return clapsStarted_.load(); }
    // the storm's clock, in seconds (the tests run it on rendered frames instead of the wall)
    void setClock(std::function<double()> clock) { clock_ = std::move(clock); }

private:
    struct Group;
    void mixVoice(Voice& v, float* bus, int n, int64_t t0);
    void runGroup(Group& g, float* bus, int n, int64_t t0);
    void recycle(Voice& v);
    void queueLoad(Voice* v, std::string uri, double at, int event);
    void stormWork(double now);
    void bedCue(Voice& v, double now);
    bool clap(double now);
    double mood(double t);
    double clock() const;

    SourceMaker maker_;
    EventSink sink_;
    StormData storm_;
    Rng rng_;
    double t0_;
    std::function<double()> clock_;

    // the layers
    std::atomic<bool> playing_{false}, quiet_{true}, skip_{false};
    std::atomic<float> level_[kLayers];
    std::atomic<float> duck_{1};
    std::atomic<int64_t> now_{0};

    // the audio callback's own
    std::vector<float> mus_, amb_, nz_;
    float lvl_[kLayers] = {0, 0, 0};       // the volumes, eased toward level_
    Env master_;                            // pausing: down over ⅓ s
    bool wasPlaying_ = false, wasOn_[kLayers] = {false, false, false};
    Env bus_[kLayers];                      // each layer's fade-in after a pause or from 0
    Biquad musLp_[2], nzHp_[2], nzLp_[2];
    // the soundscape the music plays through, and up to two it left still ringing out (frames left in each)
    std::unique_ptr<ScapeChain> scape_, ringing_[2];
    int64_t ringLeft_[2] = {0, 0};
    double musRate_ = 1;                    // the songs' speed under it
    void adoptScape();
    void retire(std::unique_ptr<ScapeChain>& c);
    // a group of voices taking turns: the music's two and the storm bed's two
    struct Group {
        std::vector<std::unique_ptr<Voice>> v;
        int cur = -1;                       // the one playing, −1 none
        double fadeIn = 1.5, cross = 0.5;   // seconds
        std::atomic<int> started{0};        // counts the voices it started, for the worker's events
        std::atomic<int> last{-1};          // the one it started last
    } music_, bed_;
    std::vector<std::unique_ptr<Voice>> claps_;
    std::atomic<int> clapsStarted_{0};

    // Noise: each ear's loop, made by the worker the first time it's wanted
    std::vector<float> nzL_, nzR_;
    std::atomic<bool> nzReady_{false};
    int64_t nzPos_[2] = {0, 0};
    Env nzFade_;

    // the worker's
    int musicStartedSeen_ = 0;
    std::mutex cueMu_;
    std::deque<std::tuple<std::string, std::string, float>> cues_;
    std::vector<float> scratch_;
    double clapNext_ = 0, clapSeen_ = -1e9;
    std::vector<int> clapBag_;
    int clapLast_ = -1;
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
