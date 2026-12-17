// The soundscapes (the game's data/scapes.js, core/sound.js and core/room.js): how the music is played. Each is a
// chain of stages (narrowing toward mono, filters, a drive, the tape's warble) and a room, played live here sample by
// sample: the room is the game's feedback delay network itself, fed the music, where the game convolves with that
// network's echo of a click. The rain is placed in each too (RainPlace): it comes from outside, so it gets what the
// walls let through and, where there is one, the room's echo.
#pragma once
#include <algorithm>
#include <cmath>
#include <memory>
#include <sstream>
#include <string>
#include <vector>

#include "dsp.h"

namespace mc {

constexpr double kWarbleBase = 0.006;     // WARBLE_BASE: the delay the tape swings about
constexpr double kTapeMax = 0.05;         // TAPE_MAX
constexpr double kScapeLevel = 0.036;     // SCAPE_LEVEL: a song's level in the mix over its file's
constexpr double kRoomEnd = 1.3;          // ROOM_END: the game's echo stops this many room times in
// WARBLE: the tape's sines, [Hz, share of the swing, phase], at the soundscape's wow (the first four) and flutter
constexpr double kWow[4][3] = {{0.23, 0.35, 0.4}, {0.47, 0.3, 2.1}, {0.83, 0.2, 4.0}, {1.37, 0.15, 5.3}};
constexpr double kFlutter[3][3] = {{7.1, 0.5, 1.2}, {9.8, 0.3, 3.3}, {12.3, 0.2, 0.7}};

struct RoomSpec {
    double rt = 1, pre = 0, scale = 1, apScale = 1, apG = 0.5, hf = 0.5, erLp = 0, erGain = 1, tail = 1;
    struct Er { double d, g; int side; double off, go; };
    std::vector<Er> er;
};

struct Stage {
    enum Kind { Mono, Hp, Lp, Peak, Drive, Tape } kind;
    double a = 0, b = 0, c = 0;
    bool chorus = false;
    double ch[4] = {0, 0, 0, 0};          // chorus: delay s, swing s, Hz, dB
};

struct ScapeSpec {
    std::string id;
    double gain = 1, rate = 1, roomDb = 0;
    std::vector<Stage> chain;
    bool hasRoom = false;
    RoomSpec room;
};

// The soundscapes as tools/radio-data.mjs writes them, one line each: "scape id gain rate roomDb", its stages
// ("mono k", "hp Hz", "lp Hz", "peak Hz dB Q", "drive d", "tape wow flutter [delay swing Hz dB]"), then "room rt pre
// scale apScale apG hf erLp erGain tail" and its "er delay gain side offset softer" lines.
inline std::vector<ScapeSpec> parseScapes(const std::string& text) {
    std::vector<ScapeSpec> out;
    std::istringstream in(text);
    std::string line;
    while (std::getline(in, line)) {
        std::istringstream ls(line);
        std::string k;
        if (!(ls >> k)) continue;
        if (k == "scape") { out.emplace_back(); ls >> out.back().id >> out.back().gain >> out.back().rate >> out.back().roomDb; continue; }
        if (out.empty()) continue;
        ScapeSpec& S = out.back();
        Stage st{};
        if (k == "mono") { st.kind = Stage::Mono; ls >> st.a; }
        else if (k == "hp") { st.kind = Stage::Hp; ls >> st.a; }
        else if (k == "lp") { st.kind = Stage::Lp; ls >> st.a; }
        else if (k == "peak") { st.kind = Stage::Peak; ls >> st.a >> st.b >> st.c; }
        else if (k == "drive") { st.kind = Stage::Drive; ls >> st.a; }
        else if (k == "tape") { st.kind = Stage::Tape; ls >> st.a >> st.b; st.chorus = (bool) (ls >> st.ch[0] >> st.ch[1] >> st.ch[2] >> st.ch[3]); }
        else if (k == "room") {
            RoomSpec& R = S.room; S.hasRoom = true;
            ls >> R.rt >> R.pre >> R.scale >> R.apScale >> R.apG >> R.hf >> R.erLp >> R.erGain >> R.tail;
            continue;
        } else if (k == "er") {
            RoomSpec::Er e{}; ls >> e.d >> e.g >> e.side >> e.off >> e.go; S.room.er.push_back(e); continue;
        } else continue;
        S.chain.push_back(st);
    }
    return out;
}

// A peaking biquad as Web Audio computes it.
inline void peaking(Biquad& q, double hz, double db, double Q, double fs = kRate) {
    double w0 = 2 * kPi * hz / fs, A = std::pow(10.0, db / 40), alpha = std::sin(w0) / (2 * Q), c = std::cos(w0);
    double a0 = 1 + alpha / A;
    q.b0 = (1 + alpha * A) / a0; q.b1 = -2 * c / a0; q.b2 = (1 - alpha * A) / a0; q.a1 = -2 * c / a0; q.a2 = (1 - alpha / A) / a0;
}

// A sine added to a delay's time, as the game's OscillatorNode: A·sin(2πft + ph), turned by a rotation each sample.
struct Sine {
    double c = 1, s = 0, cr = 1, sr = 0, A = 0;
    void set(double hz, double ph, double amp) {
        c = std::sin(ph); s = std::cos(ph);       // c carries sin(θ), s cos(θ)
        cr = std::cos(2 * kPi * hz / kRate); sr = std::sin(2 * kPi * hz / kRate); A = amp;
    }
    inline double next() {
        double v = A * c;
        double nc = c * cr + s * sr, ns = s * cr - c * sr;
        c = nc; s = ns;
        return v;
    }
    void renorm() { double m = 1 / std::sqrt(c * c + s * s); c *= m; s *= m; }
};

// A delay line read at a moving, fractional delay, between samples in a straight line (Web Audio's DelayNode).
struct ModDelay {
    std::vector<float> b;
    int w = 0, n = 0;
    void init(double maxSecs) { n = (int) std::ceil(maxSecs * kRate) + 4; b.assign(n, 0.f); w = 0; }
    inline float run(float x, double delaySecs) {
        b[w] = x;
        double rp = w - delaySecs * kRate;
        while (rp < 0) rp += n;
        int i = (int) rp;
        double f = rp - i;
        int j = i + 1 == n ? 0 : i + 1;
        float y = (float) (b[i] + (b[j] - b[i]) * f);
        if (++w == n) w = 0;
        return y;
    }
};

// The room, live: the game's roomIR loop (core/room.js) with the music where it puts a click.
class Room {
public:
    explicit Room(const RoomSpec& R) {
        const double fs = kRate, LINES[8] = {37.1, 43.7, 51.3, 59.9, 67.1, 73.7, 83.3, 93.1}, APS[4] = {4.7, 6.3, 9.1, 13.3};
        const double w8 = 2 * kPi * 8000 / fs;
        for (int i = 0; i < 8; i++) {
            L_[i] = std::max(16, (int) std::lround(LINES[i] * R.scale * fs / 1000));
            lb_[i].assign(L_[i], 0.f);
            g_[i] = (float) std::pow(10.0, -3.0 * L_[i] / (R.rt * fs));
            double e = std::pow(10.0, -3.0 * L_[i] / (R.rt * fs) * (1 / R.hf - 1)), e2 = e * e, A = 1 - e2, B = -2 * (1 - e2 * std::cos(w8));
            a_[i] = (float) ((-B - std::sqrt(B * B - 4 * A * A)) / (2 * A));
            b_[i] = (float) (1 - a_[i]);
        }
        for (int j = 0; j < 4; j++) { apl_[j] = std::max(8, (int) std::lround(APS[j] * R.apScale * fs / 1000)); apb_[j].assign(apl_[j], 0.f); }
        apg_ = R.apG;
        int mx = 16;
        for (auto& e : R.er) {
            ed_.push_back((int) std::lround(e.d * fs)); eg_.push_back((float) e.g); es_.push_back(e.side);
            eo_.push_back((int) std::lround(e.off * fs)); ego_.push_back((float) e.go);
            mx = std::max(mx, ed_.back() + eo_.back() + 2);
        }
        pre_ = (int) std::lround(R.pre * fs);
        P_ = pre_ + mx;
        pb_.assign(P_, 0.f);
        elp_ = R.erLp ? 1 - std::exp(-2 * kPi * R.erLp / fs) : 0;
        tail_ = R.tail; ke_ = R.tail * R.erGain;
        ringFrames_ = (int64_t) ((R.pre + R.rt * kRoomEnd) * fs);
    }
    int64_t ringFrames() const { return ringFrames_; }

