// A voice's source on Android: Android's own extractor and decoder (Opus in WebM), from the app's assets
// ("asset:///…") or a web address, out as 48 kHz stereo floats.
#include "codec_source.h"

#include <android/asset_manager.h>
#include <media/NdkMediaCodec.h>
#include <media/NdkMediaExtractor.h>
#include <media/NdkMediaFormat.h>

#include <cmath>
#include <cstring>
#include <unistd.h>
#include <string>
#include <vector>

namespace mc {

namespace {
constexpr int64_t kWaitUs = 20000;
constexpr int kEncodingFloat = 4;   // AudioFormat.ENCODING_PCM_FLOAT

class CodecSource : public PcmSource {
public:
    CodecSource(AAssetManager* assets, std::string uri) : assets_(assets), uri_(std::move(uri)) {}
    ~CodecSource() override {
        if (codec_) { AMediaCodec_stop(codec_); AMediaCodec_delete(codec_); }
        if (ex_) AMediaExtractor_delete(ex_);
        if (asset_) AAsset_close(asset_);
    }

    bool open() override {
        ex_ = AMediaExtractor_new();
        if (!ex_) return false;
        const std::string kAsset = "asset:///";
        if (uri_.rfind(kAsset, 0) == 0) {
            asset_ = AAssetManager_open(assets_, uri_.c_str() + kAsset.size(), AASSET_MODE_RANDOM);
            if (!asset_) return false;
            off64_t start = 0, len = 0;
            int fd = AAsset_openFileDescriptor64(asset_, &start, &len);
            if (fd < 0) return false;
            media_status_t st = AMediaExtractor_setDataSourceFd(ex_, fd, start, len);
            close(fd);
            if (st != AMEDIA_OK) return false;
        } else if (AMediaExtractor_setDataSource(ex_, uri_.c_str()) != AMEDIA_OK) {
            return false;
        }
        size_t n = AMediaExtractor_getTrackCount(ex_);
        for (size_t i = 0; i < n; i++) {
            AMediaFormat* f = AMediaExtractor_getTrackFormat(ex_, i);
            const char* mime = nullptr;
            if (AMediaFormat_getString(f, AMEDIAFORMAT_KEY_MIME, &mime) && std::strncmp(mime, "audio/", 6) == 0) {
                AMediaExtractor_selectTrack(ex_, i);
                int64_t us = 0;
                if (AMediaFormat_getInt64(f, AMEDIAFORMAT_KEY_DURATION, &us)) dur_ = us / 1e6;
                AMediaFormat_getInt32(f, AMEDIAFORMAT_KEY_CHANNEL_COUNT, &ch_);
                AMediaFormat_getInt32(f, AMEDIAFORMAT_KEY_SAMPLE_RATE, &rate_);
                codec_ = AMediaCodec_createDecoderByType(mime);
                AMediaFormat_setInt32(f, "pcm-encoding", kEncodingFloat);
                bool ok = codec_ && AMediaCodec_configure(codec_, f, nullptr, nullptr, 0) == AMEDIA_OK &&
                          AMediaCodec_start(codec_) == AMEDIA_OK;
                AMediaFormat_delete(f);
                return ok;
            }
            AMediaFormat_delete(f);
        }
        return false;
    }

    double duration() const override { return dur_; }

    bool seek(double sec) override {
        if (AMediaExtractor_seekTo(ex_, (int64_t) (sec * 1e6), AMEDIAEXTRACTOR_SEEK_PREVIOUS_SYNC) != AMEDIA_OK) return false;
        AMediaCodec_flush(codec_);
        inEos_ = outEos_ = false;
        pend_.clear(); pendAt_ = 0;
        dropUntilUs_ = (int64_t) (sec * 1e6);
        return true;
    }

