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
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
