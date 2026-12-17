#include "speech.h"

#include <algorithm>
#include <cmath>
#include <complex>
#include <cstdio>
#include <sstream>

namespace mc {

namespace {
constexpr int kAtcRate = 24000;        // ATC_SR: the chatter's own rate
constexpr double kAtcSpan = 4;          // ATC_SPAN: the soft clip's input range
constexpr int kPhone = 8000;            // PA_PHONE: the phone line's rate
constexpr int kRecRate = 24000;         // PA_REC_SR: a recorded message's rate
constexpr double kMu = 255;             // PA_MU
// the store (view/pa.js): ceiling height m, the speakers' spacing as a share of it, the room's ring in the lows and the
// highs, the speakers' own sound under it, the hum and its harmonics
constexpr double kCeil[2] = {4, 6.5}, kSpace[2] = {2, 2.5}, kRt[2] = {1.9, 0.8}, kDry[2] = {0.18, 0.4}, kHum = 0.0025;
constexpr double kHumH[6] = {0, 1, 0.55, 0.3, 0.12, 0.06};
// the chime: [Hz, s, loudness] struck tones, each a mallet's partials [× Hz, loudness, decay s]; the talker starts
// once it has rung kChimeTalk s
constexpr double kChime[2][3] = {{659.26, 0, 0.5}, {523.25, 0.55, 0.5}}, kChimeTalk = 1.45;
constexpr double kPartials[4][3] = {{1, 1, 1.15}, {2, 0.22, 0.5}, {3.94, 0.06, 0.18}, {5.4, 0.025, 0.09}};
constexpr uint32_t kRoomSeed = 136;     // PA_ROOM_SEED: the same store every time
const double kButterQ = 20 * std::log10(std::sqrt(0.5));   // BUTTER_Q, in dB as Web Audio takes it

// Web Audio's BiquadFilterNode at 48 kHz: low- and high-pass Q in dB, peaking Q plain with its gain in dB.
struct WaBiquad {
    double b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    static WaBiquad pass(bool high, double hz, double qDb) {
        WaBiquad f;
        double w0 = 2 * kPi * hz / kRate, c = std::cos(w0), alpha = std::sin(w0) / (2 * std::pow(10.0, qDb / 20)), a0 = 1 + alpha;
        if (high) { f.b0 = (1 + c) / 2 / a0; f.b1 = -(1 + c) / a0; f.b2 = (1 + c) / 2 / a0; }
        else { f.b0 = (1 - c) / 2 / a0; f.b1 = (1 - c) / a0; f.b2 = (1 - c) / 2 / a0; }
        f.a1 = -2 * c / a0; f.a2 = (1 - alpha) / a0;
        return f;
    }
    static WaBiquad peak(double hz, double Q, double db) {
        WaBiquad f;
        double w0 = 2 * kPi * hz / kRate, A = std::pow(10.0, db / 40), alpha = std::sin(w0) / (2 * Q), c = std::cos(w0), a0 = 1 + alpha / A;
        f.b0 = (1 + alpha * A) / a0; f.b1 = -2 * c / a0; f.b2 = (1 - alpha * A) / a0; f.a1 = -2 * c / a0; f.a2 = (1 - alpha / A) / a0;
        return f;
    }
    double run(double x) {
        double y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
        x2 = x1; x1 = x; y2 = y1; y1 = y;
        return y;
    }
    void runAll(std::vector<double>& v) { for (auto& s : v) s = run(s); }
};

// a buffer at rate played in a 48 kHz context: between samples in a straight line (an AudioBufferSourceNode)
std::vector<double> upsample(const std::vector<double>& b, int rate) {
    const int k = kRate / rate;
    std::vector<double> out(b.size() * k);
    for (size_t j = 0; j < out.size(); j++) {
        size_t i = j / k;
        double f = (double) (j % k) / k, a = b[i], c = i + 1 < b.size() ? b[i + 1] : b[i];
        out[j] = a + (c - a) * f;
    }
    return out;
}

// a buffer at rate started at a time in s (a fraction of a frame and all) in a 48 kHz context, onto out's frames
// (an AudioBufferSourceNode): each frame reads the buffer between its samples in a straight line
void placeAt(std::vector<double>& out, const std::vector<double>& b, int rate, double at) {
    const double r = (double) rate / kRate;
    for (size_t j = (size_t) std::ceil(at * kRate); j < out.size(); j++) {
        const double p = (j / (double) kRate - at) * rate;
        const size_t i = (size_t) p;
        if (i >= b.size()) break;
        const double f = p - i, a = b[i], c = i + 1 < b.size() ? b[i + 1] : b[i];
        out[j] = a + (c - a) * f;
    }
    (void) r;
}

// a WaveShaper's curve read at x, held past either end, between points in a straight line
inline double shape(const std::vector<float>& c, double x) {
    const int N = (int) c.size();
    double v = (N - 1) * 0.5 * (x + 1);
    if (v <= 0) return c[0];
    if (v >= N - 1) return c[N - 1];
    int k = (int) v;
    return c[k] + (c[k + 1] - c[k]) * (v - k);
}

// a fractional delay, read between samples in a straight line (a DelayNode)
std::vector<double> delayed(const std::vector<double>& x, double secs) {
    double d = secs * kRate;
    int i0 = (int) std::floor(d);
    double f = d - i0;
    std::vector<double> y(x.size(), 0.0);
    for (size_t n = 0; n < x.size(); n++) {
        long a = (long) n - i0, b = a - 1;
        double va = a >= 0 ? x[a] : 0, vb = b >= 0 ? x[b] : 0;
        y[n] = va + (vb - va) * f;
    }
    return y;
}

// ---------- the FFT, for the store's room ----------
void fft(std::vector<std::complex<double>>& a, bool inverse) {
    const size_t n = a.size();
    for (size_t i = 1, j = 0; i < n; i++) {
        size_t bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) std::swap(a[i], a[j]);
    }
    for (size_t len = 2; len <= n; len <<= 1) {
        double ang = 2 * kPi / len * (inverse ? 1 : -1);
        std::complex<double> wl(std::cos(ang), std::sin(ang));
        for (size_t i = 0; i < n; i += len) {
            std::complex<double> w(1);
            for (size_t j = 0; j < len / 2; j++) {
                auto u = a[i + j], v = a[i + j + len / 2] * w;
                a[i + j] = u + v; a[i + j + len / 2] = u - v;
                w *= wl;
            }
        }
    }
    if (inverse) for (auto& v : a) v /= (double) n;
}

// x convolved with each of the ears' echoes (overlap-add), into outL and outR (added)
void convolve(const std::vector<double>& x, const std::vector<float>& irL, const std::vector<float>& irR,
              std::vector<double>& outL, std::vector<double>& outR) {
    const size_t L = irL.size();
    size_t M = 1;
    while (M < L + L / 2) M <<= 1;
    const size_t B = M - L + 1;
    std::vector<std::complex<double>> HL(M), HR(M), X(M), Y(M);
    for (size_t i = 0; i < L; i++) { HL[i] = irL[i]; HR[i] = irR[i]; }
    fft(HL, false); fft(HR, false);
    for (size_t s = 0; s < x.size(); s += B) {
        bool any = false;
        std::fill(X.begin(), X.end(), 0);
        for (size_t i = 0; i < B && s + i < x.size(); i++) { X[i] = x[s + i]; any |= x[s + i] != 0; }
        if (!any) continue;
        fft(X, false);
        for (int ch = 0; ch < 2; ch++) {
            const auto& H = ch ? HR : HL;
            auto& out = ch ? outR : outL;
            for (size_t i = 0; i < M; i++) Y[i] = X[i] * H[i];
            fft(Y, true);
            for (size_t i = 0; i < M && s + i < out.size(); i++) out[s + i] += Y[i].real();
        }
    }
}

// ---------- Web Audio's DynamicsCompressorNode (Chromium's DynamicsCompressor), for the paging limiter ----------
class Compressor {
public:
    Compressor(float threshold, float knee, float ratio, float attack, float release)
        : dbThreshold_(threshold), dbKnee_(knee), ratio_(ratio), attack_(attack), release_(release) {
        linearThreshold_ = db2lin(threshold);
        slope_ = 1 / ratio;
        k_ = kAtSlope(1 / ratio);
        dbKneeThreshold_ = threshold + knee;
        kneeThreshold_ = db2lin(dbKneeThreshold_);
        dbYKneeThreshold_ = lin2db(kneeCurve(kneeThreshold_, k_));
        pre_.assign(1024, 0.f);
        write_ = (unsigned) (0.006f * kRate);
    }
    // mono in (both ears the same), mono out
    void run(std::vector<double>& x) {
        const float sr = kRate, postGain = std::pow(1 / saturate(1, k_), 0.6f);
        const float attackFrames = std::max(0.001f, attack_) * sr, releaseFrames = sr * release_, satReleaseFrames = 0.0025f * sr;
        const float z1 = 0.09f, z2 = 0.16f, z3 = 0.42f, z4 = 0.98f;
        const float A = 0.9999999999999998f * z1 + 1.8432219684323923e-16f * z2 - 1.9373394351676423e-16f * z3 + 8.824516011816245e-18f * z4;
        const float B = -1.5788320352845888f * z1 + 2.3305837032074286f * z2 - 0.9141194204840429f * z3 + 0.1623677525612032f * z4;
        const float C = 0.5334142869106424f * z1 - 1.272736789213631f * z2 + 0.9258856042207512f * z3 - 0.18656310191776226f * z4;
        const float D = 0.08783463138207234f * z1 - 0.1694162967925622f * z2 + 0.08588057951595272f * z3 - 0.00429891410546283f * z4;
        const float E = -0.042416883008123074f * z1 + 0.1115693827987602f * z2 - 0.09764676325265872f * z3 + 0.028494263462021576f * z4;
        const float a = releaseFrames * A, b = releaseFrames * B, c = releaseFrames * C, d = releaseFrames * D, e = releaseFrames * E;
        size_t i = 0;
        while (i < x.size()) {
            if (!std::isfinite(detector_)) detector_ = 1;
            const float desired = detector_;
            const float scaledDesired = std::asin(desired) / (float) (kPi / 2);
            float rate = 0;
            const bool releasing = scaledDesired > gain_;
            float diff = scaledDesired == 0 ? (releasing ? -1.f : 1.f) : lin2db(gain_ / scaledDesired);
            if (releasing) {
                maxAttackDiff_ = -1;
                if (!std::isfinite(diff)) diff = -1;
                float u = std::min(0.f, std::max(-12.f, diff));
                u = 0.25f * (u + 12);
                const float u2 = u * u, u3 = u2 * u, u4 = u2 * u2;
                const float frames = a + b * u + c * u2 + d * u3 + e * u4;
                rate = db2lin(5 / frames);
            } else {
                if (!std::isfinite(diff)) diff = 1;
                if (maxAttackDiff_ == -1 || maxAttackDiff_ < diff) maxAttackDiff_ = diff;
                const float eff = std::max(0.5f, maxAttackDiff_);
                rate = 1 - std::pow(0.25f / eff, 1 / attackFrames);
            }
            for (unsigned f = 0; f < 32 && i < x.size(); f++, i++) {
                const float in = (float) x[i];
                pre_[write_] = in;
                const float absIn = std::fabs(in);
                const float shaped = saturate(absIn, k_);
                const float atten = absIn <= 0.0001f ? 1 : shaped / absIn;
                const float dbAtten = std::max(2.f, -lin2db(atten));
                const float satRelease = db2lin(dbAtten / satReleaseFrames) - 1;
                const float r = atten > detector_ ? satRelease : 1;
                detector_ += (atten - detector_) * r;
                detector_ = std::min(1.f, detector_);
                if (!std::isfinite(detector_)) detector_ = 1;
                if (rate < 1) gain_ += (scaledDesired - gain_) * rate;
                else { gain_ *= rate; gain_ = std::min(1.f, gain_); }
                const float warped = (float) std::sin(kPi / 2 * gain_);
                x[i] = pre_[read_] * postGain * warped;
                read_ = (read_ + 1) & 1023; write_ = (write_ + 1) & 1023;
            }
        }
    }

private:
    static float db2lin(float db) { return std::pow(10.f, 0.05f * db); }
    static float lin2db(float v) { return 20 * std::log10(v); }
    float kneeCurve(float x, float k) const {
        if (x < linearThreshold_) return x;
        return linearThreshold_ + (1 - (float) std::exp((double) (-k * (x - linearThreshold_)))) / k;
    }
    float saturate(float x, float k) const {
        if (x < kneeThreshold_) return kneeCurve(x, k);
        return db2lin(dbYKneeThreshold_ + slope_ * (lin2db(x) - dbKneeThreshold_));
    }
    float kAtSlope(float desired) const {
        const float dbX = dbThreshold_ + dbKnee_, xv = db2lin(dbX);
        float x2 = 1, dbX2 = 0;
        if (!(xv < linearThreshold_)) { x2 = xv * 1.001f; dbX2 = lin2db(x2); }
        float lo = 0.1f, hi = 10000, k = 5, slope = 1;
        for (int i = 0; i < 15; i++) {
            if (!(xv < linearThreshold_)) slope = (lin2db(kneeCurve(x2, k)) - lin2db(kneeCurve(xv, k))) / (dbX2 - dbX);
            if (slope < desired) hi = k; else lo = k;
            k = std::sqrt(lo * hi);
        }
        return k;
    }
    float dbThreshold_, dbKnee_, ratio_, attack_, release_, linearThreshold_, slope_, k_, dbKneeThreshold_, kneeThreshold_, dbYKneeThreshold_;
    std::vector<float> pre_;
    unsigned read_ = 0, write_;
    float detector_ = 0, gain_ = 1, maxAttackDiff_ = -1;
};

// the soft clip's curve for drive d (atcCurve)
std::vector<float> atcCurve(double d, double master) {
    const int N = 16385;
    std::vector<float> c(N);
    const double td = std::tanh(d);
    for (int i = 0; i < N; i++) c[i] = (float) (std::tanh(d * kAtcSpan * (2.0 * i / (N - 1) - 1)) / td * master);
    return c;
}
inline double lerp(const double p[2], double q) { return p[0] + (p[1] - p[0]) * q; }

// a transmission's samples (24 kHz) through the radio's chain at quality q: 48 kHz, fading over its last fade s,
// shut where it ends (atcChain)
std::vector<double> atcChain(const SpeechData& D, const std::vector<double>& x, double q, double fade) {
    std::vector<double> y = upsample(x, kAtcRate);
    const double cut = D.cutoff[0] * std::pow(D.cutoff[1] / D.cutoff[0], q);
    WaBiquad hp = WaBiquad::pass(true, lerp(D.highpass, q), 0.85), lp1 = WaBiquad::pass(false, cut, 1), lp2 = WaBiquad::pass(false, cut + 180, 0.75);
    const std::vector<float> curve = atcCurve(lerp(D.drive, q), D.master);
    // the fade: from 1 at its start to 0 over its n 24 kHz samples
    const long n = (long) std::floor(fade * kAtcRate), len = (long) y.size();
    const double t1 = (double) (x.size() - n) / kAtcRate, t1e = t1 + (n - 1.0) / kAtcRate;
    for (long j = 0; j < len; j++) {
        double v = shape(curve, lp2.run(lp1.run(hp.run(y[j]))) / kAtcSpan);
        if (n) {
            double t = (double) j / kRate;
            if (t >= t1e) v = 0;
            else if (t > t1) v *= 1 - (t - t1) / (t1e - t1);
        }
        y[j] = v;
    }
    return y;
}

// a quality drawn from the mix: a range by its weight, then a value in it, to two places (atcQ)
double atcQ(const SpeechData& D, Draws& g) {
    double sum = 0;
    for (auto& m : D.mix) sum += m[0];
    double r = g.u() * sum;
    const std::vector<double>* m = &D.mix.back();
    for (auto& k : D.mix) { r -= k[0]; if (r <= 0) { m = &k; break; } }
    return std::round(((*m)[1] + ((*m)[2] - (*m)[1]) * g.u()) * 100) / 100;
}

// the store's room, made once from its own seed: two ears of noise ringing kRt[0] s in the lows, kRt[1] in the highs,
// a few early reflections, at unit energy (paRoom)
const std::vector<float>* paRoom() {
    static std::vector<float> room[2];
    static bool made = false;
    if (made) return room;
    Rng r(kRoomSeed);
    Draws g([&] { return r(); });
    const int sr = kRate, len = (int) std::lround(3.2 * sr);
    for (int ch = 0; ch < 2; ch++) {
        std::vector<float>& x = room[ch];
        x.assign(len, 0.f);
        double lp = 0, e = 0;
        for (int i = (int) std::lround(0.012 * sr); i < len; i++) {
            double t = (double) i / sr, fc = 7000 * std::pow(1200.0 / 7000, std::min(1.0, t / 2)), a = 1 - std::exp(-2 * kPi * fc / sr);
            lp += a * (g.uni(-1, 1) - lp);
            x[i] = (float) (lp * std::exp(-6.91 * t / kRt[0]) * (1 + 1.5 * std::exp(-t / 0.08)));
        }
        for (int k = 0; k < 8; k++) {
            int i = (int) std::lround(g.uni(0.008, 0.07) * sr);
            x[i] = (float) (x[i] + g.uni(-1, 1) * 0.6 * std::exp(-(double) i / sr / 0.05));
        }
        for (int i = 0; i < len; i++) e += (double) x[i] * x[i];
        const double s = 1 / std::sqrt(e);
        for (int i = 0; i < len; i++) x[i] = (float) (x[i] * s);
    }
    made = true;
    return room;
}

// the chime, the same every time (paChime)
const std::vector<double>& paChime() {
    static std::vector<double> x;
    if (!x.empty()) return x;
    const int sr = kRate, len = (int) std::ceil((kChime[1][1] + 2.4) * sr);
    std::vector<float> f(len, 0.f);
    for (auto& tone : kChime) {
        const int i0 = (int) std::lround(tone[1] * sr);
        for (auto& p : kPartials)
            for (int i = 0; i0 + i < len; i++) {
                double t = (double) i / sr;
                f[i0 + i] = (float) (f[i0 + i] + tone[2] * p[1] * std::sin(2 * kPi * tone[0] * p[0] * t) * std::exp(-t / p[2]) * std::min(1.0, t / 0.004));
            }
    }
    x.assign(f.begin(), f.end());
    return x;
}

double muEnc(double x) { return (x > 0) - (x < 0) ? ((x > 0) - (x < 0)) * std::log1p(kMu * std::fabs(x)) / std::log1p(kMu) : 0; }
double muDec(double y) { return (y > 0) - (y < 0) ? ((y > 0) - (y < 0)) * (std::pow(1 + kMu, std::fabs(y)) - 1) / kMu : 0; }

// a clip's speech at rate: mono 48 kHz from load, brought down
bool clipAt(const ClipLoader& load, const std::string& uri, int rate, std::vector<float>& out) {
    std::vector<float> s;
    if (!load(uri, s) || s.empty()) return false;
    out = rate == kRate ? s : downsample(s, rate);
    return true;
}
}  // namespace

