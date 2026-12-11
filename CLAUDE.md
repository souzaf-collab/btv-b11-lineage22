# Port LineageOS 22.2 → BTV B11

## Objetivo
Portar o LineageOS 22.2 (Android 15, interface Android TV) para o TV box
"BTV B11" (SoC Amlogic S905X3), usando como base a árvore oficial do
HardKernel ODROID-C4 (`device/hardkernel/odroidc4`), que já roda no mesmo
chip em lineage-22.2. Árvore do Banana Pi M5 é referência secundária.

Por que não Lineage 24: o S905X3 parou no 22.2 dentro do próprio projeto
Lineage; os ramos 23.2/24 exigem kernel mais novo que 4.4/4.9 (fica para
uma Fase 2).

**Definição de pronto (Fase 1):** boot autônomo pela memória interna, com
HDMI, Ethernet, Wi-Fi e controle remoto funcionando, vídeo 1080p fluido,
sem nenhum software da BTV na imagem.

## Regra crítica — NUNCA VIOLAR
Nunca incluir apps, serviços, certificados ou scripts da BTV na árvore —
somente blobs de hardware estritamente necessários (Wi-Fi, Bluetooth,
decodificador de vídeo, IR).

## Roteiro (documento fonte na raiz do projeto: "Port do LineageOS 22.2
para o BTV B11 — Roteiro da Fase 1.pdf")
- **Etapa 0 — Diagnóstico go/no-go** ✅ CONCLUÍDA — ver hardware confirmado abaixo.
- **Etapa 1 — Backup da eMMC** ✅ CONCLUÍDA (2026-12-09, 100% via USB, **sem
  solda e sem UART**). Descoberta-chave: `Stage: 0.16` não é BootROM/MaskROM
  (`Stage: 0.0`), e sim **TPL — o U-Boot original da placa já rodando com a DDR3
  inicializada** em modo USB Burning (`update 1000`). Usando `REQ_BULKCMD`
  (`0x34`) + `upload store`/`upload mem` + `REQ_READ_MEDIA` (`0x33`) pelo script
  somente-leitura `tools/b11_dump.py` (~13–14 MB/s), todas as partições críticas
  de firmware e sistema (~2,1 GiB), os primeiros 36 MiB brutos da eMMC, o DTB
  de fábrica e o ambiente do U-Boot foram salvos e verificados por SHA-256 em
  `dumps/`. Ver seção **"Etapa 1 em detalhe"** abaixo.
