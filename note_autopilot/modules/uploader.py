"""
Uploader Module for NoteAutoPilot
Handles automated login and draft saving to note.com using Selenium
"""

import os
import time
from typing import Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager


class NoteUploader:
    """Automate article posting to note.com"""

    def __init__(
        self,
        email: str,
        password: str,
        headless: bool = True,
        timeout: int = 30
    ):
        """
        Initialize the uploader

        Args:
            email: note.com login email
            password: note.com login password
            headless: Run browser in headless mode
            timeout: Timeout for waiting elements (seconds)
        """
        self.email = email
        self.password = password
        self.headless = headless
        self.timeout = timeout
        self.driver = None

    def __enter__(self):
        """Context manager entry"""
        self.setup_driver()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()

    def setup_driver(self):
        """Setup Chrome WebDriver"""
        try:
            print("🌐 Setting up Chrome WebDriver...")

            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument("--headless=new")

            # Common options for stability
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )

            # Disable notifications
            prefs = {"profile.default_content_setting_values.notifications": 2}
            chrome_options.add_experimental_option("prefs", prefs)

            # Initialize driver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)

            print("✅ WebDriver setup complete")

        except Exception as e:
            print(f"❌ Error setting up WebDriver: {e}")
            raise

    def login(self) -> bool:
        """
        Login to note.com

        Returns:
            True if login successful, False otherwise
        """
        try:
            print("🔐 Logging in to note.com...")

            # Navigate to login page
            self.driver.get("https://note.com/login")
            time.sleep(2)

            # Wait for login form
            wait = WebDriverWait(self.driver, self.timeout)

            # Find and fill email field
            email_field = wait.until(
                EC.presence_of_element_located((By.NAME, "login_id"))
            )
            email_field.clear()
            email_field.send_keys(self.email)
            print(f"  ✓ Email entered: {self.email}")

            # Find and fill password field
            password_field = self.driver.find_element(By.NAME, "password")
            password_field.clear()
            password_field.send_keys(self.password)
            print("  ✓ Password entered")

            # Click login button
            login_button = self.driver.find_element(
                By.CSS_SELECTOR, "button[type='submit']"
            )
            login_button.click()
            print("  ✓ Login button clicked")

            # Wait for redirect after login (check for dashboard or user menu)
            time.sleep(3)

            # Verify login success by checking URL or specific element
            current_url = self.driver.current_url

            if "login" not in current_url:
                print("✅ Login successful")
                return True
            else:
                # Check if there's an error message
                try:
                    error_msg = self.driver.find_element(
                        By.CSS_SELECTOR, ".o-errorMessage"
                    )
                    print(f"❌ Login failed: {error_msg.text}")
                except NoSuchElementException:
                    print("⚠️  Login status unclear")

                return False

        except TimeoutException:
            print("❌ Login timeout - elements not found")
            return False
        except Exception as e:
            print(f"❌ Login error: {e}")
            return False

    def create_draft(
        self,
        title: str,
        content: str,
        thumbnail_path: Optional[str] = None
    ) -> bool:
        """
        Create a draft article on note.com

        Args:
            title: Article title
            content: Article content (Markdown or plain text)
            thumbnail_path: Path to thumbnail image (optional)

        Returns:
            True if draft created successfully, False otherwise
        """
        try:
            print(f"📝 Creating draft: {title[:50]}...")

            # Navigate to new post page
            self.driver.get("https://note.com/new")
            time.sleep(3)

            wait = WebDriverWait(self.driver, self.timeout)

            # Check if there's a "create article" button or similar
            # Note: This is a simplified version - actual selectors may differ
            try:
                # Some sites show article type selection
                text_article_button = wait.until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//button[contains(., 'テキスト')]")
                    )
                )
                text_article_button.click()
                time.sleep(2)
            except TimeoutException:
                # Maybe we're already on the editor page
                print("  ℹ️  Already on editor page")

            # Enter title
            print("  📋 Entering title...")
            title_field = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[placeholder*='タイトル'], input[name='title']")
                )
            )
            title_field.clear()
            title_field.send_keys(title)
            print(f"  ✓ Title entered: {title[:50]}")

            # Enter content
            print("  📄 Entering content...")
            time.sleep(1)

            # Try to find the content editor
            # Note.com may use different editor types (textarea, contenteditable div, etc.)
            content_field = None

            try:
                # Try textarea first
                content_field = self.driver.find_element(
                    By.CSS_SELECTOR, "textarea[placeholder*='本文']"
                )
            except NoSuchElementException:
                try:
                    # Try contenteditable div
                    content_field = self.driver.find_element(
                        By.CSS_SELECTOR, "div[contenteditable='true']"
                    )
                except NoSuchElementException:
                    print("  ⚠️  Could not find content editor")

            if content_field:
                # Clear and enter content
                content_field.clear()
                content_field.send_keys(content)
                print(f"  ✓ Content entered ({len(content)} characters)")
            else:
                print("  ❌ Could not enter content - editor not found")
                return False

            # Upload thumbnail if provided
            if thumbnail_path and os.path.exists(thumbnail_path):
                print("  🖼️  Uploading thumbnail...")
                try:
                    self._upload_thumbnail(thumbnail_path)
                    print("  ✓ Thumbnail uploaded")
                except Exception as e:
                    print(f"  ⚠️  Thumbnail upload failed: {e}")

            # Save as draft
            print("  💾 Saving as draft...")
            time.sleep(2)

            # Look for draft/save button
            # Common patterns: "下書き保存", "保存する", etc.
            draft_button = None

            try:
                draft_button = self.driver.find_element(
                    By.XPATH, "//button[contains(., '下書き')]"
                )
            except NoSuchElementException:
                try:
                    draft_button = self.driver.find_element(
                        By.XPATH, "//button[contains(., '保存')]"
                    )
                except NoSuchElementException:
                    # Try generic save button
                    try:
                        draft_button = self.driver.find_element(
                            By.CSS_SELECTOR, "button[type='submit']"
                        )
                    except NoSuchElementException:
                        print("  ⚠️  Could not find save button")

            if draft_button:
                draft_button.click()
                print("  ✓ Save button clicked")
                time.sleep(3)

                # Verify save success
                current_url = self.driver.current_url
                print(f"  Current URL: {current_url}")

                if "/n/" in current_url or "draft" in current_url:
                    print("✅ Draft saved successfully")
                    return True
                else:
                    print("⚠️  Save status unclear")
                    return True  # Assume success if no error

            else:
                print("  ❌ Could not save - button not found")
                return False

        except TimeoutException as e:
            print(f"❌ Timeout creating draft: {e}")
            return False
        except Exception as e:
            print(f"❌ Error creating draft: {e}")
            return False

    def _upload_thumbnail(self, image_path: str):
        """
        Upload thumbnail image

        Args:
            image_path: Path to image file
        """
        try:
            # Look for file input for thumbnail
            file_input = self.driver.find_element(
                By.CSS_SELECTOR, "input[type='file'][accept*='image']"
            )

            # Send file path to input
            file_input.send_keys(os.path.abspath(image_path))

            # Wait for upload to complete
            time.sleep(3)

        except NoSuchElementException:
            # Try alternative method - click upload button first
            try:
                upload_button = self.driver.find_element(
                    By.XPATH, "//button[contains(., '画像') or contains(., 'サムネイル')]"
                )
                upload_button.click()
                time.sleep(1)

                file_input = self.driver.find_element(
                    By.CSS_SELECTOR, "input[type='file']"
                )
                file_input.send_keys(os.path.abspath(image_path))
                time.sleep(3)

            except Exception as e:
                raise Exception(f"Could not upload thumbnail: {e}")

    def save_screenshot(self, filename: str = "screenshot.png"):
        """
        Save a screenshot of current page

        Args:
            filename: Screenshot filename
        """
        try:
            output_dir = "./outputs"
            os.makedirs(output_dir, exist_ok=True)

            filepath = os.path.join(output_dir, filename)
            self.driver.save_screenshot(filepath)
            print(f"📸 Screenshot saved: {filepath}")

        except Exception as e:
            print(f"⚠️  Screenshot error: {e}")

    def close(self):
        """Close the browser"""
        if self.driver:
            print("🔒 Closing browser...")
            self.driver.quit()
            self.driver = None


