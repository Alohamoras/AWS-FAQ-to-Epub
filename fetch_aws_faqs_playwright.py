#!/usr/bin/env python3
"""
fetch_aws_faqs_playwright.py - Download AWS FAQ pages using browser automation

This script uses Playwright to fetch AWS service FAQ pages, clicking "Open all"
buttons to ensure all content is expanded before saving.

This is an ALTERNATIVE to fetch_aws_faqs.py for cases where JavaScript-rendered
content might not be captured by simple HTTP requests.

Features:
- Browser automation to click "expand all" buttons
- Ensures all accordion content is visible
- Same caching and resume functionality as httpx version
- Slower but more comprehensive
"""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from tqdm import tqdm


class PlaywrightFAQFetcher:
    """Handles fetching and caching of AWS FAQ pages using Playwright"""

    def __init__(self, cache_dir: str = "cache", timeout: int = 30000, delay: float = 1.0):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.timeout = timeout  # milliseconds for Playwright
        self.delay = delay
        self.metadata_file = self.cache_dir / "metadata.json"
        self.metadata = self._load_metadata()

    def _load_metadata(self) -> Dict:
        """Load existing metadata or create new"""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        return {"downloads": {}}

    def _save_metadata(self):
        """Save metadata to disk"""
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2)

    def _get_cache_path(self, slug: str) -> Path:
        """Get cache file path for a service"""
        return self.cache_dir / f"{slug}.html"

    def is_cached(self, slug: str) -> bool:
        """Check if a service FAQ is already cached"""
        cache_file = self._get_cache_path(slug)
        return cache_file.exists() and cache_file.stat().st_size > 0

    def fetch_url_with_playwright(self, url: str, slug: str) -> bool:
        """
        Fetch a URL using Playwright and save to cache

        This method:
        1. Opens the page in a browser
        2. Waits for content to load
        3. Clicks all "Open all" / "Expand all" buttons
        4. Waits for animations
        5. Saves the fully expanded HTML

        Returns:
            bool: True if successful, False otherwise
        """
        cache_file = self._get_cache_path(slug)

        try:
            with sync_playwright() as p:
                # Launch browser (headless mode)
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()

                # Navigate to URL
                page.goto(url, timeout=self.timeout, wait_until='networkidle')

                # Wait a bit for any dynamic content to load
                page.wait_for_timeout(2000)

                # Try to click "Open all" or "Expand all" buttons
                # These buttons might have different selectors
                expand_selectors = [
                    'button:has-text("Open all")',
                    'button:has-text("Expand all")',
                    'a:has-text("Open all")',
                    'a:has-text("Expand all")',
                    '[data-rigel-analytics*="expandAll"]',
                ]

                clicked = False
                for selector in expand_selectors:
                    try:
                        elements = page.query_selector_all(selector)
                        for element in elements:
                            if element.is_visible():
                                element.click()
                                clicked = True
                                # Wait for animations
                                page.wait_for_timeout(1000)
                    except Exception:
                        continue

                if clicked:
                    # Give time for all accordions to expand
                    page.wait_for_timeout(2000)

                # Get the fully rendered HTML
                html_content = page.content()

                # Save to cache
                with open(cache_file, 'w', encoding='utf-8') as f:
                    f.write(html_content)

                # Update metadata
                self.metadata["downloads"][slug] = {
                    "url": url,
                    "timestamp": datetime.now().isoformat(),
                    "status": "success",
                    "size": len(html_content),
                    "method": "playwright",
                    "expanded": clicked
                }
                self._save_metadata()

                browser.close()
                return True

        except PlaywrightTimeout:
            self._log_error(slug, url, "Timeout")
            return False

        except Exception as e:
            self._log_error(slug, url, str(e))
            return False

    def _log_error(self, slug: str, url: str, error: str):
        """Log an error to metadata"""
        self.metadata["downloads"][slug] = {
            "url": url,
            "timestamp": datetime.now().isoformat(),
            "status": "failed",
            "error": error,
            "method": "playwright"
        }
        self._save_metadata()

    def fetch_all(self, services: List[Dict], force: bool = False):
        """
        Fetch all service FAQs with progress bar

        Args:
            services: List of service dictionaries
            force: If True, re-download even if cached
        """
        # Filter services that need downloading
        to_download = []
        for service in services:
            if force or not self.is_cached(service['slug']):
                to_download.append(service)

        if not to_download:
            print("✓ All services already cached. Use --force to re-download.")
            return

        print(f"Downloading {len(to_download)} service FAQ(s) using Playwright...")
        print("Note: This uses browser automation and will be slower than httpx.")

        success_count = 0
        failed_count = 0

        # Progress bar for downloads
        with tqdm(total=len(to_download), unit="FAQ") as pbar:
            for service in to_download:
                pbar.set_description(f"Fetching {service['name']}")

                success = self.fetch_url_with_playwright(service['url'], service['slug'])

                if success:
                    success_count += 1
                else:
                    failed_count += 1
                    tqdm.write(f"✗ Failed: {service['name']}")

                pbar.update(1)

                # Rate limiting - be respectful
                if pbar.n < len(to_download):  # Don't delay after last item
                    time.sleep(self.delay)

        # Summary
        print(f"\n{'='*60}")
        print(f"Download complete!")
        print(f"  Success: {success_count}")
        print(f"  Failed:  {failed_count}")
        print(f"  Cache:   {self.cache_dir.absolute()}")
        print(f"  Method:  Playwright (browser automation)")
        print(f"{'='*60}")


