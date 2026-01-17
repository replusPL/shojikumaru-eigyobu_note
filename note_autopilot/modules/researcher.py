"""
Research Module for NoteAutoPilot
Handles trend extraction, competitor analysis, and title generation
"""

import os
import json
import requests
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential
import time


class Researcher:
    """Research and analysis for article creation"""

    def __init__(self, openai_api_key: str, demo_mode: bool = False):
        """
        Initialize the researcher

        Args:
            openai_api_key: OpenAI API key for content generation
            demo_mode: If True, use dummy data instead of real API calls
        """
        self.demo_mode = demo_mode
        self.client = OpenAI(api_key=openai_api_key) if openai_api_key else None

    def extract_trends(self, main_keyword: str, related_keywords: List[str] = None) -> Dict:
        """
        Extract trending topics related to the main keyword

        Args:
            main_keyword: Primary keyword (e.g., "Meta広告")
            related_keywords: Additional related keywords

        Returns:
            Dictionary containing trend data
        """
        if self.demo_mode:
            return self._get_dummy_trends(main_keyword)

        trends = {
            "main_keyword": main_keyword,
            "related_keywords": related_keywords or [],
            "trending_topics": [],
            "search_results": []
        }

        try:
            # Search for main keyword
            print(f"🔍 Searching for trends: {main_keyword}")
            with DDGS() as ddgs:
                results = list(ddgs.text(main_keyword, max_results=10))
                trends["search_results"] = results

            # Extract trending topics from search results
            trending_topics = set()
            for result in results:
                title = result.get("title", "")
                snippet = result.get("body", "")

                # Extract keywords from title and snippet
                # Simple extraction - can be enhanced with NLP
                words = (title + " " + snippet).split()
                for word in words:
                    if len(word) > 3 and word not in main_keyword:
                        trending_topics.add(word)

            trends["trending_topics"] = list(trending_topics)[:20]

            # Search for related keywords if provided
            if related_keywords:
                for keyword in related_keywords:
                    try:
                        with DDGS() as ddgs:
                            related_results = list(ddgs.text(keyword, max_results=5))
                            trends["search_results"].extend(related_results)
                        time.sleep(1)  # Rate limiting
                    except Exception as e:
                        print(f"⚠️  Error searching {keyword}: {e}")

        except Exception as e:
            print(f"❌ Error extracting trends: {e}")
            return self._get_dummy_trends(main_keyword)

        return trends

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def analyze_competitors(self, keyword: str, num_articles: int = 5) -> List[Dict]:
        """
        Analyze top competitor articles

        Args:
            keyword: Search keyword
            num_articles: Number of top articles to analyze

        Returns:
            List of competitor analysis data
        """
        if self.demo_mode:
            return self._get_dummy_competitors()

        competitors = []

        try:
            print(f"🔎 Analyzing top {num_articles} competitor articles for: {keyword}")

            # Search for top articles
            with DDGS() as ddgs:
                search_results = list(ddgs.text(keyword, max_results=num_articles))

            # Scrape and analyze each article
            for idx, result in enumerate(search_results[:num_articles], 1):
                url = result.get("href", "")
                print(f"  📄 Analyzing article {idx}/{num_articles}: {url[:50]}...")

                try:
                    article_data = self._scrape_article_structure(url)
                    if article_data:
                        article_data["rank"] = idx
                        article_data["search_title"] = result.get("title", "")
                        article_data["search_snippet"] = result.get("body", "")
                        competitors.append(article_data)
                    time.sleep(2)  # Be respectful with scraping
                except Exception as e:
                    print(f"  ⚠️  Error analyzing {url}: {e}")

        except Exception as e:
            print(f"❌ Error in competitor analysis: {e}")
            return self._get_dummy_competitors()

        return competitors

    def _scrape_article_structure(self, url: str) -> Optional[Dict]:
        """
        Scrape article structure (h2, h3 tags)

        Args:
            url: Article URL

        Returns:
            Dictionary containing article structure
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')

            # Extract title
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ""

            # Extract h2 and h3 tags
            headings = []
            for tag in soup.find_all(['h2', 'h3']):
                headings.append({
                    "level": tag.name,
                    "text": tag.get_text().strip()
                })

            # Extract meta description
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            description = meta_desc.get('content', '') if meta_desc else ''

            return {
                "url": url,
                "title": title_text,
                "description": description,
                "headings": headings,
                "heading_count": len(headings)
            }

        except Exception as e:
            print(f"  ⚠️  Scraping error for {url}: {e}")
            return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def generate_titles(
        self,
        keyword: str,
        trends: Dict,
        competitors: List[Dict],
        num_titles: int = 5
    ) -> List[str]:
        """
        Generate engaging titles using OpenAI

        Args:
            keyword: Main keyword
            trends: Trend data from extract_trends
            competitors: Competitor analysis data
            num_titles: Number of titles to generate

        Returns:
            List of generated titles
        """
        if self.demo_mode or not self.client:
            return self._get_dummy_titles(keyword)

        try:
            # Prepare context from trends and competitors
            competitor_titles = [c.get("search_title", "") for c in competitors[:5]]
            trending_topics = trends.get("trending_topics", [])[:10]

            prompt = f"""あなたは経験豊富なコンテンツマーケターです。以下の情報を基に、クリック率の高いnote記事のタイトルを{num_titles}個生成してください。

