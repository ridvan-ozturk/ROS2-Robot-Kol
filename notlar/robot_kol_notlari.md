# Joystick Kontrollü 6 Eksenli Robot Kol: Proje Notları

ROS2 Humble · Gazebo Classic 11 · STM32F103C8T6 (Blue Pill) · Ubuntu 22.04

Bu doküman üç işe yarar: sunum günü projeyi hatasız açmak, projenin nasıl çalıştığını öğrenmek ve hocanın sorularına hazırlanmak. Acelen varsa sadece 1. bölümü oku.

---

## 1. Sunum günü: projeyi açmak

### Bir gün önce

- Renk değiştireceksen bunu bir gün önce yap (bkz. 5. bölüm, "Tasarım ve renkler"), sunum sabahı değil.
- Projeyi baştan sona bir kez çalıştır. Çalışıyorsa hiçbir dosyaya dokunma.
- Yanına al: laptop + şarj aleti, Blue Pill (joystick kabloları takılı), micro-USB **veri** kablosu, ST-Link (yedek olarak).
- Kabloların pinlere sıkı oturduğunu kontrol et; taşırken en çok bunlar çıkar.

### Sunumda, sırayla

**Adım 1. Kartı tak.** Micro-USB'yi bilgisayara bağla. Kartın kırmızı LED'i yanmalı. 20-30 saniye bekle (Ubuntu yeni seri cihazı kısa süre yoklar).

**Adım 2. Kart görünüyor mu?** Bir terminal aç:

```bash
ls /dev/ttyACM*
```

`/dev/ttyACM0` yazmalı.

**Adım 3. Simülasyonu aç (Terminal 1).**

```bash
killall -9 gzserver gzclient
cd ~/arm_ws && source install/setup.bash
ros2 launch arm_description gazebo.launch.py
```

Gazebo'da kol görünene ve terminalde yeşil `Configured and activated arm_controller` yazısı çıkana kadar bekle. Bu terminale artık dokunma.

**Adım 4. Joystick'i bağla (Terminal 2).** Ctrl+Shift+T ile yeni sekme:

```bash
cd ~/arm_ws && source install/setup.bash
ros2 run arm_teleop joystick_teleop --ros-args -p port:=/dev/ttyACM0
```

`Reading joystick from /dev/ttyACM0` yazmalı.

**Adım 5. Göster.**

| Ne yaparsın | Ne olur |
|---|---|
| Stick'i itersin | Seçili iki eklem döner, bırakınca olduğu yerde kalır |
| Stick'e basarsın | Mod değişir, Terminal 2'de adı yazar |
| Mod 1 | joint1 (taban dönüşü) ve joint2 (omuz) |
| Mod 2 | joint3 (dirsek) ve joint4 (bilek dönüşü) |
| Mod 3 | joint5 (bilek eğimi) ve joint6 (uç dönüşü) |
| Mod 4 | Gripper: stick'in X ekseni parmakları açıp kapatır |

Gazebo'da yakınlaştırmak için fare tekerleği, kaydırmak için sol tuşla sürükle, döndürmek için tekerleğe basılı tutup çevir.

### Kapatırken

İki terminalde Ctrl+C. Gazebo takılı kalırsa `killall -9 gzserver gzclient`.

### B planı: joystick çalışmazsa

Kolun komut aldığını terminalden gösterebilirsin. Gazebo açıkken yeni terminalde:

```bash
cd ~/arm_ws && source install/setup.bash
ros2 topic pub --once /arm_controller/commands std_msgs/msg/Float64MultiArray "{data: [0.5, 0.5, -1.0, 0.0, 0.5, 0.0, 0.02, 0.02]}"
```

Kol bükülür. Bu aynı zamanda "joystick node'u tam olarak bunu yapıyor, sadece saniyede 50 kez" diye anlatmak için iyi bir örnektir.

### Sunumda sık çıkan üç sorun

| Belirti | Çözüm |
|---|---|
| `Package 'arm_description' not found` | `cd ~/arm_ws && source install/setup.bash` satırını atlamışsın |
| `could not open port /dev/ttyACM0` | Kart takılı değil, kablo veri kablosu değil ya da başka bir program (miniterm, eski node) portu tutuyor |
| Kol sahnede ama joystick'e tepki yok | Terminal 1'de `arm_controller` aktif mi bak; değilse her şeyi kapatıp Adım 3'ten başla |

