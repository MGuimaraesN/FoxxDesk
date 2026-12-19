# Matriz de compatibilidade do FoxxDesk 1.5.5

A comparação entre RustDesk 1.5.4 e 1.5.5 manteve o gitlink de `hbb_common`, o conjunto de dependências Cargo e Flutter e as versões de toolchain dos workflows. O cliente e o empacotador Rust passaram para 1.5.5. Flutter usa 1.5.5+73. O APK universal usa versionCode 73, e o Flutter gera 1073 no ARMv7, 2073 no ARM64 e 4073 no x86-64. Ao atualizar, escolha o mesmo tipo de APK para manter a ordem do versionCode e o mesmo certificado de assinatura. O lockfile continua na versão 3, com `crossbeam-channel` 0.5.15.

| Alvo do CI | Arquitetura | Toolchain | Saída prevista |
| --- | --- | --- | --- |
| Windows Flutter | x86-64 | Windows 2022, Flutter 3.24.5, LLVM 15.0.6 e Rust do workflow | EXE portátil com opção de instalação e MSI |
| Windows Flutter | ARM64 | Windows ARM, Flutter 3.44.9 com Dart e engine ARM64, LLVM 15.0.6 | EXE portátil com opção de instalação e MSI |
| Windows Sciter | x86 | Windows 2022, Rust 1.75 e Sciter x86 fixado | EXE legado |
| macOS Flutter | Intel | Flutter 3.24.5 e Rust 1.81 | APP no DMG |
| macOS Flutter | Apple Silicon | Flutter 3.44.9 e Rust 1.81 | APP no DMG |
| Linux Flutter | x86-64 | Flutter 3.24.5, vcpkg fixado e imagem Ubuntu 18.04 | DEB, RPM, RPM SUSE, Arch, AppImage, Flatpak |
| Linux Flutter | ARM64 | Flutter eLinux 3.16.9 e vcpkg fixado | DEB, RPM, RPM SUSE, AppImage, Flatpak |
| Linux Flutter | RISC-V 64 | Runner Ubuntu 24.04, toolchain cruzada e Flutter 3.44.9 com engine RISC-V fixada | DEB |
| Linux Sciter | x86-64 | Rust 1.75, Sciter x64 e imagem Ubuntu 18.04 | DEB e Flatpak legados |
| Linux Sciter | ARMv7 | Rust 1.75, CMake 3.29.7, NASM 2.15.05-1 e vcpkg `6f29f12e`, imagem ARM fixada por digest em QEMU | DEB legado |
| Android | armeabi-v7a | Flutter 3.24.5, Java 17, NDK r28c e Cargo NDK 3.1.2 | APK ARM32 |
| Android | arm64-v8a | Flutter 3.24.5, Java 17, NDK r28c e Cargo NDK 3.1.2 | APK ARM64 |
| Android | x86_64 | Flutter 3.24.5, Java 17, NDK r28c e Cargo NDK 3.1.2 | APK x86-64 |
| Android | Universal | Mesmas versões e bibliotecas das três ABIs | APK com ARM32, ARM64 e x86-64 |
| iOS | ARM64 | Runner macOS, SDK do Xcode e toolchain do workflow | Biblioteca Rust estática e build do app sem assinatura. O workflow não publica IPA instalável |
| Web | Navegador | Runtime JavaScript separado | Job desabilitado na matriz atual, sem pacote oficial |

O vcpkg para os alvos regulares continua em `9e593bb18ea69cc5095e012465dcd675a822ed0d`. A revisão ARMv7 continua em `6f29f12e82a8293156836ad81cc9bf5af41fe836`. O ajuste no Windows usa os ZIPs oficiais dos mesmos SDKs Flutter e SHA-256 do manifesto oficial. O RISC-V usa a instalação de dependências Multi-Arch do upstream. No macOS Intel, o compilador vem do Xcode. Os pacotes Flatpak usam flatpak-builder 1.4 com o SDK 24.08.

O Sciter legado continua com Rust 1.75 onde o workflow o exige, inclusive a restrição histórica de ABI no ecossistema macOS ARM. A matriz atual do fork empacota macOS com Flutter. O Dockerfile do repositório descreve um ambiente de compilação, sem imagem oficial de usuário final incluída na release.

O Android usa Gradle 8.11.1 com o hash oficial da distribuição, Android Gradle Plugin 8.10.1, Kotlin 2.1.21, SDK 36 para compilação e target, e SDK mínimo 22. O wrapper aponta para o mesmo ZIP já usado na 1.5.4.
