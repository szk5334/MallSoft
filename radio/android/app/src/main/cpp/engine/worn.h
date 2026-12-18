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

// A biquad in floats, transposed direct form II: the cheap one for sound that's worn anyway.
struct FBiquad {
    float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
    void from(const Biquad& q) { b0 = (float) q.b0; b1 = (float) q.b1; b2 = (float) q.b2; a1 = (float) q.a1; a2 = (float) q.a2; }
    inline float run(float x) { float y = b0 * x + z1; z1 = b1 * x - a1 * y + z2; z2 = b2 * x - a2 * y; return y; }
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
//   middle. The speed is worked out every 32 samples (1.5 kHz, far above its fastest part) and met in straight lines.
// - The oxide: soft saturation, the highs worn away (a Butterworth low-pass at 5.2 kHz and a further shelf from
//   2.6 kHz), the playback head's low bump about 100 Hz.
// - Print-through: the layer wound over it on the reel, 1.9 s on, faint and dull.
// - Dropouts, every 9 s or so: 40 to 280 ms where thin oxide loses the highs and the level sags.
// - The deck: hiss above 1.8 kHz, 60 Hz hum, nothing under 55 Hz.
class OldTape {
public:
    static constexpr int kStep = 32;
    void init(double level, uint32_t seed) {
        level_ = (float) level; seed_ = seed | 1u;
        d_.init(0.08);
        const double hz[5] = {0.52, 0.21, 7.3, 11.8, 60}, ph[5] = {1.0, 0.0, 0.0, 2.0, 0.0};
        for (int i = 0; i < 4; i++) rot_[i].set(hz[i] * kStep, ph[i], 0);   // turned once a step
        hum_.set(60, 0, 0);
        wander_.set(0.3 * kStep, seed_ * 3 + 1); jitter_.set(40 * kStep, seed_ * 5 + 3);
        leak_ = std::exp(-1.0 * kStep / (8 * kRate));
        print_.assign((size_t) (1.9 * kRate), 0.f); pw_ = 0;
        printK_ = (float) std::exp(-2 * kPi * 3000 / kRate);
        soft_.set(1.6, level);
        Biquad q; q.lowpass(5200); lp_.from(q); bump_.from(bandpass(99, 1.41));
        q.highpass(1500); dropHp_.from(q); q.highpass(55); out_.from(q);
        shelfA_ = (float) hpCoef(2600); hissA_ = (float) hpCoef(1800);
        nextDrop_ = (int64_t) (draw() * 6 * kRate + 2 * kRate);
        dt_ = dtTo_ = 0.03;
    }
    inline float run(float x) {
        // the speed's error, as a share, once a step; the read position runs it backwards
        if (--left_ <= 0) {
            left_ = kStep;
            double e = 0.0026 * rot_[0].next() + 0.0014 * rot_[1].next() + 0.0009 * wander_.next()
                     + 0.0006 * rot_[2].next() + 0.0003 * rot_[3].next() + 0.00015 * jitter_.next();
            sum_ = sum_ * leak_ - e * kStep;
            dt_ = dtTo_;
            dtTo_ = std::fmin(0.07, std::fmax(0.004, 0.03 + sum_ / kRate));
            dd_ = (dtTo_ - dt_) / kStep;
            if (++turns_ == 1500) { turns_ = 0; for (auto& q : rot_) q.renorm(); hum_.renorm(); }
        }
        dt_ += dd_;
        float y = d_.run(x, dt_);
        // print-through, from the layer beside it on the reel
        float pr = print_[pw_];
        print_[pw_] = y; if (++pw_ == (int) print_.size()) pw_ = 0;
        pz_ = pr + printK_ * (pz_ - pr);
        y += 0.006f * pz_;
        // the oxide
        y = soft_.run(y);
        float w = lp_.run(y);
        float sh = shelfA_ * (sy_ + w - sx_); sx_ = w; sy_ = sh;
        w -= 0.35f * sh;
        w += 0.12f * bump_.run(w);
        // a dropout: the highs taken out while it lasts (the filter wakes with it: its share starts at 0)
        if (t_ >= nextDrop_) {
            if (dropLen_ == 0) { dropLen_ = (int64_t) ((0.04 + 0.24 * draw()) * kRate); dropHf_ = 0.6 + 0.35 * draw(); dropLv_ = 0.05 + 0.2 * draw(); }
            int64_t k = t_ - nextDrop_;
            if (k < dropLen_) {
                float h = (float) (0.5 - 0.5 * std::cos(2 * kPi * k / dropLen_));
                w = (w - h * (float) dropHf_ * dropHp_.run(w)) * (1 - h * (float) dropLv_);
            } else {
                dropLen_ = 0; dropHp_.z1 = dropHp_.z2 = 0;
                nextDrop_ = t_ + (int64_t) (-std::log(1 - 0.999 * draw()) * 9 * kRate);
            }
        }
        // the deck: hiss and hum
        s_ ^= s_ << 13; s_ ^= s_ >> 17; s_ ^= s_ << 5;
        float n = (float) ((int32_t) s_) * (3.4641f / 4294967296.0f);   // unit variance
        float hs = hissA_ * (hy_ + n - hx_); hx_ = n; hy_ = hs;
        w += (hs * 0.0098f + (float) hum_.next() * 0.0012f) * level_;
        t_++;
        return out_.run(w);
    }

private:
    struct Rot {   // a unit sine, turned by a rotation each call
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
    static double hpCoef(double hz) { double rc = 1 / (2 * kPi * hz); return rc / (rc + 1.0 / kRate); }
    double draw() { r_ ^= r_ << 13; r_ ^= r_ >> 17; r_ ^= r_ << 5; return r_ / 4294967296.0; }
    float level_ = 1, printK_ = 0, pz_ = 0, shelfA_ = 0, sx_ = 0, sy_ = 0, hissA_ = 0, hx_ = 0, hy_ = 0;
    double sum_ = 0, leak_ = 1, dropHf_ = 0, dropLv_ = 0, dt_ = 0.03, dtTo_ = 0.03, dd_ = 0;
    uint32_t seed_ = 1, s_ = 0x2545F491u, r_ = 0x9E3779B9u;
    TapeDelay d_;
    Rot rot_[4], hum_;
    Wander wander_, jitter_;
    std::vector<float> print_;
    int pw_ = 0, left_ = 0, turns_ = 0;
    FBiquad lp_, bump_, dropHp_, out_;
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
        Biquad q; q.highpass(140); hp_.from(q);
        for (int i = 0; i < 5; i++) {
            const double* k = kCone[i];
            at_[i] = (int) std::lround(k[0] * kRate);
            // the bump, then the top, as one fourth-order filter: two biquads in a row, each lane a cone
            double w0 = 2 * kPi * k[3] / kRate, A = std::pow(10.0, k[4] / 40), al = std::sin(w0) / (2 * 1.2), c = std::cos(w0), a0 = 1 + al / A;
            set(0, i, (1 + al * A) / a0, -2 * c / a0, (1 - al * A) / a0, -2 * c / a0, (1 - al / A) / a0);
            q.lowpass(k[2]); set(1, i, q.b0 * k[1], q.b1 * k[1], q.b2 * k[1], q.a1, q.a2);   // its level in the top's
            double p = (k[5] + 1) / 2;
            gl_[i] = (float) std::sqrt(1 - p); gr_[i] = (float) std::sqrt(p);
        }
    }
    // x mono in; the cones as heard (l, r) and their sum for the room
    inline void run(float x, float& l, float& r, float& sum) {
        buf_[w_] = hp_.run(soft_.run(x));
        float v[kLanes];
        for (int i = 0; i < kLanes; i++) v[i] = buf_[(w_ - at_[i]) & 1023];
        for (int s = 0; s < 2; s++)
            for (int i = 0; i < kLanes; i++) {
                float y = b0_[s][i] * v[i] + z1_[s][i];
                z1_[s][i] = b1_[s][i] * v[i] - a1_[s][i] * y + z2_[s][i];
                z2_[s][i] = b2_[s][i] * v[i] - a2_[s][i] * y;
                v[i] = y;
            }
        l = r = sum = 0;
        for (int i = 0; i < kLanes; i++) { l += v[i] * gl_[i]; r += v[i] * gr_[i]; sum += v[i]; }
        w_ = (w_ + 1) & 1023;
    }

private:
    static constexpr int kLanes = 8;   // five cones, three silent lanes so the lanes run side by side
    void set(int s, int i, double b0, double b1, double b2, double a1, double a2) {
        b0_[s][i] = (float) b0; b1_[s][i] = (float) b1; b2_[s][i] = (float) b2; a1_[s][i] = (float) a1; a2_[s][i] = (float) a2;
    }
    Soft soft_;
    FBiquad hp_;
    float buf_[1024] = {};
    int w_ = 0, at_[kLanes] = {};
    float b0_[2][kLanes] = {}, b1_[2][kLanes] = {}, b2_[2][kLanes] = {}, a1_[2][kLanes] = {}, a2_[2][kLanes] = {};
    float z1_[2][kLanes] = {}, z2_[2][kLanes] = {};
    float gl_[kLanes] = {}, gr_[kLanes] = {};
};

}  // namespace mc
