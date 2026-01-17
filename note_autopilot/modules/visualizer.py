"""
Visualizer Module for NoteAutoPilot
Handles diagram generation using nanobanana (Google Gemini) and image insertion
"""

import os
import re
import requests
import base64
from typing import List, Dict, Optional
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("⚠️  google-genai not installed. Run: pip install google-genai")


class Visualizer:
    """Visual enhancement for articles (diagrams and images)"""

    def __init__(
        self,
        openai_api_key: str,
        gemini_api_key: str = None,
        unsplash_access_key: str = None,
        demo_mode: bool = False
    ):
        """
        Initialize the visualizer

        Args:
            openai_api_key: OpenAI API key for prompts
            gemini_api_key: Google Gemini API key for nanobanana diagram generation
            unsplash_access_key: Unsplash API access key for images
            demo_mode: If True, use dummy data instead of real API calls
        """
        self.demo_mode = demo_mode
        self.openai_client = OpenAI(api_key=openai_api_key) if openai_api_key else None
        self.unsplash_key = unsplash_access_key

        # Initialize Gemini for nanobanana
        self.gemini_key = gemini_api_key
        if gemini_api_key and GEMINI_AVAILABLE:
            genai.configure(api_key=gemini_api_key)
            self.gemini_model = genai.GenerativeModel('gemini-2.0-flash-exp')
        else:
            self.gemini_model = None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def generate_diagram_images(
        self,
        article_content: str,
        structure: Dict,
        output_dir: str = "./outputs/diagrams"
    ) -> Dict[str, str]:
        """
        Generate diagram images using nanobanana (Google Gemini) for complex concepts

        Args:
            article_content: The article content in Markdown
            structure: Article structure
            output_dir: Directory to save generated diagrams

        Returns:
            Dictionary mapping section names to diagram image file paths
        """
        if self.demo_mode or not self.gemini_model:
            if not self.gemini_model:
                print("⚠️  Gemini API not configured - skipping diagram generation")
            return {}

        diagrams = {}
        os.makedirs(output_dir, exist_ok=True)

        try:
            # Identify sections that would benefit from diagrams
            sections_to_visualize = [
                "広告運用の仕組み",
                "アカウントレンタルのフロー",
                "BAN対策",
                "運用代行",
                "配信プロセス",
                "課題",
                "メリット",
                "フロー"
            ]

            # Extract sections from structure
            sections = structure.get("sections", [])

            for idx, section in enumerate(sections):
                heading = section.get("heading", "")

                # Check if this section needs a diagram
                needs_diagram = any(keyword in heading for keyword in sections_to_visualize)

                if needs_diagram:
                    print(f"🎨 Generating diagram image for: {heading}")

                    # Generate diagram using nanobanana
                    diagram_path = self._generate_nanobanana_diagram(
                        heading,
                        section,
                        output_dir,
                        idx
                    )

                    if diagram_path:
                        diagrams[heading] = diagram_path
                        print(f"  ✅ Diagram saved: {diagram_path}")

        except Exception as e:
            print(f"⚠️  Error generating diagrams: {e}")
            return {}

        return diagrams

    def _generate_nanobanana_diagram(
        self,
        section_title: str,
        section_data: Dict,
        output_dir: str,
        index: int
    ) -> Optional[str]:
        """
        Generate a diagram image using nanobanana (Google Gemini)

        Args:
            section_title: Section title
            section_data: Section data including key points
            output_dir: Output directory
            index: Index for filename

        Returns:
            Path to generated image file, or None if failed
        """
        try:
            subsections = section_data.get("subsections", [])
            key_points = section_data.get("key_points", [])

            # Build context for the diagram
            context = f"セクション: {section_title}\n"
            if key_points:
                context += "要点:\n" + "\n".join(f"- {point}" for point in key_points)
            if subsections:
                context += "\nサブセクション:\n"
                for sub in subsections[:3]:  # Limit to 3 subsections
                    context += f"- {sub.get('heading', '')}\n"

            # Create prompt for diagram generation
            prompt = f"""以下の情報に基づいて、わかりやすいインフォグラフィック図解を生成してください。

{context}

要件:
1. Meta広告運用に関する図解
2. フローチャート、プロセス図、または関係図として表現
3. 日本語のラベル付き
4. シンプルで理解しやすいデザイン
5. ビジネス向けのプロフェッショナルなスタイル
6. 重要なポイントを視覚的に強調
7. 色は青、緑、オレンジなどビジネスカラーを使用

図解の種類の例:
- プロセスフロー（ステップ1→ステップ2→ステップ3）
- 比較図（Before vs After）
- ピラミッド図（階層構造）
- サイクル図（循環プロセス）
- ベン図（関係性）

note記事の読者（非技術者）にも一目で理解できる図解を作成してください。"""

            print(f"  🤖 Calling nanobanana API...")

            # Generate image using Gemini
            response = self.gemini_model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=1024,
                )
            )

            # Check if image was generated
            if not response.parts:
                print(f"  ⚠️  No image generated for '{section_title}'")
                return None

            # Save the generated image
            for part in response.parts:
                if hasattr(part, 'inline_data'):
                    # Extract image data
                    image_data = part.inline_data.data
                    mime_type = part.inline_data.mime_type

                    # Determine file extension
                    ext = "png" if "png" in mime_type else "jpg"
                    filename = f"diagram_{index:02d}_{self._sanitize_filename(section_title)}.{ext}"
                    filepath = os.path.join(output_dir, filename)

                    # Save image
                    with open(filepath, 'wb') as f:
                        f.write(image_data)

                    return filepath

            print(f"  ⚠️  No image data found in response")
            return None

        except Exception as e:
            print(f"  ⚠️  Error generating nanobanana diagram for '{section_title}': {e}")
            return None

    def _sanitize_filename(self, text: str) -> str:
        """Sanitize text for use in filename"""
        # Remove special characters
        sanitized = re.sub(r'[^\w\s-]', '', text)
        # Replace spaces with underscores
        sanitized = re.sub(r'[\s]+', '_', sanitized)
        # Limit length
        return sanitized[:30]

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def fetch_images(self, structure: Dict, num_images_per_section: int = 1) -> Dict[str, List[Dict]]:
        """
        Fetch relevant images from Unsplash for each section

        Args:
            structure: Article structure
            num_images_per_section: Number of images to fetch per section

        Returns:
            Dictionary mapping section headings to lists of image data
        """
        if self.demo_mode or not self.unsplash_key:
            return self._get_dummy_images(structure)

        images = {}

        try:
            sections = structure.get("sections", [])

            for section in sections:
                heading = section.get("heading", "")

                # Generate search query from heading
                search_query = self._create_image_search_query(heading)

                print(f"🖼️  Fetching images for: {heading} (query: {search_query})")

                # Search Unsplash
                section_images = self._search_unsplash(search_query, num_images_per_section)

                if section_images:
                    images[heading] = section_images

        except Exception as e:
            print(f"⚠️  Error fetching images: {e}")
            return self._get_dummy_images(structure)

        return images

    def _create_image_search_query(self, heading: str) -> str:
        """Create an English search query from Japanese heading"""
        # Mapping of common Japanese terms to English
        term_mapping = {
            "Meta広告": "facebook ads marketing",
            "Facebook広告": "facebook advertising",
            "Instagram広告": "instagram advertising",
            "広告運用": "digital marketing",
            "BAN対策": "account security",
            "アカウント": "business account",
            "代理店": "agency",
            "成功事例": "success story",
            "運用代行": "marketing agency",
            "コンサル": "consulting",
            "ターゲティング": "targeting",
            "クリエイティブ": "creative design",
            "売上": "sales growth",
            "成果": "results performance"
        }

        query = heading.lower()

        # Replace known terms
        for jp, en in term_mapping.items():
            if jp in query:
                return en

        # Default fallback
        return "digital marketing business"

    def _search_unsplash(self, query: str, per_page: int = 1) -> List[Dict]:
        """Search Unsplash API for images"""
        try:
            url = "https://api.unsplash.com/search/photos"
            headers = {"Authorization": f"Client-ID {self.unsplash_key}"}
            params = {
                "query": query,
                "per_page": per_page,
                "orientation": "landscape"
            }

            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            results = data.get("results", [])

            images = []
            for result in results:
                images.append({
                    "url": result["urls"]["regular"],
                    "thumbnail": result["urls"]["small"],
                    "description": result.get("alt_description", ""),
                    "photographer": result["user"]["name"],
                    "photographer_url": result["user"]["links"]["html"]
                })

            return images

        except Exception as e:
            print(f"  ⚠️  Unsplash API error: {e}")
            return []

    def enhance_article_with_visuals(
        self,
        article_content: str,
        structure: Dict,
        diagram_paths: Dict[str, str] = None,
        images: Dict[str, List[Dict]] = None
    ) -> str:
        """
        Enhance article with diagram images and photos

        Args:
            article_content: Original article content in Markdown
            structure: Article structure
            diagram_paths: Diagram image file paths by section
            images: Unsplash images by section

        Returns:
            Enhanced article content
        """
        enhanced_content = article_content

        try:
            # Insert diagram images
            if diagram_paths:
                print(f"🎨 Inserting {len(diagram_paths)} diagram images...")
                enhanced_content = self._insert_diagram_images(enhanced_content, diagram_paths)

            # Insert photos
            if images:
                total_images = sum(len(imgs) for imgs in images.values())
                print(f"🖼️  Inserting {total_images} photos...")
                enhanced_content = self._insert_images(enhanced_content, images)

        except Exception as e:
            print(f"⚠️  Error enhancing article: {e}")
            return article_content

        return enhanced_content

    def _insert_diagram_images(self, content: str, diagram_paths: Dict[str, str]) -> str:
        """Insert diagram images into the article"""
        for heading, image_path in diagram_paths.items():
            # Find the heading in content
            pattern = rf"(##\s+{re.escape(heading)}.*?\n)"
            match = re.search(pattern, content)

            if match:
                # Insert diagram image after the heading
                insertion_point = match.end()

                # Get relative path for markdown
                rel_path = os.path.relpath(image_path, start="./outputs")
                diagram_markdown = f"\n![{heading}の図解]({rel_path})\n\n"

                content = content[:insertion_point] + diagram_markdown + content[insertion_point:]

        return content

    def _insert_images(self, content: str, images: Dict[str, List[Dict]]) -> str:
        """Insert Unsplash photos into the article"""
        for heading, img_list in images.items():
            # Find the heading in content
            pattern = rf"(##\s+{re.escape(heading)}.*?\n)"
            match = re.search(pattern, content)

            if match and img_list:
                # Insert first image after the heading
                img_data = img_list[0]
                insertion_point = match.end()

                # Create image markdown with credit
                img_markdown = f"\n![{img_data.get('description', heading)}]({img_data['url']})\n"
                img_markdown += f"*Photo by [{img_data['photographer']}]({img_data['photographer_url']}) on Unsplash*\n\n"

                content = content[:insertion_point] + img_markdown + content[insertion_point:]

        return content

    def _get_dummy_images(self, structure: Dict) -> Dict[str, List[Dict]]:
        """Generate dummy image data"""
        dummy_images = {
            "Meta広告とは？基本を理解する": [{
                "url": "https://images.unsplash.com/photo-1460925895917-afdab827c52f",
                "thumbnail": "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=400",
                "description": "Digital marketing dashboard",
                "photographer": "Carlos Muza",
                "photographer_url": "https://unsplash.com/@kmuza"
            }],
            "Meta広告でよくある課題と失敗パターン": [{
                "url": "https://images.unsplash.com/photo-1551288049-bebda4e38f71",
                "thumbnail": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400",
                "description": "Data analytics chart",
                "photographer": "Luke Chesser",
                "photographer_url": "https://unsplash.com/@lukechesser"
            }],
            "優遇アカウントレンタルで解決できる3つの課題": [{
                "url": "https://images.unsplash.com/photo-1553877522-43269d4ea984",
                "thumbnail": "https://images.unsplash.com/photo-1553877522-43269d4ea984?w=400",
                "description": "Team collaboration",
                "photographer": "Austin Distel",
                "photographer_url": "https://unsplash.com/@austindistel"
            }]
        }

        return dummy_images