    // one sample in (both ears mixed), one out to each ear
    inline void run(float in, float& outL, float& outR) {
        static const int SL[8] = {1, 1, -1, -1, 1, -1, 1, -1}, SR[8] = {1, -1, 1, -1, -1, 1, 1, -1};
        pb_[pw_] = in;
        int q0 = pw_ - pre_; if (q0 < 0) q0 += P_;
        double u = pb_[q0], e0 = 0, e1 = 0;
        for (size_t k = 0; k < ed_.size(); k++) {
            int i1 = q0 - ed_[k]; if (i1 < 0) i1 += P_;
            int i2 = i1 - eo_[k]; if (i2 < 0) i2 += P_;
            double s1 = (double) pb_[i1] * eg_[k], s2 = (double) pb_[i2] * eg_[k] * ego_[k];
            if (es_[k]) { e1 += s1; e0 += s2; } else { e0 += s1; e1 += s2; }
        }
        if (elp_) { e0l_ += elp_ * (e0 - e0l_); e1l_ += elp_ * (e1 - e1l_); } else { e0l_ = e0; e1l_ = e1; }
        if (++pw_ == P_) pw_ = 0;
        for (int j = 0; j < 4; j++) {
            float* bf = apb_[j].data(); int i = apw_[j];
            double d = bf[i], v = u + apg_ * d;
            u = d - apg_ * v; bf[i] = (float) v;
            apw_[j] = i + 1 == apl_[j] ? 0 : i + 1;
        }
        for (int i = 0; i < 8; i++) {
            double y = lb_[i][lw_[i]];
            lp_[i] = (float) (b_[i] * y + a_[i] * lp_[i]);
            h_[i] = (float) (lp_[i] * g_[i]);
        }
        double a0 = h_[0] + h_[1], a1 = h_[0] - h_[1], a2 = h_[2] + h_[3], a3 = h_[2] - h_[3], a4 = h_[4] + h_[5], a5 = h_[4] - h_[5], a6 = h_[6] + h_[7], a7 = h_[6] - h_[7];
        double c0 = a0 + a2, c2 = a0 - a2, c1 = a1 + a3, c3 = a1 - a3, c4 = a4 + a6, c6 = a4 - a6, c5 = a5 + a7, c7 = a5 - a7;
        h_[0] = (float) (c0 + c4); h_[4] = (float) (c0 - c4); h_[1] = (float) (c1 + c5); h_[5] = (float) (c1 - c5);
        h_[2] = (float) (c2 + c6); h_[6] = (float) (c2 - c6); h_[3] = (float) (c3 + c7); h_[7] = (float) (c3 - c7);
        double l = 0, r = 0;
        const double r8 = 1 / std::sqrt(8.0);
        for (int i = 0; i < 8; i++) {
            float z = (float) (h_[i] * r8 + u);
            lb_[i][lw_[i]] = z; lw_[i] = lw_[i] + 1 == L_[i] ? 0 : lw_[i] + 1;
            l += SL[i] * z; r += SR[i] * z;
        }
        outL = (float) (tail_ * l + ke_ * e0l_);
        outR = (float) (tail_ * r + ke_ * e1l_);
    }

private:
    int L_[8], lw_[8] = {0}, apl_[4], apw_[4] = {0}, pre_ = 0, P_ = 0, pw_ = 0;
    std::vector<float> lb_[8], apb_[4], pb_;
    float g_[8], a_[8], b_[8], lp_[8] = {0}, h_[8] = {0};
    double apg_ = 0.5, elp_ = 0, tail_ = 1, ke_ = 1, e0l_ = 0, e1l_ = 0;
    std::vector<int> ed_, es_, eo_;
    std::vector<float> eg_, ego_;
    int64_t ringFrames_ = 0;
};

// Where the rain sits in a soundscape. It's outside: the walls let only some of it through (a fourth-order Butterworth
// low-pass, a high-pass in the Lobby, near mono in Forecast), the rooms add their echo of it, and Vapor's rain falls
// slowed with its music. Each is brought back to the dry rain's level.
struct RainSpec {
    const char* id;
    double lp, lpOrder, hp, mono, rate, roomDb, gainDb;   // lp and hp in Hz (0: none); roomDb 0: no echo
};
constexpr RainSpec kRainPlaces[] = {
    {"clean", 9000, 2, 0, 0, 1, 0, 0},
    {"mall", 2500, 4, 0, 0, 1, -8, -2.2},
    {"forecast", 1200, 4, 0, 0.85, 1, 0, 1.4},
    {"lobby", 3000, 4, 150, 0, 1, -11, 5},
    {"vapor", 6000, 4, 0, 0, 0.85, -7, -1.6},
};

// One Butterworth section at Q (Web Audio's RBJ form, Q linear)
inline void butterSection(Biquad& q, bool high, double hz, double Q) {
    double w0 = 2 * kPi * std::fmin(hz, kRate / 2) / kRate, c = std::cos(w0), alpha = std::sin(w0) / (2 * Q), a0 = 1 + alpha;
    if (high) { q.b0 = (1 + c) / 2; q.b1 = -(1 + c); } else { q.b0 = (1 - c) / 2; q.b1 = 1 - c; }
    q.b2 = q.b0;
    q.b0 /= a0; q.b1 /= a0; q.b2 /= a0; q.a1 = -2 * c / a0; q.a2 = (1 - alpha) / a0;
}

class RainPlace {
public:
    RainPlace(const std::string& id, const RoomSpec* room) {
        for (auto& P : kRainPlaces) if (id == P.id) { spec_ = P; known_ = true; }
        if (!known_) return;
        if (spec_.lp > 0) {
            // a fourth order is two sections at Q 0.541 and 1.307; a second order is one at √½
            if (spec_.lpOrder >= 4) { for (int e = 0; e < 2; e++) { butterSection(lp_[0][e], false, spec_.lp, 0.5411961); butterSection(lp_[1][e], false, spec_.lp, 1.3065630); } nLp_ = 2; }
            else { for (int e = 0; e < 2; e++) butterSection(lp_[0][e], false, spec_.lp, std::sqrt(0.5)); nLp_ = 1; }
        }
        if (spec_.hp > 0) { for (int e = 0; e < 2; e++) butterSection(hp_[e], true, spec_.hp, std::sqrt(0.5)); }
        if (room && spec_.roomDb != 0) { room_.reset(new Room(*room)); roomGain_ = (float) std::pow(10.0, spec_.roomDb / 20); }
        gain_ = (float) std::pow(10.0, spec_.gainDb / 20);
    }
    // how fast the rain falls here (1: as made)
    double rate() const { return known_ ? spec_.rate : 1; }
    int64_t ringFrames() const { return room_ ? room_->ringFrames() : 0; }

