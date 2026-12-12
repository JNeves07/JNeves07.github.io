"""Gera o index.html do portfólio a partir de site/data.json."""

from __future__ import annotations

import argparse
import html
import json
import re
import string
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = ROOT / "site" / "data.json"
DEFAULT_TEMPLATE_PATH = ROOT / "site" / "template.html"
DEFAULT_OUTPUT_PATH = ROOT / "index.html"

URL_PREFIXES = ("https://", "http://", "mailto:")
RELATIVE_FILE = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*")


class BuildError(Exception):
    """Erro amigável de dados ou template do site."""


def escape(value: Any) -> str:
    """Escapa valores dinâmicos antes de inseri-los no HTML."""
    return html.escape(str(value), quote=True)


def load_json(path: Path) -> dict[str, Any]:
    """Lê um JSON com mensagens claras de erro."""
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise BuildError(f"Arquivo não encontrado: {path}") from exc
    except OSError as exc:
        raise BuildError(f"Não foi possível ler {path}: {exc}") from exc

    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise BuildError(
            f"JSON inválido em {path} (linha {exc.lineno}, coluna {exc.colno})."
        ) from exc

    if not isinstance(data, dict):
        raise BuildError(f"Dados inválidos em {path}: a raiz deve ser um objeto JSON.")
    return data


def _is_text(value: Any) -> bool:
    """Verifica se o valor é um texto não vazio."""
    return isinstance(value, str) and bool(value.strip())


def _is_url(value: Any, *, allow_anchor: bool = False) -> bool:
    """Verifica se o link usa um esquema seguro."""
    if not _is_text(value) or any(char.isspace() for char in value):
        return False
    if allow_anchor and value.startswith("#"):
        return True
    return value.startswith(URL_PREFIXES)


def _is_resume(value: Any) -> bool:
    """Aceita um PDF relativo ou uma URL http(s)."""
    if isinstance(value, str) and value.startswith(URL_PREFIXES[:2]):
        return True
    return (
        isinstance(value, str)
        and not value.startswith(("/", "#"))
        and value.endswith(".pdf")
        and bool(RELATIVE_FILE.fullmatch(value))
    )


def _text(parent: dict[str, Any], key: str, errors: list[str], path: str) -> None:
    """Valida um texto obrigatório dentro de um objeto."""
    value = parent.get(key)
    if not _is_text(value):
        errors.append(f"{path}.{key} deve ser um texto não vazio")


def _optional_url(parent: dict[str, Any], key: str, errors: list[str], path: str) -> None:
    """Valida uma URL opcional, quando presente."""
    value = parent.get(key)
    if value not in (None, "") and not _is_url(value):
        errors.append(f"{path}.{key} deve ser uma URL http(s) ou mailto:")


def _mapping(parent: dict[str, Any], key: str, errors: list[str], path: str) -> dict[str, Any] | None:
    """Valida um objeto obrigatório dentro de outro objeto."""
    value = parent.get(key)
    if not isinstance(value, dict):
        errors.append(f"{path}.{key} deve ser um objeto")
        return None
    return value


def _items(parent: dict[str, Any], key: str, errors: list[str], path: str) -> list[Any]:
    """Valida uma lista não vazia dentro de um objeto."""
    value = parent.get(key)
    if not isinstance(value, list) or not value:
        errors.append(f"{path}.{key} deve ser uma lista não vazia")
        return []
    return value


def _text_list(parent: dict[str, Any], key: str, errors: list[str], path: str) -> None:
    """Valida uma lista de textos."""
    value = parent.get(key)
    if not isinstance(value, list) or not all(_is_text(item) for item in value):
        errors.append(f"{path}.{key} deve ser uma lista de textos não vazios")


