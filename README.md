# AWS FAQ to EPUB Converter

Convert AWS service FAQ pages to EPUB format for offline reading on your Kindle or e-reader.

This project fetches AWS AI/ML service FAQs and converts them into a well-formatted EPUB file, organized by priority tier for the AWS AI Practitioner certification exam.

## Features

- **Two-stage workflow**: Fetch HTML pages first, then convert to EPUB
- **Resume capability**: Skip already-downloaded pages if interrupted
- **Progress indicators**: Visual progress bars for downloads and conversions
- **Kindle-optimized**: Clean formatting with CSS styling for great readability
- **Organized by tier**: Content structured by priority (Critical, High Priority, Medium Priority)
- **Caching**: Downloaded HTML saved locally for faster re-conversion
- **Flexible filtering**: Download only specific tiers if needed

## Prerequisites

- Python 3.8 or higher
- Internet connection (for downloading FAQs)

## Installation

1. Clone or download this project
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Quick Start

### Step 1: Download FAQ Pages

Download all AWS service FAQs:

```bash
python fetch_aws_faqs.py
```

This will:
- Fetch all 24 AWS service FAQ pages
- Save them to the `cache/` directory
- Show progress as it downloads
- Skip already-downloaded files (resume-friendly)

### Step 2: Convert to EPUB

Convert cached HTML to EPUB:

```bash
python convert_to_epub.py
```

This will:
- Read all cached HTML files
- Parse and clean the content
- Create a single EPUB file: `aws_ai_practitioner_faqs.epub`
- Organize content by tier with proper chapter structure

### Step 3: Transfer to Kindle

**Option A: USB Transfer**
1. Connect your Kindle via USB
2. Copy `aws_ai_practitioner_faqs.epub` to the `Documents` folder
3. Safely eject your Kindle

**Option B: Email to Kindle**
1. Convert EPUB to MOBI first (if needed):
   ```bash
   # Using calibre's ebook-convert tool
   ebook-convert aws_ai_practitioner_faqs.epub aws_ai_practitioner_faqs.mobi
   ```
2. Email the file to your Kindle email address
3. Find your Kindle email in Amazon account settings

**Option C: Send to Kindle App**
- Most modern Kindles support EPUB natively (2022+)
- Use Amazon's "Send to Kindle" desktop app

## Advanced Usage

### Two Fetching Methods

This project provides **two different fetching methods**:

#### Method 1: httpx (Default - Recommended)
**File:** `fetch_aws_faqs.py`

✅ **Pros:**
- Fast (< 1 second per page)
- Simple and lightweight
- No browser dependencies
- **Already captures ALL content** (AWS FAQ accordions are server-rendered)

❌ **Cons:**
- Doesn't execute JavaScript (not needed for AWS FAQs)

**Use this method** for AWS FAQ pages (default choice).

#### Method 2: Playwright (Alternative)
**File:** `fetch_aws_faqs_playwright.py`

✅ **Pros:**
- Full browser automation
- Clicks "Expand all" buttons automatically
- Guaranteed to capture JavaScript-rendered content
- Handles complex dynamic pages

❌ **Cons:**
- Slower (2-5 seconds per page)
- Requires Chromium browser (~200MB)
- More complex setup
- **Overkill for AWS FAQ pages**

**Use this method** only if you encounter other sites with truly dynamic content, or want extra assurance.

#### Installation for Playwright Method

```bash
# Install additional dependencies
pip install -r requirements-playwright.txt

# Install browser
playwright install chromium

# Use it
python fetch_aws_faqs_playwright.py
```

**Verification Note:** We tested both methods and confirmed they extract the same content. The httpx method works perfectly for AWS FAQ pages.

### Fetch Specific Tiers Only

Download only Tier 1 (Critical Services):

```bash
python fetch_aws_faqs.py --tier 1
```

Download Tier 1 and Tier 2:

```bash
python fetch_aws_faqs.py --tier 1 2
```

### Force Re-download

Re-download all FAQs even if cached:

```bash
python fetch_aws_faqs.py --force
```

### Custom Cache Directory

Use a custom directory for caching:

```bash
python fetch_aws_faqs.py --cache-dir my_custom_cache
python convert_to_epub.py --cache-dir my_custom_cache
```

### Custom Output Filename

Specify a different output EPUB filename:

```bash
python convert_to_epub.py --output my_aws_study_guide.epub
```

### Adjust Download Settings

Control timeout and delay between requests:

```bash
python fetch_aws_faqs.py --timeout 60 --delay 2.0
```

## Command Reference

### fetch_aws_faqs.py

```
usage: fetch_aws_faqs.py [-h] [--force] [--tier {1,2,3} [{1,2,3} ...]]
                         [--cache-dir CACHE_DIR] [--services-file SERVICES_FILE]
                         [--timeout TIMEOUT] [--delay DELAY]

Options:
  --force                Force re-download even if already cached
  --tier {1,2,3}        Download only specific tier(s)
  --cache-dir DIR       Directory to store cached HTML (default: cache)
  --services-file FILE  Path to services.json (default: services.json)
  --timeout SECONDS     HTTP request timeout (default: 30)
  --delay SECONDS       Delay between requests (default: 1.0)
```

