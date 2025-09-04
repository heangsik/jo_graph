import time
import logging
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass
from github import PullRequest
from github_client import GitHubClient
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PREvent:
    """Represents a Pull Request event"""
    pr_number: int
    action: str  # opened, synchronize, closed, etc.
    pr_data: PullRequest
    timestamp: float
    
class PRDetector:
    """Detects new and updated pull requests for review"""
    
    def __init__(self, github_client: GitHubClient):
        self.github_client = github_client
        self.last_check_time = time.time()
        self.known_pr_states: Dict[int, str] = {}  # pr_number -> last_known_sha
        self.callbacks: List[Callable[[PREvent], None]] = []
        
    def add_callback(self, callback: Callable[[PREvent], None]):
        """Add a callback function to be called when PR events are detected"""
        self.callbacks.append(callback)
        
    def remove_callback(self, callback: Callable[[PREvent], None]):
        """Remove a callback function"""
        if callback in self.callbacks:
            self.callbacks.remove(callback)
    
    def _notify_callbacks(self, event: PREvent):
        """Notify all registered callbacks of a PR event"""
        for callback in self.callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Error in PR event callback: {e}")
    
    def detect_pr_changes(self) -> List[PREvent]:
        """Detect changes in pull requests since last check"""
        events = []
        
        try:
            # Get current open PRs
            current_prs = self.github_client.get_open_pull_requests()
            current_pr_numbers = {pr.number for pr in current_prs}
            
            # Check for new or updated PRs
            for pr in current_prs:
                pr_number = pr.number
                current_sha = pr.head.sha
                
                if pr_number not in self.known_pr_states:
                    # New PR detected
                    event = PREvent(
                        pr_number=pr_number,
                        action='opened',
                        pr_data=pr,
                        timestamp=time.time()
                    )
                    events.append(event)
                    logger.info(f"New PR detected: #{pr_number} - {pr.title}")
                    
                elif self.known_pr_states[pr_number] != current_sha:
                    # PR was updated (new commits)
                    event = PREvent(
                        pr_number=pr_number,
                        action='synchronize',
                        pr_data=pr,
                        timestamp=time.time()
                    )
                    events.append(event)
                    logger.info(f"PR updated: #{pr_number} - {pr.title}")
                
                # Update known state
                self.known_pr_states[pr_number] = current_sha
            
            # Check for closed PRs
            closed_pr_numbers = set(self.known_pr_states.keys()) - current_pr_numbers
            for pr_number in closed_pr_numbers:
                try:
                    # Get the PR to check if it was closed or merged
                    pr = self.github_client.get_pull_request(pr_number)
                    if pr.state == 'closed':
                        action = 'merged' if pr.merged else 'closed'
                        event = PREvent(
                            pr_number=pr_number,
                            action=action,
                            pr_data=pr,
                            timestamp=time.time()
                        )
                        events.append(event)
                        logger.info(f"PR {action}: #{pr_number}")
                except Exception as e:
                    logger.warning(f"Could not fetch closed PR #{pr_number}: {e}")
                
                # Remove from known states
                del self.known_pr_states[pr_number]
            
            # Notify callbacks
            for event in events:
                self._notify_callbacks(event)
                
        except Exception as e:
            logger.error(f"Error detecting PR changes: {e}")
        
        self.last_check_time = time.time()
        return events
    
    def poll_for_changes(self, interval: int = 60) -> List[PREvent]:
        """Poll for PR changes at regular intervals
        
        Args:
            interval: Polling interval in seconds
        """
        logger.info(f"Starting PR polling with {interval}s interval")
        
        while True:
            try:
                events = self.detect_pr_changes()
                if events:
                    logger.info(f"Detected {len(events)} PR events")
                
                time.sleep(interval)
                
            except KeyboardInterrupt:
                logger.info("PR polling stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in PR polling: {e}")
                time.sleep(interval)  # Continue polling even on errors
        
        return []
    
    def get_reviewable_prs(self) -> List[PullRequest]:
        """Get all PRs that need review (open PRs with reviewable files)"""
        reviewable_prs = []
        
        try:
            open_prs = self.github_client.get_open_pull_requests()
            
            for pr in open_prs:
                # Get changed files
                files = self.github_client.get_pr_files(pr)
                reviewable_files = self.github_client.filter_reviewable_files(files)
                
                if reviewable_files:
                    reviewable_prs.append(pr)
                    logger.info(f"PR #{pr.number} has {len(reviewable_files)} reviewable files")
                else:
                    logger.debug(f"PR #{pr.number} has no reviewable files")
        
        except Exception as e:
            logger.error(f"Error getting reviewable PRs: {e}")
        
        return reviewable_prs
    
    def should_review_pr(self, pr: PullRequest) -> bool:
        """Determine if a PR should be reviewed based on various criteria"""
        try:
            # Skip draft PRs
            if pr.draft:
                logger.debug(f"Skipping draft PR #{pr.number}")
                return False
            
            # Skip PRs that are already merged or closed
            if pr.state != 'open':
                logger.debug(f"Skipping non-open PR #{pr.number} (state: {pr.state})")
                return False
            
            # Check if PR has reviewable files
            files = self.github_client.get_pr_files(pr)
            reviewable_files = self.github_client.filter_reviewable_files(files)
            
            if not reviewable_files:
                logger.debug(f"PR #{pr.number} has no reviewable files")
                return False
            
            # Additional filters can be added here:
            # - Skip PRs from specific authors
            # - Skip PRs with certain labels
            # - Skip PRs below a certain size threshold
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking if PR #{pr.number} should be reviewed: {e}")
            return False
    
    def initialize_known_states(self):
        """Initialize the known PR states from current repository state"""
        try:
            current_prs = self.github_client.get_open_pull_requests()
            for pr in current_prs:
                self.known_pr_states[pr.number] = pr.head.sha
            
            logger.info(f"Initialized tracking for {len(current_prs)} existing PRs")
            
        except Exception as e:
            logger.error(f"Error initializing known PR states: {e}")