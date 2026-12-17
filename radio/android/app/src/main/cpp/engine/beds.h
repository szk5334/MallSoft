// The fan beds: Box Fan and HVAC, each ear a loop made once from a seed, as Noise is.
//
// A fan is broadband air with a hump where its airflow lives, plus narrow bands at the blade-pass frequency
// (blades × rpm ÷ 60) and its harmonics, a slight wobble at the shaft's rate, and a faint motor hum. Each ear is
// drawn straight in the frequency domain (random phases under the bed's spectrum) and turned into sound with one inverse
// FFT, so the loop is seamless by construction. The 20 Hz high-pass and the 9 kHz low-pass Noise plays through are
// part of the spectrum, so playing a bed costs a copy.
#pragma once
#include <cmath>
#include <complex>
#include <cstdint>
#include <vector>

#include "dsp.h"

namespace mc {

enum Bed { kBedBoxFan = 0, kBedHvac = 1, kBeds = 2 };

constexpr int kBedLog2 = 20;                 // each ear's loop: 2^20 frames, about 21.8 s
constexpr int kBedFrames = 1 << kBedLog2;
// each bed's RMS, which puts it as loud as Noise (integrated LUFS) at the same level
constexpr double kBedRms[kBeds] = {0.005181, 0.006321};

namespace beds {

// in place, sign +1 the inverse (unscaled)
inline void fft(std::vector<std::complex<double>>& a, int sign) {
    const int n = (int) a.size();
    for (int i = 1, j = 0; i < n; i++) {
        int bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) std::swap(a[i], a[j]);
    }
    for (int len = 2; len <= n; len <<= 1) {
        const double ang = sign * 2 * kPi / len;
        const std::complex<double> wl(std::cos(ang), std::sin(ang));
        for (int i = 0; i < n; i += len) {
            std::complex<double> w(1);
            for (int j = 0; j < len / 2; j++) {
                std::complex<double> u = a[i + j], v = a[i + j + len / 2] * w;
                a[i + j] = u + v;
                a[i + j + len / 2] = u - v;
                w *= wl;
            }
        }
    }
}

inline double hump(double f, double fc, double widthOct, double gainDb) {
    double o = std::log2(std::fmax(f, 1) / fc) / widthOct;
    return std::pow(10.0, gainDb / 20 * std::exp(-0.5 * o * o));
}
inline double bump(double f, double fc, double widthOct) {
    double o = std::log2(std::fmax(f, 1) / fc) / widthOct;
    return std::exp(-0.5 * o * o);
}
inline double tilt(double f, double dbOct) { return std::pow(std::fmax(f, 10) / 100, dbOct / 6.0206); }
inline double roll(double f, double fc, double dbOct) { return f > fc ? std::pow(f / fc, -dbOct / 6.0206) : 1.0; }
inline double peaks(double f, double f0, const double* amp, int n, double width) {
    double s = 0;
    for (int k = 0; k < n; k++) { double d = (f - f0 * (k + 1)) / width; s += amp[k] * std::exp(-0.5 * d * d); }
    return s;
}
// Noise's 20 Hz high-pass and 9 kHz low-pass (2nd-order Butterworth), as magnitudes
inline double band(double f) {
    double h = 20 / std::fmax(f, 1e-3), l = f / 9000;
    return 1 / std::sqrt((1 + h * h * h * h) * (1 + l * l * l * l));
}

struct Design {
    double (*air)(double f);     // the broadband air's shape
    double bpf;                  // blade pass, Hz
    double harm[6]; int nHarm;   // its harmonics' levels
    double width;                // their bands' width, Hz (σ)
    double toneMix;              // the blade tones against the air (each at RMS 1)
    double wobbleHz, wobble;     // the shaft's wobble on the blade tones, and its depth
    double hum;                  // the motor's 120 Hz hum against the air
};

// Box fan on medium: 5 blades at 900 rpm, a full blade hum, warm air under 2.5 kHz with some body near 150 Hz
inline double boxAir(double f) { return tilt(f, -3) * hump(f, 420, 1.2, 8) * roll(f, 2500, 9) * hump(f, 150, 0.9, 4); }
// Central air through a floor vent: deep duct rumble, a low blower tone and a whisper of the grille
inline double hvacAir(double f) {
    return tilt(f, -4.5) * hump(f, 110, 1.3, 10) * roll(f, 700, 12) + 0.02 * bump(f, 2000, 0.7);
}

inline const Design& design(Bed b) {
    static const Design d[kBeds] = {
        {boxAir, 75, {1, 0.8, 0.5, 0.25, 0.12}, 5, 1.2, 0.65, 15, 0.12, 0.04},
        {hvacAir, 45, {1, 0.4, 0.2}, 3, 2.0, 0.25, 0, 0, 0},
    };
    return d[b];
}

}  // namespace beds