// ---------- the data ----------
SpeechData parseSpeech(const std::string& text) {
    SpeechData D;
    std::istringstream in(text);
    std::string line;
    while (std::getline(in, line)) {
        std::istringstream ls(line);
        std::string k;
        if (!(ls >> k)) continue;
        if (k == "atc_r") {
            for (double* v : {&D.cutoff[0], &D.cutoff[1], &D.highpass[0], &D.highpass[1], &D.hiss[0], &D.hiss[1], &D.drive[0],
                              &D.drive[1], &D.voice[0], &D.voice[1], &D.flutterFrom, &D.flutterDepth, &D.dropoutsFrom,
                              &D.cracklePerS, &D.burst, &D.click, &D.tail[0], &D.tail[1], &D.lead[0], &D.lead[1], &D.hetHz,
                              &D.hetWobble, &D.hetLevel, &D.master})
                ls >> *v;
        } else if (k == "atc_mix") {
            std::vector<double> m(3);
            ls >> m[0] >> m[1] >> m[2];
            D.mix.push_back(m);
        } else if (k == "atc") {
            ls >> D.gap[0] >> D.gap[1] >> D.clickGap >> D.wait[0] >> D.wait[1] >> D.het >> D.atcLufs;
        } else if (k == "atc_x") {
            std::vector<SpeechData::Tx> ex;
            SpeechData::Tx t;
            while (ls >> t.clip >> t.lo >> t.hi) ex.push_back(t);
            if (!ex.empty()) D.exchanges.push_back(ex);
        } else if (k == "pa") {
            ls >> D.paLive >> D.paLufs;
        }
    }
    if (D.mix.empty()) D.mix = {{1, 0, 0.35}};
    return D;
}