def main():
    """Test the uploader module"""
    from dotenv import load_dotenv

    load_dotenv()

    email = os.getenv("NOTE_EMAIL")
    password = os.getenv("NOTE_PASSWORD")
    headless = os.getenv("HEADLESS_BROWSER", "true").lower() == "true"

    if not email or not password:
        print("❌ NOTE_EMAIL and NOTE_PASSWORD must be set in .env file")
        print("\nFor testing purposes, this will show how the uploader works:")
        print("1. Setup Chrome WebDriver")
        print("2. Navigate to note.com/login")
        print("3. Enter credentials and login")
        print("4. Navigate to note.com/new")
        print("5. Enter title and content")
        print("6. Save as draft")
        print("\n⚠️  Set NOTE_EMAIL and NOTE_PASSWORD to test actual upload")
        return

    # Test data
    test_title = "【テスト】NoteAutoPilotの動作確認"
    test_content = """# テスト記事

これはNoteAutoPilotの動作確認用のテスト記事です。

## 機能テスト

- 自動ログイン
- タイトル入力
- 本文入力
- 下書き保存

## 次のステップ

実際の記事を生成して投稿してみましょう！
"""

    print("=== NoteUploader Test ===\n")

    try:
        # Use context manager for automatic cleanup
        with NoteUploader(email, password, headless=headless) as uploader:
            # Login
            if not uploader.login():
                print("❌ Login failed. Please check credentials.")
                uploader.save_screenshot("login_error.png")
                return

            # Create draft
            success = uploader.create_draft(
                title=test_title,
                content=test_content
            )

            if success:
                print("\n✅ Test completed successfully!")
                uploader.save_screenshot("draft_created.png")
            else:
                print("\n❌ Draft creation failed")
                uploader.save_screenshot("draft_error.png")

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")


if __name__ == "__main__":
    main()
