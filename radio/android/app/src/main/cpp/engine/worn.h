// Mall's music as a mall heard it in the 1970s: a worn background-music tape (quarter-inch, 1⅞ ips, mono, played for
// years) on the mall's own sound system, a grid of small ceiling cones on a 70 V line. Two soundscape stages:
// "oldtape" and "cones" (scape.h).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

#include "dsp.h"

namespace mc {

// A slow random wander with a standard deviation of about 1: a fresh draw every 1/hz s, met in straight lines, then
// smoothed by a one-pole low-pass at hz.
struct Wander {
    double a = 0, b = 0, y = 0, k = 0, step = 0, p = 0;
    int left = 0, every = 1;
    uint32_t s = 1;
    void set(double hz, uint32_t seed) {
        s = seed | 1u; every = std::max(1, (int) (kRate / hz)); p = std::exp(-2 * kPi * hz / kRate);
        a = draw(); b = draw(); left = every; k = 0; y = a;
    }
    double draw() {
        double u = 0;   // the sum of four uniform draws: near-Gaussian, standard deviation 1
        for (int i = 0; i < 4; i++) { s ^= s << 13; s ^= s >> 17; s ^= s << 5; u += s / 4294967296.0 - 0.5; }
        return u * std::sqrt(3.0);
    }
    inline double next() {
        if (--left <= 0) { a = b; b = draw(); left = every; k = 0; }
        double v = a + (b - a) * (k++ / every);
        y = v + p * (y - v);
        return y * 1.25;   // the smoothing takes about a fifth off the spread
    }
};

// A delay read at a moving, fractional delay, between samples in a straight line.
struct TapeDelay {
    std::vector<float> b;
    int w = 0, n = 0;
    void init(double maxSecs) { n = (int) std::ceil(maxSecs * kRate) + 4; b.assign(n, 0.f); w = 0; }
    inline float run(float x, double secs) {
        b[w] = x;
        double rp = w - secs * kRate;
        if (rp < 0) rp += n;
        int i = (int) rp, j = i + 1 == n ? 0 : i + 1;
        float y = (float) (b[i] + (b[j] - b[i]) * (rp - i));
        if (++w == n) w = 0;
        return y;
    }
};

// A first-order high-pass, as an RC.
struct OnePoleHp {
    double a = 0, x1 = 0, y1 = 0;
    void set(double hz) { double rc = 1 / (2 * kPi * hz); a = rc / (rc + 1.0 / kRate); }
    inline double run(double x) { double y = a * (y1 + x - x1); x1 = x; y1 = y; return y; }
};

// A soft saturation, tanh(k·x)/k with x in units of `level`, as a table read in straight lines (held past ±4).
struct Soft {
    std::vector<float> c;
    double level = 1;
    void set(double k, double lv) {
        level = lv; c.resize(4097);
        for (int i = 0; i < 4097; i++) { double x = i / 512.0 - 4; c[i] = (float) (std::tanh(k * x) / k); }
    }
    inline float run(float x) const {
        double v = (x / level + 4) * 512;
        if (v <= 0) return (float) (c[0] * level);
        if (v >= 4096) return (float) (c[4096] * level);
        int i = (int) v;
        return (float) ((c[i] + (c[i + 1] - c[i]) * (v - i)) * level);
    }
};

// The worn tape. Levels are given against the music's own level in the chain (`level`: a song at its file's
// loudness).
// - Speed: wow from the big reels and a tired pinch roller (0.52 Hz and 0.21 Hz sines and a 0.3 Hz wander, about
//   0.3% all told), flutter from the capstan (7.3 and 11.8 Hz, and a 40 Hz jitter). The tape is read through a delay
//   that runs its speed's error backwards; the error's running sum leaks away over 8 s, so the delay stays near its
//   middle.
// - The oxide: soft saturation, the highs worn away (a Butterworth low-pass at 5.2 kHz and a further shelf from
//   2.6 kHz), the playback head's low bump about 100 Hz.
// - Print-through: the layer wound over it on the reel, 1.9 s on, faint and dull.
// - Dropouts, every 9 s or so: 40 to 280 ms where thin oxide loses the highs and the level sags.
// - The deck: hiss above 1.8 kHz, 60 Hz hum, nothing under 55 Hz.
class OldTape {
public:
    void init(double level, uint32_t seed) {
        level_ = level; seed_ = seed | 1u;
        d_.init(0.08);
        wow_[0].set(0.52, 1.0, 1); wow_[1].set(0.21, 0.0, 1);
        flut_[0].set(7.3, 0.0, 1); flut_[1].set(11.8, 2.0, 1);
        hum_.set(60, 0, 1);
        wander_.set(0.3, seed_ * 3 + 1); jitter_.set(40, seed_ * 5 + 3);
        leak_ = std::exp(-1.0 / (8 * kRate));
        print_.assign((size_t) (1.9 * kRate), 0.f); pw_ = 0;
        printLp_.lowpass(3000);
        soft_.set(1.6, level);
        lp_.lowpass(5200); shelf_.set(2600); bump_ = bandpass(99, 1.41);
        dropHp_.highpass(1500); hissHp_.set(1800); out_.highpass(55);
        nextDrop_ = (int64_t) (draw() * 6 * kRate + 2 * kRate);
    }
    inline float run(float x) {
        // the speed's error, as a share; the read position runs it backwards
        double e = 0.0026 * wow_[0].next() + 0.0014 * wow_[1].next() + 0.0009 * wander_.next()
                 + 0.0006 * flut_[0].next() + 0.0003 * flut_[1].next() + 0.00015 * jitter_.next();
        sum_ = sum_ * leak_ - e;
        double dt = std::fmin(0.07, std::fmax(0.004, 0.03 + sum_ / kRate));
        float y = d_.run(x, dt);
        // print-through, from the layer beside it on the reel
        float pr = print_[pw_];
        print_[pw_] = y; if (++pw_ == (int) print_.size()) pw_ = 0;
        y += 0.006f * printLp_.run(pr);
        // the oxide
        y = soft_.run(y);
        float w = lp_.run(y);
        w = (float) (w - 0.35 * shelf_.run(w));
        w += 0.12f * bump_.run(w);
        // a dropout
        float cut = 0, sag = 1;
        if (t_ >= nextDrop_) {
            if (dropLen_ == 0) { dropLen_ = (int64_t) ((0.04 + 0.24 * draw()) * kRate); dropHf_ = 0.6 + 0.35 * draw(); dropLv_ = 0.05 + 0.2 * draw(); }
            int64_t k = t_ - nextDrop_;
            if (k < dropLen_) {
                double h = 0.5 - 0.5 * std::cos(2 * kPi * k / dropLen_);
                cut = (float) (h * dropHf_); sag = (float) (1 - h * dropLv_);
            } else {
                dropLen_ = 0;
                nextDrop_ = t_ + (int64_t) (-std::log(1 - 0.999 * draw()) * 9 * kRate);
            }
        }
        float hf = dropHp_.run(w);
        w = (w - cut * hf) * sag;
        // the deck
        s_ ^= s_ << 13; s_ ^= s_ >> 17; s_ ^= s_ << 5;
        double n = (s_ / 4294967296.0 - 0.5) * 3.4641;   // unit variance
        w += (float) (hissHp_.run(n) * 0.0098 * level_ + hum_.next() * 0.0012 * level_);
        t_++;
        if (++tick_ == kRate) {
            tick_ = 0;
            for (auto* q : {&wow_[0], &wow_[1], &flut_[0], &flut_[1], &hum_}) q->renorm();
        }
        return out_.run(w);
    }

private:
    struct Rot {   // a unit sine, turned by a rotation each sample
        double c = 0, s = 1, cr = 1, sr = 0;
        void set(double hz, double ph, double) { c = std::sin(ph); s = std::cos(ph); cr = std::cos(2 * kPi * hz / kRate); sr = std::sin(2 * kPi * hz / kRate); }
        inline double next() { double v = c, nc = c * cr + s * sr, ns = s * cr - c * sr; c = nc; s = ns; return v; }
        void renorm() { double m = 1 / std::sqrt(c * c + s * s); c *= m; s *= m; }
    };
    static Biquad bandpass(double hz, double Q) {   // constant 0 dB peak
        Biquad q; double w0 = 2 * kPi * hz / kRate, al = std::sin(w0) / (2 * Q), c = std::cos(w0), a0 = 1 + al;
        q.b0 = al / a0; q.b1 = 0; q.b2 = -al / a0; q.a1 = -2 * c / a0; q.a2 = (1 - al) / a0;
        return q;
    }
    double draw() { r_ ^= r_ << 13; r_ ^= r_ >> 17; r_ ^= r_ << 5; return r_ / 4294967296.0; }
    double level_ = 1, sum_ = 0, leak_ = 1, dropHf_ = 0, dropLv_ = 0;
    uint32_t seed_ = 1, s_ = 0x2545F491u, r_ = 0x9E3779B9u;
    TapeDelay d_;
    Rot wow_[2], flut_[2], hum_;
    Wander wander_, jitter_;
    std::vector<float> print_;
    int pw_ = 0, tick_ = 0;
    Biquad printLp_, lp_, bump_, dropHp_, out_;
    OnePoleHp shelf_, hissHp_;
    Soft soft_;
    int64_t t_ = 0, nextDrop_ = 0, dropLen_ = 0;
};

// The mall's ceiling speakers within earshot: five 8-inch cones on a grid at 2.2× a 4.5 m ceiling, each at its own
// distance (so its own delay and level), with its own honk (a 0.9–1.35 kHz bump), its own top (lower the farther off
// it hangs) and its own side. Fed mono through the line transformer's soft give on loud bass; out come the cones as
// you hear them and their sum, which is what the room is fed.
class Cones {
public:
    // [delay s, gain, low-pass Hz, bump Hz, bump dB, pan −1 to 1]
    static constexpr double kCone[5][6] = {
        {0.0, 0.805, 5606, 909, 6.9, -0.258},
        {0.00433, 0.599, 4463, 1355, 5.3, -0.208},
        {0.01267, 0.539, 3335, 1243, 5.5, 0.8},
        {0.01539, 0.505, 3115, 1249, 6.4, 0.8},
        {0.01924, 0.412, 2870, 1267, 5.2, -0.8},
    };
    void init(double level) {
        soft_.set(1.3, level);
        hp_.highpass(140);
        buf_.assign(1024, 0.f); w_ = 0;
        for (int i = 0; i < 5; i++) {
            const double* k = kCone[i];
            at_[i] = (int) std::lround(k[0] * kRate);
            g_[i] = (float) k[1];
            lp_[i].lowpass(k[2]);
            double w0 = 2 * kPi * k[3] / kRate, A = std::pow(10.0, k[4] / 40), al = std::sin(w0) / (2 * 1.2), c = std::cos(w0), a0 = 1 + al / A;
            pk_[i].b0 = (1 + al * A) / a0; pk_[i].b1 = -2 * c / a0; pk_[i].b2 = (1 - al * A) / a0; pk_[i].a1 = -2 * c / a0; pk_[i].a2 = (1 - al / A) / a0;
            double p = (k[5] + 1) / 2;
            gl_[i] = (float) std::sqrt(1 - p); gr_[i] = (float) std::sqrt(p);
        }
    }
    // x mono in; the cones as heard (l, r) and their sum for the room
    inline void run(float x, float& l, float& r, float& sum) {
        buf_[w_] = hp_.run(soft_.run(x));
        l = r = sum = 0;
        for (int i = 0; i < 5; i++) {
            float c = lp_[i].run(pk_[i].run(buf_[(w_ - at_[i]) & 1023])) * g_[i];
            l += c * gl_[i]; r += c * gr_[i]; sum += c;
        }
        w_ = (w_ + 1) & 1023;
    }

private:
    Soft soft_;
    Biquad hp_, lp_[5], pk_[5];
    std::vector<float> buf_;
    int w_ = 0, at_[5] = {};
    float g_[5] = {}, gl_[5] = {}, gr_[5] = {};
};

}  // namespace mc