double Draws::norm(double m, double s) {
    if (has_) { has_ = false; return m + s * spare_; }
    double r = std::sqrt(-2 * std::log(1 - u_())), t = 2 * kPi * u_();
    spare_ = r * std::sin(t); has_ = true;
    return m + s * r * std::cos(t);
}

std::string clipUri(const std::string& base, int clip) {
    char b[16];
    std::snprintf(b, sizeof b, "%03d.webm", clip);
    return base + b;
}

std::vector<float> downsample(const std::vector<float>& x, int rate) {
    const int k = kRate / rate, half = 24 * k;
    // a Blackman-windowed sinc, cut just under the new rate's half
    const double fc = 0.47 / k;
    std::vector<double> h(2 * half + 1);
    double sum = 0;
    for (int i = -half; i <= half; i++) {
        double s = i == 0 ? 2 * fc : std::sin(2 * kPi * fc * i) / (kPi * i);
        double w = 0.42 + 0.5 * std::cos(kPi * i / half) + 0.08 * std::cos(2 * kPi * i / half);
        h[i + half] = s * w; sum += s * w;
    }
    for (auto& v : h) v /= sum;
    std::vector<float> y(x.size() / k);
    for (size_t j = 0; j < y.size(); j++) {
        long c = (long) j * k;
        double acc = 0;
        for (int i = -half; i <= half; i++) {
            long n = c - i;
            if (n >= 0 && n < (long) x.size()) acc += h[i + half] * x[n];
        }
        y[j] = (float) acc;
    }
    return y;
}

