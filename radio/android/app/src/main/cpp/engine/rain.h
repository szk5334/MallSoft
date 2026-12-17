// Made rain: steady rain around the listener, made as it plays, so it never repeats and needs no recording.
//
// The model (docs/mallcore-rain-thunder-design.md):
// - Ten rain patches from 6 m (20 ft) to 34 m away, each a Poisson stream of drop impacts. Drop sizes follow
//   Marshall-Palmer for the rain rate; each impact is a template for its surface (hard ground, leaves, grass) and size,
//   louder with the drop's kinetic energy. No bubbles: rain on land is impacts.
// - The far field: eight sectors of warm noise 40 m out. The sum of thousands of distant drops is noise, so it is made
//   as noise: brown below 1 kHz, pink above, dulled by the air and the trees on the way.
// - Four objects moving around the listener: two solid ones that cast a shadow (Maekawa, highs lost first) and reflect,
//   and two porous ones, like a canopy, that only shade a little.
// - The nearest three patches orbit, in opposite directions. Motion (the orbits and the objects) can be turned off;
//   everything then eases to a stop where it is.
// - Gusts: the rate swells by about a quarter every 10 to 30 s, more on the side the wind comes from.
// - Eave drips: now and then a plink, or two or three in a row.
// Every source is heard through a two-band gain (below and above 1 kHz) set every 64 frames from where it is and what
// stands between it and the ear, and panned at equal power.
#pragma once
#include <atomic>
#include <cmath>
#include <cstdint>
#include <vector>

#include "dsp.h"

namespace mc {

class Rain {
public:
    explicit Rain(uint32_t seed);
    // the rain rate, mm an hour (steady rain is about 8)
    void setRate(double mmh) { rate_ = (float) mmh; }
    // the orbits and the moving objects; off, they ease to a stop where they are
    void setMotion(bool on) { motion_ = on; }
    // n frames of stereo, added into out
    void render(float* out, int n);

    static constexpr int kTpl = 512;              // an impact's length, frames
    static constexpr int kCtl = 64;               // frames between geometry updates
    static constexpr int kPatches = 10, kSectors = 8, kSrc = kPatches + kSectors, kObjs = 4;

private:
    // a slow random wave: three sines with random speeds below hz, about unit size
    struct Wave {
        double f[3], ph[3];
        void init(Rng& r, double hz) { for (int k = 0; k < 3; k++) { f[k] = r.in(0.3, 1.0) * hz; ph[k] = r.in(0, 2 * kPi); } }
        double at(double t) const {
            double s = 0;
            for (int k = 0; k < 3; k++) s += std::sin(2 * kPi * f[k] * t + ph[k]);
            return s * 0.8165;   // 1/√1.5: three unit sines
        }
    };
    struct Src {
        double r0 = 0, az0 = 0, speed = 0, fol = 0;  // where it sits (m, radians), how fast it orbits (m/s, ± a side)
        bool orbits = false, hiss = false;
        Wave wobble, drift;
        double x = 0, y = 0;
        // the patch's rain, and its mix of surfaces
        float rate = 0, mix[3] = {0, 0, 0};
        double nextEv = 0;                           // frames until its next impact
        // the far field's noise
        uint32_t ns = 1;
        double brown = 0;
        float pk[7] = {0, 0, 0, 0, 0, 0, 0}, lp[2] = {0, 0};
        // the sound on its way: the split at 1 kHz, the gains (from → to over a control step), and its recent past
        float split = 0;
        float gLo[2] = {0, 0}, gHi[2] = {0, 0}, gL[2] = {0, 0}, gR[2] = {0, 0};
        float sLo = 0, sHi = 0;                      // without any shadow, for the reflections
        float tau[kObjs] = {}, rg[kObjs] = {}, rgL[kObjs] = {}, rgR[kObjs] = {};
        float tau0[kObjs] = {}, rg0[kObjs] = {};
    };
    struct Obj {
        bool solid = false;
        double w = 1, cap = 18, rho = 0.6, r0 = 5, speed = 1, az0 = 0;
        Wave wobble, drift;
        double x = 0, y = 0;
    };
    struct Grain { int16_t tpl; int16_t src; int32_t pos; float amp; };

    void control();
    double drawD(double lambda);
    float hissSample(Src& s);
    void spawn(int src, int off, double D, int surf, float amp);

    Rng rng_;
    std::atomic<float> rate_{8};
    std::atomic<bool> motion_{true};
    std::vector<float> tpl_;                        // [surface][size][variant][kTpl]
    Src src_[kSrc];
    Obj obj_[kObjs];
    Wave gust_, gdir_;
    double gdir0_ = 0;
    double t_ = 0, tm_ = 0, move_ = 1;              // seconds heard, seconds moved, how much it moves now (0 to 1)
    double rt_ = 8, gust = 0, gd = 0;               // this control step's rain rate and gust
    int ctl_ = 0;                                   // frames into the control step
    std::vector<float> bus_;                        // each patch's impacts this step, and the drips'
    std::vector<Grain> grains_;
    int nGrains_ = 0;
    std::vector<float> hist_;                       // each source's last kHist frames, unshadowed, for the reflections
    int histPos_ = 0;
    static constexpr int kHist = 2048;
    double dripNext_ = 0;
    int dripLeft_ = 0;
    float dripPan_[2] = {0.7f, 0.7f}, dripLp_ = 0;
    Biquad hp_[2];
};

}  // namespace mc
