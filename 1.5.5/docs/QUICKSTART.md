# Quick start

1. Open [FoxxDesk releases](https://github.com/MGuimaraesN/FoxxDesk/releases) and expand **Assets**. Select your OS and CPU architecture. The published 1.5.4 packages are previews.
2. When the release includes `SHA256SUMS`, compare the download's SHA-256 with the exact filename entry. Use `sha256sum FILE` on Linux, `shasum -a 256 FILE` on macOS or `Get-FileHash -Algorithm SHA256 PATH` in PowerShell. Review any platform signature information in the release notes before running the package.
3. Install or open the package.
   - Windows. Run the portable executable or install the MSI.
   - macOS. Open the DMG and move FoxxDesk to Applications. On the device being controlled, grant Screen Recording for capture and Accessibility for input if macOS requests them.
   - Linux. Use your distribution's package manager. For a downloaded Debian package, run `sudo apt install ./foxxdesk-1.5.4-x86_64.deb` on an x86-64 Debian-based system. With an AppImage, give the file execute permission and run it.
   - Android. Open the APK after reviewing its origin. Controlling the Android device requires permission for screen capture and the app's Accessibility service.
4. Open FoxxDesk on both devices. Ask the person at the other end for the device ID, enter it on the connecting client and approve the session on the device being controlled according to its access settings.

For your own infrastructure, set up the [ID and relay server](SELF-HOSTING.md) before connecting. See [support](../SUPPORT.md) for connection and installation questions.

## Português (Brasil)

1. Abra as [releases do FoxxDesk](https://github.com/MGuimaraesN/FoxxDesk/releases), expanda **Assets** e escolha o pacote do seu sistema e processador. A versão pública 1.5.4 é uma pré-release.
2. Se a release incluir `SHA256SUMS`, verifique o hash do arquivo baixado. Use `sha256sum ARQUIVO` no Linux, `shasum -a 256 ARQUIVO` no macOS ou `Get-FileHash -Algorithm SHA256 CAMINHO` no PowerShell. Consulte as notas da versão para informações de assinatura.
3. Abra ou instale o pacote.
   - Windows. Execute o `.exe` portátil ou instale o `.msi`.
   - macOS. Abra o `.dmg` e mova o FoxxDesk para Aplicativos. No computador controlado, conceda gravação de tela e acessibilidade conforme solicitado pelo sistema.
   - Linux. Use o gerenciador da sua distribuição. Em um sistema Debian ou derivado x86-64, por exemplo, execute `sudo apt install ./foxxdesk-1.5.4-x86_64.deb`. Para um AppImage, dê permissão de execução ao arquivo antes de abri-lo.
   - Android. Abra o APK após verificar sua origem. Para controlar o dispositivo Android remotamente, autorize a captura de tela e o serviço de acessibilidade do aplicativo.
4. Abra o FoxxDesk nos dois dispositivos. Peça o ID à pessoa do outro lado, digite-o no cliente que inicia a conexão e siga as opções de autorização do dispositivo controlado.

Se você administra a infraestrutura, configure o [servidor próprio](SELF-HOSTING.md#português-brasil) antes do teste. Para dificuldades de instalação ou conexão, use o [suporte](../SUPPORT.md).