メインキーワード: {keyword}

競合上位記事のタイトル:
{chr(10).join(f"- {title}" for title in competitor_titles if title)}

トレンドワード:
{', '.join(trending_topics)}

対象読者: Meta広告の効果を高めたい事業者、広告運用担当者

訴求ポイント:
- Meta広告の優遇アカウントレンタル
- BAN対策
- 代理店アカウントのメリット
- 広告運用代行・コンサルティング

要件:
1. 32文字以内で簡潔に
2. 具体的な数字や効果を含める
3. ターゲットの課題を明確にする
4. 解決策を示唆する
5. 【】や「」を効果的に使う

{num_titles}個のタイトル案を、番号付きリストで出力してください。タイトルのみを出力し、説明は不要です。"""

            print(f"🤖 Generating {num_titles} title options using OpenAI...")

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "あなたは優秀なコンテンツマーケターです。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=500
            )

            content = response.choices[0].message.content

            # Parse titles from response
            titles = []
            for line in content.split('\n'):
                line = line.strip()
                # Remove numbering (1., 1), etc.)
                if line and (line[0].isdigit() or line.startswith('-')):
                    # Remove leading numbers, dots, parentheses, dashes
                    title = line.lstrip('0123456789.-)- ').strip()
                    if title:
                        titles.append(title)

            return titles[:num_titles] if titles else self._get_dummy_titles(keyword)

        except Exception as e:
            print(f"❌ Error generating titles: {e}")
            return self._get_dummy_titles(keyword)

    # Dummy data methods for demo mode
    def _get_dummy_trends(self, keyword: str) -> Dict:
        """Generate dummy trend data"""
        return {
            "main_keyword": keyword,
            "related_keywords": ["Facebook広告", "Instagram広告", "広告運用"],
            "trending_topics": [
                "コンバージョン最適化", "CPM削減", "広告クリエイティブ",
                "ターゲティング", "リターゲティング", "Pixel設定"
            ],
            "search_results": [
                {
                    "title": f"{keyword}の効果的な運用方法",
                    "body": "Meta広告を最適化するための方法...",
                    "href": "https://example.com/1"
                }
            ]
        }

    def _get_dummy_competitors(self) -> List[Dict]:
        """Generate dummy competitor data"""
        return [
            {
                "rank": 1,
                "url": "https://example.com/article1",
                "title": "Meta広告運用の完全ガイド2024",
                "description": "Meta広告の基本から応用まで",
                "headings": [
                    {"level": "h2", "text": "Meta広告とは"},
                    {"level": "h3", "text": "Facebook広告の特徴"},
                    {"level": "h2", "text": "効果的な運用方法"},
                    {"level": "h3", "text": "ターゲティング設定"},
                ],
                "heading_count": 4
            },
            {
                "rank": 2,
                "url": "https://example.com/article2",
                "title": "広告BAN対策の決定版",
                "description": "アカウント停止を防ぐ方法",
                "headings": [
                    {"level": "h2", "text": "BANされる原因"},
                    {"level": "h2", "text": "予防策"},
                ],
                "heading_count": 2
            }
        ]

    def _get_dummy_titles(self, keyword: str) -> List[str]:
        """Generate dummy titles"""
        return [
            f"【2024年最新】{keyword}で成果を出す5つの戦略",
            f"{keyword}のBAN対策完全ガイド｜優遇アカウントの活用法",
            f"月間1000万円の広告費削減！{keyword}運用代行の実績公開",
            f"【初心者向け】{keyword}で失敗しない代理店アカウントの選び方",
            f"{keyword}のコンバージョン率を3倍にした運用テクニック"
        ]


def main():
    """Test the researcher module"""
    import sys
    from dotenv import load_dotenv

    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY")
    demo_mode = os.getenv("DEMO_MODE", "false").lower() == "true"

    if not api_key and not demo_mode:
        print("❌ OPENAI_API_KEY not found. Running in demo mode.")
        demo_mode = True

    researcher = Researcher(api_key, demo_mode=demo_mode)

    # Test with Meta広告
    keyword = "Meta広告 運用代行"

    print("\n=== Step 1: Extract Trends ===")
    trends = researcher.extract_trends(keyword, ["Facebook広告", "Instagram広告"])
    print(f"✅ Found {len(trends['trending_topics'])} trending topics")

    print("\n=== Step 2: Analyze Competitors ===")
    competitors = researcher.analyze_competitors(keyword, num_articles=3)
    print(f"✅ Analyzed {len(competitors)} competitor articles")

    print("\n=== Step 3: Generate Titles ===")
    titles = researcher.generate_titles(keyword, trends, competitors, num_titles=5)
    print("✅ Generated titles:")
    for i, title in enumerate(titles, 1):
        print(f"  {i}. {title}")

    # Save results
    output_dir = "./outputs"
    os.makedirs(output_dir, exist_ok=True)

    result = {
        "keyword": keyword,
        "trends": trends,
        "competitors": competitors,
        "titles": titles
    }

    output_file = f"{output_dir}/research_result.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n💾 Results saved to: {output_file}")


if __name__ == "__main__":
    main()
