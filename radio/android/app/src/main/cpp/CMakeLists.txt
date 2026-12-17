# MallCore Radio's sound engine: engine/ is plain C++ (also built and tested on Linux, radio/engine-tests);
# android/ is its audio stream, decoders and the bridge to Kotlin.
cmake_minimum_required(VERSION 3.22.1)
project(radioengine CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(radioengine SHARED
    engine/engine.cpp
    engine/rain.cpp
    engine/speech.cpp
    android/codec_source.cpp
    android/jni_bridge.cpp)
target_include_directories(radioengine PRIVATE engine android)
# calls newer than the app's lowest Android are checked at run time (__builtin_available)
target_compile_definitions(radioengine PRIVATE __ANDROID_UNAVAILABLE_SYMBOLS_ARE_WEAK__)
target_compile_options(radioengine PRIVATE -O2 -Wall -Werror=unguarded-availability)
target_link_libraries(radioengine aaudio mediandk android log)
