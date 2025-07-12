#!/usr/bin/env python3
"""
Enhanced NSE India Derivatives Reports Scraper
Features better anti-bot measures and additional functionality
"""

import requests
from bs4 import BeautifulSoup
import re
import os
import time
import random
from urllib.parse import urljoin, urlparse, parse_qs
from datetime import datetime
import json
import logging
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancedNSEDerivativesScraper:
    def __init__(self):
        self.base_url = "https://www.nseindia.com"
        self.target_url = "https://www.nseindia.com/all-reports-derivatives"
        self.archives_url = "https://archives.nseindia.com"
        self.session = requests.Session()
        
        # Enhanced headers to mimic real browser
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'DNT': '1',
            'Sec-CH-UA': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'Sec-CH-UA-Mobile': '?0',
            'Sec-CH-UA-Platform': '"Windows"',
        }
        
        # Configure session with retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        self.session.headers.update(self.headers)
        self.download_dir = "nse_derivatives_downloads"
        
        # Known NSE derivative report URLs (fallback)
        self.known_report_urls = [
            "https://archives.nseindia.com/content/historical/DERIVATIVES/",
            "https://archives.nseindia.com/content/derivatives/",
            "https://www.nseindia.com/api/reports",
            "https://www.nseindia.com/api/historical-data",
        ]
        
    def setup_download_directory(self):
        """Create download directory if it doesn't exist"""
        Path(self.download_dir).mkdir(exist_ok=True)
        
    def random_delay(self, min_delay=1, max_delay=3):
        """Add random delay to mimic human behavior"""
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)
        
    def fetch_page(self, url, timeout=60):
        """Fetch the webpage content with enhanced error handling"""
        try:
            logger.info(f"Fetching page: {url}")
            
            # Add random delay before request
            self.random_delay(0.5, 2)
            
            response = self.session.get(url, timeout=timeout)
            
            # Check if we got blocked
            if response.status_code == 403:
                logger.warning(f"Access forbidden (403) for {url}")
                return None
            elif response.status_code == 429:
                logger.warning(f"Rate limited (429) for {url}")
                time.sleep(10)  # Wait longer for rate limiting
                return None
            
            response.raise_for_status()
            return response.text
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching page {url}")
            return None
        except requests.exceptions.ConnectionError:
            logger.error(f"Connection error fetching page {url}")
            return None
        except requests.RequestException as e:
            logger.error(f"Error fetching page {url}: {e}")
            return None
    
    def extract_download_links(self, html_content):
        """Extract all downloadable links from the page"""
        soup = BeautifulSoup(html_content, 'html.parser')
        download_links = []
        
        # Common file extensions for downloadable content
        file_extensions = ['.pdf', '.xls', '.xlsx', '.csv', '.zip', '.doc', '.docx', '.txt']
        
        # Find all links
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link.get('href')
            if not href:
                continue
                
            # Convert relative URLs to absolute URLs
            absolute_url = urljoin(self.base_url, href)
            
            # Check if it's a downloadable file
            if any(href.lower().endswith(ext) for ext in file_extensions):
                link_info = {
                    'url': absolute_url,
                    'text': link.get_text(strip=True),
                    'title': link.get('title', ''),
                    'type': self.get_file_type(href),
                    'source': 'direct_link'
                }
                download_links.append(link_info)
        
        # Look for API endpoints and data URLs
        api_links = self.extract_api_links(html_content)
        download_links.extend(api_links)
        
        # Look for links in JavaScript code
        js_links = self.extract_js_links(html_content)
        download_links.extend(js_links)
        
        # Look for data attributes that might contain download URLs
        data_links = self.extract_data_attribute_links(soup)
        download_links.extend(data_links)
        
        # Remove duplicates
        unique_links = []
        seen_urls = set()
        for link in download_links:
            if link['url'] not in seen_urls:
                unique_links.append(link)
                seen_urls.add(link['url'])
                
        return unique_links
    
    def extract_api_links(self, html_content):
        """Extract API endpoints that might serve downloadable data"""
        api_links = []
        
        # Look for API endpoints
        api_patterns = [
            r'api/reports[^"\']*',
            r'api/historical[^"\']*',
            r'api/derivatives[^"\']*',
            r'api/download[^"\']*'
        ]
        
        for pattern in api_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            for match in matches:
                api_url = urljoin(self.base_url, match)
                api_links.append({
                    'url': api_url,
                    'text': f'API Endpoint: {match}',
                    'title': '',
                    'type': 'API Data',
                    'source': 'api'
                })
        
        return api_links
    
    def extract_js_links(self, html_content):
        """Extract download links from JavaScript code"""
        js_links = []
        
        # Look for URLs in JavaScript
        url_patterns = [
            r'href\s*[=:]\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx|txt))["\']',
            r'url\s*[=:]\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx|txt))["\']',
            r'window\.open\s*\(\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx|txt))["\']',
            r'location\.href\s*=\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx|txt))["\']',
            r'download\s*[=:]\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx|txt))["\']'
        ]
        
        for pattern in url_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            for match in matches:
                absolute_url = urljoin(self.base_url, match)
                js_links.append({
                    'url': absolute_url,
                    'text': 'JavaScript Download Link',
                    'title': '',
                    'type': self.get_file_type(match),
                    'source': 'javascript'
                })
                
        return js_links
    
    def extract_data_attribute_links(self, soup):
        """Extract links from data attributes"""
        data_links = []
        
        # Look for data attributes that might contain download URLs
        data_attrs = ['data-url', 'data-href', 'data-download', 'data-file', 'data-link']
        
        for attr in data_attrs:
            elements = soup.find_all(attrs={attr: True})
            for element in elements:
                url = element.get(attr)
                if url and any(url.lower().endswith(ext) for ext in ['.pdf', '.xls', '.xlsx', '.csv', '.zip', '.doc', '.docx', '.txt']):
                    absolute_url = urljoin(self.base_url, url)
                    data_links.append({
                        'url': absolute_url,
                        'text': element.get_text(strip=True) or 'Data Attribute Link',
                        'title': element.get('title', ''),
                        'type': self.get_file_type(url),
                        'source': 'data_attribute'
                    })
        
        return data_links
    
    def get_file_type(self, url):
        """Determine file type from URL"""
        extension = Path(url).suffix.lower()
        type_mapping = {
            '.pdf': 'PDF Document',
            '.xls': 'Excel Spreadsheet',
            '.xlsx': 'Excel Spreadsheet',
            '.csv': 'CSV Data',
            '.zip': 'Archive',
            '.doc': 'Word Document',
            '.docx': 'Word Document',
            '.txt': 'Text File'
        }
        return type_mapping.get(extension, 'Unknown')
    
    def try_alternative_sources(self):
        """Try alternative sources for derivative reports"""
        logger.info("Trying alternative sources for derivative reports...")
        
        all_links = []
        
        for url in self.known_report_urls:
            try:
                logger.info(f"Trying alternative source: {url}")
                html_content = self.fetch_page(url)
                
                if html_content:
                    links = self.extract_download_links(html_content)
                    all_links.extend(links)
                    logger.info(f"Found {len(links)} links from {url}")
                
                # Add delay between requests
                self.random_delay(2, 5)
                
            except Exception as e:
                logger.error(f"Error trying alternative source {url}: {e}")
                continue
        
        return all_links
    
    def save_links_to_json(self, links, filename="enhanced_nse_derivatives_links.json"):
        """Save extracted links to JSON file"""
        data = {
            'extraction_date': datetime.now().isoformat(),
            'total_links': len(links),
            'sources': list(set(link.get('source', 'unknown') for link in links)),
            'file_types': list(set(link.get('type', 'Unknown') for link in links)),
            'links': links
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(links)} links to {filename}")
    
    def download_file(self, url, filename=None):
        """Download a single file with enhanced error handling"""
        try:
            if not filename:
                filename = os.path.basename(urlparse(url).path)
                if not filename:
                    filename = f"download_{int(time.time())}"
            
            filepath = os.path.join(self.download_dir, filename)
            
            logger.info(f"Downloading: {url}")
            
            # Add random delay before download
            self.random_delay(0.5, 2)
            
            response = self.session.get(url, stream=True, timeout=120)
            response.raise_for_status()
            
            # Check if the response is actually a file
            content_type = response.headers.get('content-type', '')
            if 'text/html' in content_type.lower():
                logger.warning(f"Received HTML instead of file for {url}")
                return False, "Received HTML instead of file"
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"Downloaded: {filepath}")
            return True, filepath
            
        except Exception as e:
            logger.error(f"Error downloading {url}: {e}")
            return False, str(e)
    
    def download_all_files(self, links, delay=2):
        """Download all files with enhanced error handling"""
        self.setup_download_directory()
        
        successful_downloads = []
        failed_downloads = []
        
        for i, link in enumerate(links, 1):
            logger.info(f"Downloading {i}/{len(links)}: {link['text']}")
            
            # Generate filename
            filename = f"{i:03d}_{link['text'][:50]}"
            filename = re.sub(r'[^\w\-_\.]', '_', filename)
            
            # Add proper extension
            url_extension = Path(link['url']).suffix
            if url_extension and not filename.endswith(url_extension):
                filename += url_extension
            
            success, result = self.download_file(link['url'], filename)
            
            if success:
                successful_downloads.append({
                    'url': link['url'],
                    'file': result,
                    'title': link['text'],
                    'type': link['type'],
                    'source': link.get('source', 'unknown')
                })
            else:
                failed_downloads.append({
                    'url': link['url'],
                    'error': result,
                    'title': link['text'],
                    'type': link['type'],
                    'source': link.get('source', 'unknown')
                })
            
            # Add delay between downloads
            if delay > 0 and i < len(links):
                self.random_delay(delay, delay + 2)
        
        return successful_downloads, failed_downloads
    
    def run_scraper(self):
        """Main method to run the complete scraping process"""
        logger.info("Starting Enhanced NSE Derivatives Reports Scraper")
        
        all_links = []
        
        # Try main page first
        logger.info("Trying main NSE derivatives page...")
        html_content = self.fetch_page(self.target_url)
        
        if html_content:
            links = self.extract_download_links(html_content)
            all_links.extend(links)
            logger.info(f"Found {len(links)} links from main page")
        else:
            logger.warning("Failed to fetch main page, trying alternative sources...")
            
        # Try alternative sources
        alt_links = self.try_alternative_sources()
        all_links.extend(alt_links)
        
        # Remove duplicates
        unique_links = []
        seen_urls = set()
        for link in all_links:
            if link['url'] not in seen_urls:
                unique_links.append(link)
                seen_urls.add(link['url'])
        
        if not unique_links:
            logger.warning("No download links found from any source")
            return []
        
        logger.info(f"Found {len(unique_links)} unique download links")
        
        # Save links to JSON file
        self.save_links_to_json(unique_links)
        
        # Display found links
        self.display_links(unique_links)
        
        return unique_links
    
    def display_links(self, links):
        """Display found links in a formatted way"""
        print(f"\n{'='*80}")
        print(f"FOUND {len(links)} DOWNLOADABLE LINKS")
        print(f"{'='*80}")
        
        # Group by source and type
        by_source = {}
        by_type = {}
        
        for link in links:
            source = link.get('source', 'unknown')
            link_type = link.get('type', 'Unknown')
            
            if source not in by_source:
                by_source[source] = []
            by_source[source].append(link)
            
            if link_type not in by_type:
                by_type[link_type] = []
            by_type[link_type].append(link)
        
        print(f"\nBy Source:")
        for source, source_links in by_source.items():
            print(f"  {source}: {len(source_links)} links")
        
        print(f"\nBy Type:")
        for link_type, type_links in by_type.items():
            print(f"  {link_type}: {len(type_links)} links")
        
        print(f"\nFirst 10 links:")
        for i, link in enumerate(links[:10], 1):
            print(f"{i:3d}. {link['type']} - {link['text'][:60]}...")
            print(f"     URL: {link['url']}")
            print(f"     Source: {link.get('source', 'unknown')}")
            print("-" * 80)
        
        if len(links) > 10:
            print(f"... and {len(links) - 10} more links")

