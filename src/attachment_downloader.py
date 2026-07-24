"""
Playwright-based attachment downloader for orders.
Downloads attachments from the order web page into the order's attachments folder.
"""

import os
import asyncio
import logging
from pathlib import Path
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# Configuration for local test server
INTERNAL_URL = 'http://localhost:8000/src/login.html'
USERNAME = 'test'
PASSWORD = 'test'
ORDER_PAGE_URL_TEMPLATE = 'http://localhost:8000/src/order.html'
PAGE_LOAD_TIMEOUT = 30000  # milliseconds
DOWNLOAD_TIMEOUT = 30000  # milliseconds

logger = logging.getLogger(__name__)


async def download_order_attachments(order_id: str, download_dir: Path) -> int:
    """
    Download all attachments for an order into the specified directory.
    
    Args:
        order_id: The order ID to download attachments for
        download_dir: Path where attachments will be saved
        
    Returns:
        Number of files successfully downloaded
    """
    download_dir.mkdir(parents=True, exist_ok=True)
    downloaded_count = 0
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                accept_downloads=True,
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()

            # Login
            logger.info(f"Logging in to download attachments for order {order_id}")
            await page.goto(INTERNAL_URL, timeout=PAGE_LOAD_TIMEOUT)
            await page.fill('input[name="username"]', USERNAME)
            await page.fill('input[name="password"]', PASSWORD)
            await page.click('button[type="submit"]')
            await page.wait_for_load_state('networkidle', timeout=PAGE_LOAD_TIMEOUT)

            # Navigate to order page
            order_url = ORDER_PAGE_URL_TEMPLATE.format(order_id=order_id)
            logger.info(f"Navigating to {order_url}")
            await page.goto(order_url, timeout=PAGE_LOAD_TIMEOUT)
            await page.wait_for_load_state('networkidle', timeout=PAGE_LOAD_TIMEOUT)

            # Find all attachment elements
            attachments = await page.query_selector_all('.attachment, .attachment-icon, [data-testid="attachment"]')
            
            if not attachments:
                logger.warning(f"No attachments found for order {order_id}")
                await browser.close()
                return 0

            logger.info(f'Found {len(attachments)} attachments for order {order_id}')

            # Download each attachment
            for idx, attachment in enumerate(attachments, start=1):
                try:
                    download_filename = await attachment.get_attribute('download')
                    
                    async with page.expect_download(timeout=DOWNLOAD_TIMEOUT) as download_info:
                        await attachment.click()
                    download = await download_info.value
                    
                    file_path = download_dir / download_filename
                    await download.save_as(file_path)
                    logger.info(f'Downloaded: {download_filename}')
                    downloaded_count += 1
                except Exception as e:
                    logger.error(f'Failed to download attachment {idx}: {str(e)}')

            await browser.close()
            logger.info(f'Downloaded {downloaded_count}/{len(attachments)} attachments')

    except Exception as e:
        logger.error(f'Error downloading attachments for order {order_id}: {str(e)}')
        raise

    return downloaded_count


def download_attachments_sync(order_id: str, download_dir: Path) -> int:
    """Synchronous wrapper for download_order_attachments."""
    return asyncio.run(download_order_attachments(order_id, download_dir))
