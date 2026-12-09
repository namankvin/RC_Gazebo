# XIAO ESP32-S3 Sense FPV Air Firmware (`SmashKart1`)

Compiled firmware binaries (built from `hx-esp32-cam-fpv/air_firmware_esp32s3sense`) for the onboard **Seeed Studio XIAO ESP32-S3 Sense** FPV camera module mounted on Car 1.

## Included Files

- `firmware_merged.bin` — Full merged flash image (flash at `0x0`)
- `bootloader.bin` — Bootloader (`0x0`)
- `partitions.bin` — Partition table (`0x8000`)
- `ota_data_initial.bin` — Initial OTA data (`0xd000`)
- `firmware.bin` — Application binary (`0x10000`)

## Firmware Configuration

- **Target Board:** Seeed Studio XIAO ESP32-S3 Sense (8 MB Flash, OPI PSRAM)
- **Camera Sensor:** OV3660 supported (`CONFIG_CAMERA_TASK_STACK_SIZE=4096`, `CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=1024`)
- **Transport Mode:** APFPV SoftAP + UDP (`192.168.4.1`, port `5600`)
- **Wi-Fi SSID / Channel:** `SmashKart1` on Channel `1`
- **OSD Input:** MSP DisplayPort (`MSP_DISPLAYPORT` / `0xB6`) over UART from `esp/Car_1.ino` (`Car 1 ESP32-C6 Pin D6 / GPIO 16 -> S3 Sense Pin D3 / GPIO 4`, shared `GND`)

## Flashing (`esptool`)

### Option 1: Single Merged Image (Recommended)

```bash
esptool --chip esp32s3 -p /dev/ttyACM0 erase-flash
esptool --chip esp32s3 -p /dev/ttyACM0 -b 460800 write-flash 0x0 firmware_merged.bin
```

*(On Windows, replace `/dev/ttyACM0` with your COM port, e.g. `COM5`.)*

### Option 2: Split Binaries

```bash
esptool --chip esp32s3 -p /dev/ttyACM0 -b 460800 write-flash \
  --flash_mode dio --flash_freq 80m --flash_size 8MB \
  0x0 bootloader.bin \
  0x8000 partitions.bin \
  0xd000 ota_data_initial.bin \
  0x10000 firmware.bin
```