// ---------- ATC ----------
AtcKeyed atcTx(const SpeechData& R, const std::vector<float>* sp, double q, bool het, Draws& g) {
    const int SR = kAtcRate, L = sp ? (int) sp->size() : 0;
    const int pre = (int) std::floor(g.uni(R.lead[0], R.lead[1]) * SR), post = (int) std::floor(0.03 * SR), n = pre + L + post;
    std::vector<double> v(n, 0.0), x(n, 0.0);
    if (L) {
        double e = 0;
        for (int i = 0; i < L; i++) e += (double) (*sp)[i] * (*sp)[i];
        const double k = 0.14 / (std::sqrt(e / L) + 1e-9), vo = lerp(R.voice, q);
        for (int i = 0; i < L; i++) v[pre + i] = std::min(0.95, std::max(-0.95, (*sp)[i] * k)) * vo;
    }
    const double hiss = R.hiss[0] + (R.hiss[1] - R.hiss[0]) * std::pow(q, 1.5), burst = hiss * R.burst;
    const int a = (int) std::floor(0.006 * SR), b = (int) std::floor(0.022 * SR);
    // key-up: the static rises to the burst, then settles to the hiss
    std::vector<double> noise(n);
    for (int i = 0; i < n; i++)
        noise[i] = g.uni(-1, 1) * (i < a ? burst * i / (a - 1) : i < b ? burst + (hiss - burst) * (i - a) / (b - a - 1) : hiss);
    // the signal fading in and out
    const double d = R.flutterDepth * std::max(0.0, q - R.flutterFrom) / (1 - R.flutterFrom);
    if (d) {
        double rate = g.uni(4, 13), ph = 0;
        for (int i = 0; i < n; i++) {
            rate += g.norm(0, 0.02); ph += rate;
            const double s = 0.5 + 0.5 * std::sin(2 * kPi * ph / SR);
            v[i] *= 1 - d * s * s;
        }
    }
    if (q > R.dropoutsFrom) {
        for (int j = 0, J = (int) std::floor((q - R.dropoutsFrom) * 12); j < J; j++) {
            const int s0 = g.in(pre, std::max(pre + 1, n - post)), w = (int) std::floor(g.uni(0.04, 0.14) * SR);
            for (int i = s0; i < std::min(n, s0 + w); i++) { v[i] *= 0.05; noise[i] *= 1.8; }
        }
    }
    const double cr = R.cracklePerS * q * q / SR;
    std::vector<uint8_t> hit(n);
    for (int i = 0; i < n; i++) hit[i] = g.u() < cr ? 1 : 0;
    for (int i = 0; i < n; i++) { const double c = g.uni(-0.9, 0.9); x[i] = v[i] + noise[i] + (hit[i] ? c : 0); }
    // stepped on: a second carrier beating against this one, a whine that wobbles
    if (het) {
        const int s0 = (int) std::floor(n * 0.35), s1 = (int) std::floor(n * 0.75), N = s1 - s0;
        double ph = 0;
        for (int i = 0; i < N; i++) {
            ph += R.hetHz + R.hetWobble * std::sin(2 * kPi * 0.7 * (s0 + i) / SR);
            x[s0 + i] += R.hetLevel * std::sin(2 * kPi * ph / SR) * std::pow(0.5 - 0.5 * std::cos(2 * kPi * i / (N - 1)), 0.3);
        }
    }
    auto click = [&](std::vector<double>& y, double amp) {
        const int m = (int) std::floor(0.0015 * SR);
        for (int i = 0; i < m && i < (int) y.size(); i++) y[i] += amp * std::sin(kPi * i / (m - 1));
    };
    click(x, R.click);
    // key-off: a click, then the squelch tail, also just above the hiss
    const int tl = (int) std::floor(g.uni(R.tail[0], R.tail[1]) * SR);
    std::vector<double> tail(tl);
    for (int i = 0; i < tl; i++) tail[i] = g.uni(-1, 1) * burst * (1 - 0.3 * i / (tl - 1));
    click(tail, -R.click);
    return {std::move(x), std::move(tail)};
}

