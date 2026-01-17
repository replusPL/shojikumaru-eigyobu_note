"""
Visualizer Module for NoteAutoPilot
Handles diagram generation and image insertion
"""

import os
import re
import requests
from typing import List, Dict, Optional
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential


class Visualizer:
    """Visual enhancement for articles (diagrams and images)"""

    def __init__(self, openai_api_key: str, unsplash_access_key: str = None, demo_mode: bool = False):
        """
        Initialize the visualizer

        Args:
            openai_api_key: OpenAI API key for diagram generation
            unsplash_access_key: Unsplash API access key for images
            demo_mode: If True, use dummy data instead of real API calls
        """
        self.demo_mode = demo_mode
        self.client = OpenAI(api_key=openai_api_key) if openai_api_key else None
        self.unsplash_key = unsplash_access_key

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def generate_diagrams(self, article_content: str, structure: Dict) -> Dict[str, str]:
        """
        Generate Mermaid diagrams for complex concepts in the article

        Args:
            article_content: The article content in Markdown
            structure: Article structure

        Returns:
            Dictionary mapping section names to Mermaid diagram code
        """
        if self.demo_mode or not self.client:
            return self._get_dummy_diagrams()

        diagrams = {}

        try:
            # Identify sections that would benefit from diagrams
            sections_to_visualize = [
                "広告運用の仕組み",
                "アカウントレンタルのフロー",
                "BAN対策",
                "運用代行",
                "配信プロセス"
            ]

            # Extract sections from structure
            sections = structure.get("sections", [])

            for section in sections:
                heading = section.get("heading", "")

                # Check if this section needs a diagram
                needs_diagram = any(keyword in heading for keyword in sections_to_visualize)

                if needs_diagram:
                    print(f"📊 Generating diagram for: {heading}")

                    # Generate Mermaid diagram
                    diagram_code = self._generate_mermaid_diagram(heading, section)

                    if diagram_code:
                        diagrams[heading] = diagram_code

        except Exception as e:
            print(f"⚠️  Error generating diagrams: {e}")
            return self._get_dummy_diagrams()

        return diagrams

    def _generate_mermaid_diagram(self, section_title: str, section_data: Dict) -> Optional[str]:
        """Generate a Mermaid diagram for a specific section"""
        try:
            subsections = section_data.get("subsections", [])
            key_points = section_data.get("key_points", [])

            # Build context
            context = f"セクション: {section_title}\n"
            if key_points:
                context += "要点:\n" + "\n".join(f"- {point}" for point in key_points)

            prompt = f"""以下のセクションを視覚的に説明するMermaid図を生成してください。

{context}

Mermaid記法の種類:
- フローチャート: プロセスや手順を示す場合
- シーケンス図: 時系列や相互作用を示す場合
- クラス図: 構造や関係性を示す場合

要件:
1. 分かりやすく、シンプルな構造
2. 日本語でラベル付け
3. Meta広告運用の文脈に合わせる
4. note記事の読者（非技術者）にも理解できる

Mermaidコードのみを出力してください（```mermaidタグは不要）。"""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "あなたはMermaid図の専門家です。わかりやすい図を生成してください。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=800
            )

            diagram = response.choices[0].message.content.strip()

            # Clean up the diagram code
            diagram = diagram.replace("```mermaid", "").replace("```", "").strip()

            return diagram

        except Exception as e:
            print(f"  ⚠️  Error generating Mermaid for '{section_title}': {e}")
            return None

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
        diagrams: Dict[str, str] = None,
        images: Dict[str, List[Dict]] = None
    ) -> str:
        """
        Enhance article with diagrams and images

        Args:
            article_content: Original article content in Markdown
            structure: Article structure
            diagrams: Mermaid diagrams by section
            images: Images by section

        Returns:
            Enhanced article content
        """
        enhanced_content = article_content

        try:
            # Insert diagrams
            if diagrams:
                print(f"📊 Inserting {len(diagrams)} diagrams...")
                enhanced_content = self._insert_diagrams(enhanced_content, diagrams)

            # Insert images
            if images:
                total_images = sum(len(imgs) for imgs in images.values())
                print(f"🖼️  Inserting {total_images} images...")
                enhanced_content = self._insert_images(enhanced_content, images)

        except Exception as e:
            print(f"⚠️  Error enhancing article: {e}")
            return article_content

        return enhanced_content

    def _insert_diagrams(self, content: str, diagrams: Dict[str, str]) -> str:
        """Insert Mermaid diagrams into the article"""
        for heading, diagram_code in diagrams.items():
            # Find the heading in content
            pattern = rf"(##\s+{re.escape(heading)}.*?\n)"
            match = re.search(pattern, content)

            if match:
                # Insert diagram after the heading
                insertion_point = match.end()
                diagram_markdown = f"\n```mermaid\n{diagram_code}\n```\n\n"
                content = content[:insertion_point] + diagram_markdown + content[insertion_point:]

        return content

    def _insert_images(self, content: str, images: Dict[str, List[Dict]]) -> str:
        """Insert images into the article"""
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

    # Dummy data methods
    def _get_dummy_diagrams(self) -> Dict[str, str]:
        """Generate dummy diagrams"""
        return {
            "優遇アカウントレンタルで解決できる3つの課題": """graph TD
    A[通常アカウントの課題] --> B[アカウントBAN]
    A --> C[配信制限]
    A --> D[サポート不足]
    B --> E[優遇アカウント導入]
    C --> E
    D --> E
    E --> F[BAN対策強化]
    E --> G[配信の安定化]
    E --> H[専任サポート]
    F --> I[安心して運用]
    G --> I
    H --> I""",

            "Meta広告でよくある課題と失敗パターン": """graph LR
    A[広告配信開始] --> B{設定は正しい？}
    B -->|はい| C[配信成功]
    B -->|いいえ| D[よくある失敗]
    D --> E[ターゲティングミス]
    D --> F[予算設定ミス]
    D --> G[クリエイティブNG]
    E --> H[成果が出ない]
    F --> H
    G --> H
    H --> I[改善が必要]"""
        }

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
    unsplash_key = os.getenv("UNSPLASH_ACCESS_KEY")
    demo_mode = os.getenv("DEMO_MODE", "false").lower() == "true"

    if not openai_key and not demo_mode:
        print("❌ OPENAI_API_KEY not found. Running in demo mode.")
        demo_mode = True

    visualizer = Visualizer(openai_key, unsplash_key, demo_mode=demo_mode)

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

    print("\n=== Step 1: Generate Diagrams ===")
    diagrams = visualizer.generate_diagrams(test_article, test_structure)
    print(f"✅ Generated {len(diagrams)} diagrams")

    print("\n=== Step 2: Fetch Images ===")
    images = visualizer.fetch_images(test_structure, num_images_per_section=1)
    print(f"✅ Fetched images for {len(images)} sections")

    print("\n=== Step 3: Enhance Article ===")
    enhanced_article = visualizer.enhance_article_with_visuals(
        test_article, test_structure, diagrams, images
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
