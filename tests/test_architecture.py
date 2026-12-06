"""Teste de arquitetura (RNF-01): o domínio não importa frameworks.

Varre todos os arquivos .py de src/domain/ e falha se encontrar
import de fastapi, sqlalchemy ou pydantic.
"""

import ast
import pathlib

FORBIDDEN = {"fastapi", "sqlalchemy", "pydantic"}


def test_domain_has_no_framework_imports():
    domain_dir = pathlib.Path(__file__).resolve().parent.parent / "src" / "domain"
    violations = []
    for path in domain_dir.rglob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [(node.module or "").split(".")[0]]
            else:
                continue
            for name in names:
                if name in FORBIDDEN:
                    violations.append(f"{path.name}: import {name}")
    assert violations == [], f"Domínio importa frameworks: {violations}"


def test_application_does_not_import_infrastructure_or_interface():
    app_dir = pathlib.Path(__file__).resolve().parent.parent / "src" / "application"
    for path in app_dir.rglob("*.py"):
        text = path.read_text()
        assert "src.infrastructure" not in text, path.name
        assert "src.interface" not in text, path.name
        assert "import fastapi" not in text, path.name
        assert "import sqlalchemy" not in text, path.name
