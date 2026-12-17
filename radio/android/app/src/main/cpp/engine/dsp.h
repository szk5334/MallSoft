// The engine's building blocks, each a model of the Web Audio node or game code it stands in for, so the radio sounds
// as the game does: the biquad filters, the stereo panner, the gain curves and the noise's loops; and a slowed reader.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

namespace mc {

constexpr int kRate = 48000;
constexpr double kPi = 3.14159265358979323846;

// A biquad as Web Audio computes it (low- or high-pass at Q = the Butterworth's), in direct form I, one per channel.
struct Biquad {
    double b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
    double x1 = 0, x2 = 0, y1 = 0, y2 = 0;

    // The game passes Q as −3.01 dB (20·log10(√½)); Web Audio's alpha is ½·sin(w0)·10^(−Q/20).
    void set(bool high, double hz, double fs = kRate) {
        double w0 = 2 * kPi * std::fmin(hz, fs / 2) / fs, c = std::cos(w0), alpha = 0.5 * std::sin(w0) * std::sqrt(2.0);
        double a0 = 1 + alpha;
        if (high) { b0 = (1 + c) / 2; b1 = -(1 + c); } else { b0 = (1 - c) / 2; b1 = 1 - c; }
        b2 = b0;
        b0 /= a0; b1 /= a0; b2 /= a0; a1 = -2 * c / a0; a2 = (1 - alpha) / a0;
    }
    void lowpass(double hz) { set(false, hz); }
    void highpass(double hz) { set(true, hz); }
    void reset() { x1 = x2 = y1 = y2 = 0; }
    inline float run(float x) {
        double y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
        x2 = x1; x1 = x; y2 = y1; y1 = y;
        return (float) y;
    }
};

// Web Audio's StereoPannerNode on a stereo input: the far side folds into the near one at equal power.
inline void pan(float pan, float& l, float& r) {
    if (pan <= 0) {
        double x = (pan + 1) * kPi / 2, gl = std::cos(x), gr = std::sin(x);
        float L = l + (float) (r * gl), R = (float) (r * gr); l = L; r = R;
    } else {
        double x = pan * kPi / 2, gl = std::cos(x), gr = std::sin(x);
        float L = (float) (l * gl), R = r + (float) (l * gr); l = L; r = R;
    }
}

// A gain that moves along a curve: `n` points spread over `len` frames, read between them in straight lines as
// Web Audio's setValueCurveAtTime does, holding the last after. A ramp is a curve of two points.
struct Env {
    float pts[32] = {1};
    int n = 1;
    int64_t at = 0, len = 0;   // frames: where the curve starts on its clock, and how long it runs

