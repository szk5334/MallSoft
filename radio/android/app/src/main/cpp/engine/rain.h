// Made rain: rain around the listener, made as it plays, so it never repeats and needs no recording. It plays beside
// the soundscape, as Noise and the fans do.
//
// The model (docs/mallcore-rain-thunder-design.md):
// - Three corners in a triangle around the listener (front left, front right, behind), each its own sound of rain:
//   soft (rounded drops, an eased top), airy (little low body, the top kept, fewer drops) and hush (shaped like the
//   HVAC up top, half the drops). Each corner is three rain patches from 6 m (20 ft) to 28 m away and three sectors of
//   its far field, 40 m out. Over minutes the corners slide up and down, one leading, then another.
// - A patch is a Poisson stream of drop impacts. Drop sizes follow Marshall-Palmer for the rain rate; each impact is a
//   template for its surface (hard ground, leaves, grass) and size, louder with the drop's kinetic energy. No bubbles:
//   rain on land is impacts.
// - The far field: the sum of thousands of distant drops is noise, so it is made as noise: brown below 1 kHz, pink
//   above, dulled by the air and the trees on the way.
// - Behind it all, much quieter, distant rain on every side that ties the corners together.
// - Three objects wander between the corners and the center, shading (Maekawa, highs lost first) and reflecting the
//   corners as they pass; three reflective patches orbit the center.
// - Swells: the rate rises by about a quarter every 10 to 30 s, more on one side.
// - The wind comes and goes on its own time. A gust builds over 10 to 40 s, holds a while, and dies away a third to
//   two thirds slower than it came (rise and lapse times are lognormal, lapses the longer); calm spells between run
//   from half a minute to a few minutes, shorter when the weather turns windy. What is heard is not leaves but the
//   wind itself, a dark broadband rush that brightens as it grows, and the rain it drives: heavier and harder on the
//   wind's side, coming in sheets, thinner in the lee.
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
    // n frames of stereo, added into out
    void render(float* out, int n);

    static constexpr int kTpl = 512;              // an impact's length, frames
    static constexpr int kCtl = 64;               // frames between geometry updates
    static constexpr int kCorners = 3, kPatches = 9, kSectors = 9, kSrc = kPatches + kSectors, kObjs = 6;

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
        double r0 = 0, az0 = 0, fol = 0;            // where it sits (m, radians), metres of foliage on the way
        bool hiss = false;
        int corner = 0;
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
        double w = 1, cap = 18, rho = 0.6, r0 = 5, speed = 1, az0 = 0, reach = 0.175;   // reach: how far in and out it wanders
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
    std::vector<float> tpl_;                        // [surface][size][variant][kTpl]
    Src src_[kSrc];
    Obj obj_[kObjs];
    Wave gust_, gdir_;
    // the wind's gusts: lull, rise, hold, lapse; seconds left in the phase and its length; the gust's peak and side
    struct Gust { int phase = 0; double left = 0, len = 1, rise = 0, peak = 0, dir = 0; } wg_;
    Wave spell_, breath_, sheet_;                   // windy and calm spells, a gust's breathing, the rain's sheets
    double wind = 0, wdir = 0;                      // this control step's wind strength (0 to 1) and side
    // the rush: its level (from → to over a control step), its side, its brightness, and its noises' state
    float rush_[2] = {0, 0}, rushL_ = 0.7f, rushR_ = 0.7f, rushA_ = 0;
    uint32_t wn_[2] = {0x9E3779B9u, 0x7F4A7C15u};
    float rlp_[2][2] = {{0, 0}, {0, 0}};
    void windStep(double dt);
    // more toward the wind (up at a full gust), less in its lee (down)
    double drive(double az, double up, double down) const {
        const double c = std::cos(az - wdir);
        return 1 + wind * (c > 0 ? up * c : down * c);
    }
    double gdir0_ = 0;
    double t_ = 0;                                  // seconds heard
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
    // each corner's sound (its drops' low-pass, then two filters on the whole) and its level (from → to over a step)
    struct Corner { Biquad drops[2], a[2], b[2]; bool lp = false, two = false; float dropGain = 1, gain = 1; } cn_[kCorners];
    Wave lean_[kCorners];
    float lean0_[kCorners] = {1, 1, 1}, lean1_[kCorners] = {1, 1, 1};
    // the quiet rain behind it all: each ear its own far field, eased at the top
    Src bg_[2];
    Biquad bgSh_[2];
    float bgG_[2] = {0, 0};
};

}  // namespace mc
