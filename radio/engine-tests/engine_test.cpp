// The engine's test driver: each command runs one piece of the engine on files run.py makes, and prints or writes what
// run.py checks against the game's JS, scipy and the Web Audio spec.
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include <map>
#include <string>
#include <thread>
#include <vector>

#include "engine.h"

using namespace mc;

static std::vector<float> readF32(const std::string& path) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    size_t n = (size_t) f.tellg() / 4;
    std::vector<float> v(n);
    f.seekg(0);
    f.read((char*) v.data(), n * 4);
    return v;
}
static void writeF32(const std::string& path, const std::vector<float>& v) {
    std::ofstream f(path, std::ios::binary);
    f.write((const char*) v.data(), v.size() * 4);
}

// raw 48 kHz stereo float32, as ffmpeg writes it
class FileSource : public PcmSource {
public:
    explicit FileSource(std::string path) : path_(std::move(path)) {}
    bool open() override {
        f_ = std::fopen(path_.c_str(), "rb");
        if (!f_) return false;
        std::fseek(f_, 0, SEEK_END);
        frames_ = std::ftell(f_) / 8;
        std::fseek(f_, 0, SEEK_SET);
        return true;
    }
    ~FileSource() override { if (f_) std::fclose(f_); }
    double duration() const override { return frames_ / 48000.0; }
    bool seek(double s) override { return std::fseek(f_, (long) std::llround(s * 48000) * 8, SEEK_SET) == 0; }
    int decode(float* out, int max) override { return (int) std::fread(out, 8, max, f_); }

private:
    std::string path_;
    FILE* f_ = nullptr;
    long frames_ = 0;
};

