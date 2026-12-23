# Sets LOCKER_CONFIG_COUNT from config/cabinet.json, shared with the backend.
# The upper limit is the hardware: four lock outputs and eight 74HC165 inputs.
get_filename_component(LOCKER_CONFIG_FILE "${CMAKE_CURRENT_LIST_DIR}/../../config/cabinet.json" ABSOLUTE)
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${LOCKER_CONFIG_FILE}")
file(READ "${LOCKER_CONFIG_FILE}" locker_config_json)
if(NOT locker_config_json MATCHES "\"locker_count\"[ \t\r\n]*:[ \t\r\n]*([1-4])[ \t\r\n]*[,}]")
  message(FATAL_ERROR "${LOCKER_CONFIG_FILE}: locker_count must be a number from 1 to 4")
endif()
set(LOCKER_CONFIG_COUNT "${CMAKE_MATCH_1}")
