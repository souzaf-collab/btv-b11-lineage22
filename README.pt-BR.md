# LineageOS 22.2 (Android 15 TV) — BTV B11

> 🇺🇸 **[Read this documentation in English (README.md)](README.md)**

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

## Ambiente Utilizado no Desenvolvimento

- **Sistema operacional local:** o projeto foi desenvolvido e testado em **Ubuntu 26.04.1 LTS (Resolute Raccoon)** (8 threads, ~13 GiB de RAM). A adaptação para **Windows** (para backup, gravação via USB Burn Mode e `adb sideload`) também é possível e simples: os scripts em `tools/` são escritos em Python 3 padrão e exigem apenas `pyusb` com backend `libusb`/WinUSB (configurável via **Zadig** para o dispositivo `1b8e:c003`) e o `adb` para Windows — ou execução direta via **WSL2** (`usbipd`). *(Apenas a compilação do código-fonte do LineageOS exige Linux, tendo sido feita na nuvem.)*
- **Compilação na nuvem (GCP):** devido às limitações de memória RAM da máquina local (~13 GiB, insuficientes para a etapa `soong_build` e linkagem do LineageOS 22.2), o build completo da ROM foi realizado em nuvem no **Google Cloud** usando uma instância **`n2-standard-16`** (**16 vCPUs, 64 GiB de RAM**, disco SSD de 400 GB, em modo Spot), onde o `brunch b11` concluiu em ~2h10min usando ~19 GiB de RAM no pico sem swap.

---

## Instalação (Guia Passo a Passo)