    // the rain, n frames in place; in and out may be the same
    inline void run(const float* in, float* out, int n) {
        if (!known_) { if (out != in) std::copy(in, in + 2 * n, out); return; }
        const float h = (float) (spec_.mono / 2), k = 1 - h;
        for (int i = 0; i < n; i++) {
            float l = in[2 * i], r = in[2 * i + 1];
            for (int s = 0; s < nLp_; s++) { l = lp_[s][0].run(l); r = lp_[s][1].run(r); }
            if (spec_.hp > 0) { l = hp_[0].run(l); r = hp_[1].run(r); }
            if (h > 0) { float L = k * l + h * r, R = h * l + k * r; l = L; r = R; }
            if (room_) { float rl, rr; room_->run(0.5f * (l + r), rl, rr); l += rl * roomGain_; r += rr * roomGain_; }
            out[2 * i] = l * gain_; out[2 * i + 1] = r * gain_;
        }
    }
    // its echo ringing out once the rain is placed elsewhere: n frames added to out
    inline void ringOut(float* out, int n) {
        if (!room_) return;
        for (int i = 0; i < n; i++) { float rl, rr; room_->run(0, rl, rr); out[2 * i] += rl * roomGain_ * gain_; out[2 * i + 1] += rr * roomGain_ * gain_; }
    }

private:
    RainSpec spec_{};
    bool known_ = false;
    Biquad lp_[2][2], hp_[2];
    int nLp_ = 0;
    std::unique_ptr<Room> room_;
    float roomGain_ = 0, gain_ = 1;
};

// One soundscape, playing: its stages, then straight on and into its room, both through its gain.
class ScapeChain {
public:
    explicit ScapeChain(const ScapeSpec& S) : S_(S), rain_(S.id, S.hasRoom ? &S.room : nullptr) {
        for (auto& st : S.chain) {
            Proc p; p.st = st;
            if (st.kind == Stage::Hp || st.kind == Stage::Lp) for (auto& q : p.q) q.set(st.kind == Stage::Hp, st.a);
            if (st.kind == Stage::Peak) for (auto& q : p.q) peaking(q, st.a, st.b, st.c);
            if (st.kind == Stage::Drive) {
                p.curve.resize(4097);
                for (int i = 0; i < 4097; i++) p.curve[i] = (float) (std::tanh(st.a * (i / 1024.0 - 2)) / std::tanh(st.a));
            }
            if (st.kind == Stage::Tape) {
                for (auto& d : p.d) d.init(kTapeMax);
                double bend[2] = {std::pow(2.0, st.a / 1200) - 1, std::pow(2.0, st.b / 1200) - 1};
                for (int k = 0; k < 4; k++) p.sines.emplace_back(), p.sines.back().set(kWow[k][0], kWow[k][2], bend[0] * kWow[k][1] / (2 * kPi * kWow[k][0]));
                for (int k = 0; k < 3; k++) p.sines.emplace_back(), p.sines.back().set(kFlutter[k][0], kFlutter[k][2], bend[1] * kFlutter[k][1] / (2 * kPi * kFlutter[k][0]));
                if (st.chorus) {
                    for (auto& d : p.cd) d.init(kTapeMax);
                    p.chorusSine.set(st.ch[2], 0, st.ch[1]);
                    p.chorusGain = (float) std::pow(10.0, st.ch[3] / 20);
                }
            }
            procs_.push_back(std::move(p));
        }
        if (S.hasRoom) { room_.reset(new Room(S.room)); roomGain_ = (float) std::pow(10.0, S.roomDb / 20); }
    }
    const ScapeSpec& spec() const { return S_; }
    // how long it rings on once its input stops (the music's room or the rain's, whichever is longer)
    int64_t ringFrames() const { return std::max<int64_t>(room_ ? room_->ringFrames() : 0, rain_.ringFrames()); }
    RainPlace& rain() { return rain_; }