- **Etapa 2 — Validar ambiente de build** ✅ CONCLUÍDA (2026-12-09/10) —
  `brunch b11` compilou 100% na VM GCP (`BUILD_EXIT=0`, 2h10min, `VINTF: COMPATIBLE`),
  todos os 11 artefatos baixados e verificados em `releases/lineage-22.2-20261209-b11/`
  e VM parada (`TERMINATED`). Histórico anterior da migração para VM no GCP — build local (`/home/flavio/android/lineage`) ficou
  instável (RAM insuficiente, 13GB físicos vs 16GB recomendados; depois
  um reboot de kernel matou a sessão). `repo sync` local concluiu uma vez
  (1141 projetos, ~172GB) mas o build (`brunch odroidc4`) nunca saiu da
  fase `soong_build`/"Running globs..." lá.

  **Build migrada pra VM no Google Cloud (2026-12-09):** projeto GCP
  **"Lineage for B11"** (ID real `lineage-for-b11-39907`). VM
  `lineage-build-b11`, zona `us-central1-a`, tipo `n2-standard-16` (16
  vCPUs, 64GB RAM), modo **Spot**, disco SSD 400GB (expande sozinho via
  cloud-init). Acesso: `gcloud compute ssh lineage-build-b11
  --project=lineage-for-b11-39907 --zone=us-central1-a`. `repo sync`
  concluído com sucesso lá (165GB) dentro de `screen -dmS`. Vendor blobs
  clonados manualmente (mesmos dois abaixo). Build (`brunch odroidc4`)
  chegou a rodar de verdade (15% em ~27min, 19GB RAM usada de 62GB,
  **zero swap**) antes de ser pausado propositalmente por economia —
  **a VM está PARADA agora** (`gcloud compute instances stop
  lineage-build-b11 --project=lineage-for-b11-39907 --zone=us-central1-a`)
  pra não cobrar à toa; o disco persiste, o `out/` incremental do ninja
  também, então religar e rodar o mesmo comando de build retoma de onde
  parou (~15%), não do zero. Pra religar: `gcloud compute instances
  start lineage-build-b11 --project=lineage-for-b11-39907
  --zone=us-central1-a`, depois reconectar via ssh e rodar de novo o
  `screen -dmS lineage-build bash -c "(source build/envsetup.sh &&
  breakfast odroidc4 && brunch odroidc4; echo BUILD_EXIT=\$?) >
  ~/lineage/build.log 2>&1"` dentro de `~/lineage`. **Importante: a VM
  cobra por hora ligada (Spot ~R$1-2/h) — sempre parar quando não
  estiver compilando.**

  **Vendor blobs faltantes (não vêm no manifesto, precisam clone manual,
  tanto local quanto na VM):** o manifesto do lineage-22.2 não inclui
  `vendor/*` para este device — clonar manualmente do mirror TheMuppets
  (branch `lineage-22.2`):
  ```
  git clone -b lineage-22.2 --depth=1 https://github.com/TheMuppets/proprietary_vendor_hardkernel_odroidc4 vendor/hardkernel/odroidc4
  git clone -b lineage-22.2 --depth=1 https://github.com/TheMuppets/proprietary_vendor_amlogic_g12-common vendor/amlogic/g12-common
  ```
  Descoberto consultando `https://github.com/TheMuppets/manifests/blob/lineage-22.2/muppets.xml`.
  Pode haver mais dependências de vendor que só aparecem no build real —
  se falhar de novo com "does not exist" apontando pra outro
  `vendor/...`, procurar o path no mesmo `muppets.xml` e clonar igual.

  **Pegadinha já resolvida:** se `breakfast`/`brunch` falhar com "Cannot
  locate config makefile for product lineage_odroidc4" mesmo com o
  device tree presente, é cache velho do `out/` — rodar `rm -rf out` e
  tentar de novo resolve.
- **Etapa 3 — Criar device/btv/b11** ✅ PREPARADA LOCALMENTE (2026-12-09, R$ 0 GCP) —
  árvore limpa versionada em Git em `device/btv/b11/` + `vendor/btv/b11/`
  (com nosso `radio/bootloader.img` validado em RAM + `radio/misc.img` +
  keymaps IR e `bt_vendor.conf` estritamente de hardware, zero software BTV).
- **Etapa 4 — Kernel/DTB** ✅ PREPARADA LOCALMENTE (2026-12-09, R$ 0 GCP) —
  `kernel-patches/b11_overrides.dtsi` (sobre `sm1_s905x3_ac213.dts` com 2 GB RAM,
  Ethernet `internal_phy=1`, Wi-Fi SDIO `GPIOX_6`/`GPIOX_7`, BT UART `/dev/ttyS1`
  `GPIOX_17`/`GPIOX_19`, `gpioleds`, e todos os 107 códigos dos 3 mapas IR
  extraídos de `dumps/stock_b11.dtb`) + script idempotente
  `tools/apply_b11_to_lineage.sh` pronto para aplicar na VM do GCP ou local.
- **Etapa 5 — Compilar e gravar** 🔄 COMPILAÇÃO CONCLUÍDA (`brunch b11` OK;
  `releases/lineage-22.2-20261209-b11/lineage-22.2-20261209-UNOFFICIAL-b11.zip` +
  `aml_install_package.img` prontos e verificados) — aguardando aprovação de
  alto impacto do usuário para gravar na eMMC do B11.