    float value(int64_t t) const {
        if (n == 1 || t >= at + len) return pts[n - 1];
        if (t <= at) return pts[0];
        double u = (double) (t - at) / len * (n - 1);
        int k = (int) u;
        return (float) (pts[k] + (pts[k + 1] - pts[k]) * (u - k));
    }
    bool done(int64_t t) const { return n == 1 || t >= at + len; }
    void hold(float v) { pts[0] = v; n = 1; }
    void ramp(float from, float to, int64_t start, int64_t frames) {
        pts[0] = from; pts[1] = to; n = 2; at = start; len = std::max<int64_t>(1, frames);
    }
    // The loop players' crossfade: v·sin (in) or v·cos (out) over a quarter turn, in 32 points.
    void cross(bool in, float v, int64_t start, int64_t frames) {
        for (int i = 0; i < 32; i++) {
            double u = i / 31.0;
            pts[i] = (float) (v * (in ? std::sin(u * kPi / 2) : std::cos(u * kPi / 2)));
        }
        n = 32; at = start; len = std::max<int64_t>(1, frames);
    }
};

// One ear of Noise: white noise (xorshift from seed) through six one-pole low-passes summed with weights that tilt it
// −4.5 dB an octave; settled 1 s before it starts, its first ½ s faded at equal power from what came after its end, so
// it loops without a seam.
inline std::vector<float> noiseLoop(double fs, double secs, uint32_t seed) {
    const double F[6] = {8, 32, 128, 512, 2048, 8192}, W[6] = {1, 0.10207, 0.04078, 0.01337, 0.00524, 0.00175};
    double p[6], q[6], y[6] = {0};
    for (int k = 0; k < 6; k++) { p[k] = std::exp(-2 * kPi * F[k] / fs); q[k] = 1 - p[k]; }
    const int64_t n = std::llround(secs * fs), x = std::llround(0.5 * fs), w = std::llround(1.0 * fs);
    std::vector<float> a(n + x);
    int32_t s = (int32_t) seed ? (int32_t) seed : 1;
    for (int64_t t = -w; t < n + x; t++) {
        s ^= (int32_t) ((uint32_t) s << 13); s ^= (int32_t) ((uint32_t) s >> 17); s ^= (int32_t) ((uint32_t) s << 5);
        double u = s / 2147483648.0, v = 0;
        for (int k = 0; k < 6; k++) { y[k] = q[k] * u + p[k] * y[k]; v += W[k] * y[k]; }
        if (t >= 0) a[t] = (float) v;
    }
    for (int64_t t = 0; t < x; t++) {
        double r = kPi / 2 * t / x;
        a[t] = (float) ((double) a[n + t] * std::cos(r) + (double) a[t] * std::sin(r));
    }
    a.resize(n);
    return a;
}

// mulberry32, as the game's rng(): a seeded draw in [0, 1)
struct Rng {
    uint32_t a;
    explicit Rng(uint32_t seed) : a(seed) {}
    double operator()() {
        a += 0x6D2B79F5u;
        uint32_t t = a;
        t = (t ^ (t >> 15)) * (1u | a);
        t = (t + ((t ^ (t >> 7)) * (61u | t))) ^ t;
        return ((t ^ (t >> 14))) / 4294967296.0;
    }
    double in(double lo, double hi) { return lo + (*this)() * (hi - lo); }
};

// A stream read at `rate` of its frames a frame (below 1: slowed, as Vapor's rain), between frames in a straight
// line. fill(buf, n) adds the stream's next n stereo frames to buf, which comes zeroed.
class Slowed {
public:
    // room for reads of up to n frames (not on the audio thread, unless it must grow)
    void reserve(int n) { if ((int) buf_.size() < 2 * (n + 4)) buf_.resize(2 * (n + 4)); }
    template <class Fill>
    void read(Fill fill, float* out, int n, double rate) {
        if (rate == 1 && have_ == 0) {   // at speed, with nothing held: straight through
            std::memset(out, 0, sizeof(float) * 2 * n);
            fill(out, n);
            return;
        }
        const int need = (int) (phase_ + (n - 1) * rate) + 2;
        if (need > have_) {
            std::memset(buf_.data() + 2 * have_, 0, sizeof(float) * 2 * (need - have_));
            fill(buf_.data() + 2 * have_, need - have_);
            have_ = need;
        }
        const float* b = buf_.data();
        for (int i = 0; i < n; i++) {
            const double p = phase_ + i * rate;
            const int k = (int) p;
            const float f = (float) (p - k);
            out[2 * i] = b[2 * k] + (b[2 * k + 2] - b[2 * k]) * f;
            out[2 * i + 1] = b[2 * k + 1] + (b[2 * k + 3] - b[2 * k + 1]) * f;
        }
        const double next = phase_ + n * rate;
        const int drop = std::min((int) next, have_);
        std::memmove(buf_.data(), buf_.data() + 2 * drop, sizeof(float) * 2 * (have_ - drop));
        have_ -= drop;
        phase_ = next - drop;
    }

private:
    std::vector<float> buf_;
    int have_ = 0;
    double phase_ = 0;
};

}  // namespace mc