    int decode(float* out, int max) override {
        int got = 0;
        while (got < max) {
            if (pendAt_ < pend_.size() / 2) {
                int n = (int) std::min<size_t>(max - got, pend_.size() / 2 - pendAt_);
                std::memcpy(out + 2 * got, pend_.data() + 2 * pendAt_, sizeof(float) * 2 * n);
                pendAt_ += n; got += n;
                continue;
            }
            if (outEos_) break;
            if (!feed()) return got ? got : -1;
            int r = drain();
            if (r < 0) return got ? got : -1;
        }
        return got;
    }

private:
    // hands the decoder its next packet, if it has room
    bool feed() {
        if (inEos_) return true;
        ssize_t i = AMediaCodec_dequeueInputBuffer(codec_, kWaitUs);
        if (i < 0) return true;
        size_t cap = 0;
        uint8_t* buf = AMediaCodec_getInputBuffer(codec_, i, &cap);
        ssize_t n = AMediaExtractor_readSampleData(ex_, buf, cap);
        if (n < 0) {
            AMediaCodec_queueInputBuffer(codec_, i, 0, 0, 0, AMEDIACODEC_BUFFER_FLAG_END_OF_STREAM);
            inEos_ = true;
        } else {
            AMediaCodec_queueInputBuffer(codec_, i, 0, n, AMediaExtractor_getSampleTime(ex_), 0);
            AMediaExtractor_advance(ex_);
        }
        return true;
    }

    // takes what the decoder made into pend_, as stereo floats; skips what comes before a seek's spot
    int drain() {
        AMediaCodecBufferInfo info;
        ssize_t o = AMediaCodec_dequeueOutputBuffer(codec_, &info, kWaitUs);
        if (o == AMEDIACODEC_INFO_OUTPUT_FORMAT_CHANGED) {
            AMediaFormat* f = AMediaCodec_getOutputFormat(codec_);
            AMediaFormat_getInt32(f, AMEDIAFORMAT_KEY_CHANNEL_COUNT, &ch_);
            AMediaFormat_getInt32(f, AMEDIAFORMAT_KEY_SAMPLE_RATE, &rate_);
            int32_t enc = 2;
            if (AMediaFormat_getInt32(f, "pcm-encoding", &enc)) float_ = enc == kEncodingFloat; else float_ = false;
            AMediaFormat_delete(f);
            return 0;
        }
        if (o < 0) return 0;
        if (info.flags & AMEDIACODEC_BUFFER_FLAG_END_OF_STREAM) outEos_ = true;
        size_t cap = 0;
        uint8_t* buf = AMediaCodec_getOutputBuffer(codec_, o, &cap);
        pend_.clear(); pendAt_ = 0;
        if (buf && info.size > 0) {
            const int bps = float_ ? 4 : 2, ch = std::max(1, ch_);
            int frames = info.size / (bps * ch);
            int skip = 0;
            if (info.presentationTimeUs < dropUntilUs_) {
                skip = (int) std::min<int64_t>(frames, (dropUntilUs_ - info.presentationTimeUs) * rate_ / 1000000);
            }
            const uint8_t* p = buf + info.offset;
            pend_.resize(2 * (size_t) (frames - skip));
            for (int k = skip; k < frames; k++) {
                float l, r;
                if (float_) {
                    const float* s = (const float*) p + (size_t) k * ch;
                    l = s[0]; r = ch > 1 ? s[1] : s[0];
                } else {
                    const int16_t* s = (const int16_t*) p + (size_t) k * ch;
                    l = s[0] / 32768.f; r = (ch > 1 ? s[1] : s[0]) / 32768.f;
                }
                pend_[2 * (k - skip)] = l; pend_[2 * (k - skip) + 1] = r;
            }
            if (skip >= frames) pend_.clear(); else dropUntilUs_ = 0;
        }
        AMediaCodec_releaseOutputBuffer(codec_, o, false);
        return 0;
    }

    AAssetManager* assets_;
    std::string uri_;
    AAsset* asset_ = nullptr;
    AMediaExtractor* ex_ = nullptr;
    AMediaCodec* codec_ = nullptr;
    int32_t ch_ = 2, rate_ = 48000;
    bool float_ = false, inEos_ = false, outEos_ = false;
    double dur_ = 0;
    int64_t dropUntilUs_ = 0;
    std::vector<float> pend_;
    size_t pendAt_ = 0;
};
}  // namespace

std::unique_ptr<PcmSource> makeCodecSource(AAssetManager* assets, const std::string& uri) {
    return std::unique_ptr<PcmSource>(new CodecSource(assets, uri));
}

}  // namespace mc
