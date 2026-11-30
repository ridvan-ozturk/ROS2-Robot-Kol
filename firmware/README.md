# STM32 firmware

Joystick'i okuyup `x,y,btn\n` satırlarını USB CDC (sanal seri port) üzerinden saniyede 50 kez yollar. Örnek çıktı: `2050,2031,0`

`main_user_code.c`, CubeMX'in ürettiği `main.c` içine eklenen üç kod parçasıdır.

> Not: CubeMX proje dosyası (`.ioc`) kaybolduğu için aşağıdaki ayarlarla projeyi yeniden oluşturman gerekir.

## CubeMX ayarları

| Ayar | Değer |
|---|---|
| Board / MCU | STM32F103C8T6 |
| SYS → Debug | Serial Wire |
| RCC → HSE | Crystal/Ceramic Resonator (8 MHz) |
| Clock | HCLK 72 MHz, ADC prescaler /6 (12 MHz), USB 48 MHz |
| ADC1 | IN0 (PA0), IN1 (PA1) |
| PA2 | GPIO_Input, Pull-up |
| USB | Device (FS) |
| USB_DEVICE | Communication Device Class (Virtual Port Com) |

Yeniden oluşturma: CubeMX'te projeyi aç → kod üret → CubeIDE'ye içe aktar → `main_user_code.c` parçalarını ilgili `USER CODE` bölümlerine yapıştır → ST-Link ile yükle.
