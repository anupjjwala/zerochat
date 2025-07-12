#!/usr/bin/env python3
"""
NSE India Derivatives Reports Scraper
Extracts all downloadable links from NSE derivatives reports page and provides automated downloading interface
"""

import requests
from bs4 import BeautifulSoup
import re
import os
import time
from urllib.parse import urljoin, urlparse
from datetime import datetime
import json
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class NSEDerivativesScraper:
    def __init__(self):
        self.base_url = "https://www.nseindia.com"
        self.target_url = "https://www.nseindia.com/all-reports-derivatives#cr_deriv_equity_archives"
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.session.headers.update(self.headers)
        self.download_dir = "nse_derivatives_downloads"
        
    def setup_download_directory(self):
        """Create download directory if it doesn't exist"""
        Path(self.download_dir).mkdir(exist_ok=True)
        
    def fetch_page(self, url):
        """Fetch the webpage content"""
        try:
            logger.info(f"Fetching page: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"Error fetching page {url}: {e}")
            return None
    
    def extract_download_links(self, html_content):
        """Extract all downloadable links from the page"""
        soup = BeautifulSoup(html_content, 'html.parser')
        download_links = []
        
        # Common file extensions for downloadable content
        file_extensions = ['.pdf', '.xls', '.xlsx', '.csv', '.zip', '.doc', '.docx']
        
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
                    'type': self.get_file_type(href)
                }
                download_links.append(link_info)
                
        # Also look for links in JavaScript or AJAX calls
        # Look for patterns like onclick events or data attributes
        js_links = self.extract_js_links(html_content)
        download_links.extend(js_links)
        
        # Look for links in specific sections related to derivatives
        derivative_sections = soup.find_all(['div', 'section'], 
                                          class_=re.compile(r'deriv|report|download', re.I))
        
        for section in derivative_sections:
            section_links = section.find_all('a', href=True)
            for link in section_links:
                href = link.get('href')
                if href and any(href.lower().endswith(ext) for ext in file_extensions):
                    absolute_url = urljoin(self.base_url, href)
                    link_info = {
                        'url': absolute_url,
                        'text': link.get_text(strip=True),
                        'title': link.get('title', ''),
                        'type': self.get_file_type(href),
                        'section': 'derivatives'
                    }
                    if link_info not in download_links:
                        download_links.append(link_info)
        
        # Remove duplicates
        unique_links = []
        seen_urls = set()
        for link in download_links:
            if link['url'] not in seen_urls:
                unique_links.append(link)
                seen_urls.add(link['url'])
                
        return unique_links
    
    def extract_js_links(self, html_content):
        """Extract download links from JavaScript code"""
        js_links = []
        
        # Look for URLs in JavaScript
        url_patterns = [
            r'href\s*[=:]\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx))["\']',
            r'url\s*[=:]\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx))["\']',
            r'window\.open\s*\(\s*["\']([^"\']*\.(?:pdf|xls|xlsx|csv|zip|doc|docx))["\']',
        ]
        
        for pattern in url_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            for match in matches:
                absolute_url = urljoin(self.base_url, match)
                js_links.append({
                    'url': absolute_url,
                    'text': 'JavaScript Link',
                    'title': '',
                    'type': self.get_file_type(match),
                    'source': 'javascript'
                })
                
        return js_links
    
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
            '.docx': 'Word Document'
        }
        return type_mapping.get(extension, 'Unknown')
    
    def save_links_to_json(self, links, filename="nse_derivatives_links.json"):
        """Save extracted links to JSON file"""
        data = {
            'extraction_date': datetime.now().isoformat(),
            'total_links': len(links),
            'links': links
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(links)} links to {filename}")
    
    def download_file(self, url, filename=None):
        """Download a single file"""
        try:
            if not filename:
                filename = os.path.basename(urlparse(url).path)
                if not filename:
                    filename = f"download_{int(time.time())}"
            
            filepath = os.path.join(self.download_dir, filename)
            
            logger.info(f"Downloading: {url}")
            response = self.session.get(url, stream=True, timeout=60)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"Downloaded: {filepath}")
            return True, filepath
            
        except Exception as e:
            logger.error(f"Error downloading {url}: {e}")
            return False, str(e)
    
    def download_all_files(self, links, delay=1):
        """Download all files with optional delay between downloads"""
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
                    'title': link['text']
                })
            else:
                failed_downloads.append({
                    'url': link['url'],
                    'error': result,
                    'title': link['text']
                })
            
            # Add delay between downloads to be respectful
            if delay > 0 and i < len(links):
                time.sleep(delay)
        
        return successful_downloads, failed_downloads
    
    def run_scraper(self):
        """Main method to run the complete scraping process"""
        logger.info("Starting NSE Derivatives Reports Scraper")
        
        # Fetch the main page
        html_content = self.fetch_page(self.target_url)
        if not html_content:
            logger.error("Failed to fetch the main page")
            return
        
        # Extract all download links
        logger.info("Extracting download links...")
        links = self.extract_download_links(html_content)
        
        if not links:
            logger.warning("No download links found")
            return
        
        logger.info(f"Found {len(links)} download links")
        
        # Save links to JSON file
        self.save_links_to_json(links)
        
        # Display found links
        print(f"\n{'='*80}")
        print(f"FOUND {len(links)} DOWNLOADABLE LINKS")
        print(f"{'='*80}")
        
        for i, link in enumerate(links, 1):
            print(f"{i:3d}. {link['type']} - {link['text']}")
            print(f"     URL: {link['url']}")
            print(f"     Title: {link.get('title', 'N/A')}")
            print("-" * 80)
        
        return links

