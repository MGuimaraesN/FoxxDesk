#!/usr/bin/env python3
"""FoxxDesk V36.2 unified installer (rebrand + Smart CI Hotfix)."""
from __future__ import annotations
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

PENDING_SUBMODULE = "- `libs/hbb_common`: Submódulo com alterações locais: publique o commit em seu fork, configure a URL e atualize o gitlink antes do CI; alternativamente versione a revisão correta como código do projeto."
MARK = "# FoxxDesk Smart CI V35.2"


def only_gitlink_pending(report: str) -> bool:
    """Accept exactly the known publication task, never another rebrand error."""
    return (bool(re.search(r'^- Arquivos esperados não encontrados: `0`$', report, re.M))
            and bool(re.search(r'^- Pendências: `1`$', report, re.M))
            and report.partition('\n## Pendências\n')[2].strip() == PENDING_SUBMODULE)


def run(root: Path, script: str, *args: str) -> int:
    print(f'\n>>> {script}', flush=True)
    return subprocess.run([sys.executable, '-B', str(root / 'scripts' / script), *args], cwd=root).returncode


def install(root: Path, args: argparse.Namespace) -> int:
    pending = False
    if not args.ci_only:
        report = root / 'rebrand_report.md'
        opts = ['--target', str(root), '--apply', '--yes', '--apply-icon-assets']
        for key in ('server', 'relay', 'key', 'homepage', 'maintainer_email', 'icon_source'):
            value = getattr(args, key)
            if value is not None:
                opts.extend(['--' + key.replace('_', '-'), value])
        if args.homepage is None:
            opts.extend(['--homepage','https://desk.foxxs.site'])
        if args.dry_run:
            opts.append('--skip-hbb-common-download')
        # Remove a stale report from consideration without deleting the user's report.
        previous = report.stat().st_mtime_ns if report.exists() else None
        result = run(root, 'apply_foxxdesk_rebrand.py', *opts)
        if result:
            pending = (result == 1 and report.is_file()
                       and report.stat().st_mtime_ns != previous
                       and only_gitlink_pending(report.read_text(encoding='utf-8')))
            if not pending:
                print('Rebranding falhou: consulte rebrand_report.md. Smart CI não aplicado.', file=sys.stderr)
                return 1
            print('Rebranding aplicado; falta publicar o hbb_common no seu fork.', flush=True)
    result = run(root, 'enable_foxxdesk_smart_ci.py', '--target', str(root), '--apply')
    if result:
        print('Smart CI falhou. Consulte o erro acima e os backups; não publique.', file=sys.stderr)
        return 1
    if run(root, 'foxxdesk_v36_2.py', '--target', str(root), '--apply'):
        return 1
    print('Antes de publicar: git add -A -- flutter/android/app/src/main/kotlin .gitignore', flush=True)
    print('Valide: python3 scripts/foxxdesk_android_check.py --target . --require-tracked', flush=True)
    if pending:
        print('V36.2 aplicada. PENDÊNCIA MANUAL: publicar hbb_common e atualizar gitlink antes do CI.', flush=True)
        return 2
    print('V36.2 aplicada; revise o Git e o submódulo antes de publicar.', flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', default='.')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    parser.add_argument('--update', action='store_true', help='Atualização V36.2 pontual: UI e Gradle, sem rebrand completo.')
    parser.add_argument('--ci-only', action='store_true', help='Atualizar somente Smart CI em projeto já rebrandizado.')
    parser.add_argument('--yes', action='store_true')
    for opt in ('server', 'relay', 'key', 'homepage', 'maintainer-email', 'icon-source'):
        parser.add_argument('--' + opt)
    args = parser.parse_args()
    root = Path(args.target).expanduser().resolve()
    try:
        package = tomllib.loads((root/'Cargo.toml').read_text(encoding='utf-8'))['package']
        if package["version"] != "1.5.4":
            if args.update or args.ci_only:
                raise ValueError("Use the versioned rebrand from the FoxxDesk checkout")
            source = Path(__file__).resolve().with_name("apply_foxxdesk_rebrand.py")
            command = [sys.executable, "-B", str(source), "--target", str(root)]
            command.append("--apply" if args.apply else "--dry-run")
            for option in ("server", "relay", "key", "homepage", "maintainer_email", "icon_source"):
                if getattr(args, option) is not None:
                    command.extend(["--" + option.replace("_", "-"), getattr(args, option)])
            if args.yes:
                command.append("--yes")
            return subprocess.run(command, check=False).returncode
        if args.update:
            if any(getattr(args,k) is not None for k in ('server','relay','key','homepage','maintainer_email','icon_source')):
                raise ValueError('--update não altera configuração de servidor nem ícones')
            if args.ci_only or package.get('name') != 'foxxdesk':
                raise ValueError('--update exige FoxxDesk existente e não combina com --ci-only')
            if args.apply and not args.yes and input(f'Aplicar em {root}? Digite SIM: ').strip() != 'SIM':
                return 1
            if run(root, 'test_foxxdesk_v36_2.py'):
                return 1
            return run(root, 'foxxdesk_v36_2.py', '--target', str(root), '--apply' if args.apply else '--dry-run')
        workflow = (root/'.github/workflows/flutter-build.yml').read_text(encoding='utf-8')
        if package.get('version') != '1.5.4' or package.get('name') not in ('rustdesk', 'foxxdesk'):
            raise ValueError('Este pacote é específico para RustDesk/FoxxDesk 1.5.4.')
        if args.ci_only and package.get('name') != 'foxxdesk':
            raise ValueError('--ci-only requer rebranding já aplicado.')
        if not args.ci_only:
            if MARK in workflow:
                raise ValueError('Smart CI já instalado. Use --ci-only para atualizar sem reexecutar o rebrand.')
            if not all((root / p).is_file() for p in ('libs/hbb_common/Cargo.toml', 'libs/hbb_common/src/config.rs')):
                raise ValueError('Submódulo ausente. Execute git submodule update --init --recursive antes de continuar.')
            import PIL  # noqa: F401
        for file in ('install_foxxdesk.py', 'apply_foxxdesk_rebrand.py', 'enable_foxxdesk_smart_ci.py', 'test_foxxdesk_smart_ci.py', 'foxxdesk_ci_builder.py', 'foxxdesk_ci_hotfix.py', 'foxxdesk_android_check.py', 'test_foxxdesk_android.py'):
            if not (root/'scripts'/file).is_file():
                raise ValueError('Extraia o pacote completo na raiz do projeto: falta scripts/'+file)
        if args.ci_only and any(getattr(args,k) is not None for k in ('server','relay','key','homepage','maintainer_email','icon_source')):
            raise ValueError('Opções de rebranding não se aplicam a --ci-only.')
        if args.apply and not args.yes and input(f'Aplicar em {root}? Digite SIM: ').strip() != 'SIM':
            return 1
        # Unit tests run without writing bytecode to the original source tree.
        result = subprocess.run([sys.executable, '-B', str(root/'scripts/test_foxxdesk_smart_ci.py')], cwd=root).returncode
        if result:
            return result
        result = subprocess.run([sys.executable, '-B', str(root/'scripts/test_foxxdesk_android.py')], cwd=root).returncode
        if result:
            return result
        if run(root, 'test_foxxdesk_v36_2.py'):
            return 1
        if args.dry_run:
            with tempfile.TemporaryDirectory(prefix='foxxdesk-unified-') as tmp:
                staged = Path(tmp)/'project'
                shutil.copytree(root, staged, ignore=shutil.ignore_patterns('.git', '.rebrand_backup', '.icon_asset_backup', '__pycache__', 'target', 'node_modules', '.dart_tool'))
                result = install(staged, args)
                print('Simulação em cópia descartável concluída; fontes originais não alteradas.', flush=True)
                print('A simulação não verifica publicação do submódulo nem execução no GitHub Actions.', flush=True)
                return result
        return install(root, args)
    except (ValueError, OSError, ImportError, KeyError) as exc:
        print(f'ERRO: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
