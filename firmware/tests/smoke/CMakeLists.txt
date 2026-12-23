cmake_minimum_required(VERSION 3.16)
# Same defaults as the real image, so Wi-Fi, TLS and flash settings are the ones being tested.
set(SDKCONFIG_DEFAULTS
    "${CMAKE_CURRENT_SOURCE_DIR}/../../config/esp32/sdkconfig.defaults"
    "${CMAKE_CURRENT_SOURCE_DIR}/sdkconfig.smoke")
if(NOT SDKCONFIG)
  set(SDKCONFIG "${CMAKE_BINARY_DIR}/sdkconfig")
endif()
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_SOURCE_DIR}/main")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(smart_locker_smoke)
