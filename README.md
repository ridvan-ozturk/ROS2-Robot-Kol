# Joystick Kontrollü 6 Eksenli Robot Kol

Fiziksel bir joystick ile Gazebo'daki 6 eksenli robot kolu kontrol eden bir ROS2 projesi. Simülasyonda hazır bir 6 eksenli robot kol modeli kullanıldı. Joystick'in değerlerini bir **STM32F103C8T6 (Blue Pill)** okuyup USB üzerinden bilgisayara gönderiyor.

![Gazebo fabrika ortamı](images/ros_factory.jpg)

## Özellikler

- 6 döner eklem + 2 parmaklı kayar (prismatic) gripper, toplam yükseklik 560 mm, uzanma ~490 mm
- Joystick ile 4 mod: J1+J2, J3+J4, J5+J6 ve gripper. Stick'e basınca mod değişir
- Stick **hız** gibi yorumlanır: itili kaldıkça eklem döner, bırakınca olduğu yerde kalır
- Deadzone ve edge detection ile titremesiz kontrol
- Konveyör bant, güvenlik çiti, raf ve masada küpler olan fabrika ortamı (Gazebo world)
- Tek komutla açılan launch dosyası

## Sistem mimarisi

```
Joystick → STM32 (ADC) → USB CDC → Python node → /arm_controller/commands → ros2_control → Gazebo
```

| Katman | Görev |
|---|---|
| Joystick modülü | İki potansiyometre + bir buton, stick konumunu voltaja çevirir |
| STM32F103C8T6 | 12 bit ADC ile 0-4095 okur, saniyede 50 kez `x,y,btn` satırı yollar |
| USB CDC | Kart bilgisayarda sanal seri port (`/dev/ttyACM0`) olarak görünür |
| `joystick_teleop` | Satırı okur, normalize eder, eklem açılarını hesaplar ve yayınlar |
| `arm_controller` | `forward_command_controller`, 8 sayıyı (6 açı + 2 parmak) eklemlere iletir |
| Gazebo Classic 11 | Fizik simülasyonu ve görselleştirme |

Her katman sadece bir sonrakini tanıdığı için kart değiştirmek bilgisayar tarafında hiçbir şeyi etkilemiyor. Proje önce ESP32-S3 ile başladı, sonra STM32'ye geçildi ve Python tarafında tek satır değişmedi.

## Donanım bağlantısı

| Joystick | Blue Pill | Görev |
|---|---|---|
| GND | G | Toprak |
| +5V | 3.3 | Besleme |
| VRx | PA0 (A0) | X ekseni |
| VRy | PA1 (A1) | Y ekseni |
| SW | PA2 (A2) | Buton (pull-up) |

Joystick 3.3V ile beslenir: STM32'nin analog girişleri en fazla 3.3V ölçer, 5V pinlere zarar verebilir. Kod yüklemek için bir ST-Link gerekir (SWDIO, SWCLK, GND, 3V3).

## Yazılım

- Ubuntu 22.04, ROS2 Humble, Gazebo Classic 11
- STM32CubeMX + STM32CubeIDE (ADC1 IN0/IN1, USB Device CDC, HSE 8 MHz → HCLK 72 MHz)
- Python 3 (`pyserial`, `rclpy`)

## Çalıştırma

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

## Joystick modları

| Mod | Stick X / Y |
|---|---|
| 1 | joint1 (taban dönüşü) / joint2 (omuz) |
| 2 | joint3 (dirsek) / joint4 (bilek dönüşü) |
| 3 | joint5 (bilek eğimi) / joint6 (uç dönüşü) |
| 4 | Gripper aç-kapa (X ekseni) |

## Öğrendiklerim / ilginç noktalar

- Hazır modelde **xacro makroları** (`body`, `part`, `rev`, `iface`, `inertia`) kullanılmış; tekrar eden URDF blokları böylece tek satıra iniyor.
- Gazebo Classic bir link'e tek renk verdiği için çok renkli parçalar hazır modelde ayrı link + `fixed` joint olarak yapılmış; `preserveFixedJoint` ile Gazebo'nun bunları birleştirmesi engellendi.
- URDF'teki yorum satırları `gazebo_ros2_control` eklentisinin controller'ları açmasını engelledi. Launch dosyası yorumları `re.sub` ile siliyor.
- Stick'i doğrudan açıya bağlamak yerine integrate etmek (`yeni = eski + hız × dt`) kolun bırakınca sıfıra fırlamasını önlüyor.

## Dosyalar

| Yol | Açıklama |
|---|---|
| `arm_ws/src/arm_description/` | Hazır robot modeli (`arm.urdf.xacro`), `controllers.yaml`, `gazebo.launch.py`, fabrika dünyası (`factory.world`) |
| `arm_ws/src/arm_teleop/` | `joystick_teleop` node'u (ament_python) ve birim testleri |
| `firmware/` | STM32 kodu ve CubeMX ayarları |
| `rapor/Robot_Kol_Raporu.pdf` | Vize proje raporu (URDF, launch, kontrol mimarisi) |
| `notlar/robot_kol_notlari.md` | Detaylı proje notları: donanım, STM32 ayarları, node mantığı, sorun giderme |
| `arsiv/` | Eski not ve rapor taslakları |

> **Not:** Orijinal workspace kaybolduktan sonra kaynaklar raporlardan geri oluşturuldu. `arm.urdf.xacro` ve `gazebo.launch.py` rapordaki listelerden birebir alındı. `joystick_teleop.py`, `controllers.yaml`, paket dosyaları ve `factory.world` rapor ve notlardaki tasarıma göre yeniden yazıldı; dünya düzeni yaklaşık.


## Ders

Robot İşletim Sistemleri, Bursa Uludağ Üniversitesi TBMYO, Robotik ve Yapay Zeka (Kasım 2026).