def validate_data(data: dict[str, Any]) -> list[str]:
    """Retorna os problemas encontrados nos dados do portfólio."""
    errors: list[str] = []

    site = _mapping(data, "site", errors, "dados")
    if site:
        _text(site, "title", errors, "site")
        _text(site, "description", errors, "site")
        for key in ("canonical", "og_image"):
            _optional_url(site, key, errors, "site")

    hero = _mapping(data, "hero", errors, "dados")
    if hero:
        for key in ("eyebrow", "title_line1", "title_line2", "support"):
            _text(hero, key, errors, "hero")

    owner = _mapping(data, "owner", errors, "dados")
    if owner:
        for key in ("name", "short_name", "role", "lead", "availability", "location"):
            _text(owner, key, errors, "owner")
        for key in ("availability_short", "photo", "photo_alt"):
            _text(owner, key, errors, "owner")
        if not _is_resume(owner.get("resume")):
            errors.append("owner.resume deve ser um PDF relativo ou URL http(s)")

        links = _mapping(owner, "links", errors, "owner")
        if links:
            for key in ("github", "linkedin", "email", "whatsapp"):
                if not _is_url(links.get(key)):
                    errors.append(f"owner.links.{key} deve ser uma URL http(s) ou mailto:")

        card = _mapping(owner, "api_card", errors, "owner")
        if card:
            for key in ("status", "cargo", "onde", "status_value"):
                _text(card, key, errors, "owner.api_card")
            _text_list(card, "stack", errors, "owner.api_card")
            _text_list(card, "formacao", errors, "owner.api_card")

    nav = _items(data, "nav", errors, "dados")
    for index, item in enumerate(nav):
        path = f"nav[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} deve ser um objeto")
            continue
        _text(item, "label", errors, path)
        if not _is_url(item.get("href"), allow_anchor=True):
            errors.append(f"{path}.href deve ser uma âncora ou URL http(s)")

    for index, item in enumerate(_items(data, "stats", errors, "dados")):
        path = f"stats[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} deve ser um objeto")
            continue
        _text(item, "value", errors, path)
        _text(item, "label", errors, path)

    for index, item in enumerate(_items(data, "capabilities", errors, "dados")):
        path = f"capabilities[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} deve ser um objeto")
            continue
        for key in ("number", "title", "text"):
            _text(item, key, errors, path)
        _text_list(item, "tags", errors, path)

    projects = _items(data, "projects", errors, "dados")
    for index, item in enumerate(projects):
        path = f"projects[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} deve ser um objeto")
            continue
        for key in ("name", "kicker", "description", "link_label"):
            _text(item, key, errors, path)
        if not _is_url(item.get("url")):
            errors.append(f"{path}.url deve ser uma URL http(s)")
        _optional_url(item, "repo_url", errors, path)
        _text_list(item, "tags", errors, path)
        _text(item, "category", errors, path)
        if not isinstance(item.get("featured"), bool):
            errors.append(f"{path}.featured deve ser booleano")
        accent = item.get("accent")
        if accent is not None and accent not in {"indigo", "cherry", "toxic", "aqua", "glacier"}:
            errors.append(f"{path}.accent deve ser indigo, cherry, toxic ou aqua")
        if "audience" in item and not _is_text(item.get("audience")):
            errors.append(f"{path}.audience deve ser um texto não vazio")

    if not _is_url(data.get("repositories_url")):
        errors.append("repositories_url deve ser uma URL http(s)")

    game = _mapping(data, "game", errors, "dados")
    if game:
        for key in (
            "eyebrow",
            "title",
            "lead",
            "note",
            "cta",
            "status_idle",
            "status_running",
            "status_win",
            "status_loss",
            "target_label",
            "target",
        ):
            _text(game, key, errors, "game")
        for index, route in enumerate(_items(game, "routes", errors, "game")):
            path = f"game.routes[{index}]"
            if not isinstance(route, dict):
                errors.append(f"{path} deve ser um objeto")
                continue
            _text(route, "id", errors, path)
            _text(route, "label", errors, path)
            _text(route, "hint", errors, path)

    for index, item in enumerate(_items(data, "technologies", errors, "dados")):
        path = f"technologies[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} deve ser um objeto")
            continue
        _text(item, "category", errors, path)
        _text_list(item, "items", errors, path)

    for index, item in enumerate(_items(data, "process", errors, "dados")):
        path = f"process[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} deve ser um objeto")
            continue
        for key in ("step", "title", "text"):
            _text(item, key, errors, path)

    about = _mapping(data, "about", errors, "dados")
    if about:
        _text_list(about, "paragraphs", errors, "about")
        _text_list(about, "principles", errors, "about")

    experience = data.get("experience")
    if not isinstance(experience, list):
        errors.append("experience deve ser uma lista")
    else:
        for index, item in enumerate(experience):
            path = f"experience[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{path} deve ser um objeto")
                continue
            _text(item, "title", errors, path)
            _text(item, "meta", errors, path)
            _text_list(item, "highlights", errors, path)

    education = data.get("education")
    if not isinstance(education, list):
        errors.append("education deve ser uma lista")
    else:
        for index, item in enumerate(education):
            path = f"education[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{path} deve ser um objeto")
                continue
            _text(item, "title", errors, path)
            _text(item, "meta", errors, path)

    _text(data, "languages", errors, "dados")

    for index, item in enumerate(_items(data, "achievements", errors, "dados")):
        path = f"achievements[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} deve ser um objeto")
            continue
        _text(item, "rank", errors, path)
        _text(item, "title", errors, path)

    recruiter = _mapping(data, "recruiter", errors, "dados")
    if recruiter:
        _text(recruiter, "lead", errors, "recruiter")
        _text(recruiter, "note", errors, "recruiter")
        for index, item in enumerate(_items(recruiter, "items", errors, "recruiter")):
            path = f"recruiter.items[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{path} deve ser um objeto")
                continue
            _text(item, "label", errors, path)
            _text(item, "text", errors, path)

    contact = _mapping(data, "contact", errors, "dados")
    if contact:
        _text(contact, "intro", errors, "contact")
        items = _items(contact, "items", errors, "contact")
        for index, item in enumerate(items):
            path = f"contact.items[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{path} deve ser um objeto")
                continue
            _text(item, "label", errors, path)
            _text(item, "text", errors, path)
            if not _is_url(item.get("url")):
                errors.append(f"{path}.url deve ser uma URL http(s) ou mailto:")

    footer = _mapping(data, "footer", errors, "dados")
    if footer:
        year = footer.get("year")
        if not isinstance(year, int) or isinstance(year, bool) or year <= 0:
            errors.append("footer.year deve ser um ano inteiro positivo")
        _text(footer, "name", errors, "footer")

    return errors


