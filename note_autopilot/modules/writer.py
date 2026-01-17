"""
Writer Module for NoteAutoPilot
Handles article structure creation and content generation using OpenAI or Google Gemini
"""

import os
import json
from typing import List, Dict, Optional
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class Writer:
    """Article structure and content generation"""

    def __init__(
        self,
        openai_api_key: str = None,
        gemini_api_key: str = None,
        demo_mode: bool = False,
        prefer_gemini: bool = True
    ):
        """
        Initialize the writer

        Args:
            openai_api_key: OpenAI API key for content generation
            gemini_api_key: Google Gemini API key for content generation
            demo_mode: If True, use dummy data instead of real API calls
            prefer_gemini: If True and Gemini is available, use Gemini instead of OpenAI
        """
        self.demo_mode = demo_mode
        self.prefer_gemini = prefer_gemini

        # Initialize OpenAI
        self.openai_client = OpenAI(api_key=openai_api_key) if openai_api_key else None

        # Initialize Gemini
        self.gemini_key = gemini_api_key
        if gemini_api_key and GEMINI_AVAILABLE:
            genai.configure(api_key=gemini_api_key)
            self.gemini_model = genai.GenerativeModel('gemini-2.0-flash-exp')
        else:
            self.gemini_model = None

        # Determine which AI to use
        if prefer_gemini and self.gemini_model:
            self.ai_provider = "gemini"
            print("  ℹ️  Writer: Using Gemini API for content generation")
        elif self.openai_client:
            self.ai_provider = "openai"
            print("  ℹ️  Writer: Using OpenAI API for content generation")
        else:
            self.ai_provider = None
            if not demo_mode:
                print("  ⚠️  Writer: No API keys configured, switching to demo mode")
                self.demo_mode = True

    def _generate_with_ai(self, prompt: str, response_format: str = "text", temperature: float = 0.7, max_tokens: int = 2000) -> str:
        """
        Generate content using available AI (Gemini or OpenAI)

        Args:
            prompt: The prompt to send to AI
            response_format: "text" or "json"
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate

        Returns:
            Generated content as string
        """
        if self.ai_provider == "gemini" and self.gemini_model:
            try:
                generation_config = genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                )

                response = self.gemini_model.generate_content(
                    prompt,
                    generation_config=generation_config
                )

                return response.text

            except Exception as e:
                print(f"  ⚠️  Gemini API error: {e}")
                # Fallback to OpenAI if available
                if self.openai_client:
                    print("  ℹ️  Falling back to OpenAI...")
                    return self._generate_with_openai(prompt, response_format, temperature, max_tokens)
                raise

        elif self.ai_provider == "openai" and self.openai_client:
            return self._generate_with_openai(prompt, response_format, temperature, max_tokens)

        else:
            raise Exception("No AI provider available")

    def _generate_with_openai(self, prompt: str, response_format: str = "text", temperature: float = 0.7, max_tokens: int = 2000) -> str:
        """Generate content using OpenAI"""
        response_format_param = {"type": "json_object"} if response_format == "json" else None

        response = self.openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "あなたは優秀なSEOライター・コンテンツストラテジストです。" + (
                    "JSON形式で正確に出力してください。" if response_format == "json" else ""
                )},
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format_param
        )

        return response.choices[0].message.content

    def create_article_structure(
        self,
        title: str,
        keyword: str,
        trends: Dict,
        competitors: List[Dict]
    ) -> Dict:
        """
        Create hybrid article structure combining:
        1. Common topics from top competitor articles
        2. Trending keywords and topics
        3. Unique selling points (Meta ad privileged accounts, BAN prevention, etc.)

        Args:
            title: Selected article title
            keyword: Main keyword
            trends: Trend data from researcher
            competitors: Competitor analysis data

        Returns:
            Article structure with sections and subsections
        """
        if self.demo_mode or self.ai_provider is None:
            return self._get_dummy_structure(title, keyword)

        try:
            # Analyze competitor headings to find common patterns
            common_topics = self._extract_common_topics(competitors)
            trending_topics = trends.get("trending_topics", [])[:10]

            # Build context for structure generation
            competitor_structures = []
            for comp in competitors[:5]:
                headings = comp.get("headings", [])
                if headings:
                    structure = "\n".join([
                        f"  {'  ' if h['level'] == 'h3' else ''}- {h['text']}"
                        for h in headings
                    ])
                    competitor_structures.append(f"記事: {comp.get('search_title', '')}\n{structure}")

            prompt = f"""あなたは経験豊富なSEOライターです。以下の情報を基に、note記事の詳細な構成案を作成してください。

記事タイトル: {title}
メインキーワード: {keyword}

競合記事の構成:
{chr(10).join(competitor_structures[:3])}

トレンドトピック:
{', '.join(trending_topics)}

必須セクション（独自の訴求ポイント）:
1. Meta広告の優遇アカウントレンタルのメリット
2. BAN対策と安全な運用方法
3. 代理店アカウントを活用した成功事例

要件:
1. 読者が最初から最後まで読み通せる論理的な流れ
2. 各セクションは具体的で実践的な内容
3. SEOを意識したキーワードの自然な配置
4. 競合にはない独自性の強調
5. 最後にCTA（お問い合わせ誘導）を含める

以下のJSON形式で出力してください:
{{
  "introduction": "導入文の概要",
  "sections": [
    {{
      "heading": "セクション見出し（h2レベル）",
      "subsections": [
        {{
          "heading": "サブセクション見出し（h3レベル）",
          "key_points": ["要点1", "要点2"]
        }}
      ],
      "key_points": ["このセクションの要点"]
    }}
  ],
  "conclusion": "まとめの概要"
}}

JSON形式のみを出力してください。"""

            print(f"🤖 Creating article structure for: {title[:50]}... (using {self.ai_provider.upper()})")

            content = self._generate_with_ai(prompt, response_format="json", temperature=0.7, max_tokens=2000)

            structure = json.loads(content)
            structure["title"] = title
            structure["keyword"] = keyword

            return structure

        except Exception as e:
            print(f"❌ Error creating article structure: {e}")
            return self._get_dummy_structure(title, keyword)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def write_article(self, structure: Dict) -> str:
        """
        Write full article content based on structure in Markdown format

        Args:
            structure: Article structure from create_article_structure

        Returns:
            Complete article in Markdown format
        """
        if self.demo_mode or self.ai_provider is None:
            return self._get_dummy_article(structure)

        try:
            title = structure.get("title", "")
            keyword = structure.get("keyword", "")
            introduction = structure.get("introduction", "")
            sections = structure.get("sections", [])
            conclusion = structure.get("conclusion", "")

            # Build structure summary for the prompt
            structure_summary = self._build_structure_summary(sections)

            prompt = f"""あなたは経験豊富なSEOライター・コンテンツマーケターです。以下の構成案に基づき、note記事の本文を執筆してください。

記事タイトル: {title}
メインキーワード: {keyword}

導入文の方向性: {introduction}

記事構成:
{structure_summary}

まとめの方向性: {conclusion}

執筆要件:
1. **導入文（200-300文字）**: 読者の課題を明確にし、記事で得られる価値を示す
2. **本文**: 各セクションで具体的な情報・事例・数字を含める
3. **SEO最適化**: キーワードを自然に配置（詰め込み過ぎない）
4. **独自性**: Meta広告の優遇アカウント、BAN対策など独自の訴求を強調
5. **読みやすさ**: 箇条書き、太字、具体例を効果的に使用
6. **CTA**: 最後に自然な形でお問い合わせ・相談を促す
7. **文字数**: 3000-5000文字程度

Markdown形式で出力してください:
- 見出しは ## (h2) と ### (h3) を使用
- 重要な箇所は **太字** で強調
- 箇条書きは - を使用
- 具体的な数字や事例を含める

本文のみを出力し、タイトルは含めないでください。"""

            print(f"✍️  Writing article content ({len(sections)} sections)... (using {self.ai_provider.upper()})")

            # Use higher model for article writing with OpenAI
            if self.ai_provider == "openai":
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "あなたは優秀なSEOライター・コンテンツマーケターです。読者の心を動かす、価値ある記事を執筆してください。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=4000
                )
                article_content = response.choices[0].message.content.strip()
            else:
                article_content = self._generate_with_ai(prompt, temperature=0.7, max_tokens=4000)

            # Add title at the beginning
            full_article = f"# {title}\n\n{article_content}"

            return full_article

        except Exception as e:
            print(f"❌ Error writing article: {e}")
            return self._get_dummy_article(structure)

    def _extract_common_topics(self, competitors: List[Dict]) -> List[str]:
        """Extract common topics from competitor articles"""
        if not competitors:
            return []

        # Count heading text occurrences
        topic_count = {}
        for comp in competitors:
            headings = comp.get("headings", [])
            for heading in headings:
                text = heading.get("text", "").strip()
                if text:
                    topic_count[text] = topic_count.get(text, 0) + 1

        # Return topics that appear in multiple articles
        common = [topic for topic, count in topic_count.items() if count >= 2]
        return common[:10]

    def _build_structure_summary(self, sections: List[Dict]) -> str:
        """Build a text summary of the structure"""
        lines = []
        for i, section in enumerate(sections, 1):
            heading = section.get("heading", "")
            lines.append(f"{i}. {heading}")

            subsections = section.get("subsections", [])
            for sub in subsections:
                sub_heading = sub.get("heading", "")
                lines.append(f"   - {sub_heading}")

        return "\n".join(lines)

    # Dummy data methods
    def _get_dummy_structure(self, title: str, keyword: str) -> Dict:
        """Generate dummy article structure"""
        return {
            "title": title,
            "keyword": keyword,
            "introduction": "Meta広告運用における課題と解決策を提示し、読者の興味を引く",
            "sections": [
                {
                    "heading": "Meta広告とは？基本を理解する",
                    "subsections": [
                        {
                            "heading": "Facebook広告とInstagram広告の違い",
                            "key_points": ["配信面の違い", "ユーザー層の特徴"]
                        },
                        {
                            "heading": "Meta広告の強みと活用シーン",
                            "key_points": ["精密なターゲティング", "豊富な広告フォーマット"]
                        }
                    ],
                    "key_points": ["Meta広告の基本概念", "他の広告媒体との違い"]
                },
                {
                    "heading": "Meta広告でよくある課題と失敗パターン",
                    "subsections": [
                        {
                            "heading": "アカウントBANのリスク",
                            "key_points": ["BAN原因トップ5", "復旧の難しさ"]
                        },
                        {
                            "heading": "広告費の無駄遣い",
                            "key_points": ["よくある設定ミス", "CPAが高騰する理由"]
                        }
                    ],
                    "key_points": ["一般的な失敗事例", "損失の具体例"]
                },
                {
                    "heading": "優遇アカウントレンタルで解決できる3つの課題",
                    "subsections": [
                        {
                            "heading": "BAN対策の決定版",
                            "key_points": ["代理店アカウントの安全性", "通常アカウントとの違い"]
                        },
                        {
                            "heading": "広告配信の安定性向上",
                            "key_points": ["配信制限の緩和", "審査通過率の向上"]
                        },
                        {
                            "heading": "運用サポート体制",
                            "key_points": ["専任サポート", "トラブル時の対応"]
                        }
                    ],
                    "key_points": ["優遇アカウントの具体的メリット", "投資対効果"]
                },
                {
                    "heading": "実際の成功事例：導入企業の声",
                    "subsections": [],
                    "key_points": ["BAN回避できた事例", "広告費削減の実績", "売上向上の数字"]
                },
                {
                    "heading": "まとめ：Meta広告運用を成功させるために",
                    "subsections": [],
                    "key_points": ["重要ポイントの再確認", "次のアクションの提案"]
                }
            ],
            "conclusion": "優遇アカウントの活用メリットを強調し、お問い合わせへ自然に誘導"
        }

    def _get_dummy_article(self, structure: Dict) -> str:
        """Generate dummy article content"""
        title = structure.get("title", "Meta広告運用の成功法則")

        return f"""# {title}

Meta広告（Facebook広告・Instagram広告）を運用していて、こんな悩みはありませんか？

- 突然のアカウントBANで広告が配信できなくなった
- 広告費はかかるのに成果が出ない
- 審査が厳しくてクリエイティブが承認されない

この記事では、Meta広告運用のプロとして1000社以上をサポートしてきた知見をもとに、**確実に成果を出すための運用ノウハウ**と**BAN対策の決定版**をお伝えします。

## Meta広告とは？基本を理解する

Meta広告は、FacebookとInstagramを中心としたMeta社のプラットフォームで配信できる広告サービスです。

### Facebook広告とInstagram広告の違い

両者は同じMeta広告マネージャーから管理できますが、ユーザー層や配信面に特徴があります：

- **Facebook広告**: 30-50代のビジネスパーソンが中心、詳細なターゲティングが可能
- **Instagram広告**: 10-30代の若年層が中心、ビジュアル重視のクリエイティブが効果的

### Meta広告の強みと活用シーン

Meta広告の最大の強みは**精密なターゲティング機能**です：

- 年齢・性別・地域などの基本属性
- 興味関心・行動履歴に基づく詳細ターゲティング
- 類似オーディエンス（Lookalike）での新規開拓
- リターゲティングによる追客

## Meta広告でよくある課題と失敗パターン

実際の運用現場では、以下のような課題に直面するケースが多発しています。

### アカウントBANのリスク

**Meta広告で最も深刻な問題が、予期せぬアカウント停止（BAN）です。**

BAN原因トップ5：
1. ポリシー違反（誇大広告、禁止商材）
2. 短期間での大量配信
3. クレジットカードの決済エラー
4. ユーザーからの通報
5. AIによる誤検知

一度BANされると復旧は困難で、新規アカウント作成も厳しく制限されます。

### 広告費の無駄遣い

よくある設定ミス：
- ターゲティングが広すぎる/狭すぎる
- 入札戦略の選択ミス
- クリエイティブのABテスト不足
- コンバージョン計測の設定漏れ

これらのミスにより、**CPAが目標の2-3倍に膨れ上がる**ケースも珍しくありません。

## 優遇アカウントレンタルで解決できる3つの課題

ここからが本題です。上記の課題を一気に解決できるのが**Meta広告の優遇アカウント（代理店アカウント）レンタル**です。

### BAN対策の決定版

代理店アカウントは、Meta社から正式に認定された信頼性の高いアカウントです：

- **通常アカウントと比べてBANされにくい**：AIの誤検知リスクが大幅に低減
- **万が一の際も迅速対応**：Meta社への直接問い合わせルートを保有
- **安全な配信環境**：ポリシー遵守のサポート体制

### 広告配信の安定性向上

優遇アカウントならではのメリット：

- 配信制限の緩和（1日の配信額上限が高い）
- 審査通過率の向上（約85% → 95%に改善）
- 新規ピクセルでも学習が早い

### 運用サポート体制

単なるアカウント提供だけでなく、運用面でも全面サポート：

- 専任コンサルタントによる戦略立案
- クリエイティブ制作のアドバイス
- 月次レポートと改善提案
- トラブル時の24時間対応

## 実際の成功事例：導入企業の声

**事例1: EC事業者A社**
- 課題：通常アカウントで月2回BAN、広告配信が不安定
- 結果：優遇アカウント導入後6ヶ月間BAN無し、売上150%増

**事例2: BtoB企業B社**
- 課題：リード獲得単価が高騰（1件あたり15,000円）
- 結果：適切な運用サポートにより、CPA 6,500円まで削減

**事例3: スタートアップC社**
- 課題：社内に広告運用ノウハウがない
- 結果：0から立ち上げ、3ヶ月で月間500万円の広告配信を実現

## まとめ：Meta広告運用を成功させるために

Meta広告で成果を出すためには、以下の3つが重要です：

1. **アカウントの安定性確保**：BAN対策は最優先事項
2. **正しい運用知識**：設定ミスによる無駄を排除
3. **継続的な改善**：PDCAを高速で回す

特に、**アカウントBANのリスク**は事業継続に直結する深刻な問題です。優遇アカウントの活用により、このリスクを大幅に軽減できます。

---

**Meta広告の運用でお困りの方、優遇アカウントレンタルにご興味のある方は、お気軽にご相談ください。**

初回コンサルティング（30分）は無料で承っております。あなたのビジネスに最適な広告戦略をご提案いたします。

【お問い合わせ】
下記フォームよりお気軽にご連絡ください。
→ [お問い合わせフォーム]"""


