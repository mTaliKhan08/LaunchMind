import requests
import json
import base64
import logging
from config import Config
from utils import retry

logger = logging.getLogger(__name__)

class GitHubTool:
    def __init__(self, token=Config.GITHUB_TOKEN, owner=Config.GITHUB_OWNER, repo=Config.GITHUB_REPO):
        self.token = token
        self.owner = owner
        self.repo = repo
        self.base_url = f"https://api.github.com/repos/{owner}/{repo}"
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json"
        }

    @retry(max_attempts=3)
    def create_issue(self, title: str, body: str) -> str:
        """Creates a new issue and returns the URL"""
        url = f"{self.base_url}/issues"
        data = {"title": title, "body": body}
        response = requests.post(url, headers=self.headers, json=data)
        
        if response.status_code == 201:
            issue_url = response.json().get("html_url")
            logger.info(f"Issue created: {issue_url}")
            return issue_url
        else:
            logger.error(f"Failed to create issue: {response.text}")
            return f"Error: {response.status_code}"

    @retry(max_attempts=3)
    def create_branch(self, branch_name: str, base_branch: str = "main") -> str:
        """Creates a new branch from a base branch"""
        # 1. Get SHA of base branch
        ref_url = f"{self.base_url}/git/ref/heads/{base_branch}"
        response = requests.get(ref_url, headers=self.headers)
        if response.status_code != 200:
            return f"Error fetching base SHA: {response.text}"
        
        base_sha = response.json()["object"]["sha"]
        
        # 2. Create new reference
        url = f"{self.base_url}/git/refs"
        data = {"ref": f"refs/heads/{branch_name}", "sha": base_sha}
        response = requests.post(url, headers=self.headers, json=data)
        
        if response.status_code == 201:
            logger.info(f"Branch created: {branch_name}")
            return branch_name
        else:
            logger.error(f"Failed to create branch: {response.text}")
            return f"Error: {response.status_code}"

    @retry(max_attempts=3)
    def commit_file(self, path: str, content: str, message: str, branch: str) -> str:
        """Creates or updates a file in a specific branch"""
        url = f"{self.base_url}/contents/{path}"
        
        # Check if file exists to get its SHA (for updates)
        response = requests.get(f"{url}?ref={branch}", headers=self.headers)
        sha = response.json().get("sha") if response.status_code == 200 else None
        
        data = {
            "message": message,
            "content": base64.b64encode(content.encode()).decode(),
            "branch": branch
        }
        if sha:
            data["sha"] = sha
            
        response = requests.put(url, headers=self.headers, json=data)
        if response.status_code in [200, 201]:
            logger.info(f"File committed: {path} on branch {branch}")
            return response.json()["content"]["html_url"]
        else:
            logger.error(f"Failed to commit file: {response.text}")
            return f"Error: {response.status_code}"

    @retry(max_attempts=3)
    def create_pull_request(self, title: str, body: str, head: str, base: str = "main") -> str:
        """Creates a pull request and returns the URL"""
        url = f"{self.base_url}/pulls"
        data = {"title": title, "body": body, "head": head, "base": base}
        response = requests.post(url, headers=self.headers, json=data)
        
        if response.status_code == 201:
            pr_url = response.json().get("html_url")
            logger.info(f"PR created: {pr_url}")
            return pr_url
        else:
            logger.error(f"Failed to create PR: {response.text}")
            return f"Error: {response.status_code}"

    def post_pr_comment(self, pr_number: int, body: str) -> str:
        """Posts a general comment on a PR"""
        url = f"{self.base_url}/issues/{pr_number}/comments"
        response = requests.post(url, headers=self.headers, json={"body": body})
        return response.json().get("html_url") if response.status_code == 201 else response.text