    inline void run(float& l, float& r) {
        for (auto& p : procs_) {
            const Stage& st = p.st;
            switch (st.kind) {
                case Stage::Mono: {
                    float h = (float) (st.a / 2), k = 1 - h, L = k * l + h * r, R = h * l + k * r;
                    l = L; r = R; break;
                }
                case Stage::Hp: case Stage::Lp: case Stage::Peak:
                    l = p.q[0].run(l); r = p.q[1].run(r); break;
                case Stage::Drive:
                    l = (float) (shape(p.curve, l / (2 * kScapeLevel)) * kScapeLevel);
                    r = (float) (shape(p.curve, r / (2 * kScapeLevel)) * kScapeLevel);
                    break;
                case Stage::Tape: {
                    double dt = kWarbleBase;
                    for (auto& s : p.sines) dt += s.next();
                    float dl = p.d[0].run(l, dt), dr = p.d[1].run(r, dt);
                    if (st.chorus) {
                        double ct = st.ch[0] + p.chorusSine.next();
                        // the ears crossed into the chorus's delay
                        float cl = p.cd[0].run(dr, ct), cr = p.cd[1].run(dl, ct);
                        dl += cl * p.chorusGain; dr += cr * p.chorusGain;
                    }
                    l = dl; r = dr;
                    if (++p.tick == kRate) { p.tick = 0; for (auto& s : p.sines) s.renorm(); p.chorusSine.renorm(); }
                    break;
                }
            }
        }
        float g = (float) S_.gain;
        if (room_) {
            float rl, rr;
            room_->run(0.5f * (l + r), rl, rr);
            l = (l + rl * roomGain_) * g; r = (r + rr * roomGain_) * g;
        } else {
            l *= g; r *= g;
        }
    }

private:
    struct Proc {
        Stage st;
        Biquad q[2];
        std::vector<float> curve;
        ModDelay d[2], cd[2];
        std::vector<Sine> sines;
        Sine chorusSine;
        float chorusGain = 0;
        int tick = 0;
    };
    // a WaveShaper's curve read at x (−1 to 1, held past either end), between points in a straight line
    static inline double shape(const std::vector<float>& c, double x) {
        const int N = (int) c.size();
        double v = (N - 1) * 0.5 * (x + 1);
        if (v <= 0) return c[0];
        if (v >= N - 1) return c[N - 1];
        int k = (int) v;
        return c[k] + (c[k + 1] - c[k]) * (v - k);
    }
    ScapeSpec S_;
    RainPlace rain_;
    std::vector<Proc> procs_;
    std::unique_ptr<Room> room_;
    float roomGain_ = 0;
};

}  // namespace mc
