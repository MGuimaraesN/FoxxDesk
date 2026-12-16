<p align="center">
  <img src="res/icon.png" width="128" height="128" alt="Logotipo do FoxxDesk">
</p>

<h1 align="center">FoxxDesk</h1>

<p align="center">Cliente open source de acesso e suporte remoto mantido pela MGN Systems.</p>

[English](README.md) · [Site oficial](https://desk.foxxs.site) · [Downloads](https://github.com/MGuimaraesN/FoxxDesk/releases) · [Instalação rápida](docs/QUICKSTART.md#português-brasil) · [Suporte](SUPPORT.md)

[Documentação](https://desk.foxxs.site/pt-br/docs/) · [Política de privacidade](PRIVACY.pt-BR.md) · [Termos de uso](TERMS.pt-BR.md) · [Política de assinatura de código](CODE_SIGNING_POLICY.pt-BR.md) · [Página de downloads](https://desk.foxxs.site/pt-br/download/)

[![Versão, incluindo pré-releases](https://img.shields.io/github/v/release/MGuimaraesN/FoxxDesk?include_prereleases&sort=date)](https://github.com/MGuimaraesN/FoxxDesk/releases)
[![Licença](https://img.shields.io/github/license/MGuimaraesN/FoxxDesk)](LICENCE)
[![Downloads de arquivos das releases](https://img.shields.io/github/downloads/MGuimaraesN/FoxxDesk/total)](https://github.com/MGuimaraesN/FoxxDesk/releases)
[![CI](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/ci.yml)
[![Builds por plataforma](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/foxxdesk-build.yml/badge.svg)](https://github.com/MGuimaraesN/FoxxDesk/actions/workflows/foxxdesk-build.yml)

O FoxxDesk é um cliente derivado do RustDesk para visualizar e controlar computadores aos quais você tem permissão de acesso. Suporta transferência de arquivos, compartilhamento de área de transferência e configuração de servidores de ID e relay. A disponibilidade depende do dispositivo, do sistema operacional e das permissões da sessão.

O fork acrescenta identidade e distribuição próprias, um workflow de build com seleção de plataformas e caches de desenvolvimento e ferramentas de recuperação do empacotamento Android. O protocolo, os recursos de sessão e a interface em português brasileiro vêm do RustDesk. Consulte a [base upstream e as mudanças do FoxxDesk](AUTHORS.md) e o [roadmap](ROADMAP.md).

## Baixar e instalar

O código da atualização 1.5.5 está em validação. A página de releases contém as pré-releases publicadas.

A [página de releases do FoxxDesk](https://github.com/MGuimaraesN/FoxxDesk/releases) lista as pré-releases disponíveis. Abra **Assets** na release e escolha o pacote para seu sistema e processador.

| Plataforma | Pacotes distribuídos na pré-release 1.5.4 |
| --- | --- |
| Windows | `.exe` portátil e instalador `.msi` para x86-64 e ARM64. Executável Sciter legado para x86. |
| macOS | `.dmg` para Apple silicon e Intel. Conceda as permissões de gravação de tela e acessibilidade conforme necessário. |
| Linux | `.deb`, `.rpm`, `.AppImage` e pacote Arch, quando listados. Confira sua distribuição e arquitetura. |
| Android | APK para ARM64, ARMv7 ou x86-64, ou o APK universal quando disponível na release. |

A árvore de código inclui um alvo de build iOS. O runtime Web depende de código cliente separado. Confira o [guia de compilação](docs/BUILDING.md) para o escopo dos dois alvos.

Use o [guia rápido em português](docs/QUICKSTART.md#português-brasil) para instalar, verificar o pacote e iniciar a primeira sessão.

## Captura de tela

![Configurações do FoxxDesk 1.5.5 no Linux](docs/screenshots/foxxdesk-1.5.5-linux-settings.png)

Tela de configurações do build de validação 1.5.5 Flutter para Linux x86-64.

![FoxxDesk 1.5.5 · Linux x86-64 Sciter](docs/screenshots/foxxdesk-1.5.5-linux-sciter.png)

Compilação local do FoxxDesk 1.5.5 com a interface legada Sciter no Linux x86-64.

## Usar seu próprio servidor

O FoxxDesk pode usar uma instalação própria do RustDesk Server OSS para localizar dispositivos e intermediar conexões. Configure o **Servidor de ID** e a **Chave** pública em **Configurações → Rede** dos dois clientes. Preencha o **Servidor de relay** se a sua instalação exigir. O [guia de servidor próprio](docs/SELF-HOSTING.md#português-brasil) descreve a instalação, a validação da chave e os testes de conexão.

## Compilar e contribuir

```sh
git clone --recurse-submodules https://github.com/MGuimaraesN/FoxxDesk.git
cd FoxxDesk
```

Confira as dependências nativas, versões e comandos de teste no [guia de compilação](docs/BUILDING.md). Comece pelo [guia de contribuição](CONTRIBUTING.md) ou veja as [tarefas para novos colaboradores](https://github.com/MGuimaraesN/FoxxDesk/labels/good%20first%20issue).

## Licença e créditos

O FoxxDesk é distribuído sob a [GNU Affero General Public License v3.0](LICENCE). O código do RustDesk e as contribuições originais mantêm seus direitos autorais e atribuições. Consulte [Autores e upstream](AUTHORS.md), [licenciamento e distribuição](docs/LICENSING.md) e [reporte privado de segurança](SECURITY.md).
