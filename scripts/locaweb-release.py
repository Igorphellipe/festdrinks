#!/usr/bin/env python3
"""Publica somente os arquivos públicos, sem exclusões remotas."""
import argparse
import ftplib
import os
import re
import ssl
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname
from html.parser import HTMLParser
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("assets", "css", "js")
ROOT_FILES = ("robots.txt", "sitemap.xml", "index.html")
PUBLIC = set(ROOT_FILES)


class Sources(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key, value in attrs.items():
            if key not in {"src", "href", "poster"} or not value:
                continue
            parsed = urlsplit(value)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            path = url2pathname(parsed.path).lstrip("/").removeprefix("./")
            if path and path not in PUBLIC:
                raise ValueError(f"Recurso local fora do pacote: {path}")


def package():
    files = []
    for folder in FOLDERS:
        base = ROOT / folder
        if not base.is_dir() or base.is_symlink():
            raise ValueError(f"Pasta pública ausente ou inválida: {folder}")
        for file in sorted(base.rglob("*")):
            rel = file.relative_to(ROOT)
            if file.is_symlink():
                raise ValueError(f"Link simbólico não permitido: {rel}")
            if any(part.startswith(".") for part in rel.parts):
                continue
            if file.is_file():
                files.append(file)
                PUBLIC.add(rel.as_posix())
    files.extend(ROOT / name for name in ROOT_FILES)
    if not all(p.is_file() and not p.is_symlink() for p in files):
        raise ValueError("Arquivos públicos obrigatórios ausentes")
    Sources().feed((ROOT / "index.html").read_text(encoding="utf-8"))
    ET.parse(ROOT / "sitemap.xml")
    return files


def _raise_ftp_error(error):
    raise error


def ftp_step(stage, operation, *args):
    """Identifica a etapa e o código sem publicar a resposta do servidor."""
    try:
        return operation(*args)
    except (OSError, ftplib.Error) as error:
        if isinstance(error, ftplib.Error):
            code = re.match(r"^[1-5][0-9]{2}(?:[\s-]|$)", str(error))
            detail = "FTP " + code.group(0).strip(" -") if code else type(error).__name__
        else:
            detail = type(error).__name__
        raise ValueError(f"{stage}: {detail}") from None


def upload(files):
    names = ("LOCAWEB_FTP_HOST", "LOCAWEB_FTP_USER", "LOCAWEB_FTP_PASSWORD", "LOCAWEB_REMOTE_DIR")
    if missing := [key for key in names if not os.environ.get(key)]:
        raise ValueError("Configuração ausente: " + ", ".join(missing))
    host, user, password, dest = (os.environ[key] for key in names)
    if not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?", host):
        raise ValueError("O host deve conter somente o nome do servidor FTP")
    if dest != "/" and not re.fullmatch(r"/(?:[a-zA-Z0-9_-]+/)+", dest):
        raise ValueError("Informe o caminho FTP confirmado: /pasta/, com barras")
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    with ftplib.FTP_TLS(context=context, timeout=35) as ftp:
        ftp_step("Conectar na porta 21", ftp.connect, host, 21)
        ftp_step("Negociar TLS", ftp.auth)
        ftp_step("Autenticar com o usuário FTP", ftp.login, user, password)
        ftp_step("Proteger o canal de dados", ftp.prot_p)
        ftp_step("Abrir o diretório público", ftp.cwd, dest)  # A raiz remota deve existir; nunca é criada pelo script.
        base = ftp_step("Consultar o diretório público", ftp.pwd)
        for file in files:
            rel = file.relative_to(ROOT)
            ftp_step("Voltar ao diretório público", ftp.cwd, base)
            for name in rel.parts[:-1]:
                try:
                    ftp.cwd(name)
                except ftplib.error_perm as error:
                    if not str(error).startswith("550"):
                        ftp_step("Abrir subpasta", _raise_ftp_error, error)
                    try:
                        ftp.mkd(name)
                    except ftplib.error_perm as make_error:
                        if not str(make_error).startswith("550"):
                            ftp_step("Criar subpasta", _raise_ftp_error, make_error)
                    ftp_step("Abrir subpasta", ftp.cwd, name)
            temporary = ".festdrinks-upload-" + file.name
            with file.open("rb") as content:
                ftp_step("Enviar o arquivo temporário", ftp.storbinary, "STOR " + temporary, content)
            ftp_step("Renomear o arquivo publicado", ftp.rename, temporary, file.name)
        print(f"Upload concluído: {len(files)} arquivos. Nenhum arquivo remoto foi excluído.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--upload", action="store_true")
    args = parser.parse_args()
    try:
        files = package()
        print(f"Pacote validado: {len(files)} arquivos e {sum(p.stat().st_size for p in files)} bytes.")
        if args.upload:
            upload(files)
    except (OSError, ValueError, ftplib.Error, ET.ParseError) as error:
        # Evita imprimir mensagens do servidor que possam revelar informações de acesso.
        message = str(error) if isinstance(error, ValueError) else type(error).__name__
        raise SystemExit(f"Publicação interrompida: {message}") from None
