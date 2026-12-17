// The radio's voices: air traffic control (the game's view/atc.js) and the store's PA (view/pa.js). Each exchange or
// announcement is made whole, ahead of its turn, on the loader's thread: its clean speech clips put through the radio
// or the paging system, as the game's Web Audio graph does it, into one buffer the engine then plays like a song.
// Nothing runs between them.
#pragma once
#include <cstdint>
#include <functional>
#include <memory>
#include <string>
#include <vector>

#include "dsp.h"
#include "source.h"

namespace mc {

// The game's data (data/atc.js and data/pa.js), as tools/radio-data.mjs writes it.
struct SpeechData {
    // the VHF radio (ATC_R)
    double cutoff[2] = {1932, 700}, highpass[2] = {300, 450}, hiss[2] = {0.075, 0.335}, drive[2] = {3.2, 6.2},
           voice[2] = {1, 0.55}, flutterFrom = 0.25, flutterDepth = 0.75, dropoutsFrom = 0.6, cracklePerS = 30,
           burst = 1.3, click = 0.12, tail[2] = {0.07, 0.16}, lead[2] = {0.04, 0.12}, hetHz = 1150, hetWobble = 40,
           hetLevel = 0.09, master = 0.16;
    std::vector<std::vector<double>> mix;       // ATC_MIX: [weight, lowest q, highest q]
    double gap[2] = {0.2, 0.4}, clickGap = 0.09, wait[2] = {22, 46}, het = 0.08, atcLufs = -25.8;
    // ATC_X: each exchange's transmissions, [clip, lowest q, highest q] (clip 0: a double mic click)
    struct Tx { int clip; double lo, hi; };
    std::vector<std::vector<Tx>> exchanges;
    // PA_LIVE ('1' a live page, '0' a recorded message, clip 1 on) and PA_LUFS
    std::string paLive;
    double paLufs = -6.3;
};
// lines: "atc_r" and its values in the order above; "atc_mix w lo hi"; "atc gap0 gap1 clickGap wait0 wait1 het
// lufs"; "atc_x" and a transmission's three values after another; "pa live lufs"
SpeechData parseSpeech(const std::string& text);

// The game's draws (view/atc.js atcRng): u() in [0, 1); uni(a, b); int(a, b) in [a, b); norm(m, s) by Box–Muller,
// a spare kept.
class Draws {
public:
    explicit Draws(std::function<double()> u) : u_(std::move(u)) {}
    double u() { return u_(); }
    double uni(double a, double b) { return a + (b - a) * u_(); }
    int in(int a, int b) { return a + (int) std::floor(u_() * (b - a)); }
    double norm(double m, double s);
private:
    std::function<double()> u_;
    bool has_ = false;
    double spare_ = 0;
};

// A clip's speech, decoded: mono at 48 kHz.
using ClipLoader = std::function<bool(const std::string& uri, std::vector<float>& out)>;

// The parts, for the tests: one transmission before the chain (atcTx, at 24 kHz) and the page's phone line (paLine,
// at 8 kHz).
struct AtcKeyed { std::vector<double> x, tail; };
AtcKeyed atcTx(const SpeechData& D, const std::vector<float>* sp, double q, bool het, Draws& g);
std::vector<double> paLine(const std::vector<float>& sp, Draws& g, double feed, int& pre);
// one transmission whole at 48 kHz: keyed, through the radio's chain, then its key-off tail (atcPlayTx); sp at 24 kHz
std::vector<double> atcTransmission(const SpeechData& D, const std::vector<float>* sp, double q, bool het, Draws& g);
// one announcement whole at 48 kHz, stereo interleaved (paSched): sp at 8 kHz for a live page, 24 kHz for a recorded
// message
void paAnnounce(bool live, const std::vector<float>& sp, Draws& g, std::vector<float>& out, double feed = 1.0 / 15);
// 48 kHz speech brought down to rate (a windowed-sinc low-pass, then every n-th sample)
std::vector<float> downsample(const std::vector<float>& x, int rate);

// One exchange (ATC) made whole at 48 kHz, mono: its clips from load, its qualities and the stepped-on call drawn from g.
bool renderAtc(const SpeechData& D, int exchange, Draws& g, const ClipLoader& load, const std::string& clipBase,
               std::vector<float>& out);
// One announcement (PA) made whole at 48 kHz, stereo interleaved, until its room has rung out.
bool renderPa(const SpeechData& D, int clip, Draws& g, const ClipLoader& load, const std::string& clipBase,
              std::vector<float>& out, double feed = 1.0 / 15);
// the clip's uri: base + its number, three digits, + ".webm"
std::string clipUri(const std::string& base, int clip);

// A finished buffer played as a voice's source (mono goes to both ears).
class BufferSource : public PcmSource {
public:
    BufferSource(std::vector<float> pcm, int channels) : pcm_(std::move(pcm)), ch_(channels) {}
    bool open() override { return true; }
    double duration() const override { return pcm_.size() / (double) ch_ / kRate; }
    bool seek(double) override { return false; }
    int decode(float* out, int max) override;
private:
    std::vector<float> pcm_;
    int ch_;
    size_t pos_ = 0;
};

}  // namespace mc
