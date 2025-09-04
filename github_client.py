import os
from typing import List, Dict, Optional, Any
from github import Github, Repository, PullRequest
from github.GithubException import GithubException
import logging
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GitHubClient:
    """GitHub API client wrapper for code review bot"""
    
    def __init__(self, token: Optional[str] = None):
        self.token = token or Config.GITHUB_TOKEN
        if not self.token:
            raise ValueError("GitHub token is required. Set GITHUB_TOKEN environment variable.")
        
        self.github = Github(self.token)
        self.repo = None
        
    def set_repository(self, owner: str, repo_name: str) -> Repository:
        """Set the target repository for operations"""
        try:
            repo_full_name = f"{owner}/{repo_name}"
            self.repo = self.github.get_repo(repo_full_name)
            logger.info(f"Connected to repository: {repo_full_name}")
            return self.repo
        except GithubException as e:
            logger.error(f"Failed to connect to repository {owner}/{repo_name}: {e}")
            raise
    
    def get_open_pull_requests(self) -> List[PullRequest]:
        """Get all open pull requests from the repository"""
        if not self.repo:
            raise ValueError("Repository not set. Call set_repository() first.")
        
        try:
            prs = list(self.repo.get_pulls(state='open'))
            logger.info(f"Found {len(prs)} open pull requests")
            return prs
        except GithubException as e:
            logger.error(f"Failed to fetch pull requests: {e}")
            raise
    
    def get_pull_request(self, pr_number: int) -> PullRequest:
        """Get specific pull request by number"""
        if not self.repo:
            raise ValueError("Repository not set. Call set_repository() first.")
        
        try:
            pr = self.repo.get_pull(pr_number)
            logger.info(f"Retrieved PR #{pr_number}: {pr.title}")
            return pr
        except GithubException as e:
            logger.error(f"Failed to fetch PR #{pr_number}: {e}")
            raise
    
    def get_pr_files(self, pr: PullRequest) -> List[Dict[str, Any]]:
        """Get changed files in a pull request with their diff"""
        try:
            files = []
            for file in pr.get_files():
                file_data = {
                    'filename': file.filename,
                    'status': file.status,  # added, modified, removed
                    'additions': file.additions,
                    'deletions': file.deletions,
                    'changes': file.changes,
                    'patch': file.patch if file.patch else '',
                    'raw_url': file.raw_url,
                    'contents_url': file.contents_url
                }
                files.append(file_data)
            
            logger.info(f"Retrieved {len(files)} changed files from PR #{pr.number}")
            return files
        except GithubException as e:
            logger.error(f"Failed to fetch PR files: {e}")
            raise
    
    def get_file_content(self, file_path: str, ref: str = None) -> str:
        """Get content of a specific file"""
        if not self.repo:
            raise ValueError("Repository not set. Call set_repository() first.")
        
        try:
            file = self.repo.get_contents(file_path, ref=ref)
            content = file.decoded_content.decode('utf-8')
            return content
        except GithubException as e:
            logger.error(f"Failed to get file content for {file_path}: {e}")
            return ""
    
    def add_pr_comment(self, pr: PullRequest, comment_body: str) -> bool:
        """Add a comment to a pull request"""
        try:
            pr.create_issue_comment(comment_body)
            logger.info(f"Added comment to PR #{pr.number}")
            return True
        except GithubException as e:
            logger.error(f"Failed to add comment to PR #{pr.number}: {e}")
            return False
    
    def add_pr_review(self, pr: PullRequest, body: str, event: str = "COMMENT") -> bool:
        """Add a review to a pull request
        
        Args:
            pr: Pull request object
            body: Review body text
            event: Review event type ('APPROVE', 'REQUEST_CHANGES', 'COMMENT')
        """
        try:
            pr.create_review(body=body, event=event)
            logger.info(f"Added {event} review to PR #{pr.number}")
            return True
        except GithubException as e:
            logger.error(f"Failed to add review to PR #{pr.number}: {e}")
            return False
    
    def get_pr_diff(self, pr: PullRequest) -> str:
        """Get the full diff of a pull request"""
        try:
            # GitHub API provides diff in unified format
            diff = pr.diff_url
            # For now, we'll use the patch from individual files
            files = self.get_pr_files(pr)
            full_diff = ""
            for file in files:
                if file['patch']:
                    full_diff += f"\n--- a/{file['filename']}\n+++ b/{file['filename']}\n"
                    full_diff += file['patch'] + "\n"
            return full_diff
        except Exception as e:
            logger.error(f"Failed to get PR diff: {e}")
            return ""
    
    def is_supported_file(self, filename: str) -> bool:
        """Check if file extension is supported for review"""
        file_ext = os.path.splitext(filename)[1].lower()
        return file_ext in Config.SUPPORTED_EXTENSIONS
    
    def filter_reviewable_files(self, files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter files that should be reviewed"""
        reviewable_files = []
        for file in files:
            # Skip deleted files and unsupported file types
            if file['status'] != 'removed' and self.is_supported_file(file['filename']):
                # Skip files that are too large
                if file['changes'] <= Config.MAX_FILE_SIZE:
                    reviewable_files.append(file)
                else:
                    logger.warning(f"Skipping large file: {file['filename']} ({file['changes']} changes)")
            else:
                logger.debug(f"Skipping file: {file['filename']} (status: {file['status']})")
        
        logger.info(f"Filtered {len(reviewable_files)} reviewable files from {len(files)} total files")
        return reviewable_files