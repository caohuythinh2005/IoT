# network.c is the production file, compiled as is.
idf_component_register(
  SRCS smoke_main.c ../../../src/platform/esp32/network.c
  PRIV_INCLUDE_DIRS ../../../include ../../../src
  REQUIRES driver nvs_flash esp_wifi esp_event esp_netif mqtt json mbedtls lwip
)
target_compile_features(${COMPONENT_LIB} PRIVATE c_std_11)
include("${CMAKE_CURRENT_LIST_DIR}/../../../cmake/cabinet_config.cmake")
target_compile_definitions(${COMPONENT_LIB} PRIVATE LOCKER_COUNT=${LOCKER_CONFIG_COUNT})
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
