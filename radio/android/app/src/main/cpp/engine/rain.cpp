#include "rain.h"

#include <algorithm>
#include <cstring>

namespace mc {

namespace {
constexpr double kC = 343;                       // the speed of sound, m/s
constexpr int kVar = 8;                          // templates per surface and size
constexpr double kBins[4] = {0.8, 1.5, 3.0, 5.0};  // drop size bands, mm: audible drops only
// the patches: distance (m), azimuth (degrees, 0 ahead, 90 right), impacts a second at 8 mm/h, hard/leaves/grass,
// metres of foliage on the way
struct Patch { double dist, az, rate, mix[3], fol; };
constexpr Patch kPatch[Rain::kPatches] = {
    {6.1, 35, 110, {.6, .3, .1}, 0}, {7.6, -60, 120, {.3, .6, .1}, 2}, {9.1, 150, 140, {.5, .2, .3}, 4},
    {10, -130, 220, {.2, .6, .2}, 6}, {12, 80, 260, {.5, .3, .2}, 3}, {14, -20, 300, {.4, .4, .2}, 8},
    {18, 110, 420, {.3, .5, .2}, 10}, {22, -95, 500, {.4, .3, .3}, 12}, {28, 10, 650, {.3, .5, .2}, 15},
    {34, -170, 750, {.3, .4, .3}, 20}};
constexpr int kOrbiting = 3;                     // the nearest three orbit
constexpr double kHissDist = 40, kHissFol = 6;
constexpr double kDripRate = 0.25;               // eave drips a second
// the levels: the far field against the patches (the patches 9 dB under it), and the whole, so that the rain plays
// as loud as the game's storm bed did (−28.9 LUFS times MUS_VOL)
constexpr float kHiss = 0.00448f, kTex = 0.530f;
constexpr float kDrip = 1.3f / 7;
// the wind's rush at a full gust, against the rain
constexpr float kRush = 0.0457f;   // the rush equals the rain at 250 Hz
constexpr double kGustRise = 20, kGustLull = 60;   // median seconds: a gust's rise, the calm between gusts
constexpr double kDrive = 6;                       // the wind across the drops at a full gust, m/s

// terminal speed, m/s (Atlas et al.)
inline double vt(double D) { return std::fmax(0.5, 9.65 - 10.3 * std::exp(-0.6 * D)); }
// ISO 9613-1 air absorption at 20 °C, 70% RH, dB a metre, at 250 Hz and 4 kHz
constexpr double kAir250 = 0.0014, kAir4k = 0.063;
// Hoover's foliage loss, dB a metre: 0.01 × f^⅓
inline double foliage(double f) { return 0.01 * std::cbrt(f); }
// Maekawa's barrier loss for a path difference d (m) at f Hz
inline double maekawa(double d, double f) {
    double N = 2 * d * f / kC, s = std::sqrt(2 * kPi * N) + 1e-9;
    return 5 + 20 * std::log10(s / std::tanh(s));
}
inline double gauss(Rng& r) {
    double u = std::fmax(1e-12, r()), v = r();
    return std::sqrt(-2 * std::log(u)) * std::cos(2 * kPi * v);
}
inline double db(double x) { return std::pow(10.0, x / 20); }
inline float white(uint32_t& s) {
    s ^= s << 13; s ^= s >> 17; s ^= s << 5;
    return (float) (int32_t) s * (1.f / 2147483648.f);
}
}  // namespace

Rain::Rain(uint32_t seed) : rng_(seed) {
    // the impacts: a contact pulse about as long as D/v (its pressure the force's rate of change), then the surface
    tpl_.assign(3 * 3 * kVar * kTpl, 0.f);
    std::vector<double> p(kTpl), e(kTpl), y(kTpl);
    for (int s = 0; s < 3; s++)
        for (int b = 0; b < 3; b++)
            for (int v = 0; v < kVar; v++) {
                double D = rng_.in(kBins[b], kBins[b + 1]), tau = std::fmax(1.2 * D * 1e-3 / vt(D), 0.12e-3);
                int n = std::max(3, (int) (tau * kRate));
                std::fill(p.begin(), p.end(), 0.0);
                double prev = 0, mx = 1e-12;
                for (int k = 0; k < n && k < kTpl; k++) {
                    double f = std::pow(std::sin(kPi * k / kRate / tau), 2);
                    if (k) p[k] = f - prev;
                    prev = f; mx = std::fmax(mx, std::fabs(p[k]));
                }
                for (auto& q : p) q /= mx;
                Biquad f1, f2;
                if (s == 0) {
                    // hard ground: the tick, and the splash's spray
                    double ts = rng_.in(1.0e-3, 2.5e-3), m2 = 1e-12;
                    f1.highpass(rng_.in(1800, 3500));
                    for (int k = 0; k < kTpl; k++) { e[k] = f1.run((float) (gauss(rng_) * std::exp(-k / (ts * kRate)))); m2 = std::fmax(m2, std::fabs(e[k])); }
                    for (int k = 0; k < kTpl; k++) y[k] = p[k] + 0.35 * e[k] / m2;
                } else if (s == 1) {
                    // leaves: a broad tap around fc (never a pitch)
                    double tl = rng_.in(3e-3, 8e-3), fc = rng_.in(350, 1800), m2 = 1e-12;
                    f1.highpass(fc / 1.6); f2.lowpass(fc * 1.6);
                    for (int k = 0; k < kTpl; k++) { e[k] = f2.run(f1.run((float) (gauss(rng_) * std::exp(-k / (tl * kRate))))); m2 = std::fmax(m2, std::fabs(e[k])); }
                    for (int k = 0; k < kTpl; k++) y[k] = 0.6 * p[k] + e[k] / m2;
                } else {
                    // grass and soil: a dull thud
                    f1.lowpass(rng_.in(500, 900));
                    for (int k = 0; k < kTpl; k++) y[k] = f1.run((float) (3 * p[k] + 0.2 * gauss(rng_) * std::exp(-k / (2e-3 * kRate))));
                }
                double en = 1e-12;
                for (int k = 0; k < kTpl; k++) { y[k] *= std::exp(-k / (0.02 * kRate)); en += y[k] * y[k]; }
                float* t = &tpl_[((s * 3 + b) * kVar + v) * kTpl];
                for (int k = 0; k < kTpl; k++) t[k] = (float) (y[k] / std::sqrt(en));
            }

    for (int i = 0; i < kPatches; i++) {
        Src& s = src_[i];
        const Patch& P = kPatch[i];
        s.r0 = P.dist; s.fol = P.fol; s.rate = (float) P.rate;
        for (int k = 0; k < 3; k++) s.mix[k] = (float) P.mix[k];
        s.orbits = i < kOrbiting;
        s.az0 = s.orbits ? rng_.in(0, 2 * kPi) : P.az * kPi / 180;
        s.speed = (i % 2 ? 1 : -1) * rng_.in(0.5, 1.5);
        s.wobble.init(rng_, 0.05); s.drift.init(rng_, 0.03);
        s.nextEv = -std::log(1 - rng_()) / P.rate * kRate;
    }
    for (int k = 0; k < kSectors; k++) {
        Src& s = src_[kPatches + k];
        s.hiss = true; s.r0 = kHissDist; s.fol = kHissFol;
        s.az0 = 2 * kPi * (k + rng_.in(-0.3, 0.3)) / kSectors;
        s.ns = (uint32_t) (rng_() * 4294967295.0) | 1u;
    }
    for (int k = 0; k < kObjs; k++) {
        Obj& o = obj_[k];
        o.solid = k % 2 == 0;
        o.w = o.solid ? rng_.in(0.8, 2.2) : rng_.in(1.5, 3.5);
        o.cap = o.solid ? 18 : 7;
        o.rho = o.solid ? 0.6 : 0.15;
        o.r0 = rng_.in(3, 9);
        o.speed = (k % 2 ? 1 : -1) * rng_.in(0.6, 1.2);
        o.az0 = rng_.in(0, 2 * kPi);
        o.wobble.init(rng_, 0.05); o.drift.init(rng_, 0.03);
    }
    gust_.init(rng_, 0.08); gdir_.init(rng_, 0.02);
    spell_.init(rng_, 0.004); breath_.init(rng_, 0.12); sheet_.init(rng_, 0.15);
    for (auto& w : wn_) w = (uint32_t) (rng_() * 4294967295.0) | 1u;
    wg_.left = wg_.len = rng_.in(5, 40);           // the first gust comes after a while
    gdir0_ = rng_.in(0, 2 * kPi);
    float dp = (float) rng_.in(-0.6, 0.6);
    dripPan_[0] = (float) std::sqrt(0.5 * (1 - dp)); dripPan_[1] = (float) std::sqrt(0.5 * (1 + dp));
    dripNext_ = -std::log(1 - rng_()) / kDripRate * kRate;
    bus_.assign((kPatches + 1) * kCtl, 0.f);
    grains_.resize(4096);
    hist_.assign(kSrc * kHist, 0.f);
    hp_[0].highpass(30); hp_[1].highpass(30);
}

// a drop size, mm, from Marshall-Palmer at slope lambda, among the audible ones
double Rain::drawD(double lambda) {
    double lo = std::exp(-lambda * kBins[0]), hi = std::exp(-lambda * kBins[3]);
    return -std::log(lo - rng_() * (lo - hi)) / lambda;
}

void Rain::spawn(int src, int off, double D, int surf, float amp) {
    if (nGrains_ >= (int) grains_.size()) return;
    int b = D < kBins[1] ? 0 : D < kBins[2] ? 1 : 2;
    int v = std::min(kVar - 1, (int) (rng_() * kVar));
    grains_[nGrains_++] = {(int16_t) ((surf * 3 + b) * kVar + v), (int16_t) src, -off, amp};
}

// the far field: white noise, brown below 1 kHz and pink above (Kellet's filter), then the air's and the trees' dulling
float Rain::hissSample(Src& s) {
    s.ns ^= s.ns << 13; s.ns ^= s.ns >> 17; s.ns ^= s.ns << 5;
    const float w = (float) (int32_t) s.ns * (1.f / 2147483648.f);
    static const double p8 = std::exp(-2 * kPi * 8 / kRate);
    static const float pl = (float) std::exp(-2 * kPi * 6500 / kRate);
    s.brown = (1 - p8) * w + p8 * s.brown;
    float* b = s.pk;  // Kellet's pink
    b[0] = 0.99886f * b[0] + w * 0.0555179f; b[1] = 0.99332f * b[1] + w * 0.0750759f;
    b[2] = 0.96900f * b[2] + w * 0.1538520f; b[3] = 0.86650f * b[3] + w * 0.3104856f;
    b[4] = 0.55000f * b[4] + w * 0.5329522f; b[5] = -0.7616f * b[5] - w * 0.0168980f;
    const float pink = b[0] + b[1] + b[2] + b[3] + b[4] + b[5] + b[6] + w * 0.5362f;
    b[6] = w * 0.115926f;
    const float v = 1198.4f * (float) s.brown + pink;
    s.lp[0] = (1 - pl) * v + pl * s.lp[0];
    s.lp[1] = (1 - pl) * s.lp[0] + pl * s.lp[1];
    return s.lp[1] * 0.08f;
}

// the wind's gusts, one control step on
void Rain::windStep(double dt) {
    Gust& G = wg_;
    G.left -= dt;
    if (G.left <= 0) {
        // windy spells bring the gusts closer together and stronger
        const double spell = std::fmin(1.0, std::fmax(0.0, 0.5 + 0.35 * spell_.at(t_)));
        switch (G.phase) {
        case 0:  // a gust begins, from wherever the wind is coming from now
            G.phase = 1;
            G.rise = std::fmin(45.0, std::fmax(8.0, kGustRise * std::exp(0.4 * gauss(rng_))));
            G.len = G.left = G.rise;
            G.peak = rng_.in(0.45, 1.0) * (0.7 + 0.3 * spell);
            G.dir = gd;
            break;
        case 1: G.phase = 2; G.len = G.left = rng_.in(2, 15); break;
        case 2: G.phase = 3; G.len = G.left = G.rise * rng_.in(1.3, 1.7) * std::exp(0.15 * gauss(rng_)); break;
        default:
            G.phase = 0;
            G.len = G.left = std::fmin(300.0, std::fmax(6.0, kGustLull * (1.6 - 1.1 * spell) * std::exp(0.6 * gauss(rng_))));
        }
    }
    // smooth at both ends: no sudden start, no abrupt end
    const double f = std::fmin(1.0, std::fmax(0.0, 1 - G.left / G.len)), sm = f * f * (3 - 2 * f);
    const double e = G.phase == 1 ? sm : G.phase == 2 ? 1 : G.phase == 3 ? 1 - sm : 0;
    wind = e * G.peak * (1 + 0.12 * breath_.at(t_));
    wdir = G.dir;
    // the rush grows with the wind, faster than it (outdoor wind noise rises about 1.5 dB per m/s), and brightens:
    // 180 to 600 Hz
    rush_[0] = rush_[1]; rush_[1] = (float) (kRush * std::pow(wind, 1.5));
    if (t_ <= dt * 1.5) rush_[0] = rush_[1];
    const double p = 0.35 * std::sin(wdir);
    rushL_ = (float) std::sqrt(0.5 * (1 - p)); rushR_ = (float) std::sqrt(0.5 * (1 + p));
    rushA_ = (float) (1 - std::exp(-2 * kPi * (180 + 420 * wind) / kRate));
}

// every 64 frames: the weather, where everything is, what each source sounds like from here, and the next impacts
void Rain::control() {
    const double dt = (double) kCtl / kRate;
    t_ += dt;
    gust = gust_.at(t_);
    rt_ = rate_.load() * std::exp(0.22 * gust);
    gd = gdir0_ + gdir_.at(t_);
    windStep(dt);
    for (auto& o : obj_) {
        double rr = o.r0 * std::fmax(0.4, 1 + 0.175 * o.wobble.at(t_));
        double th = o.az0 + o.speed / o.r0 * t_ + 0.3 * o.drift.at(t_);
        o.x = rr * std::sin(th); o.y = rr * std::cos(th);
    }
    for (int i = 0; i < kSrc; i++) {
        Src& s = src_[i];
        if (s.orbits) {
            double rr = s.r0 * std::fmax(0.4, 1 + 0.1 * s.wobble.at(t_));
            double th = s.az0 + s.speed / s.r0 * t_ + 0.3 * s.drift.at(t_);
            s.x = rr * std::sin(th); s.y = rr * std::cos(th);
        } else if (s.x == 0 && s.y == 0) {
            s.x = s.r0 * std::sin(s.az0); s.y = s.r0 * std::cos(s.az0);
        }
        const double dist = std::fmax(1.0, std::hypot(s.x, s.y));
        // the far field swells with the rain, more on the wind's side; a patch falls off with distance
        const double spread = s.hiss ? std::sqrt(rt_ / std::fmax(0.5, (double) rate_.load())) * (1 + 0.15 * std::fmax(0.0, gust) * std::cos(s.az0 - gd))
                                         * drive(s.az0, 0.3, 0.1)
                                     : 1 / dist;
        const double st250 = -s.fol * foliage(250) - dist * kAir250, st4k = -s.fol * foliage(4000) - dist * kAir4k;
        double il250 = 0, il4k = 0;
        for (int k = 0; k < kObjs; k++) {
            const Obj& o = obj_[k];
            const double od = std::hypot(o.x, o.y), along = (o.x * s.x + o.y * s.y) / dist;
            const double h = std::fabs(o.x * s.y - o.y * s.x) / dist;
            if (along > 0 && along < dist) {
                if (h < o.w) {
                    double e = o.w - h, d = std::hypot(along, e) + std::hypot(dist - along, e) - dist;
                    il250 += std::fmin(maekawa(d, 250), o.cap); il4k += std::fmin(maekawa(d, 4000), o.cap);
                } else if (h < o.w + 1) {
                    double pen = (1 - (h - o.w)) * std::fmin(5.0, o.cap);
                    il250 += pen; il4k += pen;
                }
            }
            s.tau0[k] = s.tau[k]; s.rg0[k] = s.rg[k];
            s.rg[k] = 0;
            if (o.solid) {
                double rp = std::hypot(s.x - o.x, s.y - o.y) + od, tau = (rp - dist) / kC;
                if (tau < 0.035) {
                    double pr = o.x / std::fmax(od, 1e-3);
                    s.tau[k] = (float) (tau * kRate);
                    s.rg[k] = (float) (o.rho * dist / rp * std::fmin(1.0, o.w / 1.5));
                    s.rgL[k] = (float) std::sqrt(0.5 * (1 - pr)); s.rgR[k] = (float) std::sqrt(0.5 * (1 + pr));
                    if (s.rg0[k] == 0) s.tau0[k] = s.tau[k];
                }
            }
        }
        const double p = s.x / dist;
        s.gLo[0] = s.gLo[1]; s.gHi[0] = s.gHi[1]; s.gL[0] = s.gL[1]; s.gR[0] = s.gR[1];
        s.gLo[1] = (float) (spread * db(st250 - il250)); s.gHi[1] = (float) (spread * db(st4k - il4k));
        s.gL[1] = (float) std::sqrt(0.5 * (1 - p)); s.gR[1] = (float) std::sqrt(0.5 * (1 + p));
        s.sLo = (float) (spread * db(st250)); s.sHi = (float) (spread * db(st4k));
        if (t_ <= dt * 1.5) { s.gLo[0] = s.gLo[1]; s.gHi[0] = s.gHi[1]; s.gL[0] = s.gL[1]; s.gR[0] = s.gR[1]; }
    }

    // the impacts: each patch's stream, its rate swelling on one side, and the wind driving more of it, and harder,
    // into the surfaces on its side (wind-driven rain grows with the wind's speed: ISO 15927-3), in sheets
    const double lambda = 4.1 * std::pow(std::fmax(0.5, rt_), -0.21), swell = std::pow(rt_ / 8, 1.2);
    const double sheets = 1 + 0.35 * sheet_.at(t_);
    for (int i = 0; i < kPatches; i++) {
        Src& s = src_[i];
        const double az = std::atan2(s.x, s.y);
        const double face = std::fmax(0.0, std::cos(az - wdir)) * wind;
        const double per = s.rate * swell * (1 + 0.35 * std::fmax(0.0, gust) * std::cos(az - gd))
                         * std::fmax(0.2, drive(az, 0.5, 0.2) + 0.3 * face * (sheets - 1));
        const double u = kDrive * face;
        while (s.nextEv < kCtl) {
            double D = drawD(lambda), uu = rng_();
            int surf = uu < s.mix[0] ? 0 : uu < s.mix[0] + s.mix[1] ? 1 : 2;
            double amp = std::pow(D, 1.5) * vt(D) / (std::pow(2.0, 1.5) * vt(2)) * rng_.in(0.6, 1.0) * (surf == 2 ? 0.5 : 1)
                       * std::hypot(1.0, u / vt(D));
            spawn(i, (int) s.nextEv, D, surf, (float) amp);
            s.nextEv += -std::log(1 - rng_()) / std::fmax(1.0, per) * kRate;
        }
        s.nextEv -= kCtl;
    }
    // the eave drips: one, two or three in a row
    while (dripNext_ < kCtl) {
        spawn(kPatches, (int) dripNext_, rng_.in(3.5, 5.0), rng_() < 0.5 ? 0 : 1, (float) (rng_.in(0.5, 1.0) * kDrip));
        if (dripLeft_ > 0) { dripLeft_--; dripNext_ += rng_.in(0.18, 0.45) * kRate; }
        else {
            const int reps[4] = {1, 2, 2, 3};
            dripLeft_ = reps[std::min(3, (int) (rng_() * 4))] - 1;
            dripNext_ += -std::log(1 - rng_()) / kDripRate * kRate;
        }
    }
    dripNext_ -= kCtl;

    std::fill(bus_.begin(), bus_.end(), 0.f);
    for (int g = 0; g < nGrains_;) {
        Grain& G = grains_[g];
        const float* T = &tpl_[G.tpl * kTpl];
        float* B = &bus_[G.src * kCtl];
        int start = G.pos < 0 ? -G.pos : 0, k0 = G.pos < 0 ? 0 : G.pos;
        int m = std::min(kCtl - start, kTpl - k0);
        for (int j = 0; j < m; j++) B[start + j] += G.amp * T[k0 + j];
        G.pos = k0 + m;
        if (G.pos >= kTpl) G = grains_[--nGrains_];
        else g++;
    }
}

void Rain::render(float* out, int n) {
    static const float a1k = (float) (1 - std::exp(-2 * kPi * 1000 / kRate));
    static const float aDrip = (float) (1 - std::exp(-2 * kPi * 3500 / kRate));
    float x[kCtl], tl[kCtl], tr[kCtl], hl[kCtl], hr[kCtl];
    int i = 0;
    while (i < n) {
        if (ctl_ == 0) control();
        const int m = std::min(n - i, kCtl - ctl_);
        std::fill(tl, tl + m, 0.f); std::fill(tr, tr + m, 0.f); std::fill(hl, hl + m, 0.f); std::fill(hr, hr + m, 0.f);
        for (int k = 0; k < kSrc; k++) {
            Src& s = src_[k];
            if (s.hiss) for (int j = 0; j < m; j++) x[j] = hissSample(s);
            else std::copy(&bus_[k * kCtl + ctl_], &bus_[k * kCtl + ctl_] + m, x);
            float* L = s.hiss ? hl : tl;
            float* R = s.hiss ? hr : tr;
            float* H = &hist_[k * kHist];
            // the gains move from the last control step's to this one's across the step
            const float dLo = (s.gLo[1] - s.gLo[0]) / kCtl, dHi = (s.gHi[1] - s.gHi[0]) / kCtl;
            const float dL = (s.gL[1] - s.gL[0]) / kCtl, dR = (s.gR[1] - s.gR[0]) / kCtl;
            float sp = s.split;
            for (int j = 0; j < m; j++) {
                const float u = (float) (ctl_ + j + 1);
                sp += a1k * (x[j] - sp);
                const float lo = sp, hi = x[j] - sp;
                const float y = (s.gLo[0] + dLo * u) * lo + (s.gHi[0] + dHi * u) * hi;
                L[j] += y * (s.gL[0] + dL * u); R[j] += y * (s.gR[0] + dR * u);
                H[(histPos_ + j) & (kHist - 1)] = s.sLo * lo + s.sHi * hi;
            }
            s.split = sp;
            // the reflections off the solid objects: a delayed copy, from the object's side
            for (int o = 0; o < kObjs; o++) {
                if (s.rg[o] <= 0.01f && s.rg0[o] <= 0.01f) continue;
                const float dg = (s.rg[o] - s.rg0[o]) / kCtl, dd = (s.tau[o] - s.tau0[o]) / kCtl;
                for (int j = 0; j < m; j++) {
                    const float u = (float) (ctl_ + j + 1);
                    const float rp = (float) (histPos_ + j) - (s.tau0[o] + dd * u) + kHist;
                    const int ri = (int) rp;
                    const float fr = rp - ri;
                    const float v = (s.rg0[o] + dg * u) * (H[ri & (kHist - 1)] * (1 - fr) + H[(ri + 1) & (kHist - 1)] * fr);
                    L[j] += v * s.rgL[o]; R[j] += v * s.rgR[o];
                }
            }
        }
        const float* D = &bus_[kPatches * kCtl + ctl_];
        const float dW = (rush_[1] - rush_[0]) / kCtl;
        for (int j = 0; j < m; j++) {
            dripLp_ += aDrip * (D[j] - dripLp_);
            // the rush: each ear its own noise, low-passed once for air and twice for body
            const float w = rush_[0] + dW * (float) (ctl_ + j + 1);
            float wl = 0, wr = 0;
            if (w > 1e-6f) {
                for (int e = 0; e < 2; e++) {
                    float* f = rlp_[e];
                    f[0] += rushA_ * (white(wn_[e]) - f[0]);
                    f[1] += rushA_ * (f[0] - f[1]);
                    (e ? wr : wl) = w * (f[1] + 0.25f * f[0]);
                }
            }
            const float L = kTex * (tl[j] + dripLp_ * dripPan_[0]) + kHiss * hl[j] + wl * rushL_;
            const float R = kTex * (tr[j] + dripLp_ * dripPan_[1]) + kHiss * hr[j] + wr * rushR_;
            out[2 * (i + j)] += hp_[0].run(L);
            out[2 * (i + j) + 1] += hp_[1].run(R);
        }
        histPos_ = (histPos_ + m) & (kHist - 1);
        ctl_ += m; i += m;
        if (ctl_ == kCtl) ctl_ = 0;
    }
}

}  // namespace mc