// One ear of a bed, kBedFrames long, at kBedRms.
inline std::vector<float> bedLoop(Bed b, uint32_t seed) {
    using namespace beds;
    const Design& D = design(b);
    const int n = kBedFrames, h = n / 2;
    Rng r(seed);
    auto gauss = [&] {
        double u = std::fmax(r(), 1e-12), v = r();
        return std::sqrt(-2 * std::log(u)) * std::cos(2 * kPi * v);
    };
    // the air (with the hum) in the real part, the blade tones in the imaginary: one inverse FFT makes both
    std::vector<double> air(h + 1), tone(h + 1), hum(h + 1);
    double pa = 0, pt = 0, ph = 0;
    const double hm[2] = {1, 0.3};
    for (int k = 1; k < h; k++) {
        double f = (double) k * kRate / n, w = band(f);
        air[k] = D.air(f) * w; pa += air[k] * air[k];
        tone[k] = D.nHarm ? peaks(f, D.bpf, D.harm, D.nHarm, D.width) * w : 0; pt += tone[k] * tone[k];
        hum[k] = D.hum > 0 ? peaks(f, 120, hm, 2, 0.4) * w : 0; ph += hum[k] * hum[k];
    }
    const double ga = 1 / std::sqrt(pa), gt = pt > 0 ? 1 / std::sqrt(pt) : 0, gh = ph > 0 ? D.hum / std::sqrt(ph) : 0;
    std::vector<std::complex<double>> X(n);
    for (int k = 1; k < h; k++) {
        const double ar = gauss() * air[k] * ga + gauss() * hum[k] * gh, ai = gauss() * air[k] * ga + gauss() * hum[k] * gh;
        std::complex<double> A(ar, ai);
        std::complex<double> T(gauss() * tone[k] * gt, gauss() * tone[k] * gt);
        // A and T each Hermitian; X = A + iT keeps them apart in the real and imaginary parts of the result
        X[k] = A + std::complex<double>(0, 1) * T;
        X[n - k] = std::conj(A) + std::complex<double>(0, 1) * std::conj(T);
    }
    fft(X, +1);
    // the wobble's rate rounded to whole cycles in the loop, so it loops too
    const double cyc = std::round(D.wobbleHz * n / kRate), ph0 = r() * 2 * kPi;
    std::vector<float> out(n);
    double s2 = 0;
    for (int i = 0; i < n; i++) {
        double wob = 1 + D.wobble * std::sin(2 * kPi * cyc * i / n + ph0);
        double v = X[i].real() + D.toneMix * X[i].imag() * wob;
        out[i] = (float) v; s2 += v * v;
    }
    const double g = kBedRms[b] / std::sqrt(s2 / n);
    for (auto& v : out) v = (float) (v * g);
    return out;
}

// The HVAC's slow swell: its level eases toward a new draw (σ 0.8 dB, within ±1.6) every 8–15 s.
struct Breath {
    Rng r;
    double db = 0, target = 0, left = 0;
    explicit Breath(uint32_t seed) : r(seed) {}
    // the gain after n more frames
    float step(int n) {
        left -= n;
        if (left <= 0) {
            double u = std::fmax(r(), 1e-12), v = r();
            target = std::fmax(-1.6, std::fmin(1.6, 0.8 * std::sqrt(-2 * std::log(u)) * std::cos(2 * kPi * v)));
            left = r.in(8, 15) * kRate;
        }
        db += (target - db) * (1 - std::exp(-n / (6.0 * kRate)));
        return (float) std::pow(10.0, db / 20);
    }
};

}  // namespace mc
