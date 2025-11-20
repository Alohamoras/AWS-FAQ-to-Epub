#!/usr/bin/env python3
"""
convert_to_epub.py - Convert cached AWS FAQ pages to EPUB format

This script reads cached HTML files and converts them into a single EPUB
file optimized for reading on Kindle devices.

Features:
- Organized by tier with proper chapter structure
- Clean formatting with CSS styling
- Extracts Q&A pairs with proper formatting
- Progress indicators
- Kindle-friendly output
"""

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from bs4 import BeautifulSoup
from ebooklib import epub
from tqdm import tqdm


# CSS styling optimized for Kindle reading
EPUB_CSS = """
body {
    font-family: Georgia, serif;
    line-height: 1.6;
    margin: 1em;
}

h1 {
    font-size: 2em;
    font-weight: bold;
    margin-top: 1.5em;
    margin-bottom: 0.75em;
    border-bottom: 2px solid #232F3E;
    padding-bottom: 0.3em;
    color: #232F3E;
}

h2 {
    font-size: 1.5em;
    font-weight: bold;
    margin-top: 1.2em;
    margin-bottom: 0.6em;
    color: #FF9900;
}

h3 {
    font-size: 1.2em;
    font-weight: bold;
    margin-top: 1em;
    margin-bottom: 0.5em;
    color: #232F3E;
}

.question {
    font-weight: bold;
    margin-top: 1.5em;
    margin-bottom: 0.5em;
    color: #232F3E;
}

.answer {
    margin-bottom: 1.5em;
    margin-left: 1em;
}

.service-header {
    background-color: #F0F0F0;
    padding: 1em;
    margin-bottom: 1.5em;
    border-left: 4px solid #FF9900;
}

.category {
    color: #666;
    font-style: italic;
    font-size: 0.9em;
}

code, pre {
    font-family: "Courier New", monospace;
    background-color: #F4F4F4;
    padding: 0.2em 0.4em;
    border-radius: 3px;
}

pre {
    padding: 1em;
    overflow-x: auto;
    white-space: pre-wrap;
    word-wrap: break-word;
}

a {
    color: #0073BB;
    text-decoration: none;
}

ul, ol {
    margin-left: 2em;
    margin-bottom: 1em;
}

li {
    margin-bottom: 0.5em;
}

.tier-intro {
    font-style: italic;
    color: #666;
    margin-bottom: 2em;
    padding: 1em;
    background-color: #FFF9E6;
    border-left: 4px solid #FF9900;
}
"""


