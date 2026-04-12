#!/usr/bin/env python
"""
Quick GitHub setup verification script.
Run: python test_github_setup.py
"""

import logging
from config import Config
from tools.github_tool import GitHubTool

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

print("\n" + "=" * 70)
print("GitHub Setup Verification")
print("=" * 70)

print(f"\n📋 Configuration Check:")
print(f"   GITHUB_OWNER: {Config.GITHUB_OWNER}")
print(f"   GITHUB_REPO: {Config.GITHUB_REPO}")
print(f"   GITHUB_TOKEN: {Config.GITHUB_TOKEN[:20]}..." if Config.GITHUB_TOKEN else "   GITHUB_TOKEN: NOT SET")

if not Config.GITHUB_TOKEN:
    print("\n❌ ERROR: GITHUB_TOKEN is not set in .env")
    print("   Add this to your .env file:")
    print("   GITHUB_TOKEN=ghp_xxxxx")
    exit(1)

print(f"\n🔍 Verifying GitHub access...")
github = GitHubTool()

if github.verify_repo_exists():
    print("\n✅ SUCCESS!")
    print(f"   Repository is accessible and ready to use.")
    print(f"   URL: https://github.com/{Config.GITHUB_OWNER}/{Config.GITHUB_REPO}")
else:
    print("\n❌ FAILED!")
    print("\n🔧 Steps to fix:")
    print(f"   1. Go to https://github.com/new")
    print(f"   2. Create repo: {Config.GITHUB_REPO}")
    print(f"   3. Owner: {Config.GITHUB_OWNER}")
    print(f"   4. Make it PUBLIC")
    print(f"   5. Do NOT initialize (leave empty)")
    print(f"   6. Click 'Create Repository'")
    print(f"\n   Then run this script again.")

print("\n" + "=" * 70)
