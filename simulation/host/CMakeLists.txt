add_executable(locker_sim main.c)
target_link_libraries(locker_sim PRIVATE locker_mock)