def load_services(json_file: str = "services.json", tier_filter: List[int] = None) -> List[Dict]:
    """
    Load services from JSON file

    Args:
        json_file: Path to services.json
        tier_filter: List of tier numbers to include (e.g., [1, 2])

    Returns:
        List of service dictionaries
    """
    with open(json_file, 'r') as f:
        data = json.load(f)

    services = []
    for tier_data in data['tiers']:
        # Filter by tier if specified
        if tier_filter and tier_data['tier'] not in tier_filter:
            continue

        for service in tier_data['services']:
            # Add tier information to service
            service['tier'] = tier_data['tier']
            service['tier_name'] = tier_data['name']
            services.append(service)

    return services


def parse_args():
    """Parse command-line arguments"""
    parser = argparse.ArgumentParser(
        description="Download AWS FAQ pages using Playwright browser automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
This is an ALTERNATIVE to fetch_aws_faqs.py that uses browser automation
to ensure all dynamic content is captured, including JavaScript-rendered
accordion sections.

INSTALLATION:
  pip install playwright
  playwright install chromium

Examples:
  # Download all FAQs
  python fetch_aws_faqs_playwright.py

  # Download only Tier 1 services
  python fetch_aws_faqs_playwright.py --tier 1

  # Force re-download all (even if cached)
  python fetch_aws_faqs_playwright.py --force
        """
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help='Force re-download even if already cached'
    )

    parser.add_argument(
        '--tier',
        nargs='+',
        type=int,
        choices=[1, 2, 3],
        help='Download only specific tier(s) (1, 2, or 3)'
    )

    parser.add_argument(
        '--cache-dir',
        default='cache',
        help='Directory to store cached HTML files (default: cache)'
    )

    parser.add_argument(
        '--services-file',
        default='services.json',
        help='Path to services.json file (default: services.json)'
    )

    parser.add_argument(
        '--timeout',
        type=int,
        default=30000,
        help='Page load timeout in milliseconds (default: 30000)'
    )

    parser.add_argument(
        '--delay',
        type=float,
        default=2.0,
        help='Delay between requests in seconds (default: 2.0)'
    )

    return parser.parse_args()


def main():
    """Main entry point"""
    args = parse_args()

    # Check if Playwright is installed
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Error: Playwright is not installed!")
        print("\nTo install:")
        print("  pip install playwright")
        print("  playwright install chromium")
        return 1

    # Check if services.json exists
    if not Path(args.services_file).exists():
        print(f"Error: {args.services_file} not found!")
        print("Please ensure services.json is in the current directory.")
        return 1

    # Load services
    try:
        services = load_services(args.services_file, args.tier)
    except Exception as e:
        print(f"Error loading services: {e}")
        return 1

    if not services:
        print("No services to download. Check your --tier filter.")
        return 1

    # Print summary
    print(f"{'='*60}")
    print(f"AWS FAQ Fetcher (Playwright)")
    print(f"{'='*60}")
    print(f"Services file: {args.services_file}")
    print(f"Cache dir:     {args.cache_dir}")
    print(f"Total FAQs:    {len(services)}")
    if args.tier:
        print(f"Tier filter:   {', '.join(map(str, args.tier))}")
    print(f"Method:        Browser automation (slower but comprehensive)")
    print(f"{'='*60}\n")

    # Create fetcher and download
    fetcher = PlaywrightFAQFetcher(
        cache_dir=args.cache_dir,
        timeout=args.timeout,
        delay=args.delay
    )

    fetcher.fetch_all(services, force=args.force)

    return 0


if __name__ == "__main__":
    exit(main())
