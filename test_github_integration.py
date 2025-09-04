#!/usr/bin/env python3
"""
Test script for GitHub API integration
Run this script to verify that GitHub API connection is working properly
"""

import sys
import os
from github_client import GitHubClient
from pr_detector import PRDetector
from config import Config

def test_github_connection():
    """Test basic GitHub API connection"""
    print("🔍 Testing GitHub API connection...")
    
    try:
        # Initialize GitHub client
        client = GitHubClient()
        
        # Test API connection by getting user info
        user = client.github.get_user()
        print(f"✅ Connected to GitHub API as: {user.login}")
        print(f"   Rate limit remaining: {client.github.get_rate_limit().core.remaining}")
        
        return client
        
    except Exception as e:
        print(f"❌ Failed to connect to GitHub API: {e}")
        print("💡 Make sure GITHUB_TOKEN is set in your .env file")
        return None

def test_repository_access():
    """Test repository access"""
    print("\n🔍 Testing repository access...")
    
    # Check if repo config is available
    if not Config.GITHUB_REPO_OWNER or not Config.GITHUB_REPO_NAME:
        print("⚠️  Repository not configured in .env file")
        print("   Please set GITHUB_REPO_OWNER and GITHUB_REPO_NAME")
        return None
    
    try:
        client = GitHubClient()
        repo = client.set_repository(Config.GITHUB_REPO_OWNER, Config.GITHUB_REPO_NAME)
        
        print(f"✅ Connected to repository: {repo.full_name}")
        print(f"   Description: {repo.description}")
        print(f"   Language: {repo.language}")
        print(f"   Stars: {repo.stargazers_count}")
        
        return client
        
    except Exception as e:
        print(f"❌ Failed to access repository: {e}")
        return None

def test_pull_request_access(client: GitHubClient):
    """Test pull request access"""
    print("\n🔍 Testing pull request access...")
    
    try:
        # Get open PRs
        open_prs = client.get_open_pull_requests()
        print(f"✅ Found {len(open_prs)} open pull requests")
        
        if open_prs:
            # Test with the first PR
            pr = open_prs[0]
            print(f"   Testing with PR #{pr.number}: {pr.title}")
            
            # Get PR files
            files = client.get_pr_files(pr)
            print(f"   PR has {len(files)} changed files")
            
            # Filter reviewable files
            reviewable_files = client.filter_reviewable_files(files)
            print(f"   {len(reviewable_files)} files are reviewable")
            
            for file in reviewable_files[:3]:  # Show first 3 files
                print(f"   - {file['filename']} ({file['status']}, {file['changes']} changes)")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to access pull requests: {e}")
        return False

def test_pr_detector(client: GitHubClient):
    """Test PR detector functionality"""
    print("\n🔍 Testing PR detector...")
    
    try:
        detector = PRDetector(client)
        
        # Initialize known states
        detector.initialize_known_states()
        print(f"✅ Initialized PR detector with {len(detector.known_pr_states)} PRs")
        
        # Get reviewable PRs
        reviewable_prs = detector.get_reviewable_prs()
        print(f"✅ Found {len(reviewable_prs)} reviewable PRs")
        
        # Test change detection (should find no changes on first run)
        changes = detector.detect_pr_changes()
        print(f"✅ Change detection working (found {len(changes)} changes)")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to test PR detector: {e}")
        return False

def test_supported_file_detection():
    """Test supported file type detection"""
    print("\n🔍 Testing file type support...")
    
    client = GitHubClient()
    
    test_files = [
        "main.py",
        "app.js", 
        "component.tsx",
        "utils.java",
        "README.md",
        "config.yaml",
        "main.cpp"
    ]
    
    for filename in test_files:
        is_supported = client.is_supported_file(filename)
        status = "✅" if is_supported else "⚠️ "
        print(f"   {status} {filename}: {'Supported' if is_supported else 'Not supported'}")

def main():
    """Run all tests"""
    print("🚀 Starting GitHub API integration tests...\n")
    
    # Test 1: Basic connection
    client = test_github_connection()
    if not client:
        return 1
    
    # Test 2: Repository access
    client = test_repository_access()
    if not client:
        print("\n💡 To test repository features, configure GITHUB_REPO_OWNER and GITHUB_REPO_NAME in .env")
    else:
        # Test 3: Pull request access
        test_pull_request_access(client)
        
        # Test 4: PR detector
        test_pr_detector(client)
    
    # Test 5: File type detection
    test_supported_file_detection()
    
    print("\n🎉 Tests completed!")
    print("\nNext steps:")
    print("1. Set up a GitHub repository in .env file")
    print("2. Create a test PR in that repository")
    print("3. Run the full code review workflow")
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)