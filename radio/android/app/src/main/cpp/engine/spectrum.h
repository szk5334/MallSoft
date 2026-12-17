// The player's spectrum: the mix as it leaves the engine, kept in a short ring while the screen shows it, and turned
// into bar heights on request. Writing costs a sum and a store a frame, only while it's on; the analysis (a 1024-point
// FFT, about 20 µs) runs on the caller's thread, at the screen's frame rate, never on the audio thread.
#pragma once
#include <atomic>
#include <cmath>
#include <complex>
#include <cstdint>
#include <mutex>
#include <vector>

namespace mc {

class Spectrum {
public:
    static constexpr int kSize = 1024;      // frames analyzed: 21 ms at 48 kHz
    static constexpr int kRing = 1 << 14;   // frames kept: 341 ms, room for the stream's buffer behind the newest
    static constexpr int kMaxBars = 64;

    Spectrum() : ring_(kRing, 0.f), win_(kSize), buf_(kSize) {
        for (int i = 0; i < kSize; i++) win_[i] = 0.5f - 0.5f * std::cos(2 * M_PI * i / (kSize - 1));
    }

    void setOn(bool on) { on_.store(on, std::memory_order_relaxed); }
    bool on() const { return on_.load(std::memory_order_relaxed); }

    // the audio thread: n frames of the stereo mix, as it went out
    void write(const float* out, int n) {
        if (!on()) return;
        int64_t w = written_.load(std::memory_order_relaxed);
        for (int i = 0; i < n; i++) ring_[(w + i) & (kRing - 1)] = 0.5f * (out[2 * i] + out[2 * i + 1]);
        written_.store(w + n, std::memory_order_release);
    }

    // the caller's thread: bars heights from 0 to 255, log-spaced from 40 Hz to 16 kHz, for the sound lagFrames
    // behind the newest written (what the speaker plays now); 60 dB of range, the loudest bar near full at 0 dBFS
    int bars(uint8_t* out, int nBars, int64_t lagFrames, double rate) {
        std::lock_guard<std::mutex> lk(mu_);
        if (nBars < 1) return 0;
        if (nBars > kMaxBars) nBars = kMaxBars;
        const int64_t w = written_.load(std::memory_order_acquire);
        if (lagFrames < 0) lagFrames = 0;
        if (lagFrames > kRing - kSize) lagFrames = kRing - kSize;
        const int64_t end = w - lagFrames;
        if (end < kSize) { for (int b = 0; b < nBars; b++) out[b] = 0; return nBars; }
        for (int i = 0; i < kSize; i++) buf_[i] = {ring_[(end - kSize + i) & (kRing - 1)] * win_[i], 0.f};
        fft(buf_);
        const double lo = 40, hi = 16000, hz = rate / kSize;
        for (int b = 0; b < nBars; b++) {
            int k0 = (int) std::floor(lo * std::pow(hi / lo, (double) b / nBars) / hz);
            int k1 = (int) std::floor(lo * std::pow(hi / lo, (double) (b + 1) / nBars) / hz);
            if (k0 < 1) k0 = 1;
            if (k1 <= k0) k1 = k0 + 1;
            if (k1 > kSize / 2) k1 = kSize / 2;
            float peak = 0;
            for (int k = k0; k < k1; k++) peak = std::fmax(peak, std::norm(buf_[k]));
            // a full-scale sine peaks at (kSize / 4)² through the Hann window
            const double db = 10 * std::log10(peak / ((kSize / 4.0) * (kSize / 4.0)) + 1e-12);
            const double v = (db + 60) / 60;
            out[b] = (uint8_t) std::lround(255 * std::fmin(1.0, std::fmax(0.0, v)));
        }
        return nBars;
    }

private:
    // in place, radix 2
    static void fft(std::vector<std::complex<float>>& a) {
        const int n = (int) a.size();
        for (int i = 1, j = 0; i < n; i++) {
            int bit = n >> 1;
            for (; j & bit; bit >>= 1) j ^= bit;
            j ^= bit;
            if (i < j) std::swap(a[i], a[j]);
        }
        for (int len = 2; len <= n; len <<= 1) {
            const double ang = -2 * M_PI / len;
            const std::complex<float> wl((float) std::cos(ang), (float) std::sin(ang));
            for (int i = 0; i < n; i += len) {
                std::complex<float> w(1, 0);
                for (int j = 0; j < len / 2; j++) {
                    const std::complex<float> u = a[i + j], v = a[i + j + len / 2] * w;
                    a[i + j] = u + v;
                    a[i + j + len / 2] = u - v;
                    w *= wl;
                }
            }
        }
    }

    std::mutex mu_;   // bars() callers, one at a time
    std::atomic<bool> on_{false};
    std::atomic<int64_t> written_{0};
    std::vector<float> ring_, win_;
    std::vector<std::complex<float>> buf_;
};

}  // namespace mc
