# LineageOS 22.2 (Android 15 TV) — BTV B11

Port do **LineageOS 22.2** (Android 15, interface **Android TV**) para o TV Box **BTV B11**, baseado na árvore oficial do **HardKernel ODROID-C4** (`device/hardkernel/odroidc4`) e na plataforma **Amlogic G12/SM1**.

> [!WARNING]
> Este projeto é experimental e fornecido sem garantias. Faça sempre um **backup completo da eMMC** antes de gravar qualquer imagem no aparelho.

---

## Hardware Suportado

| Componente | Especificação |
| :--- | :--- |
| **SoC** | Amlogic S905X3 (SM1, ARMv8 64-bit / userspace 32-bit `arm`) |
| **Memória RAM** | 2 GiB DDR3 |
| **Armazenamento** | 16 GiB eMMC |
| **Wi-Fi / Bluetooth** | Ampak AP6212A (Broadcom BCM43438A1 — SDIO + UART `/dev/ttyS1`) |
| **Ethernet** | PHY interno 10/100 (`internal_phy = 1`) |
| **Controle Remoto** | Receptor IR Meson (`0x4040` + modo cursor/mouse integrado) |
| **Portas USB** | USB 2.0 e USB 3.0 configuradas em modo Host |

---

## Status Atual

### O que funciona
- **Boot autônomo** pela eMMC interna com **SELinux `Enforcing`**
- **Vídeo HDMI 1080p60** e **áudio HDMI** com decodificação por hardware
- **Wi-Fi** (`bcmdhd` / AP6212A) e **Bluetooth** (`libbt-vendor` Broadcom)
- **Ethernet** cabeada
- **Controle remoto IR** completo, incluindo alternância instantânea do cursor no **modo mouse**
- **LED central** (`GPIOH_6`) indicando sistema ativo
- **Portas USB** em modo Host (mouse, teclado, pendrive)
- **Google Apps** compatível com **MindTheGapps 15.0 (`arm-ATV`)** (Play Store, YouTube TV, etc.)

### Limitações conhecidas
- **Widevine L3 (`TARGET_HAS_TEE := false`):** sem chaves TEE/RPMB de fábrica. Apps que exigem Widevine L1 e certificação Cast/Play Integrity de hardware (como Netflix TV oficial e Google Cast autenticado para dispositivos certificados) não rodam nativamente com DRM L1.
- **LineageOS 22.2 (Android 15):** o suporte oficial do LineageOS para S905X3/kernel 4.9 encerrou na versão 22.2.

---

## Estrutura do Repositório

- [`device/btv/b11/`](device/btv/b11/) — Device tree do BTV B11 (`BoardConfig.mk`, `device.mk`, `lineage_b11.mk`, overlays, configs de Wi-Fi/BT/IR e propriedades).
- [`vendor/btv/b11/`](vendor/btv/b11/) — Blobs proprietários de hardware estritamente necessários (Mali GPU, firmware AP6212A `fw_bcm43438a1*.bin`, `nvram_ap6212a.txt`, `BCM43438A1.hcd`, `bootloader.img`).
- [`kernel-patches/`](kernel-patches/) — `b11_overrides.dtsi` aplicado sobre `sm1_s905x3_ac213.dts` (2 GiB RAM, Ethernet, Wi-Fi/BT, LED `GPIOH_6`, USB 2.0 Host e mapas IR).
- [`tools/`](tools/) — Scripts auxiliares:
  - `apply_b11_to_lineage.sh`: aplica device tree, vendor tree, DTSI e patch de cursor IR no código-fonte do LineageOS 22.2.
  - `b11_dump.py`: backup completo ou por partições da eMMC via USB Burn Mode (`pyamlboot`), sem necessidade de solda/UART.
  - `b11_restore.py`: gravação/restauração segura de partições via USB Burn Mode.
- [`fip-b11/`](fip-b11/) — Artefatos de bootloader/FIP de referência do B11.
- [`CLAUDE.md`](CLAUDE.md) — Notas técnicas detalhadas do processo de port e diagnóstico.

---

## Como Compilar

1. Sincronize a árvore do **LineageOS 22.2** (`lineage-22.2`) e clone os blobs comuns de referência (HardKernel `odroidc4` e Amlogic `g12-common`):
   ```bash
   git clone -b lineage-22.2 --depth=1 https://github.com/TheMuppets/proprietary_vendor_hardkernel_odroidc4 vendor/hardkernel/odroidc4
   git clone -b lineage-22.2 --depth=1 https://github.com/TheMuppets/proprietary_vendor_amlogic_g12-common vendor/amlogic/g12-common
   ```
2. Aplique os arquivos e patches do B11 na árvore do LineageOS:
   ```bash
   ./tools/apply_b11_to_lineage.sh /caminho/para/lineage
   ```
3. Compile a ROM:
   ```bash
   cd /caminho/para/lineage
   source build/envsetup.sh
   breakfast b11
   brunch b11
   ```

---

## Backup e Gravação (USB Burn Mode)

Os scripts em [`tools/`](tools/) usam o [`pyamlboot`](https://github.com/superna9999/pyamlboot) para conversar com o U-Boot original do B11 em modo USB Burning (`1b8e:c003`):

1. Clone o `pyamlboot` dentro de `tools/pyamlboot` (se ainda não existir).
2. Faça backup antes de qualquer modificação:
   ```bash
   python3 tools/b11_dump.py --help
   ```
3. Após gravar `boot`, `dtbo`, `recovery`, `vbmeta` e `_aml_dtb`, entre no **LineageOS Recovery** e instale a ROM (e opcionalmente o **MindTheGapps 15.0 ATV**) via `adb sideload`:
   ```bash
   adb sideload lineage-22.2-*-UNOFFICIAL-b11.zip
   ```

---

## Créditos

- **LineageOS** e mantenedores da plataforma **Amlogic G12/SM1**
- **HardKernel** (`device/hardkernel/odroidc4`) e **TheMuppets**
- **superna9999** (`pyamlboot`)