---

## 2. Proje ne yapıyor

Fiziksel bir joystick'i oynatıyorsun, bilgisayardaki simülasyonda 6 eksenli bir robot kol hareket ediyor.

Veri altı duraktan geçer:

```
Joystick → STM32 → USB → Python node → ROS2 topic → Controller → Gazebo
```

| Durak | Ne yapar | Benzetme |
|---|---|---|
| Joystick modülü | Stick'in konumunu voltaja çevirir (iki potansiyometre + bir buton) | Ses düğmesi gibi: çevirdikçe voltaj değişir |
| STM32F103C8T6 | Voltajı sayıya çevirir (0-4095) ve saniyede 50 kez `x,y,btn` satırı yollar | Tercüman: analog dünyayı sayıya çevirir |
| USB kablosu | Satırları bilgisayara taşır (sanal seri port) | Posta yolu |
| `joystick_teleop` node'u | Satırı okur, 6 eklem açısını ve gripper konumunu hesaplar | Beyin: "stick sağda, o zaman eklem dönsün" |
| `/arm_controller/commands` topic'i | Node'un hesapladığı 8 sayıyı taşır | İlan panosu: biri yazar, ilgilenen okur |
| `arm_controller` + Gazebo | Sayıları eklemlere uygular, kolu çizer | Kaslar ve beden |

Bu tasarımın güzel yanı: her durak sadece bir sonrakini tanır. Kartı ESP32'den STM32'ye değiştirdiğimizde bilgisayar tarafında tek satır değişmedi, çünkü Python node'u karşısındaki kartın ne olduğunu bilmez; sadece `x,y,btn` formatında satır bekler.

---

## 3. Donanım

### Bağlantılar

| Joystick pini | Blue Pill pini | Görevi |
|---|---|---|
| GND | G | Ortak toprak |
| +5V | 3.3 | Besleme |
| VRx | A0 (PA0) | X ekseni, analog |
| VRy | A1 (PA1) | Y ekseni, analog |
| SW | A2 (PA2) | Buton, dijital |

Kart, enerjisini ve veri yolunu micro-USB'den alır.

### Neden 5V değil 3.3V?

Modülde "+5V" yazar ama joystick sadece iki potansiyometredir, 3.3V ile de çalışır. 5V verseydik VRx ve VRy pinlerinden karta 5V'a kadar voltaj giderdi. STM32'nin analog girişleri en fazla 3.3V ölçer; üstü hem yanlış okunur hem de pine zarar verebilir.

### ST-Link ne zaman lazım?

Sadece karta kod yüklerken. Kod kartın kalıcı hafızasına (flash) yazılır, enerji kesilince silinmez. Sunumda ST-Link'e gerek yoktur.

Kod yüklemek için bağlantı:

