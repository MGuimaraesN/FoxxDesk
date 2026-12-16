# FoxxDesk 1.5.5 e SignPath Foundation

**Situação em 14 de dezembro de 2026. Candidatura bloqueada.** O projeto tem código e distribuições públicas para inspeção. Os principais bloqueadores são a elegibilidade do fork e de componentes Windows, o controle sobre transmissões a destinos padrão, a publicação do site e os controles de revisão e aprovação.

A avaliação usa os [termos da SignPath Foundation](https://signpath.org/terms), o [formulário](https://signpath.org/apply.html), a [documentação geral](https://docs.signpath.io/), a [integração GitHub](https://docs.signpath.io/trusted-build-systems/github) e a [verificação de origem](https://docs.signpath.io/origin-verification/). A Fundação decide a candidatura.

| Requisito | Situação inicial | Evidência e trabalho realizado | Resultado |
| --- | --- | --- | --- |
| Licença OSI e transparência do cliente | ATENDE | AGPL-3.0, fonte pública e atribuições. A cobertura de terceiros aparece nas linhas seguintes. [Licença](../../LICENCE) · [Autores](../../AUTHORS.md) | ATENDE |
| Todos os componentes OSS, sem componentes proprietários ou dual licensing comercial | NÃO ATENDE | O EXE x86 depende de `sciter.dll` binário com EULA. Os pacotes Windows incluem componentes pré-compilados de display ou impressão conforme a variante. A licença de redistribuição e o reconhecimento de bibliotecas de sistema precisam ser demonstrados para cada candidato. [EULA do Sciter](https://github.com/c-smile/sciter-sdk/blob/f33df075d9eb2f8d252cb88f1b2c8096e56197ed/license.htm) · [Inventário inicial](INTEGRATION.md#escopo-windows) | NÃO ATENDE |
| Projeto mantido, já distribuído no formato solicitado | ATENDE | Pré-release pública com EXE e MSI e atividade atual de manutenção. A versão 1.5.5 segue em homologação. [Reputação](REPUTATION.md) | ATENDE |
| Reputação verificável para software executável | PENDENTE DE VERIFICAÇÃO | Evidência pública de releases, downloads, manutenção e testes coletada. A adoção registrada é inicial. [Métricas](REPUTATION.md) | PENDENTE DE VERIFICAÇÃO |
| Propriedade e funções de manutenção | PARCIAL | Mantenedor autenticado `MGuimaraesN` com permissão administrativa. Funções documentadas e CODEOWNERS incluído na branch de trabalho. Aceitação do arranjo de uma pessoa a confirmar. [Política de assinatura](../../CODE_SIGNING_POLICY.pt-BR.md) | PARCIAL |
| Upstream publica builds assinados e revisão deriva de linha assinada | PARCIAL | Tag RustDesk 1.5.5 resolvida para `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`. Os cinco pacotes Windows correspondentes passaram em assinatura e timestamp na inspeção local, com limitação de consulta a CRL. A amostra 1.5.4 também passou. Ver evidência abaixo. | ATENDE |
| Fork visível e revisão das alterações em relação ao upstream | NÃO ATENDE | A relação é atribuída no código e na documentação. A API do GitHub indica `fork=false`, sem parent. Foram registrados o delta com SHA explícito e os dois gitlinks. Confirmar se a Fundação aceita essa estrutura e quais evidências de revisão requer. [GitHub API](https://api.github.com/repos/MGuimaraesN/FoxxDesk) · [Manutenção](../MAINTAINING.md) | NÃO ATENDE |
| Formato verificável, dependências fixadas e Origin Verification | PARCIAL | CI e pin de fonte existem. Piloto do mesmo run em runners GitHub-hosted preparado. Trusted Build System, GitHub App, regras de repositório e validação da configuração XML dependem do tenant aprovado. [Integração](INTEGRATION.md) | PARCIAL |
| Regras de metadados, assinatura própria e preservação das assinaturas de terceiros | PARCIAL | `InternalName` ajustado nos recursos WinRes, com ProductName, CompanyName e copyright preservados. O XML do piloto limita a assinatura interna ao EXE próprio de cada MSI e aplica restrições de metadados. Falta homologar o pacote final, verificar o conteúdo interno e integrar as etapas dos EXEs e auxiliares. [Configuração MSI](artifact-msi.xml) | PARCIAL |
| Ausência de malware, software indesejado e funções de exploração ou evasão | PENDENTE DE VERIFICAÇÃO | O cliente documenta acesso autorizado e controles de sessão. A auditoria não certifica ausência de comportamentos indesejados nos binários. O aviso Amyuni informa possibilidade de página de publicidade. Validar o driver e instalador em VM descartável e apresentar evidência à Fundação. [Inventário de privacidade](PRIVACY_AUDIT.md) | PENDENTE DE VERIFICAÇÃO |
| Política de privacidade e transparência sobre destinatários | NÃO ATENDE | Política bilíngue e páginas criadas, com inventário de ID, API, telemetria, terceiros e site. Operador, retenção do serviço padrão, contato privado, tráfego do build final e vigência pública precisam ser confirmados. [Política de privacidade](../../PRIVACY.pt-BR.md) | PARCIAL |
| Exibição da política e opções de desativação durante a instalação | NÃO ATENDE | Avisos e links no EXE e MSI. O MSI permite adiar a partida e o atualizador upstream foi desativado. Ainda falta controlar de forma persistente o envio a destinos padrão após abertura, validar o tráfego e tornar a política pública. [Escopo de auditoria](PRIVACY_AUDIT.md) | PARCIAL |
| Avisos de alterações do sistema, instalação e desinstalação | PARCIAL | Documentação e avisos nos instaladores incluem serviço e regras de firewall. Repetir instalação limpa, atualização e desinstalação no EXE Sciter x86, EXEs Flutter e dois MSIs finais. A instalação validada de um MSI anterior permanece vinculada ao hash anterior. [Homologação por pacote](../ARTEFATOS-1.5.5.md) | PARCIAL |
| MFA, revisão de contribuições, branch protegida e aprovação humana por solicitação | NÃO ATENDE | API mostra branch padrão e de homologação desprotegidas, sem rulesets ou ambientes. A sessão retornou estado MFA indisponível. A política local exige MFA, revisão e aprovação humana. O mantenedor precisa configurar regras compatíveis com uma equipe de uma pessoa e confirmar o estado ao solicitar a avaliação. [Política de assinatura](../../CODE_SIGNING_POLICY.md) | PARCIAL |
| Página pública, “Code signing policy”, links e atribuição | NÃO ATENDE | Site bilíngue pronto para preview com páginas canônicas. Atribuição preparada para após aprovação. O DNS público retorna NXDOMAIN e o Pages não está disponível pelo endpoint consultado. [Publicação do site](../WEBSITE.md) | PARCIAL |
| Resposta a incidentes e cooperação com a Fundação | PARCIAL | GitHub tem reporte privado ativo. Políticas descrevem suspensão, revogação, coordenação e aviso a usuários. Revisar o procedimento no tenant antes de ativar. [Reporte privado](../../SECURITY.md) · [Procedimento de assinatura](../../CODE_SIGNING_POLICY.md#incident-response) | ATENDE |

## Origem do fork

- RustDesk 1.5.5, tag `1.5.5`, commit `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`. O upstream referencia `hbb_common` em `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`. O FoxxDesk fixa `0287ec44cb5be2771f418e095d796f1e55db4ce8` em `MGuimaraesN/hbb_common`. [Tag upstream](https://github.com/rustdesk/rustdesk/tree/1.5.5) · [Submódulo FoxxDesk](https://github.com/MGuimaraesN/hbb_common/tree/0287ec44cb5be2771f418e095d796f1e55db4ce8)
- O delta reproduzível toma como base FoxxDesk `8c2a43e5e207077f6221a6e3e3d26490344be45c`. A [configuração de identidade](../../foxxdesk.toml) fixa a revisão de referência e o script aceita o SHA completo de outra revisão revisada. O dry-run conferiu os 1.134 arquivos do ZIP e verificou o gitlink oficial. A aplicação foi validada tanto no ZIP quanto em um checkout Git com o submódulo upstream. O GitHub não apresentou metadados para determinar a branch exata que produziu os cinco arquivos assinados. A origem confirmada é a release oficial da tag. [Release oficial](https://github.com/rustdesk/rustdesk/releases/tag/1.5.5)
- A amostra EXE x64 da tag upstream 1.5.4 passou em Authenticode e timestamp. A amostra EXE x64 da tag 1.5.3 continha assinatura PURSLANE e timestamp Sectigo, mas o verificador local não resolveu o emissor da cadeia de code signing. [Upstream 1.5.4](https://github.com/rustdesk/rustdesk/releases/tag/1.5.4) · [Upstream 1.5.3](https://github.com/rustdesk/rustdesk/releases/tag/1.5.3)

| Arquivo publicado upstream 1.5.5 | SHA-256 cotejado com a API | Authenticode e timestamp |
| --- | --- | --- |
| `rustdesk-1.5.5-x86-sciter.exe` | `dca7952826f226cded9840240f47064acfa851dcfaadfb7d34db6cc46617b1d2` | APROVADO, Purslane |
| `rustdesk-1.5.5-x86_64.exe` | `24102101febd3cecd44a31b015c36221bb21bd5369a580435252b43353888cd9` | APROVADO, Purslane |
| `rustdesk-1.5.5-x86_64.msi` | `ce62a2b8a9071c295eb7a8661854005caeca502a27d99fee377ebc5e775efa8b` | APROVADO, Purslane |
| `rustdesk-1.5.5-aarch64.exe` | `3fd8478ef23f6f017ebdd96cb1f3914f63c3330b5ea608f0f8649b64f0568166` | APROVADO, Purslane |
| `rustdesk-1.5.5-aarch64.msi` | `4c1484e1903835b13b853a111e0ac7d7a60965d2f5a658c5115d8270f18017c8` | APROVADO, Purslane |

O Linux validou assinatura e timestamp com `osslsigncode`. A consulta de CRL da autoridade de timestamp falhou por resolução DNS. Nenhum desses resultados pertence a um binário FoxxDesk.

## Artefatos Windows já publicados

A pré-release [FoxxDesk 1.5.4](https://github.com/MGuimaraesN/FoxxDesk/releases/tag/foxxdesk-1.5.4) possui o formato já distribuído exigido na análise de elegibilidade. Os cinco hashes baixados corresponderam à API. O `osslsigncode` não encontrou assinatura em nenhum dos cinco arquivos. O histórico da tag contém a árvore do hbb_common, porém o vínculo com o commit exato de build de cada arquivo publicado ainda precisa ser comprovado.

| Arquivo | Arquitetura | Integridade | Assinatura pública |
| --- | --- | --- | --- |
| `foxxdesk-1.5.4-x86-sciter.exe` | x86 | APROVADO | REPROVADO, sem assinatura |
| `foxxdesk-1.5.4-x86_64.exe` | x86-64 | APROVADO | REPROVADO, sem assinatura |
| `foxxdesk-1.5.4-x86_64.msi` | x86-64 | APROVADO | REPROVADO, sem assinatura |
| `foxxdesk-1.5.4-aarch64.exe` | ARM64 | APROVADO | REPROVADO, sem assinatura |
| `foxxdesk-1.5.4-aarch64.msi` | ARM64 | APROVADO | REPROVADO, sem assinatura |

Os dois MSIs históricos ainda declaram Purslane em Manufacturer. O código 1.5.5 configura MGN Systems como fabricante. A verificação dessa configuração deve usar os novos MSIs.

## Candidatos Windows 1.5.5 inspecionados

Os quatro pacotes Flutter abaixo vieram da [execução 49303538157](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157) no commit `4e652e8608d74c90bbbc75678e0334241b0ce7f7`. A inspeção confirmou `ProductName=FoxxDesk`, `CompanyName=MGN Systems` nos dois EXEs e `Manufacturer=MGN Systems` nos dois MSIs. A revisão numérica extra do MSI varia por empacotamento. Esses arquivos antecedem as mudanças desta preparação.

| Arquitetura | Formato | Versão | Compilação | Instalação | Inicialização | Rebrand estático | Assinatura | Funcional | Final |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| x86 | EXE Sciter | 1.5.5 prevista | REPROVADO, empacotamento | PENDENTE | PENDENTE | PENDENTE | PENDENTE | PENDENTE | REPROVADO |
| x86-64 | EXE Flutter | 1.5.5 | APROVADO | PENDENTE | PENDENTE | APROVADO | PENDENTE | PENDENTE | PENDENTE |
| x86-64 | MSI Flutter | 1.5.5.29954331 | APROVADO | PENDENTE | PENDENTE | APROVADO | PENDENTE | PENDENTE | PENDENTE |
| ARM64 | EXE Flutter | 1.5.5 | APROVADO | PENDENTE | PENDENTE | APROVADO | PENDENTE | PENDENTE | PENDENTE |
| ARM64 | MSI Flutter | 1.5.5.29954335 | APROVADO | PENDENTE | PENDENTE | APROVADO | PENDENTE | PENDENTE | PENDENTE |

| Arquivo baixado | SHA-256 observado |
| --- | --- |
| `foxxdesk-1.5.5-x86_64.exe` | `b0ec7024e23dc9943706b9aa7beaecfcdb0cf19875746f9ec7b9b565859df185` |
| `foxxdesk-1.5.5-x86_64.msi` | `09759d121fd0648a6de65b8466f5ea11862c64bdbb060056587aed152add2a34` |
| `foxxdesk-1.5.5-aarch64.exe` | `c7209fe9af9fcaa7d7ead77c78c7271a9637ea8bc2559943e1ae865363f796c3` |
| `foxxdesk-1.5.5-aarch64.msi` | `f40cb7bb304922a25cebdd23eb65379b7b359a1e4e2f88eba3d8c5263028e715` |

## Homologação e falhas de CI

| Execução e job | Causa observada | Situação |
| --- | --- | --- |
| [Windows Sciter x86](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157/job/151701998519) | Compilação Rust em 17 min 40 s. O ZIP Amyuni correspondeu ao SHA-256 esperado. `tar.exe` tratou o arquivo como tar e falhou. | Alterado para o extrator ZIP da biblioteca padrão do Python. A extração do arquivo verificado passou localmente. Rebuild Windows pendente. |
| [AppImage x86-64](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157/job/151742406689) | O AppImage foi produzido. O runner recebeu erro de permissão ao mover o artefato gerado pelo builder elevado. | Alterados a renomeação e o dono do arquivo na saída. Rebuild pendente. |
| [AppImage ARM64](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157/job/151742406803) | Mesma falha de permissão, em job separado. | Rebuild ARM64 pendente. |
| [APK universal](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157/job/151726127810) | Maven Central retornou 429 na resolução do plugin Kotlin e seu BOM. | O fix já presente para repositórios Maven precisa de rebuild limpo para o universal. |
| [macOS Intel](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157/job/151706036110) | Homebrew falhou no download de recursos readline. | A tentativa antecede o limite de tempo ajustado na branch. Rebuild Intel continua pendente. |
| [Linux ARMv7 Sciter](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157/job/151702000055) | O run seguia aberto na consulta e o GitHub não retornou log completo do job ainda ativo. | Sem comparação de tempos ou causa final comprovada. |
| [Windows portátil x64](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49305240816/job/151707840050) | O smoke selecionou um pacote construído em revisão anterior e falhou na verificação de metadados. | Repetir com o novo EXE. A execução independente do MSI desse mesmo run está registrada na homologação anterior. |

O rascunho 1.5.5 existente tem zero ativos e usa identificação provisória. A tag final `foxxdesk-1.5.5` não existia na consulta. A matriz de distribuição e instalação por arquitetura continua em [ARTEFATOS-1.5.5.md](../ARTEFATOS-1.5.5.md). Nenhuma evidência de um commit anterior aprova um novo arquivo.

## Estado do repositório

- **Community Profile de 85%.** A API informa ausência de template de issues e de pull requests na branch padrão. Os templates já existem na branch de homologação. Conferir o índice depois da integração aprovada à main. [Community Profile](https://api.github.com/repos/MGuimaraesN/FoxxDesk/community/profile)
- **Segurança do GitHub.** Reporte privado, secret scanning e push protection ativos. O token padrão de Actions está em leitura, com aprovação de pull requests pelo token desativada. A API mostrou atualizações automáticas de segurança do Dependabot desabilitadas e CodeQL configurado para Actions, C/C++, Python e Rust, com análises na main. MFA, proteção de branches e tags, revisão de workflow e configuração SignPath seguem pendentes. [Política de segurança](../../SECURITY.md)
- **Website.** O campo Homepage no GitHub já tem o domínio correto. As páginas pública, privacidade, assinaturas, segurança, downloads e sobre têm versão equivalente em português. DNS e HTTPS públicos dependem da publicação. [Procedimento DNS e HTTPS](../WEBSITE.md)
- **Candidatura.** Campos, descrição em inglês e evidência em [APPLICATION.md](APPLICATION.md). O endereço de e-mail e a origem da descoberta dependem do mantenedor. O formulário e os termos aguardam sua revisão.
- **Codex for Open Source.** A governança, a documentação bilíngue, o histórico de manutenção e a auditoria oferecem material para uma candidatura. A distribuição 1.5.5 assinada, a disponibilidade pública do site, a revisão da plataforma de hospedagem e a atualização do Community Profile continuam pendentes.

### Triagem inicial de alertas

A consulta de 14 de dezembro de 2026 retornou 140 alertas abertos de code scanning (68 críticos, 50 altos, 22 médios) e 87 do Dependabot (2 críticos, 24 altos, 34 médios, 27 baixos). Esses totais pertencem ao repositório no GitHub. A análise da branch 1.5.5 requer uma execução sobre o commit a distribuir.

- Os 68 críticos do CodeQL na main correspondem a `rust/hard-coded-cryptographic-value`. A inspeção encontrou 66 em módulos de teste de hbb_common e os outros 2 em caminhos que passam strings vazias para sinalizar credenciais ausentes. A revisão dessa regra não confirmou credenciais privadas embutidas.
- Os dois críticos do Dependabot repetem o mesmo aviso sobre o crate Rust `zip` no Cargo.lock da main e em um backup histórico. O `Cargo.lock` da branch 1.5.5 não contém o crate e o backup não é rastreado nessa branch. O alerta na main continua aberto. [CVE-2026-115905](https://nvd.nist.gov/vuln/detail/CVE-2026-115905)
- O lockfile da 1.5.5 mantém `crossbeam-channel` em 0.5.15. A triagem de dependências transitivas e dos demais achados CodeQL segue pendente, incluindo alcance e remediação para o build final.

## Validação e superfície de regressão

| Área | Teste e resultado |
| --- | --- |
| CI | Actionlint passou com as opções usadas pelo repositório. |
| Documentação e política | Lychee encontrou 0 links internos quebrados. XML WiX e XML da allowlist SignPath passaram em análise estrutural. |
| Tooling | 40 testes Python passaram. Android source check validou 17 classes e a fronteira JNI `ffi.FFI`. A validação do fallback Maven verificou 6 arquivos. |
| Metadados de atualização | 12 testes passaram. Os 2 testes de scripts AppleScript exigem macOS e foram ignorados no Linux. |
| Rebrand | Dry-run na árvore FoxxDesk e no ZIP upstream extraído passou, associado ao commit fixado. |
| Website | Chromium carregou as 12 páginas em 390 e 1366 px, sem overflow da página. 17 URLs locais passaram e as duas tabelas de download conferem com os 22 ativos de plataforma na API. |
| Windows | Cinco artefatos upstream 1.5.5 e cinco FoxxDesk 1.5.4 inspecionados. A sintaxe PowerShell e a rejeição de conjunto incompleto e de certificado ausente passaram. Cadeia Windows para os novos artefatos e execução de assinatura no tenant aguardam configuração e rebuild. |

Foram alterados os pontos de configuração de CI em `.github/workflows`, o instalador MSI em `res/msi/Package` e os recursos PE em ambos os `Cargo.toml`. Os novos avisos utilizam as tabelas de idioma. O instalador nativo Flutter e o Sciter passaram a exibir o aviso e o link de privacidade. As telas Sobre abrem as páginas canônicas e a lista FoxxDesk de releases. O caminho automático de atualização em `src/common.rs` e `src/updater.rs` retorna sem consultar o canal upstream. O delta moderno de rebrand consulta o SHA registrado no manifesto. O site reutiliza a landing page e o CSS já existentes. Essas mudanças atingem as rotas de instalação, atualização, identidade, CI e publicação solicitadas.

Os drivers, gestos de consentimento, mecanismos de autenticação e endpoints de sessão permanecem na revisão existente. As suítes nativas completas, execução de instaladores novos e testes funcionais de cada plataforma exigem a nova compilação e ambientes compatíveis.

## Checklist de elegibilidade

- [x] Preservar AGPL-3.0, atribuições e fonte pública.
- [x] Verificar releases e amostras de assinatura no upstream.
- [x] Preparar as políticas bilíngues, páginas, formulário e documentação de proveniência.
- [x] Preparar o piloto SignPath e a verificação obrigatória de assinaturas para anexar Windows a um draft.
- [ ] Validar a aceitação do fork sem vínculo nativo e do mantenedor único com a Fundação.
- [ ] Comprovar as condições de licenciamento, redistribuição e comportamento dos componentes Sciter, Amyuni e impressão.
- [ ] Confirmar operador, retenção, canal privado e vigência da política. Validar o opt-out durante e após instalação.
- [ ] Publicar o site e confirmar os links sem autenticação, DNS e HTTPS.
- [ ] Confirmar MFA. Aprovar integração à main e configurar proteções de branch, tags e aprovações de ambientes.
- [ ] Configurar o tenant e a política de aprovação após a decisão da Fundação. Validar assinatura interna, timestamp, cadeia, MSI, EXEs e hashes do build final.
- [ ] Confirmar e-mail, canal de descoberta e origem exata. O mantenedor deve revisar os termos e enviar o formulário.