- **Etapa 6 — Checklist de hardware**, em ordem de dependência: HDMI →
  Ethernet → IR → Wi-Fi → Bluetooth → vídeo por hardware → áudio
  HDMI/passthrough → HDMI-CEC → SELinux enforcing → suspender/LED.

**Critérios de parada:** falha no go/no-go da Etapa 0 (não ocorreu); build
de referência do C4 não fecha após 1 semana; aparelho não chega à tela
inicial após 4 fins de semana.

## Etapa 1 em detalhe (CONCLUÍDA — sem solda / sem UART)

**Descoberta técnica central (2026-12-09):**
- Ao segurar o botão **UPDATE** (`GPIOAO_3`) durante o power-on com o cabo na
  **porta USB 2.0** (porta OTG; a USB 3.0 não responde ao `update 1000` e cai
  no `recovery_from_flash`), a placa **não** entra em MaskROM/BootROM (`Stage 0.0`),
  e sim executa o **próprio BL2 + U-Boot de fábrica (TPL, `Stage 0.16`)**,
  com a DDR3 SKhynix já inicializada e o protocolo Amlogic Optimus/WorldCup
  ativo em `1b8e:c003` (`bcdDevice 0.07`, Self Powered).
- Os testes anteriores com `boot-g12.py` falhavam por dois motivos: (1)
  `boot-g12.py` é exclusivo para `Stage 0.0` (IPL/BootROM) e sobrescrevia
  `0xfffa0000` derrubando o U-Boot TPL; (2) 11 dos 14 binários baixados de
  `ophub/u-boot/amlogic/overload/` eram BL33 puros (`u-boot.ext`, sem `@AML`/BL2).
  Esses binários inválidos foram removidos e `tools/pyamlboot/files/sei610/u-boot.bin`
  foi restaurado.

**Backup realizado via `tools/b11_dump.py` (somente-leitura, ~13–14 MB/s):**
- Todos os 20 arquivos em `dumps/` validados com `sha256sum -c dumps/SHA256SUMS.txt`:
  - `dumps/uboot_env.txt` (7.714 bytes) — ambiente completo do U-Boot.
  - `dumps/stock_b11.dtb` (87.478 bytes) e `dumps/stock_b11.dts` — Device Tree
    de fábrica descompilado.
  - `dumps/raw_first_36mb.bin` (36 MiB) + `dumps/stock_u-boot_from_emmc.bin` —
    MBR, bootloader original (`@AML` no setor 1 + 16 bytes, com treino exato da DDR3).
  - `dumps/partitions/*.img` — 17 partições individuais: `bootloader` (4M),
    `env` (8M), `logo` (8M), `recovery` (24M), `misc` (8M), `dtbo` (8M),
    `cri_data` (8M), `rsv` (16M), `metadata` (16M), `vbmeta` (2M), `param` (16M),
    `boot` (16M), `tee` (32M), `vendor` (384M), `odm` (64M), `system` (1280M),
    `product` (128M). (`reserved` tem sub-região `unifykey` protegida contra
    leitura direta pelo U-Boot; `cache` e `data` foram omitidas por opção de
    velocidade, mas `tools/b11_dump.py --mode full-emmc` existe caso queira dump
    bruto total de 15.032 MiB).
- **Backup FULL bit-a-bit da eMMC concluído e verificado (2026-12-09):**
  salvo em `dumps/full_backup/` e validado via `tools/b11_restore.py --full-dir dumps/full_backup`
  (`SHA256SUMS.txt` 100% OK): `emmc_boot0.bin` (4 MiB), `emmc_boot1.bin` (4 MiB),
  `emmc_user_full.bin` (**15.032 MiB / 15.762.194.432 bytes**, todos os 30.785.536
  setores sem pular nada, incluindo área `reserved`/`unifykeys` via `store disprotect key`),
  `uboot_env.txt` e `stock_b11.dtb`. Restauração completa via `tools/b11_restore.py`.
- **Decisão do usuário:** **não soldar nada na placa do box** (UART descartada;
  temos `bulkcmd` + `fastboot` nativo no U-Boot + `ramoops` + ADB).