| ST-Link | Blue Pill (uçtaki 4'lü pin) |
|---|---|
| 3.3V | 3V3 |
| SWDIO | SWIO |
| SWCLK | SWCLK |
| GND | GND |

ST-Link tarafında SWIM ve 5V pinlerini kullanma.

---

## 4. STM32 tarafı

### Araçlar

- **STM32CubeMX**: çipin pinlerini ve saat ayarlarını fareyle seçtiğin program. Başlangıç kodunu üretir.
- **STM32CubeIDE**: kodu yazdığın, derlediğin ve karta yüklediğin program.

CubeIDE'nin 2.0 sürümünden itibaren bu ikisi ayrı programlar. Proje CubeMX'te başlatılır, CubeIDE'ye içe aktarılır.

### CubeMX ayarları ve nedenleri

| Ayar | Değer | Neden |
|---|---|---|
| SYS → Debug | Serial Wire | ST-Link'in çipe bağlandığı pinleri (PA13, PA14) açık tutar. Seçmezsen ilk yüklemeden sonra karta bir daha kod atamazsın |
| RCC → HSE | Crystal/Ceramic Resonator | Karttaki 8 MHz kristali kullanır. USB hassas saat ister, iç osilatör yetmez |
| ADC1 | IN0, IN1 | PA0 ve PA1'i analog giriş yapar |
| PA2 | GPIO_Input, Pull-up | Buton girişi. Pull-up'ı aşağıda anlatıyorum |
| USB | Device (FS) | Kartın USB girişini açar |
| USB_DEVICE | Communication Device Class | Kartı bilgisayara "sanal seri port" olarak tanıtır |
| Clock: HCLK | 72 MHz | 8 MHz kristal × 9. USB'nin istediği 48 MHz buradan türetilir |
| Clock: ADC Prescaler | /6 | ADC en fazla 14 MHz ile çalışır; 72 / 6 = 12 MHz |

### Kod (main.c içine eklediğimiz üç parça)

**Parça 1: kütüphaneler**

```c
#include "usbd_cdc_if.h"   // CDC_Transmit_FS fonksiyonu burada
#include <stdio.h>         // snprintf için
```

**Parça 2: bir ADC kanalını okuyan fonksiyon**

```c
static uint16_t read_adc(uint32_t channel)
{
  ADC_ChannelConfTypeDef cfg = {0};
  cfg.Channel = channel;                        // hangi pin okunacak
  cfg.Rank = ADC_REGULAR_RANK_1;
  cfg.SamplingTime = ADC_SAMPLETIME_55CYCLES_5; // ölçüm süresi
  HAL_ADC_ConfigChannel(&hadc1, &cfg);

  HAL_ADC_Start(&hadc1);                 // ölçümü başlat
  HAL_ADC_PollForConversion(&hadc1, 10); // bitmesini bekle (en çok 10 ms)
  uint16_t value = HAL_ADC_GetValue(&hadc1); // sonucu al
  HAL_ADC_Stop(&hadc1);
  return value;
}
```

Çipte tek bir ADC var ama iki pin okuyoruz. Bu fonksiyon her çağrıda ADC'yi istenen pine çevirir, ölçer, sonucu döndürür.

**Parça 3: ana döngü**

```c
uint16_t x = read_adc(ADC_CHANNEL_0);   // PA0 = VRx
uint16_t y = read_adc(ADC_CHANNEL_1);   // PA1 = VRy
int btn = (HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_2) == GPIO_PIN_RESET) ? 1 : 0;

char line[32];
int len = snprintf(line, sizeof(line), "%u,%u,%d\n", x, y, btn);
CDC_Transmit_FS((uint8_t *)line, len);  // satırı USB'den yolla
HAL_Delay(20);                          // 20 ms bekle = saniyede 50 kez
```

### Üç kavram

**ADC (Analog-Digital Converter).** Voltajı sayıya çevirir. Bu çipte 12 bit: 0 V → 0, 3.3 V → 4095. Stick ortadayken voltaj yaklaşık yarıdadır, o yüzden 2050 civarı okuyoruz (bizim ölçüm: 2050 ve 2031).

**Pull-up.** Buton basılı değilken PA2 pini hiçbir yere bağlı değildir ve değeri rastgele oynar. Pull-up, pini çipin içindeki bir dirençle 3.3V'a bağlar; böylece boşta hep 1 okunur. Butona basınca pin GND'ye bağlanır ve 0 okunur. Kodda bu yüzden "pin RESET (0) ise buton basılı" diyoruz: mantık terstir.

**USB CDC (sanal seri port).** Kart bilgisayara "ben bir seri portum" der. Ubuntu onu `/dev/ttyACM0` olarak gösterir ve herhangi bir program oradan satır okuyabilir. Ayrıca bir USB-seri dönüştürücüye gerek kalmaz.

### STM32 kodunu değiştirmem gerekirse

1. Joystick kablolarını sök, ST-Link'i yukarıdaki tabloya göre bağla, bilgisayara tak.
2. CubeIDE'yi aç: `/opt/st/stm32cubeide_*/stm32cubeide &`
3. Sol panelden `joystick_usb → Core → Src → main.c`
4. Değişikliği `USER CODE BEGIN` ve `USER CODE END` yorumlarının **arasına** yaz. Dışına yazılan kod, CubeMX yeniden kod üretince silinir.
5. Sol panelde `joystick_usb` seçiliyken yeşil **Run** tuşu. ST-Link güncellemesi sorarsa **No**.
6. Konsolda `Download verified successfully` yazınca ST-Link'i sök, joystick'i geri bağla.

---

## 5. ROS2 tarafı

### Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `~/arm_ws/src/arm_description/urdf/arm.urdf.xacro` | Robotun tanımı: parçalar, eklemler, kütleler, renkler |
| `~/arm_ws/src/arm_description/config/controllers.yaml` | Hangi controller'ların çalışacağı ve hangi eklemleri süreceği |
| `~/arm_ws/src/arm_description/launch/gazebo.launch.py` | Tek komutla her şeyi başlatan dosya |
| `~/arm_ws/src/arm_teleop/arm_teleop/joystick_teleop.py` | Joystick node'u: projenin "beyni" |
| `~/joystick_usb/` | STM32 projesi (CubeMX + CubeIDE) |

### Robot nasıl tanımlanıyor

Robot iki tür şeyden oluşur:

- **link**: katı parça. Üç bölümü var: `visual` (nasıl göründüğü), `collision` (çarpışma şekli), `inertial` (kütlesi). RViz sadece görüntüye bakar; Gazebo fizik hesapladığı için üçünü de ister.
- **joint**: iki link'i birbirine bağlar. Tipi vardır: `revolute` (döner), `prismatic` (kayar), `fixed` (sabit). Dönme ekseni (`axis`) ve limitleri vardır.

Bizim kolda 6 döner eklem ve gripper için 2 kayan eklem var:

| Eklem | Ekseni | Görevi |
|---|---|---|
| joint1 | Z | Taban dönüşü |
| joint2 | Y | Omuz |
| joint3 | Y | Dirsek |
| joint4 | Z | Bilek dönüşü |
| joint5 | Y | Bilek eğimi |
| joint6 | Z | Uç dönüşü |
| finger_left, finger_right | Y (kayan) | Gripper parmakları, 0 açık, 0.04 m kapalı |

**xacro**, URDF'in makrolu halidir. Tekrar eden blokları bir kez tanımlayıp tek satırla çağırıyoruz. Dosyamızdaki makrolar:

| Makro | Ne yapar |
|---|---|
| `inertia` | Bir parçaya kütle ve atalet verir |
| `body` | Hareket eden ana parça: görüntü + çarpışma + kütle + renk |
| `part` | Süs parçası: bir ana parçaya sabit (`fixed`) eklemle yapışır, kendi rengi olur |
| `rev` | Döner eklem: eksen, konum, limit |
| `iface` | Bir eklemi ros2_control'e tanıtır (komut: konum; durum: konum + hız) |

### Tasarım ve renkler

Kol **turuncu-siyah endüstriyel** görünümde, hazır model kullanılmadan sıfırdan yazıldı:

| Bölge | Görünüş |
|---|---|
| Taban | Siyah kare plaka, köşelerde 4 gri cıvata, üstünde turuncu sütun |
| Omuz (link1) | Siyah döner tabla, iki turuncu plakadan çatal, arada gri mil |
| Üst kol (link2) | İki paralel turuncu kiriş, ortada siyah omurga, uçta gri dirsek mili |
| Ön kol (link3) | Kalından inceye: siyah gövde, gri halka, turuncu uç |
| Bilek (link4, link5) | Gri gövde, siyah küre, turuncu boyun |
| Gripper (link6) | Siyah avuç, gri flanş, turuncu parmaklar, siyah parmak uçları |

**Neden süs parçaları ayrı link?** Gazebo Classic bir link'e tek renk verir (`<gazebo reference>` içindeki `<material>`). Bir parçada iki renk istediğimiz için her renkli parçayı ayrı link yapıp sabit eklemle bağladık. Normalde Gazebo sabit eklemleri birleştirir ve renkler karışır; `preserveFixedJoint` bunu engelliyor.

**Renk değiştirmek:** dosyanın en üstündeki üç satır bütün kolun rengini belirler:

```xml
<xacro:property name="c_main"  value="Gazebo/Orange"/>   <!-- ana renk -->
<xacro:property name="c_dark"  value="Gazebo/Black"/>    <!-- koyu renk -->
<xacro:property name="c_metal" value="Gazebo/Grey"/>     <!-- metal parçalar -->
```

Örneğin ana rengi kırmızı yapmak için:

```bash
sed -i 's#Gazebo/Orange#Gazebo/Red#' ~/arm_ws/src/arm_description/urdf/arm.urdf.xacro
cd ~/arm_ws && colcon build
```

Sonra Gazebo'yu kapatıp yeniden aç. Kullanılabilecek renkler: `Red`, `Blue`, `Green`, `Yellow`, `Purple`, `Turquoise`, `Indigo`, `SkyBlue`, `White`, `DarkGrey` (hepsinin başına `Gazebo/` gelir).

**Eski tasarıma dönmek** (turkuaz-beyaz, yana kaydırılmış dirsekli kol):

```bash
cp ~/arm_ws/src/arm_description/urdf/arm.urdf.xacro.eski ~/arm_ws/src/arm_description/urdf/arm.urdf.xacro
cd ~/arm_ws && colcon build
```

**Neyi değiştirmemek gerekir:** eklem isimleri (`joint1`...`joint6`, `finger_left_joint`, `finger_right_joint`) ve limitleri. Bunlar `controllers.yaml` ve `joystick_teleop.py` içinde de geçiyor; değişirse kol oynamaz. Şekil, ölçü ve renk serbest.

### Kontrol nasıl çalışıyor

- **ros2_control**: komutlarla robot arasındaki standart katman. Gerçek robotta motor sürücüsüne, bizde `gazebo_ros2_control` eklentisiyle Gazebo'ya bağlanır.
- **joint_state_broadcaster**: eklemlerin o anki açılarını yayınlar.
- **arm_controller**: tipi `forward_command_controller`. Gelen 8 sayıyı hiç işlemeden eklemlere "bu konuma git" diye iletir.
- **topic**: node'ların mesajlaştığı kanal. Bizimki `/arm_controller/commands`, mesaj tipi `Float64MultiArray` (6 açı radyan + 2 parmak konumu metre).

### Launch dosyası ne başlatıyor

1. Gazebo'yu
2. `robot_state_publisher`: robot tanımını yayınlar
3. `spawn_entity`: robotu Gazebo sahnesine koyar
4. `joint_state_broadcaster`
5. `arm_controller`

Ayrıca robot tanımındaki açıklama satırlarını siler (nedeni 6. bölümde).

### Joystick node'unun mantığı

Node her 20 ms'de şunları yapar:

**1. Oku.** Seri porttan gelen en yeni satırı alır: `2050,2031,0`.

**2. Normalize et.** Ham değeri -1 ile +1 arasına çevirir:

```python
value = raw - CENTER          # merkezden ne kadar uzakta
if abs(value) < DEADZONE:     # merkeze çok yakınsa
    return 0.0                # sıfır say
return max(-1.0, min(1.0, value / 2000.0))
```

**Deadzone** neden var: stick ortadayken değer tam sabit durmaz, birkaç sayı oynar. Bunu sıfır saymazsak kol kendi kendine yavaşça kayar.

**3. Butonu kontrol et.** Mod sadece butona basıldığı **anda** değişir:

```python
if btn == 1 and self.last_btn == 0:   # az önce 0'dı, şimdi 1
    self.mode = (self.mode + 1) % 4
```

Buna **edge detection** (kenar yakalama) denir. Sadece `btn == 1` deseydik, butonu yarım saniye basılı tutunca mod 25 kez değişirdi.

**4. Integrate et.** Stick'i hız gibi yorumlar:

```python
new_pos = self.positions[index] + self.normalize(raw) * speed * DT
```

Yani `yeni konum = eski konum + hız × süre`. Stick itili kaldıkça eklem döner, bırakınca olduğu yerde kalır. Stick'i doğrudan açıya bağlasaydık bırakınca kol sıfıra fırlardı.

**5. Sınırla ve yayınla.** Açıyı eklem limitlerinin içinde tutar, 8 sayıyı topic'e yayınlar.

### Ayar değerleri (`joystick_teleop.py` başında)

| Değişken | Değer | Ne zaman değiştirilir |
|---|---|---|
| `CENTER` | 1900 (ölçülen: ~2040) | Kol kendi kendine kayıyorsa, stick ortadayken okunan değere eşitle |
| `DEADZONE` | 300 | Kayma sürüyorsa büyüt, stick geç tepki veriyorsa küçült |
| `SPEED` | 1.0 rad/s | Kol çok hızlı ya da yavaşsa |
| `GRIP_SPEED` | 0.04 m/s | Gripper hızı |
| `DT` | 0.02 s | STM32'deki `HAL_Delay(20)` ile aynı kalmalı |
| `LIMITS` | URDF ile aynı | URDF'te eklem limiti değişirse |

Bir Python ya da xacro dosyasını değiştirdikten sonra yeniden derle:

```bash
cd ~/arm_ws && colcon build && source install/setup.bash
```

### Faydalı komutlar

```bash
ros2 topic list                            # açık topic'ler
ros2 topic echo /joint_states              # eklemlerin o anki açıları
ros2 topic echo /arm_controller/commands   # joystick node'unun gönderdiği sayılar
ros2 control list_controllers              # controller'ların durumu
python3 -m serial.tools.miniterm /dev/ttyACM0 115200   # ham joystick verisi (çıkış: Ctrl+])
```

`miniterm` açıkken joystick node'u çalışmaz; seri port aynı anda tek programa açılır.

---

## 6. Karşılaştığımız sorunlar

Bunları bilmek iki işe yarar: aynısı olursa çözersin, hoca "ne zorluk yaşadınız" derse anlatırsın.

| Sorun | Sebep | Çözüm |
|---|---|---|
| Gazebo "yanıt vermiyor", robot sahneye gelmiyor | Gazebo açılışta `sun` ve `ground_plane` modellerini internetten indirmeye çalışırken dondu | İki modeli elle `~/.gazebo/models` içine koyduk |
| Gazebo ikinci açılışta bozuk | Önceki `gzserver` arkada çalışmaya devam ediyor | `killall -9 gzserver gzclient` |
| Kol sahnede ama oynamıyor, `Couldn't parse parameter override rule` | xacro'daki `<!-- link1: ... -->` gibi açıklamalarda iki nokta + boşluk var; `gazebo_ros2_control` bunu ayar satırı sanıyor | Launch dosyası açıklamaları siliyor |
| `Package not found` | Yeni terminalde workspace tanıtılmamış | `source ~/arm_ws/install/setup.bash` |
| Kol joystick'e tepki vermiyor | Başka bir program (Arduino IDE, miniterm) seri portu tutuyor | O programı kapat |
| Disk doldu ("no space left on device") | Ubuntu bölümü dardı | Önbellekler silindi, bölüm büyütüldü |
| Hoca ESP32'yi kabul etmedi | Proje şartı | Sadece kart tarafı STM32 ile yeniden yazıldı; ROS2 tarafı hiç değişmedi |
| CubeIDE'de "New STM32 Project" yok | 2.0 sürümünden beri CubeMX ayrı program | Proje CubeMX'te oluşturulup CubeIDE'ye içe aktarıldı |
| `No device found on target` | Kart enerji almıyordu | ST-Link'in 3.3V pini karta bağlandı |
| Bilgisayar kartı görmüyor | Micro-USB kablosu yoktu / sadece şarj kablosu olabilir | Veri kablosu alındı |

---

## 7. Hoca sorarsa

**Proje kısaca ne yapıyor?**
Fiziksel joystick'ten okunan değerler STM32 ile bilgisayara aktarılıyor, bir ROS2 node'u bunları eklem komutuna çeviriyor ve Gazebo'daki 6 eksenli kol hareket ediyor.

**STM32 ile ROS2 nasıl haberleşiyor?**
USB sanal seri port (CDC) üzerinden düz metin satırlarıyla. STM32 `x,y,btn` yazıyor, Python node'u `pyserial` ile okuyor. micro-ROS da kullanılabilirdi; seri port daha basit ve hatası kolay bulunuyor.

**ADC değerleri neden 0-4095 arası?**
Çipin ADC'si 12 bit: 2¹² = 4096 farklı değer. 0 V sıfıra, 3.3 V 4095'e karşılık geliyor.

**Butonda neden pull-up var?**
Basılı değilken pin boşta kalmasın ve rastgele değer okumasın diye. Bu yüzden buton mantığı ters: basılıyken 0 okunur.

**Neden position kontrol?**
Hedef açıyı doğrudan vermek en basit ve kararlı yöntem, PID ayarı istemiyor. Velocity ya da effort kontrolü daha gerçekçi ama ayar gerektirir.

**Stick neden açıya değil hıza bağlı?**
Açıya bağlı olsaydı bırakınca kol sıfıra fırlardı ve eklem ancak stick'in dar aralığı kadar dönebilirdi.

**6 eklem tek joystick'le nasıl sürülüyor?**
Butonla mod değiştirerek. Dört mod var: üç eklem çifti ve gripper.

**Bu joint-space mi, Cartesian kontrol mü?**
Joint-space: her eksen bir eklemi döndürüyor. Uç noktayı XYZ'de hareket ettirmek ters kinematik gerektirir (örneğin MoveIt Servo); bu projede yok.

**Kolun özgün yanı ne?**
Hazır model kullanılmadı, xacro ile sıfırdan tasarlandı: kare taban, çatal omuz, çift kirişli üst kol, kalından inceye ön kol, küre bilek ve iki parmaklı kayan gripper. Renkler üç değişkenle tek yerden yönetiliyor; her renkli süs parçası ayrı link olduğu için tek parçada birden fazla renk var.

**`collision` ve `inertial` neden var?**
Gazebo fizik hesapladığı için her parçanın kütlesini ve çarpışma şeklini bilmek zorunda.

**Bilinen eksikler neler?**
- Tek joystick olduğu için aynı anda en fazla 2 eklem hareket ediyor.
- Gripper konum kontrollü; tutma kuvveti ölçülmüyor, cisim kavrama denenmedi.
- Ters kinematik yok.
- Gazebo Classic'in desteği Ocak 2025'te bitti; Humble ile çalışıyor ama yeni projelerde yeni Gazebo öneriliyor.

---

## 8. Kendini test et

Cevaplara bakmadan dene. Her sorunun altında ipucu var. Cevapların çoğu bu dokümanda; bulamadığın olursa raporu ve kodu tekrar oku.

1. Stick ortadayken neden yaklaşık 2050 okuyoruz?
   *İpucu: 3.3 V'un yarısı ADC'de hangi sayıya denk gelir?*
2. `DEADZONE`'u 0 yaparsan ne olur?
   *İpucu: stick ortadayken değer tam sabit mi?*
3. STM32'de `HAL_Delay(20)`'yi `HAL_Delay(100)` yaparsan kol nasıl davranır?
   *İpucu: saniyede kaç satır gelir? Node her satırda ne kadar ilerletiyor?*
4. Butondaki pull-up'ı kaldırırsan sunumda ne görürsün?
   *İpucu: boşta kalan pin ne okur, mod neye bağlı?*
5. Kartı başka bir mikrodenetleyiciyle değiştirsen ROS2 tarafında neyi değiştirmen gerekir?
   *İpucu: node karşısındaki kart hakkında ne biliyor?*
6. `world` link'ini ve `world_joint` eklemini silersen Gazebo'da ne olur?
   *İpucu: kolu yere bağlayan ne?*
7. Mod kontrolünde `self.last_btn` olmasaydı ne olurdu?
   *İpucu: node saniyede kaç kez çalışıyor, butona basış ne kadar sürüyor?*
8. `part` makrosundaki `preserveFixedJoint` satırını silersen kolun görünüşünde ne değişir?
   *İpucu: Gazebo sabit eklemle bağlı link'leri ne yapar, birleşen link'in kaç rengi olabilir?*

---

## 9. Mini sözlük

| Terim | Anlamı |
|---|---|
| Node | ROS2'de tek bir iş yapan program |
| Topic | Node'ların mesajlaştığı kanal |
| Launch file | Birden çok node'u tek komutla başlatan dosya |
| Workspace | ROS2 paketlerinin durduğu ve derlendiği klasör (`~/arm_ws`) |
| `source` | Terminale "bu workspace'teki paketleri tanı" demek |
| `colcon build` | Workspace'i derleyen komut |
| URDF / xacro | Robot tanım dosyası / onun makrolu hali |
| Link / Joint | Robotun parçası / parçaları bağlayan eklem |
| Revolute / Prismatic / Fixed | Dönen eklem / kayan eklem / sabit eklem |
| `preserveFixedJoint` | Gazebo'ya "bu sabit eklemi birleştirme" demek; süs parçalarının kendi rengini korumasını sağlar |
| ros2_control | Komutlarla robot (ya da simülasyon) arasındaki katman |
| ADC | Voltajı sayıya çeviren birim |
| GPIO | Genel amaçlı dijital giriş/çıkış pini |
| HAL | STM32'nin hazır fonksiyon kütüphanesi |
| CDC | USB üzerinden sanal seri port sınıfı |
| SWD | ST-Link'in çipe kod yüklediği iki telli bağlantı |
| Deadzone | Stick merkezinde yok sayılan küçük aralık |
| Radyan | Açı birimi; 3.14 rad = 180°, 1.57 rad = 90° |