std::vector<double> atcTransmission(const SpeechData& D, const std::vector<float>* sp, double q, bool het, Draws& g) {
    AtcKeyed K = atcTx(D, sp, q, het, g);
    std::vector<double> y = atcChain(D, K.x, q, 0), t = atcChain(D, K.tail, q, 0.004);
    y.insert(y.end(), t.begin(), t.end());
    return y;
}

bool renderAtc(const SpeechData& D, int exchange, Draws& g, const ClipLoader& load, const std::string& base,
               std::vector<float>& out) {
    if (exchange < 0 || exchange >= (int) D.exchanges.size()) return false;
    const auto& ex = D.exchanges[exchange];
    std::vector<std::vector<float>> sp(ex.size());
    for (size_t i = 0; i < ex.size(); i++)
        if (ex[i].clip && !clipAt(load, clipUri(base, ex[i].clip), kAtcRate, sp[i])) return false;
    // one spoken call, any, stepped on now and then
    std::vector<int> said;
    for (size_t i = 0; i < ex.size(); i++) if (ex[i].clip) said.push_back((int) i);
    int het = -1;
    if (!said.empty() && g.u() < D.het) het = said[(int) std::floor(g.u() * said.size())];
    std::vector<double> mix;
    double t = 0;
    auto put = [&](const std::vector<double>& y, double at) {
        const size_t s = (size_t) std::llround(at * kRate);
        if (mix.size() < s + y.size()) mix.resize(s + y.size(), 0.0);
        for (size_t i = 0; i < y.size(); i++) mix[s + i] += y[i];
    };
    for (size_t i = 0; i < ex.size(); i++) {
        const auto& tx = ex[i];
        const double q = tx.lo < 0 ? atcQ(D, g) : std::round(g.uni(tx.lo, tx.hi) * 100) / 100;
        if (i) t += g.uni(D.gap[0], D.gap[1]);
        for (int k = 0; k < (tx.clip ? 1 : 2); k++) {
            std::vector<double> y = atcTransmission(D, tx.clip ? &sp[i] : nullptr, q, (int) i == het, g);
            put(y, t);
            t += (double) y.size() / kRate + (tx.clip ? 0 : D.clickGap);
        }
    }
    out.assign(mix.begin(), mix.end());
    return true;
}

