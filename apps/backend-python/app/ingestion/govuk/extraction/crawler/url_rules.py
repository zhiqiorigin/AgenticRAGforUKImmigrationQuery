from __future__ import annotations

from urllib.parse import urljoin, urlparse


def normalize_url(url: str) -> str:
    clean_url = url.split("#")[0]
    if "?" in clean_url:
        clean_url = clean_url.split("?", 1)[0]
    return clean_url.rstrip("/")


def is_allowed_extension(path: str) -> bool:
    blocked_ext = (".pdf", ".csv", ".doc", ".docx", ".xlsx", ".ods")
    if path.endswith(blocked_ext):
        return False
    if path.endswith((".uk", ".ru")):
        return False
    if path.endswith("/print"):
        return False
    return True


def is_allowed_content_path(path: str) -> bool:
    if not is_allowed_extension(path):
        return False
    if path.startswith("/check-uk-visa/"):
        return False
    return True


def is_relevant_second_level_path(path: str, root_path: str) -> bool:
    if root_path and path.startswith(root_path + "/"):
        return True

    if path.startswith("/browse/visas-immigration/"):
        return True

    keywords = [
        "visa",
        "immigration",
        "asylum",
        "settle",
        "indefinite-leave",
        "leave-to-remain",
        "citizen",
        "appeal",
        "ukraine",
        "permission",
        "study",
        "work",
        "rent",
        "family",
        "talent",
    ]
    return any(token in path for token in keywords)


def extract_top_categories(response, top_category_slugs: list[str]) -> list[dict[str, str]]:
    prefix = "/browse/visas-immigration/"
    by_slug: dict[str, dict[str, str]] = {}

    for anchor in response.css("a"):
        href = anchor.attrib.get("href")
        if not href:
            continue

        full_url = urljoin(response.url, href)
        parsed = urlparse(full_url)

        if parsed.netloc.lower() != "www.gov.uk":
            continue

        path = parsed.path.rstrip("/")
        if not path.startswith(prefix.rstrip("/")):
            continue

        suffix = path[len(prefix.rstrip("/")) :].strip("/")
        if not suffix or "/" in suffix:
            continue

        if suffix not in top_category_slugs:
            continue

        clean_url = f"https://www.gov.uk{path}"
        if suffix in by_slug:
            continue

        title_parts = anchor.css("::text").getall()
        title = " ".join(t.strip() for t in title_parts if t and t.strip())
        if not title:
            title = suffix.replace("-", " ").title()

        by_slug[suffix] = {"name": title, "url": clean_url}

    return [by_slug[slug] for slug in top_category_slugs if slug in by_slug]


def extract_second_level_links(response, top_root: str | None) -> list[str]:
    links = response.css("main a::attr(href), .govuk-main-wrapper a::attr(href)").getall()
    root_path = urlparse(top_root).path.rstrip("/").lower() if top_root else ""
    blocked_prefixes = [
        "/news",
        "/world",
        "/search",
        "/help",
        "/contact",
    ]
    seen: set[str] = set()
    results: list[str] = []

    for link in links:
        full_url = normalize_url(urljoin(response.url, link))
        parsed = urlparse(full_url)
        path = parsed.path.rstrip("/").lower()

        if parsed.netloc.lower() != "www.gov.uk":
            continue
        if not path or path == "/":
            continue
        if path == root_path:
            continue
        if any(path.startswith(prefix) for prefix in blocked_prefixes):
            continue
        if not is_strict_second_level_candidate(path, root_path):
            continue
        if not is_allowed_content_path(path):
            continue
        if full_url in seen:
            continue

        seen.add(full_url)
        results.append(full_url)

    return results


def should_follow(
    full_url: str,
    max_branch_depth: int,
    top_root: str | None = None,
    next_level: int = 1,
    branch_root: str | None = None,
) -> bool:
    parsed = urlparse(full_url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()

    if host != "www.gov.uk":
        return False
    if not path or path == "/":
        return False
    if not is_allowed_content_path(path):
        return False
    if next_level > max_branch_depth:
        return False

    current_path = path.rstrip("/")

    if next_level == 1 and top_root:
        root_path = urlparse(top_root).path.rstrip("/").lower()
        return current_path == root_path

    if next_level >= 2 and branch_root:
        branch_path = urlparse(branch_root).path.rstrip("/").lower()

        if current_path == branch_path or current_path.startswith(branch_path + "/"):
            return True

        if branch_path.startswith("/government/collections/"):
            if current_path.startswith("/government/publications/") or current_path.startswith("/guidance/"):
                tokens = ["sponsor", "sponsorship", "student", "study", "visa"]
                return any(token in current_path for token in tokens)

        top_path = urlparse(top_root).path.rstrip("/").lower() if top_root else ""
        if is_strict_second_level_candidate(current_path, top_path):
            return True

        return False

    return path.startswith("/browse/visas-immigration")


def is_strict_second_level_candidate(path: str, root_path: str) -> bool:
    segments = [segment for segment in path.strip("/").split("/") if segment]
    if not segments:
        return False

    disallowed_first_segment = {
        "news",
        "world",
        "search",
        "help",
        "contact",
        "service-manual",
        "performance",
    }
    if segments[0] in disallowed_first_segment:
        return False

    if path.startswith("/government/collections/"):
        collection_tokens = ["sponsor", "sponsorship", "student", "study", "visa"]
        return any(token in path for token in collection_tokens)

    root_slug = _root_slug(root_path)
    first_segment = segments[0]

    if root_slug == "student-visas":
        study_tokens = [
            "student",
            "study",
            "visa",
            "child",
            "visitor",
            "sponsor",
            "check-uk-visa",
        ]
        if any(token in first_segment for token in study_tokens):
            return True

    tokens = _slug_tokens(root_path)
    if not tokens:
        return is_relevant_second_level_path(path, root_path)

    return any(token in first_segment for token in tokens) or is_relevant_second_level_path(
        path,
        root_path,
    )


def _slug_tokens(root_path: str) -> list[str]:
    slug = root_path.rsplit("/", 1)[-1] if root_path else ""
    raw = [token for token in slug.split("-") if token]
    stop_words = {"in", "the", "to", "and", "uk", "what", "you", "need", "do", "visas"}
    return [token for token in raw if token not in stop_words]


def _root_slug(root_path: str) -> str:
    if not root_path:
        return ""
    return root_path.rsplit("/", 1)[-1]
