# FoxxDesk V36 — Branding/UI hotfix for RustDesk 1.5.4

Esta versão atualiza o instalador/script de rebrand para corrigir pontos visuais que ainda apareciam como RustDesk/Purslane no app final.

## Ajustes incluídos

- `Sobre FoxxDesk` passa a aparecer corretamente nas telas traduzidas.
- `Desenvolvido por RustDesk` / `Powered by RustDesk` passa para `Desenvolvido por FoxxDesk` / `Powered by FoxxDesk`.
- `Purslane Tech Pte. Ltd.` passa para `MGN Systems` nas áreas visíveis.
- Links de website e links de rodapé passam a usar `https://mgnsystems.xyz`.
- O link de privacidade também passa a usar `https://mgnsystems.xyz` por padrão.
- O patch deixa de pular `src/lang/*`, permitindo rebrand dos valores visíveis sem alterar as chaves de tradução.

## Arquivo principal alterado

- `scripts/apply_foxxdesk_rebrand.py`

## Uso recomendado

Aplique esta versão por cima do seu projeto FoxxDesk baseado no RustDesk 1.5.4.

Exemplo:

```bash
python3 scripts/apply_foxxdesk_rebrand.py \
  --target /caminho/para/FoxxDesk \
  --apply --yes \
  --homepage https://mgnsystems.xyz
```

Se quiser, você ainda pode informar `--server`, `--relay` e `--key` normalmente.

## Observação

Este pacote corrige o rebrand/branding visual. Ele não garante, por si só, que todos os jobs do GitHub Actions irão compilar sem dependências externas, secrets, cache válido e toolchains corretos.
