# Política de privacidade do FoxxDesk

[English](PRIVACY.md) · [Versão no site](https://desk.foxxs.site/pt-br/privacy/)

Revisão preparada em 14 de dezembro de 2026 para o FoxxDesk 1.5.5. A MGN Systems registrará a data de vigência ao publicar a política.

## Dados de conexão

O servidor de ID vê o IP de origem e pode receber o ID FoxxDesk, o UUID ou identificador da máquina, a chave pública e o estado do protocolo. A negociação de sessão pode trocar IDs, IPs, portas e características da rede. O submódulo do FoxxDesk define `foxxdesk.mguimaraesn.dev` como padrão para ID e relay. O endereço público `rs-ny.rustdesk.com` pode ser usado quando não houver servidor de ID prioritário. O cliente pode contatar a infraestrutura ao iniciar, antes de abrir uma sessão.

Na conexão direta, os dispositivos trocam os dados. Na intermediada, o tráfego passa pelo relay selecionado. Conforme a plataforma e as permissões, a sessão pode transmitir tela, entradas de teclado e mouse, áudio, clipboard, arquivos, chat, impressão ou atividade de terminal. O outro participante pode guardar os dados recebidos. Revise as permissões e consulte a organização responsável pela sessão.

## Configuração, contas e armazenamento local

O operador pode escolher servidores de ID e relay compatíveis e sua chave pública pelo [guia self-hosted](docs/SELF-HOSTING.md#português-brasil). O MSI para Windows permite adiar a partida. Essa opção posterga a inicialização. Quando o FoxxDesk iniciar, as configurações de conexão serão aplicadas.

APIs gerenciadas podem receber dados de conta e dispositivo, versões do sistema e do app, hostname, usuário, CPU, memória e eventos de auditoria, como IDs, nomes e caminhos de arquivos. Implantações com upload habilitado podem enviar gravações à API configurada. Funções de conta podem usar um provedor de identidade escolhido ou a API pública do RustDesk. Credenciais e tokens são enviados ao serviço utilizado para o login.

O dispositivo pode armazenar configurações, histórico, IDs, chaves, estado de conta ou de credenciais salvas, logs e gravações. A retenção local depende de rotação, limpeza e backups. A desinstalação pode deixar dados de usuário no disco. Retire informações sensíveis dos logs antes de compartilhá-los. Operadores determinam o acesso e a retenção nos seus servidores. Ainda é preciso confirmar o responsável e a retenção no endpoint padrão do FoxxDesk.

## Atualizações, site e outros provedores

O atualizador desta revisão não faz consultas automáticas. Abrir downloads, ajuda ou documentação envia uma requisição ao destino escolhido. O site estático não inclui scripts de analytics nem código que configure cookies. Hospedagem e DNS podem tratar metadados de conexão segundo suas próprias políticas.

O código auditado do cliente não configura Firebase Analytics ou Crashlytics de forma ativa. A verificação dos pacotes finais e do tráfego inicial segue pendente. O aviso do componente opcional Amyuni de tela virtual em alguns pacotes Windows prevê a possibilidade de exibir publicidade. O comportamento e os destinos precisam ser verificados no FoxxDesk. [Aviso do componente Amyuni](https://github.com/rustdesk-org/rdev/releases/tag/usbmmidd_v2)

Consulte as políticas dos serviços utilizados. [RustDesk](https://rustdesk.com/privacy/) · [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement) · [Cloudflare](https://www.cloudflare.com/privacypolicy/)

## Direitos e contato

A MGN Systems mantém o software. Encaminhe pedidos sobre dados de servidores ao operador correspondente e pedidos sobre sessões gerenciadas à organização responsável. Os direitos aplicáveis podem incluir acesso, correção, eliminação, restrição, oposição ou portabilidade. O operador deve confirmar seu papel, base legal, transferências internacionais, retenção e contato privado. [LGPD](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) · [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/)

Use o [suporte](SUPPORT.md) para dúvidas sobre o projeto e o [reporte privado](SECURITY.md) para vulnerabilidades. O canal privado dedicado a solicitações de privacidade ainda precisa ser definido. Evite divulgar dados pessoais em canais públicos.

## Histórico

- 14 de dezembro de 2026. Política para o código em homologação da 1.5.5, incluindo conexão e ajuda do `hbb_common`. Consulte o [inventário técnico](docs/signpath/PRIVACY_AUDIT.md).
