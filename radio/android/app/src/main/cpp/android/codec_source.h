#pragma once
#include <android/asset_manager.h>

#include <memory>
#include <string>

#include "source.h"

namespace mc {
// a source for an "asset:///…" path in the app or a web address
std::unique_ptr<PcmSource> makeCodecSource(AAssetManager* assets, const std::string& uri);
}  // namespace mc
