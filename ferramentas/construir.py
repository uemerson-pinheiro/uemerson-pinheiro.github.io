"""Gera a página inicial dos portfólios em docs/ (publicada em https://uemerson-pinheiro.github.io/).

Uso (na pasta portfolios/inicio):  python ferramentas/construir.py

Lê conteudo/inicio.yaml, converte as capas de assets/capas/ em WebP e monta docs/index.html.
Procura termos proibidos (genéricos + ferramentas/termos_proibidos.local.txt, fora do git) e aborta se achar.
"""
from __future__ import annotations

import re
import shutil
import sys
import unicodedata
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "docs"
TERMOS_GENERICOS = [r"\.gov\.br", r"senha\s*[:=]", r"password\s*[:=]",
                    r"\b(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b"]


def sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def verificar() -> None:
    padroes = [re.compile(t, re.I) for t in TERMOS_GENERICOS]
    local = Path(__file__).with_name("termos_proibidos.local.txt")
    if local.exists():
        padroes += [re.compile(re.escape(sem_acento(l.strip())), re.I)
                    for l in local.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    else:
        print(f"AVISO: {local.name} não encontrado; só os termos genéricos serão verificados.")
    achados = []
    for arq in RAIZ.rglob("*"):
        rel = arq.relative_to(RAIZ)
        if not arq.is_file() or ".git" in rel.parts or arq.name.endswith(".local.txt"):
            continue
        achados += [f"nome: {rel}" for p in padroes if p.search(sem_acento(str(rel)))]
        if arq.suffix.lower() in {".html", ".css", ".yaml", ".md", ".txt", ".py"}:
            alvo = sem_acento(arq.read_text(encoding="utf-8", errors="ignore"))
            achados += [f"{rel}: '{m.group(0)}'" for p in padroes for m in p.finditer(alvo)]
    if achados:
        print("TERMOS PROIBIDOS ENCONTRADOS:\n  - " + "\n  - ".join(achados))
        sys.exit(1)
    print("Busca por termos proibidos: limpa.")


def main() -> None:
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    (SAIDA / "capas").mkdir(parents=True)
    c = yaml.safe_load((RAIZ / "conteudo" / "inicio.yaml").read_text(encoding="utf-8"))
    for p in c["portfolios"]:
        with Image.open(RAIZ / "assets" / "capas" / p["capa"]) as im:
            im = im.convert("RGB")
            if im.width > 960:
                im = im.resize((960, round(im.height * 960 / im.width)), Image.LANCZOS)
            nome = Path(p["capa"]).stem + ".webp"
            im.save(SAIDA / "capas" / nome, "WEBP", quality=80, method=6)
            p["capa_webp"], (p["capa_l"], p["capa_a"]) = nome, im.size
    env = Environment(loader=FileSystemLoader(RAIZ / "modelo"), autoescape=select_autoescape(["html", "j2"]))
    (SAIDA / "index.html").write_text(env.get_template("index.html.j2").render(c=c), encoding="utf-8")
    shutil.copy2(RAIZ / "modelo" / "estilo.css", SAIDA / "estilo.css")
    (SAIDA / ".nojekyll").write_text("", encoding="utf-8")
    print("Página gerada em docs/.")
    verificar()


if __name__ == "__main__":
    main()
