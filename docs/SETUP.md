# Установка и сборка

## Среда

Целевая среда — Ubuntu 22.04, ROS 2 Humble и Gazebo Harmonic. Нужны графическая сессия для Gazebo, RViz2 и окон MAVProxy. Для запуска сервера без графики предусмотрены параметры ниже.

1. Установите ROS 2 Humble Desktop и инструменты сборки по [инструкции ROS](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html).
2. Установите Gazebo Harmonic по [инструкции Gazebo для Humble](https://gazebosim.org/docs/harmonic/ros_installation/). Для сборки из исходников, в том числе на ARM64, установите зависимости после подключения репозиториев ROS и Gazebo

   ```bash
   sudo apt update
   sudo apt install gz-harmonic libgz-sim8-dev rapidjson-dev libopencv-dev \
     libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev libgflags-dev \
     ros-humble-ros2-control ros-humble-ros2-controllers ros-humble-robot-state-publisher \
     ros-humble-ros2controlcli ros-humble-xacro ros-humble-gps-msgs \
     ros-humble-marine-acoustic-msgs ros-humble-actuator-msgs ros-humble-vision-msgs \
     ros-humble-tf2-msgs ros-humble-yaml-cpp-vendor \
     python3-colcon-common-extensions python3-rosdep python3-pytest
   ```

3. Из корня проекта соберите мост и плагин управления

   ```bash
   export GZ_CONTROL_WS="$HOME/gz_control_ws"
   ./build-gazebo-overlay.sh
   ```

   Скрипт закрепляет версии исходников и ограничивает параллелизм для машин с небольшим объёмом памяти. Для другого каталога задайте `GZ_CONTROL_WS` перед запуском.

## Сборка

В корне репозитория:

```bash
git submodule update --init --recursive
export GZ_CONTROL_WS="$HOME/gz_control_ws"
source /opt/ros/humble/setup.bash
source "$GZ_CONTROL_WS/install/setup.bash"
export GZ_VERSION=harmonic
rosdep install --from-paths src/basic_robot src/mobile_manipulator --ignore-src \
  --rosdistro humble --skip-keys="ros_gz_bridge ros_gz_sim gz_ros2_control" -r -y

cmake -S 3rdparty/ardupilot_gazebo -B 3rdparty/ardupilot_gazebo/build \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build 3rdparty/ardupilot_gazebo/build -j4
./build-packages.sh
```

Для SITL установите зависимости ArduPilot и MAVProxy по [инструкции ArduPilot](https://ardupilot.org/dev/docs/building-setup-linux.html). В частности, `mavproxy.py` должен находиться в `PATH`. Первую сборку Rover можно выполнить заранее

```bash
cd 3rdparty/ardupilot
./waf configure --board sitl
./waf rover
cd ../..
```

Если каталог `gz_control_ws` находится в другом месте, задайте `GZ_CONTROL_WS` в каждом терминале. `env.bash` подключает ROS, overlay при заданном `GZ_CONTROL_WS` и собранный стенд, а также задаёт путь к плагину ArduPilot.

Обычная команда `colcon build` собирает пакеты стенда. Четыре несвязанных учебных пакета исходного репозитория сохранены с `COLCON_IGNORE`. Для их отдельной сборки удалите соответствующие маркеры.