def render_nav(items: list[dict[str, Any]]) -> str:
    """Renderiza os links de navegação."""
    return "\n".join(
        f'        <a href="{escape(item["href"])}">{escape(item["label"])}</a>'
        for item in items
    )


def render_hero_links(links: dict[str, Any]) -> str:
    """Renderiza GitHub, LinkedIn, e-mail e WhatsApp do cabeçalho."""
    labels = (
        ("GitHub", "github"),
        ("LinkedIn", "linkedin"),
        ("E-mail", "email"),
        ("WhatsApp", "whatsapp"),
    )
    return "\n".join(
        f'          <li><a href="{escape(links[key])}">{escape(label)} '
        '<span aria-hidden="true">&#8599;</span></a></li>'
        for label, key in labels
    )


def render_api_card(card: dict[str, Any]) -> str:
    """Renderiza o bloco que imita uma resposta de API."""
    stack = ", ".join(f'"{escape(item)}"' for item in card["stack"])
    formacao = ", ".join(f'"{escape(item)}"' for item in card["formacao"])
    return "\n".join(
        (
            '          <div class="terminal-bar" aria-hidden="true">',
            '            <span></span><span></span><span></span>',
            "          </div>",
            '          <pre class="terminal-code"><code>'
            '<span class="k">GET</span> <b>/joao</b>\n'
            f'<span class="ok">{escape(card["status"])}</span>\n'
            "{\n"
            f'  <span class="k">"cargo"</span>: "{escape(card["cargo"])}",\n'
            f'  <span class="k">"onde"</span>: "{escape(card["onde"])}",\n'
            f'  <span class="k">"stack"</span>: [{stack}],\n'
            f'  <span class="k">"formacao"</span>: [{formacao}],\n'
            f'  <span class="k">"status"</span>: "{escape(card["status_value"])}"\n'
            "}</code></pre>",
        )
    )


