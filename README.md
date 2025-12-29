# Source Map Extractor

A bug bounty tool that crawls domains for JavaScript files and extracts source maps using [sourcemapper](https://github.com/denandz/sourcemapper).

## Features

- � **Recommended: Direct JS URL List** (`-l`) - Most accurate method for targeting specific files
- 🔍 **Smart Crawling** (`-d`) - Automatically discovers JavaScript files from a target domain
- 📝 **Flexible Input**: Accept domain for crawling OR a file with JS URLs list
- 🎯 **Domain Filtering**: Only processes JS files that contain the root domain in their hostname
- 🔐 **Authentication Support**: Add custom headers (Cookie, Authorization) for authenticated crawling
- 🤖 **Auto-Install**: Automatically installs `sourcemapper` if not present
- 📦 **Batch Processing**: Extracts source maps from all discovered JavaScript files
- 🔧 **Configurable**: Adjustable crawl depth and output directory

## Prerequisites

- Python 3.7+
- Go (for sourcemapper installation)

## Installation

1. Clone or download this tool:
```bash
cd d:\Tools\Utils\SourceMapperExtractor
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. The tool will automatically install `sourcemapper` when you first run it. If automatic installation fails, install it manually:
```bash
go install github.com/denandz/sourcemapper@latest
```

Make sure `$GOPATH/bin` (or `%GOPATH%\bin` on Windows) is in your PATH.

## Usage

### Recommended: Use JS URL List (Most Accurate)

For the best results, manually collect JavaScript URLs from the target and use the `-l` option:

**Step 1: Collect JS URLs**
- Use browser DevTools (Network tab)
- Use tools like `waybackurls`, `gau`, or `katana`
- Manually inspect the application

**Step 2: Create a file with URLs** (`js_urls.txt`):
```
https://example.com/assets/app.js
https://cdn.example.com/bundle.js
https://api.example.com/main.js
```

**Step 3: Run the tool**:
```bash
python sourcemap_extractor.py -l js_urls.txt
```

### Alternative: Domain Crawling (Automatic Discovery)

**Method 1: Crawl a domain**
```bash
python sourcemap_extractor.py -d sub.domain.com
```

**With authentication headers** (for logged-in areas):
```bash
python sourcemap_extractor.py -d app.example.com -H "Cookie: session=abc123"
```

### Advanced Usage

```bash
# Domain crawling with options
python sourcemap_extractor.py -d example.com -o my_output -v

# Adjust crawl depth (default: 3)
python sourcemap_extractor.py -d api.example.com --max-depth 5

# Use JS list file with verbose output
python sourcemap_extractor.py -l my_urls.txt -o output -v

# Multiple authentication headers
python sourcemap_extractor.py -d app.example.com -H "Cookie: session=abc" -H "Authorization: Bearer token123"
```

### Command-Line Options

```
Input (choose one):
-d, --domain DOMAIN       Target domain to crawl
-l, --js-list FILE        File containing JavaScript URLs (one per line)

Options:
-o, --output DIR          Output directory (default: output)
--max-depth DEPTH         Maximum crawl depth (default: 3, only for -d)
-v, --verbose             Enable verbose output
-h, --help                Show help message
```

### JS List File Format

When using `-l` option, create a text file with one JavaScript URL per line:

```
# Comments start with #
https://example.com/assets/main.js
https://cdn.example.com/bundle.js
https://api.example.com/app.js
```

## How It Works

### Method 1: Domain Crawling (`-d`)

1. **Domain Input**: You provide a domain like `sub.domain.com`
2. **Root Domain Extraction**: The tool extracts the root domain (e.g., `domain` from `sub.domain.com`)
3. **Crawling**: Starts crawling from the target domain, finding all links
4. **JS Discovery**: Identifies all JavaScript files that contain the root domain in their hostname
5. **Filtering**: Only includes JS files from hosts like:
   - `sub.domain.com`
   - `cdn.domain.com`
   - `api.domain.net` (contains "domain")
6. **Source Map Extraction**: Uses `sourcemapper` to extract source code from each JS file
7. **Output**: Saves all extracted source code to the output directory

### Method 2: JS List File (`-l`)

1. **File Input**: You provide a text file containing JavaScript URLs
2. **URL Loading**: The tool reads and validates each URL from the file
3. **Comment Support**: Lines starting with `#` are ignored
4. **Source Map Extraction**: Uses `sourcemapper` to extract source code from each JS file
5. **Output**: Saves all extracted source code to the output directory

## Example

```bash
python sourcemap_extractor.py -d app.bugcrowd.com -v
```

Output:
```
======================================================================
Source Map Extractor - Bug Bounty Tool
======================================================================
[+] Starting crawl of https://app.bugcrowd.com
[+] Looking for JS files containing 'bugcrowd' in hostname
[*] Crawling: https://app.bugcrowd.com (depth: 0)
[*] Crawling: https://app.bugcrowd.com/about (depth: 1)
...

[+] Found 15 JavaScript files
[+] Saved JS URLs to: output\js_urls.txt

[*] Processing: https://app.bugcrowd.com/assets/main.js
[+] Successfully extracted from https://app.bugcrowd.com/assets/main.js
...

[+] Extraction complete!
[+] Successfully processed 12/15 JavaScript files
[+] Output directory: d:\Tools\Utils\SourceMapperExtractor\output
```

## Output Structure

The tool creates the following structure:

```
output/
├── js_urls.txt           # List of all discovered JS URLs
├── domain1.com/          # Extracted source code organized by domain
│   ├── src/
│   │   ├── components/
│   │   └── utils/
│   └── ...
└── domain2.com/
    └── ...
```

## Bug Bounty Tips

### Recommended Workflow

**For Maximum Accuracy:**
1. **Use the `-l` option** with manually collected JS URLs
2. Gather JS URLs using:
   - Browser DevTools Network tab
   - `waybackurls https://example.com | grep '\.js$'`
   - `gau example.com | grep '\.js$'`
   - `katana -u https://example.com -f jspath`
3. Save URLs to a file and run: `python sourcemap_extractor.py -l urls.txt`

**Why `-l` is better than `-d`:**
- ✅ More accurate - you control exactly which files to extract
- ✅ Faster - no crawling overhead
- ✅ No depth limitations - get JS from any page depth
- ✅ Works with Single Page Applications (SPA) that load JS dynamically
- ✅ Can include JS from external CDNs or different domains

**When to use `-d` (domain crawling):**
- Quick reconnaissance on a new target
- When you want automatic discovery
- For simple multi-page applications

### What to Look For

- **Check for sensitive data**: Look for API keys, credentials, internal URLs
- **Review commented code**: Developers often leave useful information in comments
- **Analyze logic**: Understanding the frontend logic can help find vulnerabilities
- **Look for hidden endpoints**: Source maps often reveal API endpoints not visible in production
- **Check for debug code**: Development code sometimes contains security issues

## Troubleshooting

### Recommended: Combine with Other Tools

```bash
# Collect JS URLs with waybackurls
waybackurls https://example.com | grep '\.js$' > js_urls.txt
python sourcemap_extractor.py -l js_urls.txt

# Collect JS URLs with gau
gau example.com | grep '\.js$' | sort -u > js_urls.txt
python sourcemap_extractor.py -l js_urls.txt

# Collect JS URLs with katana
katana -u https://example.com -f jspath -o js_urls.txt
python sourcemap_extractor.py -l js_urls.txt
```

### sourcemapper not found
If automatic installation fails:
```bash
go install github.com/denandz/sourcemapper@latest
```

Make sure Go is installed and `$GOPATH/bin` is in your PATH.

### Go not installed
Download and install Go from: https://golang.org/dl/

### SSL Certificate Errors
The tool disables SSL verification by default for testing purposes. For production use, consider enabling SSL verification.

### No JavaScript files found
- Try increasing `--max-depth`
- Enable `-v` for verbose output to see what's being crawled
- Verify the domain is accessible
- Check if JS files are loaded from different domains

## Disclaimer

This tool is for educational and authorized security testing purposes only. Always ensure you have permission before testing any domain. Unauthorized access to computer systems is illegal.

## License

MIT License - Feel free to use and modify for your bug bounty hunting!

## Credits

- Uses [sourcemapper](https://github.com/denandz/sourcemapper) by denandz for extracting source maps
- Built for the bug bounty community 🐛💰
