find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter)
add_test(NAME simulator_integration
         COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/test_simulator.py $<TARGET_FILE:locker_sim>)
add_test(NAME bridge_receiver
         COMMAND ${Python3_EXECUTABLE} -B ${PROJECT_SOURCE_DIR}/bridge/receiver.py --self-test)
add_test(NAME bridge_authorization
         COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/test_authorization.py)
add_test(NAME wokwi_tools
         COMMAND ${Python3_EXECUTABLE} -B -m unittest -v test_wokwi
         WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR})