def main():
    """Test the writer module"""
    from dotenv import load_dotenv

    load_dotenv()

    openai_key = os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    demo_mode = os.getenv("DEMO_MODE", "false").lower() == "true"

    if not openai_key and not gemini_key and not demo_mode:
        print("❌ OPENAI_API_KEY or GEMINI_API_KEY not found. Running in demo mode.")
        demo_mode = True

    writer = Writer(openai_key, gemini_key, demo_mode=demo_mode, prefer_gemini=True)

    # Test data
    title = "【2024年最新】Meta広告のBAN対策完全ガイド｜優遇アカウント活用法"
    keyword = "Meta広告 運用代行"
    trends = {"trending_topics": ["BAN対策", "優遇アカウント", "代理店アカウント"]}
    competitors = []

    print("\n=== Step 1: Create Article Structure ===")
    structure = writer.create_article_structure(title, keyword, trends, competitors)
    print(f"✅ Structure created with {len(structure.get('sections', []))} sections")

    print("\n=== Step 2: Write Article Content ===")
    article = writer.write_article(structure)
    print(f"✅ Article written ({len(article)} characters)")

    # Save results
    output_dir = "./outputs"
    os.makedirs(output_dir, exist_ok=True)

    # Save structure
    with open(f"{output_dir}/article_structure.json", 'w', encoding='utf-8') as f:
        json.dump(structure, f, ensure_ascii=False, indent=2)

    # Save article
    with open(f"{output_dir}/article.md", 'w', encoding='utf-8') as f:
        f.write(article)

    print(f"\n💾 Structure saved to: {output_dir}/article_structure.json")
    print(f"💾 Article saved to: {output_dir}/article.md")

    # Preview
    print("\n=== Article Preview ===")
    print(article[:500] + "...\n")


if __name__ == "__main__":
    main()