class HTMLCleaner:
    """Cleans and formats AWS FAQ HTML"""

    @staticmethod
    def clean_html(html_content: str) -> BeautifulSoup:
        """Clean HTML and remove unnecessary elements"""
        soup = BeautifulSoup(html_content, 'lxml')

        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header',
                            'aside', 'iframe', 'noscript']):
            element.decompose()

        # Remove AWS-specific UI elements (common class names)
        for class_name in ['breadcrumb', 'navigation', 'menu', 'sidebar',
                           'lb-header', 'lb-footer', 'aws-nav', 'aws-header']:
            for element in soup.find_all(class_=class_name):
                element.decompose()

        # Remove AWS navigation by ID
        for id_name in ['aws-page-header', 'aws-page-footer']:
            for element in soup.find_all(id=id_name):
                element.decompose()

        return soup

    @staticmethod
    def extract_main_content(soup: BeautifulSoup) -> BeautifulSoup:
        """Extract the main FAQ content area"""
        # Try common content containers
        main_content = None

        # Try to find main content area
        for selector in ['main', '[role="main"]', '.main-content',
                        '#main-content', 'article']:
            main_content = soup.select_one(selector)
            if main_content:
                break

        # If no main content found, use body
        if not main_content:
            main_content = soup.find('body')

        if not main_content:
            return soup

        return BeautifulSoup(str(main_content), 'lxml')

    @staticmethod
    def extract_qa_pairs(soup: BeautifulSoup) -> List[Tuple[str, str]]:
        """
        Extract Q&A pairs from FAQ page

        Returns:
            List of (question, answer_html) tuples
        """
        qa_pairs = []

        # Method 1: AWS ItemExpander structure (most common)
        item_expanders = soup.find_all('div', {'data-rg-n': 'ItemExpander'})

        if item_expanders:
            for expander in item_expanders:
                # Find question in button
                button = expander.find('button')
                if button:
                    # Extract question text (strip the icon/arrow elements)
                    question_span = button.find('span', {'data-rg-n': 'UtilityText'})
                    if question_span:
                        question = question_span.get_text(strip=True)
                    else:
                        # Fallback to button text
                        question = button.get_text(strip=True)

                    # Find answer content
                    # Answer is in a div with id starting with "content-"
                    aria_controls = button.get('aria-controls')
                    if aria_controls:
                        answer_div = expander.find('div', id=aria_controls)
                        if answer_div:
                            # Get the inner content div
                            content_div = answer_div.find('div')
                            if content_div:
                                answer_html = str(content_div)
                                qa_pairs.append((question, answer_html))

        # Method 2: Find questions starting with "Q:" (fallback for other formats)
        if not qa_pairs:
            questions = soup.find_all(string=re.compile(r'^\s*Q:', re.IGNORECASE))

            for q_text in questions:
                # Get the parent element
                q_parent = q_text.parent

                # Clean up question text
                question = re.sub(r'^\s*Q:\s*', '', str(q_text), flags=re.IGNORECASE).strip()

                # Find answer content
                answer_html = []
                current = q_parent.next_sibling

                # Collect answer elements until next question or end
                while current:
                    if isinstance(current, str):
                        current = current.next_sibling
                        continue

                    # Check if we hit another question
                    if current.name and current.get_text().strip().startswith('Q:'):
                        break

                    # Check if we hit a heading (often separates FAQ sections)
                    if current.name in ['h1', 'h2', 'h3', 'h4']:
                        break

                    # Add this element to answer
                    if current.name:
                        answer_html.append(str(current))

                    current = current.next_sibling

                if question and answer_html:
                    qa_pairs.append((question, ''.join(answer_html)))

        # Method 3: If no other format found, try dt/dd pairs
        if not qa_pairs:
            for dt in soup.find_all('dt'):
                dd = dt.find_next_sibling('dd')
                if dd:
                    question = dt.get_text().strip()
                    answer = str(dd)
                    qa_pairs.append((question, answer))

        return qa_pairs


