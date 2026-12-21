"""Refresh the profile's five most starred public projects."""
from pathlib import Path
import json
import subprocess


def featured(repos):
    projects = [r for r in repos if not r["private"] and not r["fork"]
                and r["owner"]["login"].lower() == "amedgl"
                and r["name"].lower() != "amedgl"]
    projects.sort(key=lambda r: r["name"].lower())
    projects.sort(key=lambda r: (r["stargazers_count"], r["updated_at"]), reverse=True)
    return projects[:5]


def update(text, repos):
    start = text.index("## 05 / Featured ")
    end = text.index("[Explore all repositories", start)
    lines = ["## 05 / Featured projects", "",
             "| Project | Language | Stars | Last updated (UTC) |",
             "| :--- | :--- | ---: | :--- |"]
    for r in featured(repos):
        name = r["name"]
        lang = r["language"] or "—"
        lines.append(f'| [{name}](https://github.com/amedgl/{name}) | {lang} | ⭐ {r["stargazers_count"]} | {r["updated_at"][:10]} |')
    return text[:start] + "\n".join(lines) + "\n\n" + text[end:]


if __name__ == "__main__":
    repos = []
    page = 1
    while True:
        batch = json.loads(subprocess.check_output([
            "gh", "api", f"users/amedgl/repos?type=owner&per_page=100&page={page}"
        ]))
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    readme = Path("README.md")
    readme.write_text(update(readme.read_text(), repos))
