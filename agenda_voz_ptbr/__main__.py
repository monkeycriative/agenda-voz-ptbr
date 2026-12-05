"""Command-line runner for the booking regression suite."""

import argparse
import asyncio
from dataclasses import asdict
from importlib import import_module
import json
from typing import Optional

from .contract import AgentFactory
from .reference import create_session
from .scenarios import run_suite


def import_factory(path: str) -> AgentFactory:
    module, delimiter, name = path.partition(":")
    if not delimiter or not module or not name:
        raise argparse.ArgumentTypeError("Use --agent módulo:função.")
    try:
        factory = getattr(import_module(module), name)
    except (ImportError, AttributeError) as error:
        raise argparse.ArgumentTypeError(f"Falha ao carregar {path!r}: {error}") from error
    if not callable(factory):
        raise argparse.ArgumentTypeError(f"{path!r} deve apontar para uma função.")
    return factory


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Testes de agendamento por voz em português brasileiro.")
    parser.add_argument("--agent", type=import_factory, default=create_session, metavar="MÓDULO:FUNÇÃO")
    parser.add_argument("--json", action="store_true", help="Emite os resultados em JSON.")
    args = parser.parse_args(argv)

    results = asyncio.run(run_suite(args.agent))
    if args.json:
        print(json.dumps([asdict(result) for result in results], ensure_ascii=False, indent=2))
    else:
        for result in results:
            status = "OK" if result.passed else "FALHOU"
            print(f"{status}  [{result.id}] {result.title}")
            if result.error:
                print(f"    {result.error}")
        print(f"\n{sum(result.passed for result in results)}/{len(results)} passaram.")
    return int(not all(result.passed for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
