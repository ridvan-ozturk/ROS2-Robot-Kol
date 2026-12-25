# Robot kolu çalıştırma

Ubuntu 22.04, ROS 2 Humble ve Gazebo Classic 11 gerekir. Donanım bağlantısı ve STM32 ayarları için [proje notlarına](robot_kol_notlari.md) bak.

```bash
# Terminal 1 · Depo kökünden başla. colcon ve rosdep kurulu ve rosdep başlatılmış olmalı.
source /opt/ros/humble/setup.bash
cd arm_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build
source install/setup.bash

# Terminal 1: simülasyon
ros2 launch arm_description gazebo.launch.py
```

İkinci terminali de depo kökünde aç. Kartın seri portu farklıysa komuttaki yolu değiştir.

```bash
source /opt/ros/humble/setup.bash
source arm_ws/install/setup.bash
ros2 run arm_teleop joystick_teleop --ros-args -p port:=/dev/ttyACM0
```

Joystick yoksa ikinci terminalde iki `source` komutunu çalıştır. Gazebo ve denetleyiciler hazır olduğunda `ros2 run` yerine şu komutu kullan.

```bash
ros2 topic pub --once /arm_controller/commands std_msgs/msg/Float64MultiArray \
  "{data: [0.5, 0.5, -1.0, 0.0, 0.5, 0.0, 0.02, 0.02]}"
```

Simülasyonu kapatmak için önce joystick düğümünü, ardından Gazebo’yu kendi terminalinde `Ctrl+C` ile durdur.