class EPUBConverter:
    """Converts AWS FAQs to EPUB format"""

    def __init__(self, output_file: str = "aws_ai_practitioner_faqs.epub"):
        self.output_file = output_file
        self.book = epub.EpubBook()

        # Set metadata
        self.book.set_identifier('aws-ai-practitioner-faqs-2025')
        self.book.set_title('AWS AI Practitioner Exam - Service FAQs')
        self.book.set_language('en')
        self.book.add_author('Amazon Web Services')
        self.book.add_metadata('DC', 'description',
                               'Comprehensive FAQ collection for AWS AI Practitioner certification exam')
        self.book.add_metadata('DC', 'date', datetime.now().strftime('%Y-%m-%d'))

        # Add CSS
        self.css = epub.EpubItem(
            uid="style",
            file_name="style/style.css",
            media_type="text/css",
            content=EPUB_CSS
        )
        self.book.add_item(self.css)

        self.chapters = []
        self.spine = ['nav']

    def create_intro_chapter(self) -> epub.EpubHtml:
        """Create introduction chapter with study strategy"""
        intro_html = """
        <h1>AWS AI Practitioner Exam Study Guide</h1>

        <h2>About This Collection</h2>
        <p>This EPUB contains all AWS service FAQs organized by priority tier for the AWS AI Practitioner certification exam.</p>

        <h2>Reading Strategy</h2>

        <div class="tier-intro">
        <h3>Tier 1 Services (60-70% of time)</h3>
        <ul>
            <li>Read Bedrock FAQ completely (2-3 times if needed)</li>
            <li>Read SageMaker FAQ focusing on: training, deployment, monitoring, Clarify, Ground Truth, Canvas, JumpStart</li>
            <li>Read Amazon Q FAQ completely</li>
        </ul>
        </div>

        <div class="tier-intro">
        <h3>Tier 2 Services (20-30% of time)</h3>
        <ul>
            <li>Read the first 15-20 questions of each FAQ</li>
            <li>Focus on "What is it?" and "When should I use it?" questions</li>
            <li>Note specific use cases and differentiators</li>
        </ul>
        </div>

        <div class="tier-intro">
        <h3>Tier 3 Services (10% of time)</h3>
        <ul>
            <li>Skim for main use cases only</li>
            <li>Just understand what problem each service solves</li>
            <li>Don't memorize technical details</li>
        </ul>
        </div>

        <h2>Pro Tips</h2>
        <ul>
            <li>Take notes on when to use each service vs others</li>
            <li>Pay special attention to questions about pricing models (often tested)</li>
            <li>Look for integration patterns between services</li>
            <li>Note any limitations or best practices mentioned</li>
            <li>Questions starting with "When should I use..." are gold for the exam</li>
        </ul>

        <h2>Time Estimate</h2>
        <ul>
            <li>Tier 1: 4-6 hours</li>
            <li>Tier 2: 3-4 hours</li>
            <li>Tier 3: 1-2 hours</li>
            <li><strong>Total: 8-12 hours of focused FAQ reading</strong></li>
        </ul>
        """

        intro = epub.EpubHtml(
            title='Study Guide',
            file_name='intro.xhtml',
            lang='en'
        )
        intro.content = f'<html><head></head><body>{intro_html}</body></html>'
        intro.add_item(self.css)

        return intro

    def create_service_chapter(self, service: Dict, html_content: str) -> epub.EpubHtml:
        """Create a chapter for a single service"""
        # Clean HTML
        soup = HTMLCleaner.clean_html(html_content)
        soup = HTMLCleaner.extract_main_content(soup)

        # Extract Q&A pairs
        qa_pairs = HTMLCleaner.extract_qa_pairs(soup)

        # Build chapter HTML
        chapter_html = f"""
        <h1>{service['name']}</h1>
        <div class="service-header">
            <p class="category">{service['category']}</p>
            <p><em>Study Notes: {service['notes']}</em></p>
            <p><small>Source: <a href="{service['url']}">{service['url']}</a></small></p>
        </div>
        """

        if qa_pairs:
            for i, (question, answer) in enumerate(qa_pairs, 1):
                chapter_html += f"""
                <div class="qa-pair">
                    <h3 class="question">Q{i}: {question}</h3>
                    <div class="answer">{answer}</div>
                </div>
                """
        else:
            # Fallback: use cleaned soup content
            chapter_html += f"""
            <div class="content">
                {soup.get_text()}
            </div>
            """

        # Create chapter
        chapter = epub.EpubHtml(
            title=service['name'],
            file_name=f"{service['slug']}.xhtml",
            lang='en'
        )
        chapter.content = f'<html><head></head><body>{chapter_html}</body></html>'
        chapter.add_item(self.css)

        return chapter

    def add_tier_separator(self, tier_data: Dict) -> epub.EpubHtml:
        """Create a separator/intro page for each tier"""
        tier_html = f"""
        <h1>Part {tier_data['tier']}: {tier_data['name']}</h1>
        <div class="tier-intro">
            <p>{tier_data['description']}</p>
        </div>
        """

        separator = epub.EpubHtml(
            title=f"Tier {tier_data['tier']}: {tier_data['name']}",
            file_name=f"tier_{tier_data['tier']}_intro.xhtml",
            lang='en'
        )
        separator.content = f'<html><head></head><body>{tier_html}</body></html>'
        separator.add_item(self.css)

        return separator

    def build_epub(self, services_data: Dict, cache_dir: str = "cache"):
        """Build the complete EPUB from cached HTML files"""
        cache_path = Path(cache_dir)

        # Add intro chapter
        print("Creating introduction chapter...")
        intro = self.create_intro_chapter()
        self.book.add_item(intro)
        self.chapters.append(intro)
        self.spine.append(intro)

        # Process each tier
        total_services = sum(len(tier['services']) for tier in services_data['tiers'])

        with tqdm(total=total_services, unit="service") as pbar:
            for tier_data in services_data['tiers']:
                # Add tier separator
                pbar.set_description(f"Creating Tier {tier_data['tier']} intro")
                tier_intro = self.add_tier_separator(tier_data)
                self.book.add_item(tier_intro)
                self.chapters.append(tier_intro)
                self.spine.append(tier_intro)

                # Process each service in tier
                tier_chapters = []
                for service in tier_data['services']:
                    pbar.set_description(f"Converting {service['name']}")

                    # Load cached HTML
                    cache_file = cache_path / f"{service['slug']}.html"

                    if not cache_file.exists():
                        tqdm.write(f"⚠ Warning: {service['name']} not found in cache, skipping")
                        pbar.update(1)
                        continue

                    with open(cache_file, 'r', encoding='utf-8') as f:
                        html_content = f.read()

                    # Create chapter
                    service['tier'] = tier_data['tier']
                    service['tier_name'] = tier_data['name']
                    chapter = self.create_service_chapter(service, html_content)

                    self.book.add_item(chapter)
                    tier_chapters.append(chapter)
                    self.spine.append(chapter)

                    pbar.update(1)

                # Add tier chapters to main chapters list
                self.chapters.extend(tier_chapters)

        # Build table of contents
        self._build_toc(services_data)

        # Set spine
        self.book.spine = self.spine

        # Write EPUB
        print(f"\nWriting EPUB to {self.output_file}...")
        epub.write_epub(self.output_file, self.book)

        print(f"✓ EPUB created successfully: {Path(self.output_file).absolute()}")

    def _build_toc(self, services_data: Dict):
        """Build hierarchical table of contents"""
        toc = []

        # Add intro
        toc.append(self.chapters[0])

        # Build nested TOC by tier
        chapter_index = 1  # Start after intro

        for tier_data in services_data['tiers']:
            tier_intro = self.chapters[chapter_index]
            chapter_index += 1

            # Get service chapters for this tier
            tier_chapters = []
            for _ in tier_data['services']:
                if chapter_index < len(self.chapters):
                    tier_chapters.append(self.chapters[chapter_index])
                    chapter_index += 1

            # Add as nested section
            toc.append((tier_intro, tier_chapters))

        self.book.toc = toc

        # Add navigation files
        self.book.add_item(epub.EpubNcx())
        self.book.add_item(epub.EpubNav())