def render_stats(items: list[dict[str, Any]]) -> str:
    """Renderiza a faixa de métricas."""
    cards = []
    for item in items:
        value = escape(item["value"])
        count = f' data-count="{value}"' if value.isdigit() else ""
        cards.append(
            f'        <div class="stat"><strong{count}>{value}</strong>'
            f'<span>{escape(item["label"])}</span></div>'
        )
    return "\n".join(cards)


def render_tags(tags: list[str], class_name: str = "tags") -> str:
    """Renderiza uma lista de tags."""
    return (
        f'<ul class="{class_name}">'
        + "".join(f"<li>{escape(tag)}</li>" for tag in tags)
        + "</ul>"
    )


def render_capabilities(items: list[dict[str, Any]]) -> str:
    """Renderiza os cartões de serviços/capacidades."""
    cards = []
    for item in items:
        cards.append(
            "\n".join(
                (
                    '        <article class="capability">',
                    f'          <span class="capability-number">{escape(item["number"])}</span>',
                    f'          <h3>{escape(item["title"])}</h3>',
                    f'          <p>{escape(item["text"])}</p>',
                    f'          {render_tags(item["tags"])}',
                    "        </article>",
                )
            )
        )
    return "\n".join(cards)


def render_project_card(item: dict[str, Any], index: int) -> str:
    """Renderiza um cartão de projeto."""
    featured = " is-featured" if item["featured"] else ""
    accent = escape(item.get("accent") or "indigo")
    metric = (
        f'<span class="project-metric">{escape(item["metric"])}</span>'
        if item.get("metric")
        else ""
    )
    badge = '<span class="project-badge">SaaS</span>' if item.get("saas") else ""
    audience = (
        f'<p class="project-audience">{escape(item["audience"])}</p>'
        if item.get("audience")
        else ""
    )
    repo = item.get("repo_url")
    repo_link = (
        f'<a class="project-link muted" href="{escape(repo)}">Código</a>'
        if repo and repo != item["url"]
        else ""
    )
    return "\n".join(
        (
            f'        <article class="project{featured}" data-accent="{accent}" data-category="{escape(item["category"])}" data-index="{index}">',
            '          <div class="project-chrome" aria-hidden="true">',
            '            <span class="chrome-dots"><i></i><i></i><i></i></span>',
            f'            <span class="chrome-url">{escape(item["name"])}</span>',
            '            <span class="chrome-badge">&#8599;</span>',
            "          </div>",
            '          <div class="project-body">',
            '            <div class="project-top">',
            f'              <span class="project-index">{index:02d}</span>',
            f'              <span class="project-flags">{badge}{metric}</span>',
            "            </div>",
            f'            <p class="project-kicker">{escape(item["kicker"])}</p>',
            f'            <h3>{escape(item["name"])}</h3>',
            f'            <p class="project-text">{escape(item["description"])}</p>',
            f"            {audience}",
            f'            {render_tags(item["tags"], "tags project-tags")}',
            '            <div class="project-links">',
            f'              <a class="project-link" href="{escape(item["url"])}">{escape(item["link_label"])} <span aria-hidden="true">&#8599;</span></a>',
            f"              {repo_link}",
            "            </div>",
            "          </div>",
            "        </article>",
        )
    )