def main():
    """Main function with interactive menu"""
    scraper = EnhancedNSEDerivativesScraper()
    
    while True:
        print(f"\n{'='*60}")
        print("ENHANCED NSE DERIVATIVES REPORTS SCRAPER")
        print(f"{'='*60}")
        print("1. Extract all download links")
        print("2. Download all files")
        print("3. Load links from JSON and download")
        print("4. Try alternative sources only")
        print("5. Exit")
        print("-" * 60)
        
        choice = input("Enter your choice (1-5): ").strip()
        
        if choice == '1':
            links = scraper.run_scraper()
            if links:
                print(f"\nExtracted {len(links)} links. Saved to enhanced_nse_derivatives_links.json")
        
        elif choice == '2':
            links = scraper.run_scraper()
            if links:
                confirm = input(f"\nDo you want to download all {len(links)} files? (y/n): ").strip().lower()
                if confirm == 'y':
                    delay = input("Enter delay between downloads in seconds (default: 2): ").strip()
                    try:
                        delay = float(delay) if delay else 2.0
                    except ValueError:
                        delay = 2.0
                    
                    successful, failed = scraper.download_all_files(links, delay)
                    
                    print(f"\nDownload Summary:")
                    print(f"✓ Successful: {len(successful)}")
                    print(f"✗ Failed: {len(failed)}")
                    
                    if failed:
                        print("\nFailed downloads:")
                        for fail in failed:
                            print(f"- {fail['title']}: {fail['error']}")
        
        elif choice == '3':
            try:
                with open('enhanced_nse_derivatives_links.json', 'r') as f:
                    data = json.load(f)
                links = data['links']
                
                print(f"Loaded {len(links)} links from JSON file")
                confirm = input(f"Do you want to download all {len(links)} files? (y/n): ").strip().lower()
                
                if confirm == 'y':
                    delay = input("Enter delay between downloads in seconds (default: 2): ").strip()
                    try:
                        delay = float(delay) if delay else 2.0
                    except ValueError:
                        delay = 2.0
                    
                    successful, failed = scraper.download_all_files(links, delay)
                    
                    print(f"\nDownload Summary:")
                    print(f"✓ Successful: {len(successful)}")
                    print(f"✗ Failed: {len(failed)}")
                    
            except FileNotFoundError:
                print("JSON file not found. Please extract links first.")
            except Exception as e:
                print(f"Error loading JSON file: {e}")
        
        elif choice == '4':
            print("Trying alternative sources only...")
            links = scraper.try_alternative_sources()
            if links:
                scraper.save_links_to_json(links)
                scraper.display_links(links)
                print(f"Found {len(links)} links from alternative sources")
            else:
                print("No links found from alternative sources")
        
        elif choice == '5':
            print("Exiting...")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()