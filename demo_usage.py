#!/usr/bin/env python3
"""
Demo script showing how to use NSE Derivatives Scraper programmatically
"""

from nse_derivatives_scraper import NSEDerivativesScraper
import json

def demo_basic_usage():
    """Basic usage demo"""
    print("=== NSE Derivatives Scraper Demo ===\n")
    
    # Create scraper instance
    scraper = NSEDerivativesScraper()
    
    # Extract all links
    print("1. Extracting download links...")
    links = scraper.run_scraper()
    
    if not links:
        print("No links found!")
        return
    
    print(f"Found {len(links)} downloadable links\n")
    
    # Show first few links
    print("First 5 links:")
    for i, link in enumerate(links[:5], 1):
        print(f"{i}. {link['type']} - {link['text']}")
        print(f"   URL: {link['url']}")
    
    if len(links) > 5:
        print(f"... and {len(links) - 5} more links")
    
    # Ask user if they want to download
    choice = input(f"\nDo you want to download all {len(links)} files? (y/n): ").strip().lower()
    
    if choice == 'y':
        print("\n2. Downloading files...")
        successful, failed = scraper.download_all_files(links, delay=1)
        
        print(f"\nDownload Results:")
        print(f"✓ Successful: {len(successful)}")
        print(f"✗ Failed: {len(failed)}")
        
        if failed:
            print("\nFailed downloads:")
            for fail in failed:
                print(f"- {fail['title']}: {fail['error']}")
    
    print("\nDemo completed!")

def demo_advanced_usage():
    """Advanced usage demo with custom settings"""
    print("=== Advanced Usage Demo ===\n")
    
    # Create scraper with custom settings
    scraper = NSEDerivativesScraper()
    
    # You can modify scraper settings
    scraper.download_dir = "custom_downloads"
    
    # Extract links
    print("Extracting links...")
    links = scraper.run_scraper()
    
    if not links:
        print("No links found!")
        return
    
    # Filter links by type
    pdf_links = [link for link in links if link['type'] == 'PDF Document']
    excel_links = [link for link in links if 'Excel' in link['type']]
    
    print(f"Found {len(pdf_links)} PDF files")
    print(f"Found {len(excel_links)} Excel files")
    
    # Download only PDF files
    if pdf_links:
        print(f"\nDownloading {len(pdf_links)} PDF files...")
        successful, failed = scraper.download_all_files(pdf_links, delay=2)
        
        print(f"PDF Download Results:")
        print(f"✓ Successful: {len(successful)}")
        print(f"✗ Failed: {len(failed)}")

def demo_load_from_json():
    """Demo loading links from JSON file"""
    print("=== Load from JSON Demo ===\n")
    
    try:
        # Load links from JSON file
        with open('nse_derivatives_links.json', 'r') as f:
            data = json.load(f)
        
        links = data['links']
        print(f"Loaded {len(links)} links from JSON file")
        print(f"Extraction date: {data['extraction_date']}")
        
        # Show link types
        types = {}
        for link in links:
            link_type = link['type']
            types[link_type] = types.get(link_type, 0) + 1
        
        print("\nLink types:")
        for link_type, count in types.items():
            print(f"- {link_type}: {count}")
        
        # Download specific types
        scraper = NSEDerivativesScraper()
        
        # Filter for specific file types
        target_types = ['PDF Document', 'Excel Spreadsheet']
        filtered_links = [link for link in links if link['type'] in target_types]
        
        if filtered_links:
            print(f"\nDownloading {len(filtered_links)} files of types: {', '.join(target_types)}")
            successful, failed = scraper.download_all_files(filtered_links, delay=1)
            
            print(f"Download Results:")
            print(f"✓ Successful: {len(successful)}")
            print(f"✗ Failed: {len(failed)}")
        
    except FileNotFoundError:
        print("JSON file not found. Run the scraper first to extract links.")
    except Exception as e:
        print(f"Error loading JSON: {e}")

def main():
    """Main demo function"""
    print("NSE Derivatives Scraper - Demo Scripts\n")
    print("Choose a demo to run:")
    print("1. Basic Usage")
    print("2. Advanced Usage")
    print("3. Load from JSON")
    print("4. Exit")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    if choice == '1':
        demo_basic_usage()
    elif choice == '2':
        demo_advanced_usage()
    elif choice == '3':
        demo_load_from_json()
    elif choice == '4':
        print("Goodbye!")
    else:
        print("Invalid choice!")

if __name__ == "__main__":
    main()