def render_projects(items: list[dict[str, Any]]) -> str:
    """Renderiza todos os projetos, com os destaques primeiro."""
    ordered = [item for item in items if item["featured"]] + [
        item for item in items if not item["featured"]
    ]
    return "\n".join(
        render_project_card(item, index)
        for index, item in enumerate(ordered, start=1)
    )


def render_project_filters(items: list[dict[str, Any]]) -> str:
    """Renderiza os filtros por categoria com a contagem de projetos."""
    categories = ["Todos"]
    for item in items:
        if item["category"] not in categories:
            categories.append(item["category"])
    buttons = []
    for category in categories:
        count = (
            len(items)
            if category == "Todos"
            else sum(1 for item in items if item["category"] == category)
        )
        value = "todos" if category == "Todos" else category
        buttons.append(
            f'            <button class="filter-btn" type="button" data-filter="{escape(value)}" '
            f'aria-pressed="true">{escape(category)} <span>{count}</span></button>'
        )
    return "\n".join(buttons)


def render_tech_groups(items: list[dict[str, Any]]) -> str:
    """Renderiza os grupos de tecnologias."""
    groups = []
    for item in items:
        groups.append(
            "\n".join(
                (
                    '        <div class="tech-group">',
                    f'          <h3>{escape(item["category"])}</h3>',
                    f'          {render_tags(item["items"], "pills")}',
                    "        </div>",
                )
            )
        )
    return "\n".join(groups)


def render_process(items: list[dict[str, Any]]) -> str:
    """Renderiza as etapas de trabalho."""
    return "\n".join(
        "\n".join(
            (
                '        <li class="step">',
                f'          <span class="step-number">{escape(item["step"])}</span>',
                f'          <h3>{escape(item["title"])}</h3>',
                f'          <p>{escape(item["text"])}</p>',
                "        </li>",
            )
        )
        for item in items
    )


def render_paragraphs(paragraphs: list[str]) -> str:
    """Renderiza parágrafos do texto de apresentação."""
    return "\n".join(f"        <p>{escape(text)}</p>" for text in paragraphs)


def render_principles(items: list[str]) -> str:
    """Renderiza a lista de princípios de trabalho."""
    return "\n".join(f"          <li>{escape(item)}</li>" for item in items)


def render_experience(items: list[dict[str, Any]]) -> str:
    """Renderiza a experiência profissional."""
    blocks = []
    for item in items:
        highlights = "\n".join(
            f"            <li>{escape(text)}</li>" for text in item["highlights"]
        )
        blocks.append(
            "\n".join(
                (
                    '        <div class="timeline-item">',
                    f'          <h3>{escape(item["title"])}</h3>',
                    f'          <div class="meta">{escape(item["meta"])}</div>',
                    "          <ul>",
                    highlights,
                    "          </ul>",
                    "        </div>",
                )
            )
        )
    return "\n".join(blocks)


def render_education(items: list[dict[str, Any]]) -> str:
    """Renderiza a formação acadêmica."""
    return "\n".join(
        "\n".join(
            (
                '        <div class="education-item">',
                f'          <h3>{escape(item["title"])}</h3>',
                f'          <div class="meta">{escape(item["meta"])}</div>',
                "        </div>",
            )
        )
        for item in items
    )


def render_achievements(items: list[dict[str, Any]]) -> str:
    """Renderiza as conquistas acadêmicas."""
    return "\n".join(
        f'          <li class="achievement"><span class="achievement-rank">{escape(item["rank"])}</span>'
        f'<span class="achievement-title">Lugar na {escape(item["title"])}</span></li>'
        for item in items
    )


def render_recruiter_items(items: list[dict[str, Any]]) -> str:
    """Renderiza o checklist da triagem para recrutadores."""
    rows = []
    for index, item in enumerate(items):
        rows.append(
            f'          <li class="screening-item" style="--i:{index}">'
            '<span class="screening-check" aria-hidden="true"></span>'
            f'<div><span class="screening-label">{escape(item["label"])}</span>'
            f'<p>{escape(item["text"])}</p></div></li>'
        )
    return "\n".join(rows)


