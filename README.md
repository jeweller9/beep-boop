# Мобильный манипулятор

Учебный стенд объединяет платформу Wild Thumper и манипулятор PUMA 560 в Gazebo. База управляется через ArduPilot SITL и MAVProxy, рука — через ROS 2 и ros2_control. RViz2 отображает модель и TF.

## Сборка

Среда — Ubuntu 22.04, ROS 2 Humble и Gazebo Harmonic. Установка зависимостей описана в [инструкции](docs/SETUP.md).

После установки зависимостей из корня проекта

```bash
git submodule update --init --recursive
export GZ_CONTROL_WS="$HOME/gz_control_ws"
source /opt/ros/humble/setup.bash
source "$GZ_CONTROL_WS/install/setup.bash"
export GZ_VERSION=harmonic
./build-packages.sh
```

## Запуск

В первом терминале

```bash
export GZ_CONTROL_WS="$HOME/gz_control_ws"
source env.bash
ros2 launch mobile_manipulator lab.launch.py
```

Во втором терминале

```bash
./sitl-start.sh
```

В MAVProxy после готовности SITL

```text
mode manual
arm throttle
rc 1 1500
rc 3 1550
```

В третьем терминале, пока база движется

```bash
export GZ_CONTROL_WS="$HOME/gz_control_ws"
source env.bash
ros2 run mobile_manipulator arm_demo
```

Для остановки в MAVProxy выполните `rc 3 1500`, затем `disarm`.

## Проверка

```bash
ros2 run mobile_manipulator check_live
colcon test --packages-select mobile_manipulator
colcon test-result --verbose
```

[Видео](docs/demo.mp4) · [Результаты проверки](docs/VERIFICATION.md) · [Критерии](docs/ASSESSMENT.md) · [Источники](docs/UPSTREAM.md)