def main():
    """Test the visualizer module"""
    from dotenv import load_dotenv
    import json

    load_dotenv()

    openai_key = os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    unsplash_key = os.getenv("UNSPLASH_ACCESS_KEY")
    demo_mode = os.getenv("DEMO_MODE", "false").lower() == "true"

    if not gemini_key and not demo_mode:
        print("⚠️  GEMINI_API_KEY not found. Diagram generation will be skipped.")
        print("   Get your API key at: https://aistudio.google.com/app/apikey")

    visualizer = Visualizer(openai_key, gemini_key, unsplash_key, demo_mode=demo_mode)

    # Load test article structure
    test_structure = {
        "title": "Meta広告運用の完全ガイド",
        "sections": [
            {
                "heading": "Meta広告とは？基本を理解する",
                "key_points": ["Facebook広告", "Instagram広告", "ターゲティング"]
            },
            {
                "heading": "優遇アカウントレンタルで解決できる3つの課題",
                "key_points": ["BAN対策", "配信安定化", "サポート"]
            }
        ]
    }

    test_article = """# Meta広告運用の完全ガイド

## Meta広告とは？基本を理解する

Meta広告は、FacebookとInstagramで配信できる広告サービスです。

## 優遇アカウントレンタルで解決できる3つの課題

通常アカウントでは解決できない課題を、優遇アカウントで解決できます。
"""

    print("\n=== Step 1: Generate Diagram Images with nanobanana ===")
    diagram_paths = visualizer.generate_diagram_images(test_article, test_structure)
    print(f"✅ Generated {len(diagram_paths)} diagram images")

    print("\n=== Step 2: Fetch Photos from Unsplash ===")
    images = visualizer.fetch_images(test_structure, num_images_per_section=1)
    print(f"✅ Fetched images for {len(images)} sections")

    print("\n=== Step 3: Enhance Article ===")
    enhanced_article = visualizer.enhance_article_with_visuals(
        test_article, test_structure, diagram_paths, images
    )
    print(f"✅ Article enhanced")

    # Save results
    output_dir = "./outputs"
    os.makedirs(output_dir, exist_ok=True)

    with open(f"{output_dir}/enhanced_article.md", 'w', encoding='utf-8') as f:
        f.write(enhanced_article)

    print(f"\n💾 Enhanced article saved to: {output_dir}/enhanced_article.md")

    # Preview
    print("\n=== Enhanced Article Preview ===")
    print(enhanced_article[:800] + "...\n")


if __name__ == "__main__":
    main()
