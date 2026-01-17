#!/usr/bin/env python3
"""
NoteAutoPilot - Main Execution Controller
Automates note article creation and posting for Meta advertising services
"""

import os
import sys
import json
from datetime import datetime
from dotenv import load_dotenv

# Add modules to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))

from modules.researcher import Researcher
from modules.writer import Writer
from modules.visualizer import Visualizer
from modules.uploader import NoteUploader


class NoteAutoPilot:
    """Main controller for automated note article creation and posting"""

    def __init__(self):
        """Initialize NoteAutoPilot with configuration from environment"""
        # Load environment variables
        load_dotenv()

        # API Keys
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.gemini_key = os.getenv("GEMINI_API_KEY")
        self.unsplash_key = os.getenv("UNSPLASH_ACCESS_KEY")

        # Note.com credentials
        self.note_email = os.getenv("NOTE_EMAIL")
        self.note_password = os.getenv("NOTE_PASSWORD")

        # Settings
        self.demo_mode = os.getenv("DEMO_MODE", "false").lower() == "true"
        self.debug_mode = os.getenv("DEBUG_MODE", "false").lower() == "true"
        self.output_dir = os.getenv("OUTPUT_DIR", "./outputs")
        self.headless = os.getenv("HEADLESS_BROWSER", "true").lower() == "true"

        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)

        # Validate configuration
        self._validate_config()

        # Initialize modules
        self.researcher = Researcher(self.openai_key, demo_mode=self.demo_mode)
        self.writer = Writer(
            self.openai_key,
            self.gemini_key,
            demo_mode=self.demo_mode,
            prefer_gemini=True
        )
        self.visualizer = Visualizer(
            self.openai_key,
            self.gemini_key,
            self.unsplash_key,
            demo_mode=self.demo_mode
        )

    def _validate_config(self):
        """Validate configuration and show warnings"""
        print("⚙️  Configuration Check:")

        if not self.openai_key:
            if not self.demo_mode:
                print("  ⚠️  OPENAI_API_KEY not set - enabling demo mode")
                self.demo_mode = True
            else:
                print("  ℹ️  Running in DEMO mode (no API calls)")
        else:
            print("  ✓ OpenAI API key configured")

        if not self.gemini_key:
            print("  ⚠️  GEMINI_API_KEY not set - diagram generation will be skipped")
            print("      Get API key at: https://aistudio.google.com/app/apikey")
        else:
            print("  ✓ Gemini API key configured (nanobanana)")

        if not self.unsplash_key:
            print("  ⚠️  UNSPLASH_ACCESS_KEY not set - using dummy images")
        else:
            print("  ✓ Unsplash API key configured")

        if not self.note_email or not self.note_password:
            print("  ⚠️  Note.com credentials not set - will skip upload")
        else:
            print("  ✓ Note.com credentials configured")

        print()

    def run(self, keyword: str, auto_upload: bool = False):
        """
        Execute the complete article creation and posting workflow

        Args:
            keyword: Target keyword for article research
            auto_upload: If True, automatically upload to note.com

        Returns:
            Dictionary with workflow results
        """
        print("=" * 60)
        print("🚀 NoteAutoPilot - Starting Article Generation")
        print("=" * 60)
        print(f"Keyword: {keyword}")
        print(f"Auto Upload: {auto_upload}")
        print(f"Demo Mode: {self.demo_mode}")
        print("=" * 60)
        print()

        results = {
            "keyword": keyword,
            "timestamp": datetime.now().isoformat(),
            "success": False
        }

        try:
            # Step 1: Research & Title Generation
            print("📊 STEP 1: Research & Title Generation")
            print("-" * 60)

            trends = self.researcher.extract_trends(
                keyword,
                related_keywords=["Facebook広告", "Instagram広告", "BAN対策"]
            )
            print(f"✅ Extracted {len(trends.get('trending_topics', []))} trending topics")

            competitors = self.researcher.analyze_competitors(keyword, num_articles=5)
            print(f"✅ Analyzed {len(competitors)} competitor articles")

            titles = self.researcher.generate_titles(keyword, trends, competitors, num_titles=5)
            print(f"✅ Generated {len(titles)} title options:")
            for i, title in enumerate(titles, 1):
                print(f"   {i}. {title}")

            # Save research results
            research_file = os.path.join(self.output_dir, "research_results.json")
            with open(research_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "trends": trends,
                    "competitors": competitors,
                    "titles": titles
                }, f, ensure_ascii=False, indent=2)

            results["research"] = {
                "trends_count": len(trends.get("trending_topics", [])),
                "competitors_count": len(competitors),
                "titles": titles
            }

            print()

            # Select title (use first one, or prompt user)
            selected_title = self._select_title(titles)
            print(f"📝 Selected title: {selected_title}\n")

            # Step 2: Article Structure & Writing
            print("✍️  STEP 2: Article Structure & Content Creation")
            print("-" * 60)

            structure = self.writer.create_article_structure(
                selected_title,
                keyword,
                trends,
                competitors
            )
            print(f"✅ Created structure with {len(structure.get('sections', []))} sections")

            article_content = self.writer.write_article(structure)
            print(f"✅ Article written ({len(article_content)} characters)")

            # Save structure and article
            structure_file = os.path.join(self.output_dir, "article_structure.json")
            with open(structure_file, 'w', encoding='utf-8') as f:
                json.dump(structure, f, ensure_ascii=False, indent=2)

            article_file = os.path.join(self.output_dir, "article_draft.md")
            with open(article_file, 'w', encoding='utf-8') as f:
                f.write(article_content)

            results["article"] = {
                "title": selected_title,
                "sections_count": len(structure.get("sections", [])),
                "character_count": len(article_content),
                "file": article_file
            }

            print()

            # Step 3: Visual Enhancement
            print("🎨 STEP 3: Visual Enhancement (Diagrams & Images)")
            print("-" * 60)

            diagram_paths = self.visualizer.generate_diagram_images(
                article_content,
                structure,
                output_dir=os.path.join(self.output_dir, "diagrams")
            )
            print(f"✅ Generated {len(diagram_paths)} diagram images with nanobanana")

            images = self.visualizer.fetch_images(structure, num_images_per_section=1)
            total_images = sum(len(imgs) for imgs in images.values())
            print(f"✅ Fetched {total_images} images")

            enhanced_article = self.visualizer.enhance_article_with_visuals(
                article_content,
                structure,
                diagram_paths,
                images
            )
            print(f"✅ Article enhanced with visuals")

            # Save enhanced article
            enhanced_file = os.path.join(self.output_dir, "article_final.md")
            with open(enhanced_file, 'w', encoding='utf-8') as f:
                f.write(enhanced_article)

            results["visuals"] = {
                "diagrams_count": len(diagram_paths),
                "images_count": total_images,
                "final_file": enhanced_file
            }

            print()

            # Step 4: Upload to note.com (optional)
            if auto_upload:
                print("📤 STEP 4: Upload to note.com")
                print("-" * 60)

                if not self.note_email or not self.note_password:
                    print("⚠️  Note.com credentials not configured - skipping upload")
                    print("   Set NOTE_EMAIL and NOTE_PASSWORD in .env to enable upload")
                    results["upload"] = {"status": "skipped", "reason": "credentials not set"}
                else:
                    upload_success = self._upload_to_note(selected_title, enhanced_article)

                    results["upload"] = {
                        "status": "success" if upload_success else "failed"
                    }

                print()
            else:
                print("ℹ️  Auto-upload disabled - article saved locally")
                results["upload"] = {"status": "disabled"}
                print()

            # Success!
            results["success"] = True

            # Summary
            print("=" * 60)
            print("✅ WORKFLOW COMPLETED SUCCESSFULLY")
            print("=" * 60)
            print(f"Title: {selected_title}")
            print(f"Content: {len(enhanced_article)} characters")
            print(f"Sections: {len(structure.get('sections', []))}")
            print(f"Diagram Images: {len(diagram_paths)}")
            print(f"Photos: {total_images}")
            print(f"\nFiles saved to: {self.output_dir}/")
            print(f"  - Research: research_results.json")
            print(f"  - Structure: article_structure.json")
            print(f"  - Draft: article_draft.md")
            print(f"  - Final: article_final.md")
            print("=" * 60)

        except Exception as e:
            print(f"\n❌ ERROR: Workflow failed")
            print(f"Error: {e}")

            if self.debug_mode:
                import traceback
                traceback.print_exc()

            results["error"] = str(e)

        # Save workflow results
        results_file = os.path.join(self.output_dir, "workflow_results.json")
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        return results

    def _select_title(self, titles: list) -> str:
        """
        Select title from generated options

        Args:
            titles: List of generated titles

        Returns:
            Selected title
        """
        if not titles:
            return "Meta広告運用の完全ガイド"

        # In interactive mode, could prompt user
        # For now, return first title
        return titles[0]

    def _upload_to_note(self, title: str, content: str) -> bool:
        """
        Upload article to note.com

        Args:
            title: Article title
            content: Article content

        Returns:
            True if upload successful
        """
        try:
            with NoteUploader(
                self.note_email,
                self.note_password,
                headless=self.headless
            ) as uploader:

                # Login
                if not uploader.login():
                    print("❌ Login failed")
                    return False

                # Create draft
                success = uploader.create_draft(title, content)

                if success:
                    print("✅ Draft uploaded successfully")
                else:
                    print("❌ Draft upload failed")

                return success

        except Exception as e:
            print(f"❌ Upload error: {e}")
            return False


def main():
    """Main entry point"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║              📝 NoteAutoPilot v1.0                        ║
║                                                           ║
║     Meta広告の集客記事を自動生成・投稿するツール             ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Get keyword from user
    print("🎯 記事生成のメインキーワードを入力してください")
    print("   例: Meta広告 運用代行, Facebook広告 BAN対策, など\n")

    keyword = input("キーワード: ").strip()

    if not keyword:
        print("❌ キーワードが入力されていません")
        return

    # Ask about auto-upload
    print("\n📤 note.comへ自動アップロードしますか？ (y/N)")
    auto_upload_input = input("選択: ").strip().lower()
    auto_upload = auto_upload_input in ['y', 'yes']

    print()

    # Initialize and run
    autopilot = NoteAutoPilot()
    autopilot.run(keyword, auto_upload=auto_upload)


if __name__ == "__main__":
    main()