### Pré-requisitos
- PC Linux (testado no Ubuntu 26.04.1 LTS; facilmente adaptável para outras distros) com `python3`, `pyusb`/`libusb` e `adb` (`android-sdk-platform-tools`)
- Cabo **USB-A macho ↔ USB-A macho** conectado à porta USB de burn do B11
- Clone deste repositório com o [`pyamlboot`](https://github.com/superna9999/pyamlboot) em `tools/pyamlboot`:
  ```bash
  git clone https://github.com/souzaf-collab/btv-b11-lineage22.git
  cd btv-b11-lineage22
  git clone https://github.com/superna9999/pyamlboot.git tools/pyamlboot
  ```

### 1. Entrar em USB Burn Mode (`1b8e:c003`)
1. Desconecte o B11 da tomada e do HDMI (opcional).
2. Conecte o cabo USB-A ↔ USB-A entre o PC e a porta USB de gravação do B11.
3. Pressione e segure o botão interno de reset dentro da porta **AV** (com um palito/clipe) e ligue o cabo de energia.
4. Solte o botão após ~3 segundos e confirme no PC com `lsusb` que o dispositivo `1b8e:c003` apareceu.

### 2. Fazer backup da eMMC (Obrigatório)
Antes de gravar qualquer coisa, salve um backup completo das partições originais:
```bash
python3 tools/b11_dump.py --help
```
*(Em caso de necessidade de restauração total no futuro, use `python3 tools/b11_restore.py --full-dir <pasta_backup> --write --i-understand-this-writes-emmc`.)*

### 3. Baixar e verificar os arquivos da Release
Baixe todos os arquivos da aba [**Releases**](https://github.com/souzaf-collab/btv-b11-lineage22/releases) para uma pasta e valide os checksums SHA-256:
```bash
sha256sum -c b11_release_sha256.txt
```

### 4. Gravar partições de boot e recovery via USB Burn Mode
Com o B11 em USB Burn Mode (`1b8e:c003`), grave `dtb`, `boot`, `dtbo`, `recovery` e `vbmeta`:
```bash
python3 tools/b11_restore.py --part _aml_dtb --img dtb.img      --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part boot     --img boot.img     --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part dtbo     --img dtbo.img     --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part recovery --img recovery.img --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part vbmeta   --img vbmeta.img   --write --i-understand-this-writes-emmc
```

### 5. Instalar a ROM (e MindTheGapps) pelo LineageOS Recovery
1. Desligue o B11 da tomada, desconecte o cabo USB-A ↔ USB-A do PC, conecte na TV via HDMI e ligue segurando o botão da porta **AV** para entrar no **LineageOS Recovery**.
   *(Se preferir, também é possível conectar um cabo USB na porta USB-A para usar `adb sideload` direto do PC.)*
2. Na primeira instalação (vindo da ROM original), selecione **Factory reset → Format data/factory reset**.
3. Volte ao menu principal e selecione **Apply update → Apply from ADB**, depois execute no PC:
   ```bash
   adb sideload lineage-22.2-20261210-UNOFFICIAL-b11.zip
   ```
4. *(Opcional — recomendado para Play Store e YouTube TV)* Sem reiniciar, entre novamente em **Apply update → Apply from ADB** e envie o **MindTheGapps 15.0 `arm-ATV`** (se o Recovery avisar sobre assinatura do pacote adicional, confirme *Yes* para instalar):
   ```bash
   adb sideload MindTheGapps-15.0.0-arm-ATV-*.zip
   ```
5. Selecione **Reboot system now**. O primeiro boot leva cerca de 1 a 2 minutos.

> [!NOTE]
> Como ambas as portas USB ficam em modo Host após o boot do sistema, o ADB em uso normal funciona via rede (Wi-Fi/Ethernet): ative a **Depuração de rede (ADB over network)** nas Opções do Desenvolvedor e conecte com `adb connect <IP_DO_B11>:5555`.

---

## Estrutura do Repositório

- [`device/btv/b11/`](device/btv/b11/) — Device tree do BTV B11 (`BoardConfig.mk`, `device.mk`, `lineage_b11.mk`, overlays, configs de Wi-Fi/BT/IR e propriedades).
- [`vendor/btv/b11/`](vendor/btv/b11/) — Blobs proprietários de hardware estritamente necessários (Mali GPU, firmware AP6212A `fw_bcm43438a1*.bin`, `nvram_ap6212a.txt`, `BCM43438A1.hcd`, `bootloader.img`).
- [`kernel-patches/`](kernel-patches/) — `b11_overrides.dtsi` aplicado sobre `sm1_s905x3_ac213.dts` (2 GiB RAM, Ethernet, Wi-Fi/BT, LED `GPIOH_6`, USB 2.0 Host e mapas IR).
- [`tools/`](tools/) — Scripts auxiliares (`apply_b11_to_lineage.sh`, `b11_dump.py`, `b11_restore.py`).
- [`fip-b11/`](fip-b11/) — Artefatos de bootloader/FIP de referência do B11.
- [`CLAUDE.md`](CLAUDE.md) — Notas técnicas detalhadas do processo de port e diagnóstico.

---

## Como Compilar

1. Sincronize a árvore do **LineageOS 22.2** (`lineage-22.2`) e clone os blobs comuns de referência (HardKernel `odroidc4` e Amlogic `g12-common`) em uma máquina com **32+ GiB de RAM** (ex.: `n2-standard-16` no GCP):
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

## Créditos e Repositórios de Referência

- **LineageOS (`lineage-22.2`):** https://github.com/LineageOS/android
- **Device Tree HardKernel ODROID-C4:** https://github.com/LineageOS/android_device_hardkernel_odroidc4
- **Device Tree Amlogic G12 Common:** https://github.com/LineageOS/android_device_amlogic_g12-common
- **Kernel Amlogic Linux 4.9:** https://github.com/LineageOS/android_kernel_amlogic_linux-4.9
- **TheMuppets (Vendor Blobs):**
  - https://github.com/TheMuppets/proprietary_vendor_hardkernel_odroidc4
  - https://github.com/TheMuppets/proprietary_vendor_amlogic_g12-common
- **pyamlboot (`superna9999`):** https://github.com/superna9999/pyamlboot

---

## Autor

**Flavio F. de Souza**
- GitHub: [@souzaf-collab](https://github.com/souzaf-collab)
- LinkedIn: [linkedin.com/in/flaviofsouza](https://www.linkedin.com/in/flaviofsouza/)
