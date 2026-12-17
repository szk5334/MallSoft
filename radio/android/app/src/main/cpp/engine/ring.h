// A single-writer, single-reader ring of stereo frames: the worker decodes into it, the audio callback reads from it.
#pragma once
#include <algorithm>
#include <atomic>
#include <cstdint>
#include <vector>

namespace mc {

class Ring {
public:
    // frames: a power of two
    explicit Ring(int frames) : buf_(2 * (size_t) frames), cap_(frames), mask_(frames - 1) {}
    int capacity() const { return cap_; }
    int readable() const { return (int) (w_.load(std::memory_order_acquire) - r_.load(std::memory_order_relaxed)); }
    int writable() const { return cap_ - (int) (w_.load(std::memory_order_relaxed) - r_.load(std::memory_order_acquire)); }
    // writer: up to n frames from in
    int write(const float* in, int n) {
        int64_t w = w_.load(std::memory_order_relaxed);
        n = std::min(n, writable());
        for (int i = 0; i < n; i++) { size_t k = 2 * (size_t) ((w + i) & mask_); buf_[k] = in[2 * i]; buf_[k + 1] = in[2 * i + 1]; }
        w_.store(w + n, std::memory_order_release);
        return n;
    }
    // reader: frame i ahead of the read point (i < readable())
    inline void peek(int i, float& l, float& r) const {
        size_t k = 2 * (size_t) ((r_.load(std::memory_order_relaxed) + i) & mask_);
        l = buf_[k]; r = buf_[k + 1];
    }
    void skip(int n) { r_.store(r_.load(std::memory_order_relaxed) + n, std::memory_order_release); }
    // writer, only while the reader is off it: empty it
    void clear() { r_.store(w_.load(std::memory_order_relaxed), std::memory_order_release); }

private:
    std::vector<float> buf_;
    int cap_;
    int64_t mask_;
    std::atomic<int64_t> w_{0}, r_{0};
};

}  // namespace mc
