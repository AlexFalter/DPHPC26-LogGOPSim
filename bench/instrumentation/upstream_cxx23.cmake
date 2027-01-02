# Included at the end of upstream's project() (build "base-cxx23" of configs/builds.json): upstream's CMakeLists asks
# for C++11, and this makes the option behind that name -std=gnu++23, the standard our own code is built with. No file of
# upstream changes. It answers whether the language standard explains a part of our speedup.
set(CMAKE_CXX11_STANDARD_COMPILE_OPTION "-std=c++23")
set(CMAKE_CXX11_EXTENSION_COMPILE_OPTION "-std=gnu++23")