def render_contacts(items: list[dict[str, Any]]) -> str:
    """Renderiza a lista de contatos como cartões."""
    return "\n".join(
        f'        <a class="contact-card" href="{escape(item["url"])}">'
        f'<span>{escape(item["label"])}</span><strong>{escape(item["text"])}</strong></a>'
        for item in items
    )


def render_game_routes(items: list[dict[str, Any]]) -> str:
    """Renderiza os botões de rota do mini jogo."""
    return "\n".join(
        f'          <button class="route" type="button" data-route="{escape(item["id"])}">'
        f'<span class="route-label">{escape(item["label"])}</span>'
        f'<span class="route-hint">{escape(item["hint"])}</span>'
        '<span class="route-key" aria-hidden="true">&#8594;</span>'
        "</button>"
        for item in items
    )


def render_json_ld(data: dict[str, Any]) -> str:
    """Gera o JSON-LD da pessoa para mecanismos de busca."""
    owner = data["owner"]
    site = data["site"]
    parts = [part.strip() for part in owner["location"].split(",")]
    address = {"@type": "PostalAddress"}
    if len(parts) >= 3:
        address.update(
            {"addressLocality": parts[0], "addressRegion": parts[1], "addressCountry": parts[2]}
        )
    else:
        address["addressLocality"] = owner["location"]

    knows = []
    for group in data["technologies"]:
        for item in group["items"]:
            if item not in knows:
                knows.append(item)

    payload = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": owner["name"],
        "jobTitle": owner["role"],
        "description": site["description"],
        "url": site.get("canonical", ""),
        "email": owner["links"]["email"].removeprefix("mailto:"),
        "address": address,
        "sameAs": [owner["links"]["github"], owner["links"]["linkedin"]],
        "worksFor": {"@type": "Organization", "name": owner["api_card"]["onde"]},
        "image": site.get("canonical", "").rstrip("/") + "/" + owner["photo"],
        "knowsAbout": knows,
        "award": [
            f'{item["rank"]} lugar na {item["title"]}'
            for item in data.get("achievements", [])
        ],
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    return text.replace("</", "<\\/")