def main():
    """Main function with interactive menu"""
    scraper = NSEDerivativesScraper()
    
    while True:
        print(f"\n{'='*60}")
        print("NSE DERIVATIVES REPORTS SCRAPER")
        print(f"{'='*60}")
        print("1. Extract all download links")
        print("2. Download all files")
        print("3. Load links from JSON and download")
        print("4. Exit")
        print("-" * 60)
        
        choice = input("Enter your choice (1-4): ").strip()
        
        if choice == '1':
            links = scraper.run_scraper()
            if links:
                print(f"\nExtracted {len(links)} links. Saved to nse_derivatives_links.json")
        
        elif choice == '2':
            # First extract links, then download
            links = scraper.run_scraper()
            if links:
                confirm = input(f"\nDo you want to download all {len(links)} files? (y/n): ").strip().lower()
                if confirm == 'y':
                    delay = input("Enter delay between downloads in seconds (default: 1): ").strip()
                    try:
                        delay = float(delay) if delay else 1.0
                    except ValueError:
                        delay = 1.0
                    
                    successful, failed = scraper.download_all_files(links, delay)
                    
                    print(f"\nDownload Summary:")
                    print(f"Successful: {len(successful)}")
                    print(f"Failed: {len(failed)}")
                    
                    if failed:
                        print("\nFailed downloads:")
                        for fail in failed:
                            print(f"- {fail['title']}: {fail['error']}")
        
        elif choice == '3':
            # Load from JSON and download
            try:
                with open('nse_derivatives_links.json', 'r') as f:
                    data = json.load(f)
                links = data['links']
                
                print(f"Loaded {len(links)} links from JSON file")
                confirm = input(f"Do you want to download all {len(links)} files? (y/n): ").strip().lower()
                
                if confirm == 'y':
                    delay = input("Enter delay between downloads in seconds (default: 1): ").strip()
                    try:
                        delay = float(delay) if delay else 1.0
                    except ValueError:
                        delay = 1.0
                    
                    successful, failed = scraper.download_all_files(links, delay)
                    
                    print(f"\nDownload Summary:")
                    print(f"Successful: {len(successful)}")
                    print(f"Failed: {len(failed)}")
                    
            except FileNotFoundError:
                print("JSON file not found. Please extract links first.")
            except Exception as e:
                print(f"Error loading JSON file: {e}")
        
        elif choice == '4':
            print("Exiting...")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()