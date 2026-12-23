idf_component_register(
  SRCS app/app_main.c config/defaults.c locker/controller.c app/app.c
       edge/telemetry.c panel/display.c panel/keypad.c protocol/json.c
       platform/esp32/board.c platform/esp32/drivers/lcd.c platform/esp32/drivers/keypad.c
       platform/esp32/clock.c platform/esp32/network.c platform/esp32/storage.c
       platform/esp32/provisioning.c
  INCLUDE_DIRS ../include
  PRIV_INCLUDE_DIRS .
  REQUIRES driver esp_timer nvs_flash esp_wifi esp_event esp_netif mqtt json mbedtls lwip
)
target_compile_features(${COMPONENT_LIB} PRIVATE c_std_11)
# After idf_component_register: the requirement scan runs this file in script mode and stops there.
include("${CMAKE_CURRENT_LIST_DIR}/../cmake/cabinet_config.cmake")
target_compile_definitions(${COMPONENT_LIB} PUBLIC LOCKER_COUNT=${LOCKER_CONFIG_COUNT})
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
