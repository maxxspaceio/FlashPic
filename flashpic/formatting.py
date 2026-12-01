import html


def format_links(entries, fmt):
    if fmt not in ("url", "markdown", "html", "bbcode"):
        raise ValueError(f"不支持的复制格式：{fmt}")
    lines = []
    for entry in entries:
        url = entry.get("url", "")
        if not url:
            continue
        if fmt == "url":
            lines.append(url)
        elif fmt == "markdown":
            lines.append(f"![]({url})")
        elif fmt == "html":
            lines.append(f'<img src="{html.escape(url, quote=True)}" alt="">')
        else:
            lines.append(f"[img]{url}[/img]")
    return "\n".join(lines)