### convert_to_epub.py

```
usage: convert_to_epub.py [-h] [--cache-dir CACHE_DIR]
                          [--services-file SERVICES_FILE] [--output OUTPUT]

Options:
  --cache-dir DIR       Directory with cached HTML files (default: cache)
  --services-file FILE  Path to services.json (default: services.json)
  --output FILE         Output EPUB filename (default: aws_ai_practitioner_faqs.epub)
```

## Project Structure

```
Study-Plan/
├── fetch_aws_faqs.py           # Downloads FAQ pages
├── convert_to_epub.py          # Converts HTML to EPUB
├── services.json               # Service definitions with URLs
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── cache/                      # Cached HTML files (created automatically)
│   ├── bedrock.html
│   ├── sagemaker.html
│   ├── metadata.json          # Download metadata
│   └── ...
└── aws_ai_practitioner_faqs.epub  # Final EPUB output
```

## Services Included

### Tier 1: Critical Services (5 services)
- Amazon Bedrock
- Amazon SageMaker
- Amazon Q
- Amazon Q Developer
- Amazon Q Business

### Tier 2: High Priority Services (7 services)
- Amazon Comprehend (NLP)
- Amazon Translate (NLP)
- Amazon Lex (NLP)
- Amazon Polly (Speech)
- Amazon Transcribe (Speech)
- Amazon Rekognition (Vision)
- Amazon Textract (Vision)

### Tier 3: Medium Priority Services (10 services)
- Amazon SageMaker Feature Store
- Amazon Augmented AI (A2I)
- AWS DeepRacer
- Amazon Personalize
- Amazon Forecast
- Amazon Fraud Detector
- Amazon Kendra
- Amazon Lookout for Metrics
- Amazon Lookout for Vision
- Amazon Lookout for Equipment

**Total: 24 AWS AI/ML services**

## Study Strategy

The EPUB includes a built-in study guide with these recommendations:

### Time Allocation
- **Tier 1 (60-70%)**: 4-6 hours - Read completely, multiple times if needed
- **Tier 2 (20-30%)**: 3-4 hours - First 15-20 questions, focus on use cases
- **Tier 3 (10%)**: 1-2 hours - Skim for main use cases only

### Pro Tips
- Pay attention to "When should I use..." questions
- Note pricing models (frequently tested)
- Understand service integration patterns
- Identify limitations and best practices

## Troubleshooting

### "Error: services.json not found"
Make sure you're running the scripts from the `Study-Plan` directory.

### "Cache directory not found"
Run `fetch_aws_faqs.py` first to download the FAQ pages before converting.

### Download fails for specific service
- Check your internet connection
- The script will retry once automatically
- Check `cache/metadata.json` for error details
- Use `--force` to re-download failed pages

### EPUB looks wrong on Kindle
- Ensure you're using a recent Kindle model (EPUB support added in 2022)
- For older Kindles, convert to MOBI using Calibre
- Check that the conversion completed without errors

### Missing Q&A pairs in EPUB
Some AWS FAQ pages may use different HTML structures. The converter tries multiple parsing methods, but occasionally may fall back to plain text. Check the cached HTML file to verify the source content.

## Customization

### Modifying the Service List

Edit `services.json` to add/remove services or change organization:

```json
{
  "tiers": [
    {
      "tier": 1,
      "name": "Critical Services",
      "services": [
        {
          "name": "Your Service Name",
          "category": "Category",
          "url": "https://aws.amazon.com/service/faqs/",
          "slug": "service-slug",
          "notes": "Study notes"
        }
      ]
    }
  ]
}
```

### Modifying EPUB Styling

Edit the `EPUB_CSS` constant in `convert_to_epub.py` to customize:
- Fonts
- Colors
- Spacing
- Layout

## Dependencies

- **httpx**: Modern HTTP client for fetching pages
- **beautifulsoup4**: HTML parsing
- **lxml**: Fast XML/HTML parser
- **ebooklib**: EPUB creation library
- **tqdm**: Progress bars

## License

This project is for personal educational use. AWS service documentation and FAQs are property of Amazon Web Services.

## Contributing

Feel free to:
- Add more AWS services to `services.json`
- Improve HTML parsing for better Q&A extraction
- Enhance EPUB styling
- Add new features

## Acknowledgments

- Service list and study strategy based on AWS AI Practitioner exam preparation materials
- FAQ content © Amazon Web Services

## Tips for Exam Preparation

1. **Read actively**: Take notes as you go through the EPUB
2. **Focus on differences**: Understand when to use Service A vs Service B
3. **Practice with real exams**: FAQs are great, but practice tests calibrate you to question style
4. **Review pricing**: Many exam questions involve cost optimization
5. **Understand integrations**: How services work together is frequently tested

Good luck with your AWS AI Practitioner certification!

---

**Created**: 2025-11-18
**Version**: 1.0
**Python**: 3.8+