## U-Boot LineageOS 22.2 para B11 (VALIDADO AO VIVO EM RAM — R$ 0 GCP)

**Prova concluída em 2026-12-09 (sem solda, sem UART, zero gravações na eMMC):**
- Extraídos todos os blobs de boot originais do próprio B11 a partir de
  `dumps/partitions/bootloader.img` para `fip-b11/` (`bl2.bin`, `acs.bin`,
  `bl30.bin`, `bl301.bin`, `bl31.img`, todos os 9 `*.fw` de DDR, `soc-var.sh`,
  `aml_encrypt_g12a`), seguindo exatamente o método oficial do LineageOS
  (`hardware/amlogic/u-boot_build` commit `9ea51e3` do `x96x9`).
- **Round-trip verificado byte a byte:** reconstruir o FIP com `fip-b11/`
  reproduz os `727.408` bytes pré-BL33 (`0x00000..0xb1970`) do `bootloader.img`
  de fábrica com **zero diferenças** além dos dois nonces aleatórios de 16 bytes
  e do tamanho/SHA do BL33. Confirmado também que o BL33 de fábrica não tem
  criptografia nem assinatura RSA (`sig_type = 0`, apenas SHA-256 + `LZ4C`).
- Criado o board `sm1_b11_v1` em `u-boot-b11/` (derivado de `g12a_u212_v1`,
  ancestral exato do `sm1_ac213_2g`/`franklin` com `ETHERNET_INTERNAL_PHY` e
  `GPIOAO_3` de upgrade key, acrescido dos ajustes devkit oficiais do LineageOS
  22.2: `AVBMODE=avb2`, `lock=10100000`, `CONFIG_DEVICE_PRODUCT="b11"`,
  `reboot_mode=bootloader` → `fastboot`, `CONFIG_AML_DOLBY` desabilitado).
- Compilado localmente com toolchains Linaro 4.8 em `toolchains/` (`u-boot-b11/build/u-boot.bin`)
  e empacotado o FIP de produção em `out_uboot/bootloader_b11_lineage.img`
  (`1.359.728` bytes, + `.sd.bin`, `.usb.bl2`, `.usb.tpl`).
- **Validação ao vivo na placa (somente RAM, zero escrita na eMMC):** feito
  chainload do `out_uboot/u-boot-b11-ramtest.bin` em `0x01000000` via USB
  (`download mem` + `dcache flush; go 0x01000000`). O B11 reenumerou como
  `18d1:0d02` (Android Fastboot) e respondeu com sucesso a `fastboot getvar all`:
  `product: b11`, `version-bootloader: 01.01.261209.200012`, lendo todas as
  partições reais da eMMC (`boot`, `system`, `vendor`, `odm`, `data`).

## Hardware confirmado (Etapas 0 e 1)
- Etiqueta física: "Product Name: OTT BOX, Model B11, CPU AMLOGIC S905X3".
- Placa: `X3BL46_V1.0` (2019.12.16), design de referência **`sm1_ac213_2g`**
  (Amlogic SM1 AC213, 2 GB DDR3 SKhynix `H5TQ4G63AFR`).
- Fingerprint Android: `Amlogic/franklin/franklin:9/PPR1.180610.011.20200115:user/test-keys`,
  Android 9 (API 28, ABI 32-bit `armeabi-v7a`), kernel 4.9.113, Cortex-A55 quad-core @1908MHz.
- eMMC: **16 GB** (`15032 MiB` / ~14,68 GiB, 8-bit HS200), 17 partições
  (`logo`, `recovery`, `misc`, `dtbo`, `cri_data`, `rsv`, `metadata`, `vbmeta`,
  `param`, `boot`, `tee`, `vendor`, `odm`, `system`, `product`, `cache`, `data`).