def parse_args():
    """Parse command-line arguments"""
    parser = argparse.ArgumentParser(
        description="Convert cached AWS FAQ pages to EPUB format",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--cache-dir',
        default='cache',
        help='Directory containing cached HTML files (default: cache)'
    )

    parser.add_argument(
        '--services-file',
        default='services.json',
        help='Path to services.json file (default: services.json)'
    )

    parser.add_argument(
        '--output',
        '-o',
        default='aws_ai_practitioner_faqs.epub',
        help='Output EPUB file name (default: aws_ai_practitioner_faqs.epub)'
    )

    return parser.parse_args()


def main():
    """Main entry point"""
    args = parse_args()

    # Check if services.json exists
    if not Path(args.services_file).exists():
        print(f"Error: {args.services_file} not found!")
        return 1

    # Check if cache directory exists
    if not Path(args.cache_dir).exists():
        print(f"Error: Cache directory '{args.cache_dir}' not found!")
        print("Run fetch_aws_faqs.py first to download the FAQs.")
        return 1

    # Load services data
    try:
        with open(args.services_file, 'r') as f:
            services_data = json.load(f)
    except Exception as e:
        print(f"Error loading services: {e}")
        return 1

    # Print summary
    print(f"{'='*60}")
    print(f"AWS FAQ to EPUB Converter")
    print(f"{'='*60}")
    print(f"Services file: {args.services_file}")
    print(f"Cache dir:     {args.cache_dir}")
    print(f"Output file:   {args.output}")
    print(f"{'='*60}\n")

    # Create converter and build EPUB
    converter = EPUBConverter(output_file=args.output)
    converter.build_epub(services_data, cache_dir=args.cache_dir)

    print(f"\n{'='*60}")
    print(f"✓ Conversion complete!")
    print(f"  EPUB file: {Path(args.output).absolute()}")
    print(f"{'='*60}")

    return 0


if __name__ == "__main__":
    exit(main())