// ---------- the PA ----------
std::vector<double> paLine(const std::vector<float>& sp, Draws& g, double feed, int& preOut) {
    const int SR = kPhone, L = (int) sp.size();
    const int pre = (int) std::lround(g.uni(0.25, 0.9) * SR), post = (int) std::lround(g.uni(0.25, 0.7) * SR), cl = (int) std::lround(0.09 * SR);
    const int n = pre + L + post + cl;
    std::vector<double> x(n, 0.0);
    double e = 0;
    for (int i = 0; i < L; i++) e += (double) sp[i] * sp[i];
    const double k = std::pow(10.0, g.uni(-27, -13) / 20) / (std::sqrt(e / L) + 1e-9);
    for (int i = 0; i < L; i++) x[pre + i] = sp[i] * k;
    // the store behind the talker (a soft rumble), and the line's hiss
    const double room = std::pow(10.0, g.uni(-50, -40) / 20), hiss = std::pow(10.0, -58.0 / 20);
    double lp = 0;
    for (int i = 0; i < n - cl; i++) { lp += 0.06 * (g.uni(-1, 1) - lp); x[i] += lp * room * 4 + g.uni(-1, 1) * hiss; }
    // feedback: a ring that swells while the talker talks, until they turn away from the speaker
    if (g.u() < feed) {
        const double f = g.uni(1100, 2900);
        const int s0 = pre + (int) std::lround(L * g.uni(0.2, 0.6)), up = (int) std::lround(g.uni(0.2, 0.5) * SR),
                  hold = (int) std::lround(g.uni(0.2, 0.6) * SR), dn = (int) std::lround(0.08 * SR);
        const double A = g.uni(0.5, 0.9);
        for (int i = 0; i < up + hold + dn && s0 + i < n - cl; i++)
            x[s0 + i] += A * std::sin(2 * kPi * f * i / SR) * (i < up ? std::pow((double) i / up, 2) : i < up + hold ? 1 : 1 - (double) (i - up - hold) / dn);
    }
    // the hang-up: a knock and a rattle, then nothing
    const int c0 = n - cl;
    for (int i = 0; i < cl; i++) {
        const double t = (double) i / SR;
        const double a = g.uni(-1, 1), b = g.uni(-1, 1);
        x[c0 + i] = 0.8 * std::exp(-t / 0.012) * (std::sin(2 * kPi * 140 * t) + 0.6 * a) + 0.15 * std::exp(-t / 0.03) * b;
    }
    for (int i = 0; i < n; i++) x[i] = muDec(std::round(muEnc(std::max(-1.0, std::min(1.0, x[i]))) * 127) / 127);
    preOut = pre;
    return x;
}

