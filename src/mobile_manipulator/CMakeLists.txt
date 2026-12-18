cmake_minimum_required(VERSION 3.8)
project(mobile_manipulator)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch models config worlds rviz
  DESTINATION share/${PROJECT_NAME})
install(PROGRAMS scripts/odom_tf.py
  DESTINATION lib/${PROJECT_NAME} RENAME odom_tf)

install(PROGRAMS scripts/spawn_when_ready.py
  DESTINATION lib/${PROJECT_NAME} RENAME spawn_when_ready)
install(PROGRAMS scripts/arm_demo.py
  DESTINATION lib/${PROJECT_NAME} RENAME arm_demo)

install(PROGRAMS scripts/check_live.py
  DESTINATION lib/${PROJECT_NAME} RENAME check_live)

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(model_structure test/test_models.py)
  ament_add_pytest_test(kinematics test/test_kinematics.py)
endif()

ament_package()