int main(int argc, char** argv) {
    std::string cmd = argc > 1 ? argv[1] : "";
    if (cmd == "biquad") {   // biquad lp|hp hz in out
        Biquad b;
        b.set(std::string(argv[2]) == "hp", std::atof(argv[3]));
        auto x = readF32(argv[4]);
        for (auto& s : x) s = b.run(s);
        writeF32(argv[5], x);
    } else if (cmd == "noise") {   // noise secs seed out
        writeF32(argv[4], noiseLoop(48000, std::atof(argv[2]), (uint32_t) std::strtoul(argv[3], nullptr, 10)));
    } else if (cmd == "bed") {   // bed fan|hvac seed out: one ear's loop
        writeF32(argv[4], bedLoop(std::string(argv[2]) == "hvac" ? kBedHvac : kBedBoxFan, (uint32_t) std::strtoul(argv[3], nullptr, 10)));
    } else if (cmd == "rng") {   // rng seed count
        Rng r((uint32_t) std::strtoul(argv[2], nullptr, 10));
        for (int i = 0, n = std::atoi(argv[3]); i < n; i++) std::printf("%.17g\n", r());
    } else if (cmd == "pan") {   // pan p l r
        float l = std::atof(argv[3]), r = std::atof(argv[4]);
        mc::pan(std::atof(argv[2]), l, r);
        std::printf("%.9g %.9g\n", l, r);
    } else if (cmd == "env") {   // env in|out v frames: the curve at every frame
        Env e;
        e.cross(std::string(argv[2]) == "in", std::atof(argv[3]), 0, std::atoll(argv[4]));
        for (int64_t t = 0; t <= std::atoll(argv[4]); t++) std::printf("%.9g\n", e.value(t));
    } else if (cmd == "mix") {   // mix dir secs: the whole engine on the files in dir; a log of what happened
        std::string dir = argv[2];
        double secs = std::atof(argv[3]);
        std::vector<std::pair<double, std::string>> log;
        int64_t frame = 0;
        std::vector<std::string> songs = {"a", "b", "c", "d", "e", "f"};
        size_t nextSong = 0;
        Engine* E = nullptr;
        std::mutex logMu;
        auto sink = [&](int ev, const std::string& id) {
            std::lock_guard<std::mutex> lk(logMu);
            log.push_back({frame / 48000.0, std::to_string(ev) + ":" + id});
            if ((ev == kMusicNeeded || ev == kMusicFailed) && nextSong < songs.size()) {
                const std::string& s = songs[nextSong++];
                E->cueMusic(s, dir + "/" + s + ".f32", 1.0f);
            }
        };
        Engine engine([](const std::string& uri) { return std::unique_ptr<PcmSource>(new FileSource(uri)); }, sink, 12345);
        E = &engine;
        engine.setClock([&] { return frame / 48000.0; });
        std::thread loader([&] { while (engine.load()) {} });
        for (int i = 0; i < 2; i++) { const std::string& s = songs[nextSong++]; engine.cueMusic(s, dir + "/" + s + ".f32", 1.0f); }
        for (int k = 0; k < kLayers; k++) engine.setLevel((Layer) k, 5);
        engine.play();
        const int N = 960;   // 20 ms blocks
        std::vector<float> out(2 * N), all;
        double renderSecs = 0;
        bool paused = false;
        for (int64_t b = 0; frame < secs * 48000; b++) {
            if (b % 10 == 0) {
                engine.work();
                while (engine.loading()) std::this_thread::sleep_for(std::chrono::milliseconds(1));
                engine.work();
            }
            // a pause at 40 s for 2 s
            double t = frame / 48000.0;
            if (!paused && t >= 40 && t < 42) { engine.pause(); paused = true; std::lock_guard<std::mutex> lk(logMu); log.push_back({t, "pause"}); }
            if (paused && t >= 42) { engine.play(); paused = false; std::lock_guard<std::mutex> lk(logMu); log.push_back({t, "play"}); }
            auto c0 = std::chrono::steady_clock::now();
            engine.render(out.data(), N);
            renderSecs += std::chrono::duration<double>(std::chrono::steady_clock::now() - c0).count();
            all.insert(all.end(), out.begin(), out.end());
            frame += N;
        }
        engine.stop();
        loader.join();
        writeF32(dir + "/out.f32", all);
        for (auto& [t, s] : log) std::printf("%.3f %s\n", t, s.c_str());
        std::printf("cpu %.6f\n", renderSecs / secs);
    } else if (cmd == "rain") {   // rain secs mmh out.f32: the rain alone at a fixed weight, and its cost
        double secs = std::atof(argv[2]);
        Rain rain(4321);
        rain.setRate(std::atof(argv[3]));
        const int N = 192;
        std::vector<float> out(2 * N), all;
        double renderSecs = 0;
        for (int64_t f = 0; f < secs * 48000; f += N) {
            std::fill(out.begin(), out.end(), 0.f);
            auto c0 = std::chrono::steady_clock::now();
            rain.render(out.data(), N);
            renderSecs += std::chrono::duration<double>(std::chrono::steady_clock::now() - c0).count();
            all.insert(all.end(), out.begin(), out.end());
        }
        writeF32(argv[4], all);
        std::printf("%.6f\n", renderSecs / secs);
    } else if (cmd == "cpu") {   // cpu dir secs layers [scapes.txt id]: render cost alone, for the layers given (m, r, n)
        std::string dir = argv[2], layers = argv[4];
        double secs = std::atof(argv[3]);
        Engine* E = nullptr;
        int64_t frame = 0;
        Engine engine([](const std::string& uri) { return std::unique_ptr<PcmSource>(new FileSource(uri)); },
                      [&](int ev, const std::string&) { if (ev == kMusicNeeded) E->cueMusic("a", dir + "/a.f32", 1); }, 7);
        E = &engine;
        engine.setClock([&] { return frame / 48000.0; });
        std::thread loader([&] { while (engine.load()) {} });
        engine.cueMusic("a", dir + "/a.f32", 1); engine.cueMusic("b", dir + "/b.f32", 1);
        if (argc > 6) {
            std::ifstream f(argv[5]);
            engine.setScapes(std::string((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()));
            engine.setScape(argv[6]);
        }
        if (layers.find('m') != std::string::npos) engine.setLevel(kMusic, 5);
        if (layers.find('r') != std::string::npos) engine.setLevel(kRain, 5);
        if (layers.find('n') != std::string::npos) engine.setLevel(kNoise, 5);
        if (layers.find('f') != std::string::npos) engine.setLevel(kFan, 5);
        if (layers.find('h') != std::string::npos) engine.setLevel(kHvac, 5);
        engine.play();
        const int N = 960;
        std::vector<float> out(2 * N);
        double renderSecs = 0;
        for (int64_t b = 0; frame < secs * 48000; b++) {
            if (b % 10 == 0) { engine.work(); while (engine.loading()) std::this_thread::sleep_for(std::chrono::milliseconds(1)); engine.work(); }
            auto c0 = std::chrono::steady_clock::now();
            engine.render(out.data(), N);
            renderSecs += std::chrono::duration<double>(std::chrono::steady_clock::now() - c0).count();
            frame += N;
        }
        engine.stop();
        loader.join();
        std::printf("%.6f\n", renderSecs / secs);
    } else if (cmd == "room" || cmd == "scape") {
        // room scapes.txt id frames out.f32: the room alone answering a click; scape scapes.txt id in.f32 out.f32: a
        // stereo file through the whole soundscape
        std::ifstream f(argv[2]);
        std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
        const ScapeSpec* S = nullptr;
        auto all = parseScapes(text);
        for (auto& x : all) if (x.id == argv[3]) S = &x;
        if (!S) { std::fprintf(stderr, "no soundscape %s\n", argv[3]); return 2; }
        std::vector<float> out;
        if (cmd == "room") {
            Room room(S->room);
            int64_t n = std::atoll(argv[4]);
            out.resize(2 * n);
            for (int64_t t = 0; t < n; t++) room.run(t == 0 ? 1.f : 0.f, out[2 * t], out[2 * t + 1]);
            writeF32(argv[5], out);
        } else {
            ScapeChain c(*S);
            out = readF32(argv[4]);
            auto c0 = std::chrono::steady_clock::now();
            for (size_t i = 0; i + 1 < out.size(); i += 2) c.run(out[i], out[i + 1]);
            double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - c0).count();
            writeF32(argv[5], out);
            std::printf("cpu %.6f\n", secs / (out.size() / 2 / 48000.0));
        }
    } else if (cmd == "replace") {
        // replace dir: songs a and b cued; at 3 s c replaces b (b already loaded); at 20 s d replaces the next and is
        // skipped to at once; prints when each started
        std::string dir = argv[2];
        int64_t frame = 0;
        std::vector<std::string> more = {"e", "f"};
        size_t nextSong = 0;
        Engine* E = nullptr;
        std::mutex logMu;
        std::vector<std::pair<double, std::string>> log;
        auto sink = [&](int ev, const std::string& id) {
            std::lock_guard<std::mutex> lk(logMu);
            if (ev == kMusicStarted) log.push_back({frame / 48000.0, id});
            if (ev == kMusicNeeded && nextSong < more.size()) { const std::string& s = more[nextSong++]; E->cueMusic(s, dir + "/" + s + ".f32", 1); }
        };
        Engine engine([](const std::string& uri) { return std::unique_ptr<PcmSource>(new FileSource(uri)); }, sink, 5);
        E = &engine;
        engine.setClock([&] { return frame / 48000.0; });
        std::thread loader([&] { while (engine.load()) {} });
        engine.cueMusic("a", dir + "/a.f32", 1); engine.cueMusic("b", dir + "/b.f32", 1);
        engine.setLevel(kMusic, 5);
        engine.play();
        const int N = 960;
        std::vector<float> out(2 * N);
        bool did3 = false, did20 = false;
        for (int64_t b = 0; frame < 40 * 48000; b++) {
            if (b % 10 == 0) { engine.work(); while (engine.loading()) std::this_thread::sleep_for(std::chrono::milliseconds(1)); engine.work(); }
            double t = frame / 48000.0;
            if (!did3 && t >= 3) { did3 = true; engine.replaceNext("c", dir + "/c.f32", 1); }
            if (!did20 && t >= 20) { did20 = true; engine.replaceNext("d", dir + "/d.f32", 1); engine.skip(); }
            engine.render(out.data(), N);
            frame += N;
        }
        engine.stop();
        loader.join();
        for (auto& [t, s] : log) std::printf("%.2f %s\n", t, s.c_str());
    } else if (cmd == "place") {
        // place scapes.txt id in.f32 out.f32: stereo rain placed in a soundscape (its walls, its room, its level)
        std::ifstream f(argv[2]);
        auto all = parseScapes(std::string((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()));
        const ScapeSpec* S = nullptr;
        for (auto& x : all) if (x.id == argv[3]) S = &x;
        if (!S) { std::fprintf(stderr, "no soundscape %s\n", argv[3]); return 2; }
        RainPlace P(S->id, S->hasRoom ? &S->room : nullptr);
        auto x = readF32(argv[4]);
        auto c0 = std::chrono::steady_clock::now();
        for (size_t i = 0; i + 2 * 960 <= x.size(); i += 2 * 960) P.run(x.data() + i, x.data() + i, 960);
        double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - c0).count();
        writeF32(argv[5], x);
        std::printf("%.17g %.6f\n", P.rate(), secs / (x.size() / 2 / 48000.0));
    } else if (cmd == "slowed") {
        // slowed rate in.f32 out.f32: a stereo stream read slowed, in uneven reads
        double rate = std::atof(argv[2]);
        auto x = readF32(argv[3]);
        size_t pos = 0;
        Slowed s;
        s.reserve(1024);
        std::vector<float> out, buf(2 * 1024);
        const int sizes[] = {192, 960, 7, 1024, 333};
        for (int k = 0; out.size() / 2 < (size_t) ((x.size() / 2 - 2048) / rate); k++) {
            int n = sizes[k % 5];
            s.read([&](float* b, int m) { for (int i = 0; i < 2 * m && pos < x.size(); i++) b[i] += x[pos++]; }, buf.data(), n, rate);
            out.insert(out.end(), buf.begin(), buf.begin() + 2 * n);
        }
        writeF32(argv[4], out);
    } else if (cmd == "speak") {
        // speak dir speech.txt secs: ATC and the PA alone at 5 (clips dir/atc/<nnn>.webm and dir/pa/<nnn>.webm, raw
        // PCM), the engine's clock on rendered frames; prints when each started and the render's cost
        std::string dir = argv[2];
        std::ifstream f(argv[3]);
        std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
        double secs = std::atof(argv[4]);
        int64_t frame = 0;
        Engine engine([](const std::string& uri) { return std::unique_ptr<PcmSource>(new FileSource(uri)); }, [](int, const std::string&) {}, 21);
        engine.setClock([&] { return frame / 48000.0; });
        engine.setSpeech(text, dir + "/atc/", dir + "/pa/");
        std::thread loader([&] { while (engine.load()) {} });
        engine.setLevel(kMusic, 0); engine.setLevel(kAtc, 5); engine.setLevel(kPa, 5);
        engine.play();
        const int N = 960;
        std::vector<float> out(2 * N), all;
        double renderSecs = 0;
        int seen[2] = {0, 0};
        for (int64_t b = 0; frame < secs * 48000; b++) {
            if (b % 10 == 0) { engine.work(); while (engine.loading()) std::this_thread::sleep_for(std::chrono::milliseconds(1)); engine.work(); }
            auto c0 = std::chrono::steady_clock::now();
            engine.render(out.data(), N);
            renderSecs += std::chrono::duration<double>(std::chrono::steady_clock::now() - c0).count();
            all.insert(all.end(), out.begin(), out.end());
            frame += N;
            for (int k = 0; k < 2; k++) {
                int s = engine.spoken(k ? kPa : kAtc);
                if (s != seen[k]) { seen[k] = s; std::printf("%s %.2f\n", k ? "pa" : "atc", frame / 48000.0); }
            }
        }
        engine.stop();
        loader.join();
        writeF32(dir + "/speak.f32", all);
        std::printf("cpu %.6f\n", renderSecs / secs);
    } else if (cmd == "atctx" || cmd == "atckeyed" || cmd == "paline" || cmd == "pa" || cmd == "down") {
        // atctx data.txt q het seed sp24.f32|- out.f32: one transmission whole at 48 kHz
        // atckeyed data.txt q het seed sp24.f32|- x.f32 tail.f32: before the chain, at 24 kHz
        // paline seed feed sp8.f32 out.f32: the phone line at 8 kHz
        // pa live seed feed sp.f32 out.f32: one announcement whole, stereo at 48 kHz
        // down rate in.f32 out.f32: 48 kHz brought down
        auto text = [](const char* path) { std::ifstream f(path); return std::string((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()); };
        auto f64to32 = [](const std::vector<double>& v) { return std::vector<float>(v.begin(), v.end()); };
        if (cmd == "down") { writeF32(argv[4], downsample(readF32(argv[3]), std::atoi(argv[2]))); return 0; }
        if (cmd == "paline" || cmd == "pa") {
            const bool pa = cmd == "pa";
            const int o = pa ? 1 : 0;
            Rng r((uint32_t) std::strtoul(argv[2 + o], nullptr, 10));
            Draws g([&] { return r(); });
            auto sp = readF32(argv[4 + o]);
            if (pa) {
                std::vector<float> out;
                paAnnounce(std::atoi(argv[2]) != 0, sp, g, out, std::atof(argv[4]));
                writeF32(argv[6], out);
            } else {
                int pre;
                writeF32(argv[5], f64to32(paLine(sp, g, std::atof(argv[3]), pre)));
            }
            return 0;
        }
        SpeechData D = parseSpeech(text(argv[2]));
        Rng r((uint32_t) std::strtoul(argv[5], nullptr, 10));
        Draws g([&] { return r(); });
        std::vector<float> sp;
        if (std::string(argv[6]) != "-") sp = readF32(argv[6]);
        const std::vector<float>* spp = sp.empty() ? nullptr : &sp;
        if (cmd == "atctx") writeF32(argv[7], f64to32(atcTransmission(D, spp, std::atof(argv[3]), std::atoi(argv[4]) != 0, g)));
        else {
            AtcKeyed K = atcTx(D, spp, std::atof(argv[3]), std::atoi(argv[4]) != 0, g);
            writeF32(argv[7], f64to32(K.x)); writeF32(argv[8], f64to32(K.tail));
        }
    } else {
        std::fprintf(stderr, "usage: engine_test biquad|noise|bed|rng|pan|env|mix|cpu|room|scape|replace|place|slowed|rain|speak|atctx|atckeyed|paline|pa|down ...\n");
        return 2;
    }
    return 0;
}
