# FoxxDesk V36.2 — correção pontual de interface e Android

Base: pacote V35.2.2, com correção visual V36 revisada. Compatível com RustDesk/FoxxDesk 1.5.4. Preserva as condições existentes de publicação, o Smart CI, servidor, relay, chave e JNI. O caminho de atualização pontual não reexecuta o rebranding nem sobrescreve o wrapper do CI. Não substitui arquivos de licença ou as chaves de tradução. A política de privacidade continua a apontar para o endereço existente; uma política própria deve ser revisada/publicada separadamente.

## Projeto existente

Extraia o ZIP na raiz excluindo o ícone se já personalizado:

```bash
unzip -o ~/Downloads/FoxxDesk-V36.2-Unificado.zip -d . -x res/icon.png
python3 scripts/install_foxxdesk.py --target . --update --dry-run
python3 scripts/install_foxxdesk.py --target . --update --apply --yes
```

O patch cria backups dos fontes alterados em `.rebrand_backup/`. Traduções mantêm a chave `powered_by_me` e `About RustDesk`; só os valores são alterados. Valores vazios continuam com o fallback de idioma; a tabela template permanece intacta. Os links de website e rodapé apontam para `https://mgnsystems.xyz`. O copyright de modificações MGN Systems preserva o campo de licença original.

## Fallback Maven local opcional, versionável

Falha confirmada no log: HTTP 429 de Maven Central durante `:gradle:compileGroovy` para `com.squareup:javawriter:2.5.0` e `org.ow2.asm:asm:9.1`. O pacote não contém os binários desses módulos: o ambiente de preparação não conseguiu acessar o Maven Central. Quando o seu computador conseguir acessar o repositório, execute:

```bash
python3 scripts/foxxdesk_maven_fallback.py seed
python3 scripts/foxxdesk_maven_fallback.py verify
```

O seed obtém POM/JAR das versões exatas e seus POMs pais, via HTTPS, verifica o checksum publicado (SHA-256 quando disponível, SHA-1 quando o SHA-256 não estiver publicado) e gera um manifesto SHA-256 local. Revise a origem, os arquivos e as licenças de redistribuição antes de versionar. Um checksum obtido do mesmo servidor não é uma assinatura independente. Não edite o manifesto para aceitar arquivos modificados. Se optar por armazenar o fallback no repositório:

```bash
git add -- vendor/maven-fallback/
```

O workflow tenta a compilação normal, com cache Gradle. Em caso de HTTP 429, repete até duas vezes (60 e 120 segundos); se o diretório local existir e passar na verificação, carrega o init script Gradle durante as tentativas, limitado às coordenadas do manifesto. O init script é removido ao terminar. Sem os binários versionados, continua com as tentativas e cache normal. Erros de código não são ignorados nem repetidos automaticamente. O fallback não cobre todas as dependências futuras nem garante sucesso quando outras dependências estiverem indisponíveis.

## Commit e publicação

```bash
git add -- src/lang flutter/lib/common.dart flutter/lib/desktop/pages/desktop_setting_page.dart flutter/lib/mobile/pages/settings_page.dart src/ui/index.tis .github/workflows/flutter-build.yml scripts README_FOXXDESK_V36_2.md
git diff --cached --check
git diff --cached --stat
git commit -m "fix: FoxxDesk V36.2 translations and Android Maven fallback"
git push origin HEAD
```

A restrição de publicação da versão anterior foi mantida; para release use full, smart_cache=false, publish_release=true. Para testar só Android use custom, targets=android, publish_release=false. O cache Gradle novo funciona em ambos os modos.

## Instalação nova

Inicialize o submódulo oficial exato, extraia o pacote, instale Pillow e execute `python3 scripts/install_foxxdesk.py --target . --apply --yes`. O instalador aplica rebranding, Smart CI, correções Android e a etapa V36.2; publique o submódulo personalizado no seu fork e revise o gitlink conforme README_FOXXDESK_V35_2.md. O site padrão para instalação nova é https://mgnsystems.xyz. As instruções antigas de uso do modo `--ci-only` continuam disponíveis, mas `--update` é preferido para o projeto existente.

## Validação local

20 testes Smart CI, 6 testes Android e 7 testes V36.2 aprovados. Aplicação pontual sobre fonte original 1.5.4: 54 entradas `powered_by_me` verificadas, 58 arquivos alterados, reaplicação sem alterações. Workflow Smart CI derivado do original: YAML válido, 18 jobs preservados, apenas os dois jobs Android modificados. As tentativas e o repositório local foram testados com dados simulados. Não houve build real de APK, resolução real pelo Gradle ou download dos binários Maven no ambiente de preparação.
