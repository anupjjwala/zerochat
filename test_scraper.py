#!/usr/bin/env python3
"""
Simple test script for NSE Derivatives Scraper
"""

from nse_derivatives_scraper import NSEDerivativesScraper
import time

def test_connection():
    """Test if we can connect to NSE website"""
    print("Testing NSE Derivatives Scraper...")
    
    scraper = NSEDerivativesScraper()
    
    # Test basic connection
    print("1. Testing connection to NSE website...")
    html_content = scraper.fetch_page(scraper.target_url)
    
    if html_content:
        print("✓ Successfully connected to NSE website")
        print(f"✓ Page content length: {len(html_content)} characters")
        
        # Test link extraction
        print("\n2. Testing link extraction...")
        links = scraper.extract_download_links(html_content)
        
        if links:
            print(f"✓ Found {len(links)} downloadable links")
            
            # Show first few links
            print("\nFirst 3 links found:")
            for i, link in enumerate(links[:3], 1):
                print(f"{i}. {link['type']} - {link['text'][:60]}...")
                print(f"   URL: {link['url']}")
            
            # Save links to JSON for testing
            scraper.save_links_to_json(links, "test_links.json")
            print(f"\n✓ Saved {len(links)} links to test_links.json")
            
        else:
            print("⚠ No downloadable links found")
            
    else:
        print("✗ Failed to connect to NSE website")
        return False
    
    return True

if __name__ == "__main__":
    test_connection()