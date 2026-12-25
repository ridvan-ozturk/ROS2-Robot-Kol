# Joystick ile altı eksenli robot kol kontrolü

Robot İşletim Sistemleri dersinde gerçek bir joystick ile Gazebo’daki bir robot kolu kontrol ettim. Robot kolun modeli hazırdı. Joystick’ten gelen verileri STM32 ile okudum. Python’da yazdığım ROS 2 düğümü bu verileri eklem komutlarına çeviriyor.

![Gazebo fabrika ortamı](images/ros_factory.jpg)

## İki eksenli joystick ile altı eklemi nasıl kontrol ettim?

Joystick’in iki ekseni olduğu için her seferinde iki eklemi hareket ettirebiliyorum. Diğer eklemlere geçmek için joystick’in üzerindeki düğmeyi kullandım. Her basışta bir sonraki moda geçiliyor. Düğmeyi basılı tutunca modun sürekli değişmemesi için sadece ilk basıldığı anı kontrol ediyorum.

| Mod | Stick X / Y |
|---|---|
| 1 | joint1 (taban dönüşü) / joint2 (omuz) |
| 2 | joint3 (dirsek) / joint4 (bilek dönüşü) |
| 3 | joint5 (bilek eğimi) / joint6 (uç dönüşü) |
| 4 | Gripper aç-kapa (X ekseni) |

Joystick’i bırakınca çubuk ortaya dönüyor. Eklemin açısını doğrudan çubuğun konumuna bağlasaydım kol da geri dönecekti. Bu yüzden çubuğun ne kadar eğildiğine göre hızı hesapladım. Her adımda önceki açıya `hız × geçen süre` ekliyorum. Merkezdeki küçük oynamaları da yok sayıyorum.

## Joystick’ten Gazebo’ya veri akışı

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

İlk denemede ESP32-S3 kullandım, sonra STM32’ye geçtim. İki kart da aynı `x,y,btn` biçiminde veri gönderdiği için Python kodunu değiştirmem gerekmedi.

Modelin yüksekliği 560 mm, erişimi yaklaşık 490 mm. Altı döner ekleme ek olarak tutucunun iki parmağı da hareket ediyor. Gazebo’daki fabrika ortamında konveyör, güvenlik çiti, raf ve masanın üstünde küpler var.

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

- Ubuntu 22.04, ROS 2 Humble, Gazebo Classic 11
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

## Modeli incelerken öğrendiklerim

Hazır modelde `body`, `part`, `rev`, `iface` ve `inertia` gibi xacro makroları kullanılmış. Böylece aynı URDF tanımını her eklem için tekrar yazmak gerekmiyor. Farklı renklerdeki parçalar da ayrı bağlantılarla modellenmiş. `preserveFixedJoint` ayarı Gazebo’nun bu parçaları birleştirmesini engelliyor.

Simülasyonu açarken denetleyicilerin başlamadığı bir durumla karşılaştım. URDF içindeki yorumları launch dosyasında `re.sub` ile temizleyince bu sorunu çözdüm.

## Dosyalar

| Yol | Açıklama |
|---|---|
| `arm_ws/src/arm_description/` | Hazır robot modeli (`arm.urdf.xacro`), `controllers.yaml`, `gazebo.launch.py`, fabrika dünyası (`factory.world`) |
| `arm_ws/src/arm_teleop/` | `joystick_teleop` node'u (ament_python) ve birim testleri |
| `firmware/` | STM32 kodu ve CubeMX ayarları |
| `rapor/Robot_Kol_Raporu.pdf` | Vize proje raporu (URDF, launch, kontrol mimarisi) |
| `notlar/robot_kol_notlari.md` | Detaylı proje notları: donanım, STM32 ayarları, node mantığı, sorun giderme |
| `arsiv/` | Eski not ve rapor taslakları |

**Kaynak dosyalar hakkında bir not**

İlk çalışma klasörümü kaybettiğim için bu depoyu raporlarımdan ve notlarımdan tekrar oluşturdum. `arm.urdf.xacro` ve `gazebo.launch.py` dosyalarını rapordaki kodlardan aldım. `joystick_teleop.py`, `controllers.yaml`, paket dosyaları ve `factory.world` dosyasını yeniden yazdım. Bu yüzden simülasyondaki yerleşim ekran görüntüsünden biraz farklı olabilir.

## Ders

Robot İşletim Sistemleri, Bursa Uludağ Üniversitesi TBMYO, Robotik ve Yapay Zekâ (Kasım 2026).
