from datetime import datetime, timedelta, timezone
import json
import sys

from generate_topo import CONFIG, MONTHS, ROOT


PROJECTS = {
    "TypeSpeed": "SamTypeShii",
    "Nexuz-Unity": "Nexuz Unity",
    "YggdrasilMemory": "YggdrasilMemory",
}


def main() -> None:
    repositories = json.load(sys.stdin)
    featured = [
        repo for repo in repositories
        if repo["name"] in PROJECTS and not repo["private"] and repo["pushed_at"]
    ]
    if not featured:
        return
    latest = max(featured, key=lambda repo: repo["pushed_at"])
    name = latest["name"]
    local = timezone(timedelta(hours=CONFIG["timezone_offset_hours"]))
    day = datetime.fromisoformat(latest["pushed_at"].replace("Z", "+00:00")).astimezone(local)
    url = f'https://github.com/{CONFIG["username"]}/{name}/commits'
    stamp = f"{day.day} {MONTHS[day.month-1]} {day.year}"
    line = f"Push terbaru · [{PROJECTS[name]}]({url}) · {stamp}"

    readme = ROOT / "README.md"
    before, rest = readme.read_text(encoding="utf-8").split("<!-- latest:start -->")
    _, after = rest.split("<!-- latest:end -->")
    readme.write_text(f"{before}<!-- latest:start -->\n{line}\n<!-- latest:end -->{after}", encoding="utf-8")


if __name__ == "__main__":
    main()
