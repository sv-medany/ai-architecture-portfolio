"""Automated guardrails for the structure described in the README."""
import ast
from pathlib import Path

import pytest

from sanad.shared.llm.ports import Embedder

SRC = Path(__file__).parents[1] / "src" / "sanad"
SERVICES = ("assistant", "campaigns", "personalization", "store")
INWARD = {"domain": {"domain"}, "services": {"domain", "services"}, "adapters": {"domain", "adapters"}}
VENDORS = {"confluent_kafka", "clickhouse_connect", "redis", "fastembed", "httpx", "qdrant_client", "fastapi", "sqlite3", "psycopg", "psycopg_pool"}


def imports(path):
    """Yields the full path of everything a file imports, such as ('sanad', 'shared', 'text')."""
    package = ("sanad", *path.relative_to(SRC).parts[:-1])
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (tuple(a.name.split(".")) for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = tuple((node.module or "").split("."))
            yield package[: len(package) - node.level + 1] + module if node.level else module


def test_services_do_not_know_each_other():
    for service in SERVICES:
        others = set(SERVICES) - {service}
        for path in (SRC / service).rglob("*.py"):
            assert not any(i[0] == "sanad" and i[1:2] and i[1] in others for i in imports(path)), path


def test_shared_core_knows_no_service():
    for path in (SRC / "shared").rglob("*.py"):
        assert not any(i[0] == "sanad" and i[1] in SERVICES for i in imports(path)), path


def test_layers_point_inward():
    for service in SERVICES:
        for layer, allowed in INWARD.items():
            for path in (SRC / service / layer).rglob("*.py"):
                assert all(i[2] in allowed for i in imports(path) if i[:2] == ("sanad", service)), path


def test_business_layers_name_no_vendor():
    for service in SERVICES:
        for layer in ("domain", "services"):
            for path in (SRC / service / layer).rglob("*.py"):
                assert not any(i[0] in VENDORS for i in imports(path)), path


def test_sql_lives_only_in_repositories():
    for path in SRC.rglob("*.py"):
        if any(i[0] in {"sqlite3", "psycopg", "psycopg_pool"} for i in imports(path)):
            assert "persistence" in path.parts, path


def test_routes_only_reach_use_cases_through_a_controller():
    for service in SERVICES:
        for path in (SRC / service / "api" / "routes").glob("*.py"):
            assert not any(i[2:3] == ("services",) for i in imports(path)), path


def test_docstrings_are_one_line():
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)):
                assert "\n" not in (ast.get_docstring(node) or ""), f"{path}: {getattr(node, 'name', 'module')}"


def is_private(name):
    return name.startswith("_") and not name.startswith("__")


def test_public_parts_come_first_and_private_parts_stay_inside():
    for path in SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for scope in [tree, *(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef))]:
            private = [is_private(n.name) for n in scope.body if isinstance(n, ast.FunctionDef | ast.ClassDef)]
            assert private == sorted(private), f"{path}: put private parts below public ones"
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and is_private(node.attr):
                assert isinstance(node.value, ast.Name) and node.value.id in ("self", "cls"), f"{path}:{node.lineno} uses a private part of something else"


def test_every_interface_is_an_abstract_class():
    for path in SRC.rglob("*.py"):
        assert ("typing", "Protocol") not in {(n.module, a.name) for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, ast.ImportFrom) for a in n.names}, path


def test_an_embedder_must_implement_every_method():
    class Unfinished(Embedder):
        name = "unfinished"

    with pytest.raises(TypeError):
        Unfinished()
