"""
Python + Playwright prototype for downloading attachments from an internal conversation UI.

Features:
- Logs in to the internal website.
- Navigates to a conversation page given an Order ID.
- Finds all attachment buttons/icons.
- Clicks them to download files to a local directory.
- Handles dynamic content and waits for downloads to complete.
- Includes error handling and retries
- Logging support

Requirements:
- pip install playwright
- playwright install (to install browser binaries)
- Python 3.8+
"""

import os
import asyncio
import logging
from typing import List, Optional
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError, Page, Browser, BrowserContext
from tenacity import retry, stop_after_attempt, wait_exponential

# ----------------- Configuration -----------------
# Using local test server
INTERNAL_URL = 'http://localhost:8000/src/login.html'
USERNAME = 'test'  # test credentials
PASSWORD = 'test'
DOWNLOAD_DIR = Path('./data/downloaded_files')
TEST_FILES_DIR = Path('./data/test_files')
ORDER_PAGE_URL_TEMPLATE = 'http://localhost:8000/src/order.html'  # We'll ignore order_id for testing
MAX_RETRIES = 3
DOWNLOAD_TIMEOUT = 30000  # milliseconds
PAGE_LOAD_TIMEOUT = 30000  # milliseconds

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('attachment_downloader.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Ensure download directory exists
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ----------------- Helper Functions -----------------
class LoginError(Exception):
    """Raised when login fails"""
    pass

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
async def login(page: Page) -> None:
    """
    Log in to the internal system with retry logic
    """
    try:
        logger.info("Attempting to log in...")
        await page.goto(INTERNAL_URL, timeout=PAGE_LOAD_TIMEOUT)
        await page.fill('input[name="username"]', USERNAME)
        await page.fill('input[name="password"]', PASSWORD)
        await page.click('button[type="submit"]')
        await page.wait_for_load_state('networkidle', timeout=PAGE_LOAD_TIMEOUT)
        
        # Check for login errors (adjust selectors based on your UI)
        error_element = await page.query_selector('.error-message')
        if error_element:
            error_text = await error_element.text_content()
            raise LoginError(f"Login failed: {error_text}")
            
        logger.info("Login successful")
    except PlaywrightTimeoutError:
        logger.error("Login timed out")
        raise
    except Exception as e:
        logger.error(f"Login failed: {str(e)}")
        raise

async def download_attachment(page: Page, attachment: any, index: int) -> Optional[str]:
    """
    Download a single attachment with error handling
    """
    try:
        # Get the download filename from the element before clicking
        download_filename = await attachment.get_attribute('download')
        
        async with page.expect_download(timeout=DOWNLOAD_TIMEOUT) as download_info:
            await attachment.click()
        download = await download_info.value
        
        # Use the filename from the download attribute
        file_path = DOWNLOAD_DIR / download_filename
        await download.save_as(file_path)
        logger.info(f'Downloaded attachment {index}: {download_filename}')
        return str(file_path)
    except PlaywrightTimeoutError:
        logger.error(f'Download timeout for attachment {index}')
        return None
    except Exception as e:
        logger.error(f'Failed to download attachment {index}: {str(e)}')
        return None

async def download_attachments_for_order(order_id: str) -> List[str]:
    """
    Download all attachments for a given order with comprehensive error handling
    """
    browser: Optional[Browser] = None
    downloaded_files: List[str] = []
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,  # Set to False for debugging
            )
            context: BrowserContext = await browser.new_context(
                accept_downloads=True,
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()

            # Log in
            await login(page)

            # Navigate to the order conversation page
            logger.info(f"Navigating to order {order_id}")
            order_url = ORDER_PAGE_URL_TEMPLATE.format(order_id=order_id)
            await page.goto(order_url, timeout=PAGE_LOAD_TIMEOUT)
            await page.wait_for_load_state('networkidle', timeout=PAGE_LOAD_TIMEOUT)

            # Find all attachment elements
            # Adjust selectors according to your internal UI
            attachment_selectors = await page.query_selector_all('.attachment, .attachment-icon, [data-testid="attachment"]')
            
            if not attachment_selectors:
                logger.warning(f"No attachments found for order {order_id}")
                return []

            logger.info(f'Found {len(attachment_selectors)} attachments for order {order_id}')

            # Download attachments with concurrent processing
            tasks = [
                download_attachment(page, att, idx)
                for idx, att in enumerate(attachment_selectors, start=1)
            ]
            
            results = await asyncio.gather(*tasks)
            downloaded_files = [f for f in results if f is not None]

            if len(downloaded_files) < len(attachment_selectors):
                logger.warning(f'Some attachments failed to download. Success: {len(downloaded_files)}/{len(attachment_selectors)}')
            else:
                logger.info(f'Successfully downloaded all {len(downloaded_files)} attachments')

    except Exception as e:
        logger.error(f'Error processing order {order_id}: {str(e)}')
        raise
    finally:
        if browser:
            await browser.close()
            logger.info('Browser closed')

    return downloaded_files

# ----------------- Main Entry -----------------
if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Download attachments for a given order ID.')
    parser.add_argument('--order-id', type=str, required=True, help='Order ID to fetch attachments for')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging')
    args = parser.parse_args()

    if args.debug:
        logger.setLevel(logging.DEBUG)

    try:
        start_time = datetime.now()
        logger.info(f"Starting download for order {args.order_id}")
        
        files = asyncio.run(download_attachments_for_order(args.order_id))
        
        if files:
            logger.info('All downloads complete. Files downloaded:')
            for f in files:
                logger.info(f'- {f}')
        else:
            logger.warning('No files were downloaded')

        duration = datetime.now() - start_time
        logger.info(f"Process completed in {duration.total_seconds():.2f} seconds")
    except Exception as e:
        logger.error(f"Process failed: {str(e)}")
        raise
