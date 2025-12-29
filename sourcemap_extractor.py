#!/usr/bin/env python3
"""
Source Map Extractor Tool
Crawls a domain for JavaScript files and extracts source maps using sourcemapper
"""

import argparse
import subprocess
import sys
import os
import re
from urllib.parse import urlparse, urljoin
from collections import deque
import requests
from bs4 import BeautifulSoup


class SourceMapExtractor:
    def __init__(self, domain, output_dir="output", max_depth=3, verbose=False, custom_headers=None):
        self.domain = domain
        self.output_dir = output_dir
        self.max_depth = max_depth
        self.verbose = verbose
        self.custom_headers = custom_headers or {}
        self.visited_urls = set()
        self.js_urls = set()
        self.root_domain = self._extract_root_domain(domain)
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
    def _get_headers(self):
        """Get headers with custom headers merged"""
        default_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        # Merge custom headers, they take precedence
        return {**default_headers, **self.custom_headers}
    
    def _extract_root_domain(self, domain):
        """Extract root domain from subdomain (e.g., sub.domain.com -> domain, mail.bitel.com.pe -> bitel)"""
        # Remove protocol if present
        if '://' in domain:
            domain = domain.split('://')[1]
        
        # Remove path if present
        domain = domain.split('/')[0]
        
        # Split by dots and get the root domain
        parts = domain.split('.')
        
        # Handle country-code TLDs (e.g., .com.pe, .co.uk, .com.br, etc.)
        # If we have 4+ parts (e.g., mail.bitel.com.pe), check if second-to-last is a common gTLD
        common_gtlds = ['com', 'org', 'net', 'edu', 'gov', 'mil', 'co']
        
        if len(parts) >= 4 and parts[-2] in common_gtlds:
            # Country-code TLD: return third from end (e.g., 'bitel' from mail.bitel.com.pe)
            return parts[-3]
        elif len(parts) >= 2:
            # Regular TLD: return second from end (e.g., 'domain' from sub.domain.com)
            return parts[-2]
        
        return domain
    
    def _is_valid_url(self, url):
        """Check if URL is valid and belongs to the target domain"""
        try:
            parsed = urlparse(url)
            return bool(parsed.netloc) and bool(parsed.scheme)
        except:
            return False
    
    def _should_crawl_domain(self, url):
        """Check if URL contains the root domain"""
        try:
            parsed = urlparse(url)
            hostname = parsed.netloc.lower()
            return self.root_domain.lower() in hostname
        except:
            return False
    
    def _get_js_from_html(self, url, html_content):
        """Extract JavaScript URLs from HTML content"""
        js_urls = set()
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Find script tags with src attribute
        for script in soup.find_all('script', src=True):
            js_url = urljoin(url, script['src'])
            if self._should_crawl_domain(js_url) and js_url.endswith('.js'):
                js_urls.add(js_url)
        
        # Find inline script tags with source map references
        for script in soup.find_all('script'):
            if script.string:
                # Look for sourceMappingURL in inline scripts
                if '//# sourceMappingURL=' in script.string:
                    match = re.search(r'//# sourceMappingURL=(.+)', script.string)
                    if match:
                        map_url = urljoin(url, match.group(1).strip())
                        if self._should_crawl_domain(map_url):
                            js_urls.add(map_url)
        
        return js_urls
    
    def _find_js_in_page(self, url, depth=0):
        """Crawl a page and find JavaScript files"""
        if depth > self.max_depth or url in self.visited_urls:
            return
        
        self.visited_urls.add(url)
        
        if self.verbose:
            print(f"[*] Crawling: {url} (depth: {depth})")
        
        try:
            headers = self._get_headers()
            response = requests.get(url, headers=headers, timeout=10, verify=False)
            response.raise_for_status()
            
            # If it's a JavaScript file, add it directly
            if url.endswith('.js'):
                self.js_urls.add(url)
                return
            
            # If it's HTML, parse it for JS files
            if 'text/html' in response.headers.get('Content-Type', ''):
                js_found = self._get_js_from_html(url, response.text)
                self.js_urls.update(js_found)
                
                # Find more links to crawl
                soup = BeautifulSoup(response.text, 'html.parser')
                for link in soup.find_all('a', href=True):
                    next_url = urljoin(url, link['href'])
                    if (self._is_valid_url(next_url) and 
                        self._should_crawl_domain(next_url) and
                        next_url not in self.visited_urls):
                        self._find_js_in_page(next_url, depth + 1)
        
        except requests.exceptions.RequestException as e:
            if self.verbose:
                print(f"[!] Error crawling {url}: {e}")
    
    def load_js_from_file(self, filepath):
        """Load JavaScript URLs from a file"""
        print(f"[+] Loading JavaScript URLs from file: {filepath}")
        
        try:
            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        # Validate URL
                        if self._is_valid_url(line):
                            self.js_urls.add(line)
                        elif self.verbose:
                            print(f"[!] Skipping invalid URL: {line}")
            
            print(f"[+] Loaded {len(self.js_urls)} JavaScript URLs from file")
            if self.verbose:
                for js_url in self.js_urls:
                    print(f"    - {js_url}")
            
            return self.js_urls
        except FileNotFoundError:
            print(f"[!] File not found: {filepath}")
            return set()
        except Exception as e:
            print(f"[!] Error reading file: {e}")
            return set()
    
    def crawl(self):
        """Start crawling from the main domain"""
        start_url = f"https://{self.domain}"
        if not start_url.startswith(('http://', 'https://')):
            start_url = f"https://{start_url}"
        
        print(f"[+] Starting crawl of {start_url}")
        print(f"[+] Looking for JS files containing '{self.root_domain}' in hostname")
        
        self._find_js_in_page(start_url)
        
        print(f"\n[+] Found {len(self.js_urls)} JavaScript files")
        if self.verbose:
            for js_url in self.js_urls:
                print(f"    - {js_url}")
        
        return self.js_urls
    
    def check_sourcemapper(self):
        """Check if sourcemapper is installed"""
        try:
            result = subprocess.run(['sourcemapper'], 
                                   capture_output=True, 
                                   text=True,
                                   timeout=5)
            return True  # If sourcemapper runs without error, it's installed
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def install_sourcemapper(self):
        """Install sourcemapper using go install"""
        print("\n[*] sourcemapper not found. Attempting to install...")
        
        # Check if Go is installed
        try:
            go_version = subprocess.run(['go', 'version'], 
                                       capture_output=True, 
                                       text=True,
                                       timeout=5)
            if go_version.returncode != 0:
                print("[!] Go is not installed. Please install Go from https://golang.org/dl/")
                return False
            print(f"[+] Found Go: {go_version.stdout.strip()}")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            print("[!] Go is not installed. Please install Go from https://golang.org/dl/")
            return False
        
        # Install sourcemapper
        try:
            print("[*] Running: go install github.com/denandz/sourcemapper@latest")
            install_result = subprocess.run(
                ['go', 'install', 'github.com/denandz/sourcemapper@latest'],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if install_result.returncode == 0:
                print("[+] sourcemapper installed successfully!")
                
                # Check GOPATH
                gopath_result = subprocess.run(['go', 'env', 'GOPATH'],
                                             capture_output=True,
                                             text=True,
                                             timeout=5)
                if gopath_result.returncode == 0:
                    gopath = gopath_result.stdout.strip()
                    gobin = os.path.join(gopath, 'bin')
                    print(f"[!] Make sure {gobin} is in your PATH")
                
                return True
            else:
                print(f"[!] Failed to install sourcemapper: {install_result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            print("[!] Installation timed out")
            return False
        except Exception as e:
            print(f"[!] Error installing sourcemapper: {e}")
            return False
    
    def extract_sourcemaps(self):
        """Run sourcemapper on all found JavaScript files"""
        if not self.js_urls:
            print("[!] No JavaScript files found to process")
            return
        
        # Check if sourcemapper is installed
        if not self.check_sourcemapper():
            if not self.install_sourcemapper():
                print("\n[!] Cannot proceed without sourcemapper. Please install it manually:")
                print("    go install github.com/denandz/sourcemapper@latest")
                return
        
        print(f"\n[+] Extracting source maps to: {self.output_dir}")
        
        # Create a temporary file with all JS URLs
        js_list_file = os.path.join(self.output_dir, 'js_urls.txt')
        with open(js_list_file, 'w') as f:
            for js_url in self.js_urls:
                f.write(f"{js_url}\n")
        
        print(f"[+] Saved JS URLs to: {js_list_file}")
        
        # Run sourcemapper for each JS file
        success_count = 0
        for js_url in self.js_urls:
            try:
                print(f"\n[*] Processing: {js_url}")
                cmd = ['sourcemapper', '-output', self.output_dir, '-jsurl', js_url]
                
                result = subprocess.run(cmd,
                                      capture_output=True,
                                      text=True,
                                      timeout=500)  # 500 seconds for large JS files
                
                if result.returncode == 0:
                    print(f"[+] Successfully extracted from {js_url}")
                    success_count += 1
                else:
                    if self.verbose or result.stderr:
                        print(f"[!] Failed to extract from {js_url}")
                        if result.stderr:
                            print(f"    Error: {result.stderr}")
                    elif not self.verbose:
                        print(f"[!] Failed to extract from {js_url} (no source map found or other error)")
            
            except subprocess.TimeoutExpired:
                print(f"[!] Timeout processing {js_url} (exceeded 500 seconds)")
                print(f"    This file may be too large or the source map may not exist")
            except Exception as e:
                print(f"[!] Error processing {js_url}: {e}")
        
        print(f"\n[+] Extraction complete!")
        print(f"[+] Successfully processed {success_count}/{len(self.js_urls)} JavaScript files")
        print(f"[+] Output directory: {os.path.abspath(self.output_dir)}")


def main():
    parser = argparse.ArgumentParser(
        description='Source Map Extractor - Crawl domains and extract JavaScript source maps',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Crawl a domain
  python sourcemap_extractor.py -d sub.domain.com
  python sourcemap_extractor.py -d example.com -o output_dir -v
  python sourcemap_extractor.py -d app.example.com --max-depth 5
  
  # Use authentication headers
  python sourcemap_extractor.py -d app.example.com -H "Cookie: session=abc123"
  python sourcemap_extractor.py -d api.example.com -H "Authorization: Bearer token" -v
  python sourcemap_extractor.py -d app.example.com -H "Cookie: session=abc" -H "X-API-Key: key123"
  
  # Use a JS URL list file
  python sourcemap_extractor.py -l js_urls.txt -o output_dir
  python sourcemap_extractor.py --js-list my_urls.txt -v
        """
    )
    
    # Create mutually exclusive group for input methods
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('-d', '--domain',
                            help='Target domain to crawl (e.g., sub.domain.com)')
    input_group.add_argument('-l', '--js-list',
                            help='File containing list of JavaScript URLs (one per line)')
    
    parser.add_argument('-o', '--output', default=None,
                       help='Output directory for extracted source maps (default: domain name or "output")')
    parser.add_argument('--max-depth', type=int, default=3,
                       help='Maximum crawl depth (default: 3, only used with -d)')
    parser.add_argument('-H', '--header', action='append', dest='headers',
                       help='Add custom header (e.g., -H "Cookie: session=abc" -H "Authorization: Bearer token")')
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Enable verbose output')
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("Source Map Extractor - Bug Bounty Tool")
    print("=" * 70)
    
    # Disable SSL warnings
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # Use domain if provided, otherwise use empty string for file-based input
    domain = args.domain if args.domain else ''
    
    # Determine output directory
    if args.output:
        output_dir = args.output
    elif args.domain:
        # Use domain name as output directory
        output_dir = args.domain.replace('://', '_').replace('/', '_')
    else:
        # Use JS list filename (without extension) as output directory
        output_dir = os.path.splitext(os.path.basename(args.js_list))[0]
    
    # Parse custom headers
    custom_headers = {}
    if args.headers:
        for header in args.headers:
            if ':' in header:
                key, value = header.split(':', 1)
                custom_headers[key.strip()] = value.strip()
            else:
                print(f"[!] Warning: Invalid header format '{header}', should be 'Name: Value'")
    
    if custom_headers and args.verbose:
        print("[+] Using custom headers:")
        for key, value in custom_headers.items():
            # Mask sensitive values
            display_value = value if len(value) < 20 else value[:10] + '...' + value[-5:]
            print(f"    {key}: {display_value}")
    
    extractor = SourceMapExtractor(
        domain=domain,
        output_dir=output_dir,
        max_depth=args.max_depth,
        verbose=args.verbose,
        custom_headers=custom_headers
    )
    
    # Load JavaScript URLs from file or crawl domain
    if args.js_list:
        extractor.load_js_from_file(args.js_list)
    else:
        # Crawl for JavaScript files
        extractor.crawl()
    
    # Extract source maps
    extractor.extract_sourcemaps()


if __name__ == '__main__':
    main()
