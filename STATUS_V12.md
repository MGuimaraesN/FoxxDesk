# FoxxDesk Rebrand V12 — camada atual

Este ZIP contém a camada V12 corrente solicitada pelo usuário.

**Importante:** o pacote não está sendo rotulado como `V12 FINAL — APROVADA`, porque a regressão final completa/roundtrip exigida anteriormente ainda não foi concluída. Ele é o script/camada V12 atual para uso e continuação dos testes.

## Comando principal

```bash
python3 scripts/foxxdesk_prepare.py --target . --apply --yes --sync-deps
```

## Política hbb_common

- RustDesk 1.4.9: `7e1c392c62d39c364127307cd408421dd5f8cfb0`
- política: `exact-version`
- `main`, `master` e `latest` não são fallback válidos.

## Master icon

`.foxxdesk/assets/icon.png`

## CI

A action `prepare-foxxdesk` deve permanecer read-only no CI; o build FoxxDesk é manual-only.
