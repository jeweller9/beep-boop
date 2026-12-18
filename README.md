# Мобильный манипулятор в Gazebo

Лабораторный стенд НИУ ВШЭ. Колёсная база Wild Thumper управляется ArduPilot Rover SITL через MAVProxy, а шесть суставов PUMA 560 — через ROS 2 и `ros2_control`. Gazebo Sim моделирует единый объект, RViz2 показывает его положение и дерево TF.

## Состав проекта

- `src/mobile_manipulator/models/mobile_manipulator.sdf` — физическая модель Gazebo с фиксированным креплением манипулятора.
- `src/mobile_manipulator/models/mobile_manipulator.urdf` — описание той же кинематики для ROS 2.
- `src/mobile_manipulator/launch/lab.launch.py` — Gazebo, мосты, TF, контроллер руки и RViz2.
- `src/mobile_manipulator/config/` — настройки контроллера и моста.
- `sitl-start.sh` и `wildthumper.parm` — запуск и параметры SITL.
- `docs/ASSESSMENT.md` — соответствие критериям и порядок демонстрации.

Исходная база проекта — [asmaslov/ros2_ws](https://github.com/asmaslov/ros2_ws), снимок `1272d3ba9aa9325b5fa7db937400a5adbce5dc6e`. Модели и сетки взяты из `basic_robot`. Манипулятор масштабирован до 22% исходных линейных размеров, масса — до 2,5%, тензоры инерции пересчитаны. Это учебная модель, размеры и массы требуют экспериментальной калибровки.

## Получение репозитория из Git-пакета

Если проект получен как `mobile-manipulator.bundle`, создайте рабочую копию

```bash
git clone mobile-manipulator.bundle ros2_ws
cd ros2_ws
git submodule update --init --recursive
```

Git-пакет содержит историю локального репозитория и ссылки на закреплённые версии подмодулей. ZIP содержит снимок файлов без истории Git.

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

## Запуск

Из корня репозитория в первом терминале

```bash
export GZ_CONTROL_WS="$HOME/gz_control_ws"
source env.bash
ros2 launch mobile_manipulator lab.launch.py
```

Во втором терминале из корня репозитория

```bash
./sitl-start.sh
```

Дождитесь подключения SITL и активации `arm_controller`. Gazebo работает в режиме lockstep и может ждать SITL. При первом запуске сборка ArduPilot занимает некоторое время. Если spawner завершился по тайм-ауту, после запуска SITL повторите

```bash
ros2 run controller_manager spawner arm_controller --controller-manager /controller_manager
```

Для запуска без окон Gazebo и RViz2 используйте `ros2 launch mobile_manipulator lab.launch.py headless:=true rviz:=false`. Для MAVProxy без окон задайте `SITL_HEADLESS=1 ./sitl-start.sh`.

## Демонстрация

В MAVProxy дождитесь готовности SITL, затем введите

```text
mode manual
arm throttle
rc 1 1500
rc 3 1550
```

Пока база движется, в третьем терминале из корня проекта запустите

```bash
export GZ_CONTROL_WS="$HOME/gz_control_ws"
source env.bash
ros2 run mobile_manipulator arm_demo
```

Манипулятор выполнит плавный цикл по `j1` и `j6` и вернётся в нулевое положение. В MAVProxy остановите базу командой `rc 3 1500`, затем выполните `disarm`. В Gazebo и RViz2 наблюдайте движение, в ROS проверьте

```bash
ros2 run mobile_manipulator check_live
ros2 control list_controllers
ros2 topic echo /joint_states --once
ros2 run tf2_ros tf2_echo odom arm_link7
```

Для демонстрации запишите экран с Gazebo, RViz2 и терминалами MAVProxy и ROS 2. Покажите одновременное движение базы и руки, обновление TF и остановку.

## Проверки

Без ROS 2 можно выполнить структурные проверки

```bash
python3 -m unittest discover -s src/mobile_manipulator/test -v
```

После сборки в ROS 2

```bash
colcon test --packages-select mobile_manipulator
colcon test-result --verbose
```

Генератор моделей использует исходные SDF и Xacro из `basic_robot`. Готовые модели уже включены в репозиторий. Для регенерации из корня проекта установите `xacro` в выбранное Python-окружение и выполните

```bash
python3 src/mobile_manipulator/scripts/generate_models.py
python3 -m unittest discover -s src/mobile_manipulator/test -v
```

Проверки модели охватывают дерево связей, совпадение кадров SDF и URDF в нулевой конфигурации, положительную определённость тензоров инерции, наличие сеток, пределы суставов и консервативную проверку пересечений коллизионных объёмов в нулевой конфигурации. Эти проверки не заменяют испытание физики в Gazebo.

## Статус проверки

В контейнере Ubuntu 22.04 ARM64 с ROS 2 Humble и CMake 3.22.1 успешно выполнена сборка двух пакетов командой `colcon build --symlink-install --cmake-args -DBUILD_TESTING=OFF`. В контейнере прошли все восемь структурных и кинематических тестов через Python unittest. Обнаружение пакетов и установка пакета `mobile_manipulator` проверены.

Совместный запуск Gazebo Harmonic, ROS 2 Humble и ArduPilot SITL проверен без графического интерфейса. Проверены движение базы и руки, одометрия, контроллер и TF. Результаты и ограничения приведены в [отчёте проверки](docs/VERIFICATION.md). Исходные материалы сохранены в `docs/UPSTREAM.md`.

## Демонстрация и результаты

[Видео Gazebo и RViz2](docs/demo.mp4) · [Отчёт проверки](docs/VERIFICATION.md)

Видео записано при управлении через MAVLink. Отдельная проверка консоли MAVProxy описана в отчёте.
