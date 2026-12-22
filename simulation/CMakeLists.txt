cmake_minimum_required(VERSION 3.16)
project(smart_locker_simulation VERSION 4.0.0 LANGUAGES C)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

# Build the same portable core and in-memory ports as the firmware unit tests.
set(LOCKER_BUILD_HOST ON CACHE BOOL "Build the portable C core for the PC" FORCE)
add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../firmware firmware)

enable_testing()
add_subdirectory(host)
add_subdirectory(tests)
