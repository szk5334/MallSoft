// Where a voice's sound comes from: a file decoded to 48 kHz stereo floats. Android's comes from its media decoders
// (android/codec_source.cpp); the tests read raw PCM.
#pragma once
#include <functional>
#include <memory>
#include <string>

namespace mc {

class PcmSource {
public:
    virtual ~PcmSource() = default;
    virtual bool open() = 0;
    virtual double duration() const = 0;          // seconds, 0 if unknown
    virtual bool seek(double sec) = 0;
    // up to max frames into out (stereo, interleaved): how many, 0 at the end, −1 on an error
    virtual int decode(float* out, int max) = 0;
};

using SourceMaker = std::function<std::unique_ptr<PcmSource>(const std::string& uri)>;

}  // namespace mc
