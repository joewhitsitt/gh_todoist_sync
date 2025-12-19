#!/usr/bin/env python3

"""
GitHub -> Todoist sync (minimal)

- Syncs assigned Issues + PRs
- Creates tasks with due_string "Thursday at 4:30 PM" because of sprint end.
- Completes tasks when item disappears from open+assigned set
- Sync history stored in item_task_mapping.json
"""

import json
from pathlib import Path
from typing import Dict

import requests
from github import Auth, Github

# App config helpers.

DATA_DIR = Path("/app/data")
CONFIG_PATH = DATA_DIR / "config.json"
MAPPING_PATH = DATA_DIR / "item_task_mapping.json"

DATA_DIR.mkdir(exist_ok=True)

def load_config() -> Dict:
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def load_mapping() -> Dict[str, str]:
    f = MAPPING_PATH
    if not f.exists():
        return {}
    with open(f, "r") as fh:
        return json.load(fh)


def save_mapping(mapping: Dict[str, str]) -> None:
    f = MAPPING_PATH
    with open(f, "w") as fh:
        json.dump(mapping, fh, indent=4)

# GitHub helpers.

def get_repo_full_name(item) -> str:
    if hasattr(item, "repository"):
        return item.repository.full_name
    if hasattr(item, "base") and hasattr(item.base, "repo"):
        return item.base.repo.full_name
    raise RuntimeError("Unable to determine repository")


def get_assigned_issues(g: Github, username: str):
    q = f"is:issue is:open assignee:{username}"
    results = g.search_issues(q)
    items = []

    for r in results:
        try:
            issue = r.repository.get_issue(r.number)
        except Exception:
            continue
        if username in [a.login for a in issue.assignees]:
            items.append(issue)

    return items


def get_assigned_prs(g: Github, username: str):
    q = f"is:pr is:open assignee:{username}"
    results = g.search_issues(q)
    items = []

    for r in results:
        try:
            pr = r.repository.get_pull(r.number)
        except Exception:
            continue
        if username in [a.login for a in pr.assignees]:
            items.append(pr)

    return items

# Todoist helpers.

TODOIST_API = "https://api.todoist.com/rest/v2"


def todoist_headers(token: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

def create_task(
    token: str,
    content: str,
    project_id: int | None,
    description: str,
) -> str:
    payload = {
        "content": content,
        "description": description,
        "due_string": "Thursday at 4:30 PM",
    }

    if project_id:
        payload["project_id"] = project_id

    resp = requests.post(
        f"{TODOIST_API}/tasks",
        headers=todoist_headers(token),
        json=payload,
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def complete_task(token: str, task_id: str) -> None:
    resp = requests.post(
        f"{TODOIST_API}/tasks/{task_id}/close",
        headers=todoist_headers(token),
        timeout=10,
    )
    resp.raise_for_status()


# Main sync.
def sync():
    cfg = load_config()
    mapping = load_mapping()

    github_token = cfg["GITHUB_TOKEN"]
    todoist_token = cfg["TODOIST_TOKEN"]
    username = cfg["USERNAME"]
    repo_project_map = cfg.get("REPO_PROJECT_MAPPING", {})

    gh = Github(auth=Auth.Token(github_token))

    assigned_issues = get_assigned_issues(gh, username)
    assigned_prs = get_assigned_prs(gh, username)

    all_open_items: Dict[str, tuple[str, object]] = {}

    for issue in assigned_issues:
        all_open_items[str(issue.id)] = ("issue", issue)

    for pr in assigned_prs:
        all_open_items[str(pr.id)] = ("pr", pr)

    # Create todoist task from github change.

    for item_id, (kind, item) in all_open_items.items():
        if item_id in mapping:
            continue

        repo = get_repo_full_name(item)
        project_id = repo_project_map.get(repo)

        try:
            task_id = create_task(
                todoist_token,
                item.title,
                int(project_id) if project_id else None,
                f"url: {item.html_url}\nid: {item.id}",
            )
            mapping[item_id] = task_id
            print(f"Created task for {repo} #{item.number}")
        except Exception as e:
            print(f"ERROR creating task for {repo} #{item.number}: {e}")

    # Complete todoist task from github change.

    open_ids = set(all_open_items.keys())

    for item_id, task_id in list(mapping.items()):
        if item_id not in open_ids:
            try:
                complete_task(todoist_token, task_id)
                print(f"Completed task {task_id}")
            except Exception as e:
                print(f"ERROR completing task {task_id}: {e}")
            del mapping[item_id]

    save_mapping(mapping)
    print("Sync complete.")


if __name__ == "__main__":
    sync()