- Boot / Segurança: `avb2=0` (sem Android Verified Boot), `EnableSelinux=permissive`,
  **`fastboot` nativo no U-Boot**, suporte a `aml_autoscript` via SD/USB, e
  **ADB via rede habilitado na porta TCP `5188`** (`service.adb.tcp.port=5188`
  em `vendor/build.prop` — útil para inspecionar SDIO ID / `lsmod` do chip Wi-Fi/BT).
- Ethernet: `dwmac@ff3f0000` com **PHY interno** (`internal_phy = 1`, 100 Mbps).
- Wi-Fi / BT: SDIO 4-bit UHS SDR104 (`power_on_pin` + `interrupt_pin` mapeados
  no DTS), BT via UART `/dev/ttyS1` (`gpio_reset` + `gpio_hostwake` no DTS).
  `vendor/lib/modules` contém múltiplos drivers (multi-wifi Amlogic); confirmar
  o chip exato via `adb connect <IP>:5188` (`/sys/bus/sdio/devices/`).
- IR e HDMI-CEC: suportados nativamente; 3 mapas IR (`0xfb04`, `0x4040`, `0xbd02`)
  e `vendor/etc/remote.tab*` já extraídos; LED `sys_led` mapeado no DTS.
- Dois orifícios físicos: **RESET** (função desconhecida) e **UPDATE** (`GPIOAO_3`:
  entra em U-Boot TPL USB Burning Mode `Stage 0.16` na porta USB 2.0 ao segurar
  durante o power-on).

## Ambiente de trabalho
- Máquina: Ubuntu 26.04, hostname guilherme-Nitro-AN515-43.
- **Pasta do projeto (código, scripts, docs):** `/home/flavio/Documentos/projetos/B11`
  (este arquivo e o PDF do roteiro ficam aqui). Tudo que é código/script
  nosso (não ferramenta de terceiros) deve ser organizado dentro dela,
  ex: `tools/pyamlboot` (clone com patches aplicados, ver Etapa 1).
- **Árvore de build (AOSP/Lineage, só ferramenta, fora da pasta do
  projeto):** `/home/flavio/android/lineage`. Em 2026-12-08 o `/home`
  inteiro foi migrado do disco de sistema (nvme) para um disco dedicado
  (`/dev/sda1`, ~916GB ext4, montado em `/home` via fstab — era NTFS
  antes, reformatado). O caminho antigo
  `/run/media/flavio/User/android/lineage` não existe mais; o `repo init`
  precisa ser refeito do zero neste local.
- `ccache` habilitado (`USE_CCACHE=1`, 50GB) via `~/.bashrc`.
- pyamlboot clonado em `tools/pyamlboot` (dentro da pasta do projeto,
  persiste entre reboots/sessões), com os dois patches de correção já
  aplicados em `boot-g12.py` e `pyamlboot/pyamlboot.py` (ver Etapa 1).
  venv recriado em `tools/pyamlboot/venv`.
- udev rule em `/etc/udev/rules.d/99-amlogic.rules` (acesso sem sudo ao
  dispositivo `1b8e:c003`) — sobrevive a reboots, está no disco de sistema.
- Adaptador USB-serial (UART, CP2102) chegou, ver detalhes na seção
  "Etapa 1 em detalhe" acima.
- **GCP:** `gcloud` CLI instalado, autenticado como `souzaf@gmail.com`.
  Projeto "Lineage for B11" (`lineage-for-b11-39907`), faturamento
  vinculado à "Minha conta de faturamento". VM `lineage-build-b11` em
  `us-central1-a` — ver detalhes e comandos na Etapa 2 acima. **Sempre
  conferir/parar a VM ao final de uma sessão de trabalho**, pra não
  gerar custo desnecessário.
- Pastas sugeridas pelo roteiro: `~/dump_b11/`, `~/logs/`,
  `device/btv/b11` versionado em Git (um commit por ajuste).

## Como ajudar neste projeto
Situar qualquer pedido dentro da etapa correspondente do roteiro, checar
se os pré-requisitos/critérios de go-no-go daquela etapa já foram
cumpridos, e nunca sugerir incluir código/blobs da BTV.