bool renderPa(const SpeechData& D, int clip, Draws& g, const ClipLoader& load, const std::string& base,
              std::vector<float>& out, double feed) {
    if (clip < 1 || clip > (int) D.paLive.size()) return false;
    const bool live = D.paLive[clip - 1] == '1';
    std::vector<float> sp;
    if (!clipAt(load, clipUri(base, clip), live ? kPhone : kRecRate, sp)) return false;
    paAnnounce(live, sp, g, out, feed);
    return true;
}

void paAnnounce(bool live, const std::vector<float>& sp, Draws& g, std::vector<float>& out, double feed) {
    const double t0 = kChimeTalk;
    // the talker: a live page down the phone line, or a recorded message, at its time on the 48 kHz frames
    std::vector<double> x;
    double at, vEnd, k = 1;
    int rate;
    if (live) {
        int pre;
        x = paLine(sp, g, feed, pre);
        rate = kPhone; at = t0;
    } else {
        double e = 0;
        for (float s : sp) e += (double) s * s;
        k = 0.1 / (std::sqrt(e / sp.size()) + 1e-9);
        x.assign(sp.begin(), sp.end());
        rate = kRecRate; at = t0 + g.uni(0.2, 0.5);
    }
    vEnd = at + (double) x.size() / rate;
    const double end = vEnd + kRt[0] + 0.3;
    const size_t N = (size_t) std::ceil(end * kRate);
    std::vector<double> voice(N, 0.0);
    placeAt(voice, x, rate, at);
    if (live) {
        WaBiquad f[5] = {WaBiquad::pass(true, 300, kButterQ), WaBiquad::pass(true, 300, kButterQ), WaBiquad::peak(2500, 0.8, 4),
                         WaBiquad::pass(false, 3400, kButterQ), WaBiquad::pass(false, 3400, kButterQ)};
        for (auto& s : voice) { double v = s; for (auto& q : f) v = q.run(v); s = v * 1.6; }
    } else {
        WaBiquad hp = WaBiquad::pass(true, 150, kButterQ), lp = WaBiquad::pass(false, 7000, kButterQ);
        for (auto& s : voice) s = lp.run(hp.run(s * k));
    }
    // the amplifier: the chime and the voice into the limiter
    std::vector<double> amp = std::move(voice);
    const auto& chime = paChime();
    for (size_t i = 0; i < chime.size() && i < N; i++) amp[i] += 0.45 * chime[i];
    Compressor lim(-34, 4, 16, 0.003f, 0.3f);
    lim.run(amp);
    // the hum (60 Hz and its harmonics, as a normalized PeriodicWave) while the page zone is open
    {
        double peak = 0;
        for (int i = 0; i < 4096; i++) {
            double s = 0, p = 2 * kPi * i / 4096;
            for (int h = 1; h < 6; h++) s += kHumH[h] * std::sin(h * p);
            peak = std::max(peak, std::fabs(s));
        }
        const double stop = vEnd + 0.06;
        for (size_t i = 0; i < N && i < (size_t) (stop * kRate); i++) {
            const double t = (double) i / kRate;
            double gl = t < 0.05 ? kHum * t / 0.05 : t <= vEnd ? kHum : t < vEnd + 0.04 ? kHum * (1 - (t - vEnd) / 0.04) : 0;
            if (!gl) continue;
            double s = 0;
            for (int h = 1; h < 6; h++) s += kHumH[h] * std::sin(2 * kPi * 60 * h * t);
            amp[i] += gl * s / peak;
        }
    }
    // the ceiling speakers within earshot: the nearest grid points to where you stand
    const double h = g.uni(kCeil[0], kCeil[1]), spc = h * g.uni(kSpace[0], kSpace[1]), ox = g.uni(0, spc), oy = g.uni(0, spc);
    std::vector<std::pair<double, double>> pts;
    for (int i = -2; i <= 2; i++)
        for (int j = -2; j <= 2; j++) {
            const double dx = i * spc - ox, dy = j * spc - oy;
            pts.push_back({dx, std::sqrt(h * h + dx * dx + dy * dy)});
        }
    std::stable_sort(pts.begin(), pts.end(), [](auto& a, auto& b) { return a.second < b.second; });
    const int n = g.in(3, 6);
    const double d0 = pts[0].second, dry = g.uni(kDry[0], kDry[1]);
    std::vector<double> L(N, 0.0), R(N, 0.0), wet(N, 0.0);
    for (int s = 0; s < n; s++) {
        const double dx = pts[s].first, d = pts[s].second;
        std::vector<double> c = delayed(amp, (d - d0) / 343);
        const double lv = (d0 / d) * std::pow(10.0, g.uni(-3, 3) / 20);
        const float pan = (float) std::max(-0.8, std::min(0.8, 1.2 * dx / d));
        const double pf = g.uni(800, 1600), pg = g.uni(3, 7);
        WaBiquad pk = WaBiquad::peak(pf, 1.2, pg), lp = WaBiquad::pass(false, 1500 + 6500 * std::pow(h / d, 1.5), kButterQ),
                 hp = WaBiquad::pass(true, 140, kButterQ);
        for (size_t i = 0; i < N; i++) {
            const double v = hp.run(lp.run(pk.run(c[i]))) * lv;
            float l = (float) v, r = (float) v;
            mc::pan(pan, l, r);
            L[i] += l * dry; R[i] += r * dry;
            wet[i] += v;
        }
    }
    // the store's room, far stronger than the speakers themselves
    const std::vector<float>* room = paRoom();
    std::vector<double> wl(N, 0.0), wr(N, 0.0);
    convolve(wet, room[0], room[1], wl, wr);
    out.resize(2 * N);
    for (size_t i = 0; i < N; i++) { out[2 * i] = (float) (L[i] + 1.4 * wl[i]); out[2 * i + 1] = (float) (R[i] + 1.4 * wr[i]); }
}

int BufferSource::decode(float* out, int max) {
    const size_t frames = pcm_.size() / ch_;
    int n = 0;
    for (; n < max && pos_ < frames; n++, pos_++) {
        out[2 * n] = pcm_[pos_ * ch_];
        out[2 * n + 1] = pcm_[pos_ * ch_ + (ch_ - 1)];
    }
    return n;
}

}  // namespace mc