def render(data: dict[str, Any], template: str) -> str:
    """Preenche o template com os dados validados e escapados."""
    errors = validate_data(data)
    if errors:
        details = "\n".join(f"  - {error}" for error in errors)
        raise BuildError(f"Dados inválidos:\n{details}")

    owner = data["owner"]
    site = data["site"]
    hero = data["hero"]
    values = {
        "language": escape(site.get("language", "pt-BR")),
        "title": escape(site["title"]),
        "description": escape(site["description"]),
        "keywords": escape(site.get("keywords", "Portfólio, Python, PHP")),
        "canonical": escape(site.get("canonical", "")),
        "og_image": escape(site.get("og_image", "")),
        "theme_color": escape(site.get("theme_color", "#071026")),
        "brand": escape(owner["short_name"]),
        "name": escape(owner["name"]),
        "role": escape(owner["role"]),
        "lead": escape(owner["lead"]),
        "availability": escape(owner["availability"]),
        "availability_short": escape(owner["availability_short"]),
        "location": escape(owner["location"]),
        "photo": escape(owner["photo"]),
        "photo_alt": escape(owner["photo_alt"]),
        "resume": escape(owner["resume"]),
        "email_href": escape(owner["links"]["email"]),
        "whatsapp_href": escape(owner["links"]["whatsapp"]),
        "linkedin_href": escape(owner["links"]["linkedin"]),
        "github_href": escape(owner["links"]["github"]),
        "hero_eyebrow": escape(hero["eyebrow"]),
        "hero_line1": escape(hero["title_line1"]),
        "hero_line2": escape(hero["title_line2"]),
        "hero_support": escape(hero["support"]),
        "nav_links": render_nav(data["nav"]),
        "hero_links": render_hero_links(owner["links"]),
        "api_card": render_api_card(owner["api_card"]),
        "stats": render_stats(data["stats"]),
        "capabilities": render_capabilities(data["capabilities"]),
        "project_cards": render_projects(data["projects"]),
        "project_filters": render_project_filters(data["projects"]),
        "project_total": escape(str(len(data["projects"]))),
        "repositories_url": escape(data["repositories_url"]),
        "tech_groups": render_tech_groups(data["technologies"]),
        "process": render_process(data["process"]),
        "about": render_paragraphs(data["about"]["paragraphs"]),
        "principles": render_principles(data["about"]["principles"]),
        "experience": render_experience(data["experience"]),
        "education": render_education(data["education"]),
        "languages": escape(data["languages"]),
        "achievements": render_achievements(data["achievements"]),
        "recruiter_lead": escape(data["recruiter"]["lead"]),
        "recruiter_note": escape(data["recruiter"]["note"]),
        "recruiter_items": render_recruiter_items(data["recruiter"]["items"]),
        "game_eyebrow": escape(data["game"]["eyebrow"]),
        "game_title": escape(data["game"]["title"]),
        "game_lead": escape(data["game"]["lead"]),
        "game_note": escape(data["game"]["note"]),
        "game_cta": escape(data["game"]["cta"]),
        "game_status_idle": escape(data["game"]["status_idle"]),
        "game_status_running": escape(data["game"]["status_running"]),
        "game_status_win": escape(data["game"]["status_win"]),
        "game_status_loss": escape(data["game"]["status_loss"]),
        "game_target_label": escape(data["game"]["target_label"]),
        "game_target": escape(data["game"]["target"]),
        "game_routes": render_game_routes(data["game"]["routes"]),
        "contact_intro": escape(data["contact"]["intro"]),
        "contacts": render_contacts(data["contact"]["items"]),
        "year": escape(data["footer"]["year"]),
        "footer_name": escape(data["footer"]["name"]),
        "json_ld": render_json_ld(data),
    }

    try:
        return string.Template(template).substitute(values)
    except KeyError as exc:
        raise BuildError(f"Placeholder sem valor no template: {exc.args[0]}") from exc
    except ValueError as exc:
        raise BuildError(f"Template inválido: {exc}") from exc


def build(
    *,
    data_path: Path = DEFAULT_DATA_PATH,
    template_path: Path = DEFAULT_TEMPLATE_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    check: bool = False,
) -> Path:
    """Gera (ou confere) o index.html na raiz do site."""
    data = load_json(data_path)
    try:
        template = template_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise BuildError(f"Não foi possível ler {template_path}: {exc}") from exc

    generated = render(data, template).rstrip("\n") + "\n"

    if check:
        try:
            current = output_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise BuildError(f"Não foi possível ler {output_path}: {exc}") from exc
        if current != generated:
            raise BuildError(f"{output_path} está desatualizado. Execute: python build.py")
        return output_path

    try:
        with output_path.open("w", encoding="utf-8", newline="\n") as output:
            output.write(generated)
    except OSError as exc:
        raise BuildError(f"Não foi possível escrever {output_path}: {exc}") from exc
    return output_path


def main(argv: list[str] | None = None) -> int:
    """Executa a interface de linha de comando do build."""
    parser = argparse.ArgumentParser(
        description="Gera o index.html do portfólio a partir de site/data.json."
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument(
        "--check",
        action="store_true",
        help="confere se o index.html está atualizado sem sobrescrevê-lo",
    )
    args = parser.parse_args(argv)

    try:
        path = build(
            data_path=args.data,
            template_path=args.template,
            output_path=args.output,
            check=args.check,
        )
    except BuildError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    action = "atualizado" if args.check else "gerado"
    print(f"Site {action}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
