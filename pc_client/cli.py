from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .repository import CredentialRepository, default_database_path
from .service import CredentialManager
from .transport import list_available_ports


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m pc_client",
        description="Utilitario simples para operar a placa ATmega32U4 e manter o espelho local.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=default_database_path(),
        help="Caminho do banco SQLite local. Padrao: %(default)s",
    )
    parser.add_argument(
        "--port",
        help="Porta serial do Arduino, por exemplo COM7.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        help="Tempo maximo de espera pela resposta serial, em segundos.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("ports", help="Lista as portas seriais disponiveis.")
    subparsers.add_parser("info", help="Consulta versao e limites informados pela placa.")
    subparsers.add_parser("backup", help="Baixa o dump logico da EEPROM sem alterar o espelho local.")
    subparsers.add_parser("sync", help="Baixa o dump da placa e substitui o espelho local.")
    subparsers.add_parser("list", help="Lista as credenciais do espelho local.")

    show_parser = subparsers.add_parser("show", help="Mostra uma credencial do espelho local.")
    show_parser.add_argument("id", type=int, help="ID da credencial.")

    create_parser = subparsers.add_parser("create", help="Cria uma credencial na placa.")
    create_parser.add_argument("--nome", required=True, help="Nome da credencial.")
    create_parser.add_argument("--usuario", required=True, help="Usuario.")
    create_parser.add_argument("--senha", required=True, help="Senha.")

    edit_parser = subparsers.add_parser("edit", help="Edita uma credencial existente.")
    edit_parser.add_argument("id", type=int, help="ID da credencial.")
    edit_parser.add_argument("--nome", help="Novo nome. Vazio ou ausente = nao alterar.")
    edit_parser.add_argument("--usuario", help="Novo usuario. Vazio ou ausente = nao alterar.")
    edit_parser.add_argument("--senha", help="Nova senha. Vazio ou ausente = nao alterar.")

    delete_parser = subparsers.add_parser("delete", help="Deleta uma credencial existente.")
    delete_parser.add_argument("id", type=int, help="ID da credencial.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return _run_command(args, parser)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def _run_command(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    if args.command == "ports":
        _print_json(
            [
                {
                    "device": port.device,
                    "description": port.description,
                    "hwid": port.hwid,
                }
                for port in list_available_ports()
            ]
        )
        return 0

    repository = CredentialRepository(args.db)

    if args.command == "list":
        _print_json([credential.to_dict() for credential in repository.list_credentials()])
        return 0

    if args.command == "show":
        credential = repository.get_credential(args.id)
        if credential is None:
            raise ValueError(f"Credential id {args.id} was not found in the local mirror.")
        _print_json(credential.to_dict())
        return 0

    if not args.port:
        parser.error("--port e obrigatoria para info, backup, sync, create, edit e delete.")

    with CredentialManager(
        port=args.port,
        database_path=args.db,
        timeout=args.timeout,
        repository=repository,
    ) as manager:
        if args.command == "info":
            _print_json(manager.get_info().to_dict())
            return 0

        if args.command == "backup":
            _print_json(manager.backup_credentials().to_dict())
            return 0

        if args.command == "sync":
            _print_json(manager.sync_from_device().to_dict())
            return 0

        if args.command == "create":
            credential = manager.create_credential(args.nome, args.usuario, args.senha)
            _print_json(credential.to_dict())
            return 0

        if args.command == "edit":
            if args.nome is None and args.usuario is None and args.senha is None:
                raise ValueError("Informe ao menos um campo para editar.")
            credential = manager.edit_credential(
                args.id,
                nome=args.nome,
                usuario=args.usuario,
                senha=args.senha,
            )
            _print_json(credential.to_dict())
            return 0

        if args.command == "delete":
            credential = manager.delete_credential(args.id)
            _print_json(
                {
                    "deleted_id": args.id,
                    "previous_local": None if credential is None else credential.to_dict(),
                }
            )
            return 0

    raise ValueError(f"Unsupported command: {args.command}")


def _print_json(payload: object) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=True))
