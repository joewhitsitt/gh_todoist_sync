> [!WARNING]
> Though this was functional when I last used it, I have switched over to using https://github.com/joewhitsitt/obsidian-github-assignments for personal use.

# GitHub to Todoist Sync

A docker python container for syncing github issues and prs to todoist.

## Prerequisites

- **Docker**
- **GitHub Personal Access Token**: [Create one here](https://github.com/settings/tokens)
- **Todoist API Token**: [Find it in Todoist settings](https://todoist.com/app/settings/integrations/developer)

## Setup

### Configure

Create a `config.json` file in the project data directory with your API credentials and repository mappings (Todoist likes the integer instead of the project label):

```json
{
    "GITHUB_TOKEN": "your_actual_github_token",
    "TODOIST_TOKEN": "your_actual_todoist_token",
    "USERNAME": "your_github_username",
    "REPO_PROJECT_MAPPING": {
        "owner1/repo1": "2363713326",
        "owner2/repo2": "2363713326"
    }
}
```

**Configuration Fields**:
- `GITHUB_TOKEN`: Your GitHub personal access token
- `TODOIST_TOKEN`: Your Todoist API token
- `USERNAME`: Your GitHub username
- `REPO_PROJECT_MAPPING`: Maps GitHub repositories to Todoist project names (integer)

### Build and Run

```bash
docker build -t github-todoist-sync .
docker run -d \
  --name gh-sync \
  -v $(pwd)/data:/app/data \
  github-todoist-sync
```

### 3. Rebuild

```bash
docker stop gh-sync
docker rm gh-sync
docker build -t github-todoist-sync .
docker run -d \
  --name gh-sync \
  -v $(pwd)/data:/app/data \
  github-todoist-sync
```

## Monitoring
```bash
# View container logs
docker logs gh-sync

# Follow logs in real-time
docker logs -f gh-sync

# View last 100 lines of logs
docker logs --tail 100 gh-sync
```

## Project Structure

```
.
├── Dockerfile
├── entrypoint.sh
├── readme.md
├── requirements.txt
├── data/
│   └── config.json (ignored)
│   └── item_task_mapping.json (ignored)
└── src/
    └── main.py
```
