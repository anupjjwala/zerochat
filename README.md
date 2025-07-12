# NSE Derivatives Reports Scraper

A Python script to automatically extract and download all available reports from the NSE India derivatives page.

## Features

- **Link Extraction**: Automatically finds all downloadable links from NSE derivatives reports page
- **Multiple File Types**: Supports PDF, Excel (XLS/XLSX), CSV, ZIP, Word documents
- **JavaScript Link Detection**: Extracts links from JavaScript code and dynamic content
- **Batch Downloads**: Download all files automatically with configurable delays
- **Error Handling**: Robust error handling with detailed logging
- **Resume Capability**: Save links to JSON and resume downloads later
- **Interactive Interface**: User-friendly menu system

## Installation

1. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Script**:
   ```bash
   python nse_derivatives_scraper.py
   ```

## Usage

### Interactive Menu

When you run the script, you'll see an interactive menu:

```
============================================================
NSE DERIVATIVES REPORTS SCRAPER
============================================================
1. Extract all download links
2. Download all files
3. Load links from JSON and download
4. Exit
------------------------------------------------------------
```

### Menu Options

1. **Extract all download links**: 
   - Scrapes the NSE derivatives page
   - Extracts all downloadable links
   - Saves links to `nse_derivatives_links.json`
   - Displays all found links

2. **Download all files**:
   - First extracts links (option 1)
   - Then downloads all files to `nse_derivatives_downloads/` folder
   - Allows you to set delay between downloads

3. **Load links from JSON and download**:
   - Loads previously saved links from JSON file
   - Downloads all files without re-scraping the page

4. **Exit**: Closes the program

### File Organization

- **Downloads**: All files are saved to `nse_derivatives_downloads/` folder
- **Links**: All extracted links are saved to `nse_derivatives_links.json`
- **Logs**: Detailed logs are displayed in the console

### Advanced Usage

You can also import and use the `NSEDerivativesScraper` class directly:

```python
from nse_derivatives_scraper import NSEDerivativesScraper

# Create scraper instance
scraper = NSEDerivativesScraper()

# Extract links
links = scraper.run_scraper()

# Download files with custom delay
successful, failed = scraper.download_all_files(links, delay=2)
```

## Configuration

### Headers and User Agent

The script uses realistic browser headers to avoid blocking:
- User-Agent: Chrome browser
- Standard HTTP headers for compatibility

### Download Settings

- **Default delay**: 1 second between downloads
- **Timeout**: 60 seconds for file downloads
- **Chunk size**: 8192 bytes for streaming downloads

### File Types Supported

- PDF documents (`.pdf`)
- Excel spreadsheets (`.xls`, `.xlsx`)
- CSV data files (`.csv`)
- Archive files (`.zip`)
- Word documents (`.doc`, `.docx`)

## Output Files

### Links JSON File
```json
{
  "extraction_date": "2024-01-15T10:30:00",
  "total_links": 25,
  "links": [
    {
      "url": "https://www.nseindia.com/content/reports/derivative.pdf",
      "text": "Derivative Market Report",
      "title": "Monthly Derivative Report",
      "type": "PDF Document",
      "section": "derivatives"
    }
  ]
}
```

### Downloaded Files
Files are saved with descriptive names:
- `001_Monthly_Derivative_Report.pdf`
- `002_Options_Statistics.xlsx`
- `003_Futures_Data.csv`

## Error Handling

The script handles various error conditions:
- Network timeouts
- Invalid URLs
- File access errors
- Missing dependencies
- Rate limiting

## Troubleshooting

### Common Issues

1. **No links found**: 
   - Check if the NSE website structure has changed
   - Verify internet connection
   - Check if the target URL is accessible

2. **Download failures**:
   - Some files may require authentication
   - Network issues can cause timeouts
   - Rate limiting may block requests

3. **Permission errors**:
   - Ensure write permissions for download directory
   - Check available disk space

### Solutions

- **Increase delays**: Use higher delay values between downloads
- **Check logs**: Review console output for detailed error messages
- **Retry downloads**: Use option 3 to retry failed downloads
- **Update dependencies**: Ensure all packages are up to date

## Legal Considerations

- Respect robots.txt and website terms of service
- Use appropriate delays between requests
- Don't overwhelm the server with requests
- Only download publicly available content

## License

This script is for educational and personal use only. Please ensure compliance with NSE India's terms of service and applicable laws.
