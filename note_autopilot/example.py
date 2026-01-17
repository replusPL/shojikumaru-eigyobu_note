#!/usr/bin/env python3
"""
Example usage of NoteAutoPilot
Quick start script for testing the system
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add modules to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))

from modules.researcher import Researcher
from modules.writer import Writer
from modules.visualizer import Visualizer


def example_research_only():
    """Example: Research and title generation only"""
    print("=" * 60)
    print("Example 1: Research & Title Generation")
    print("=" * 60)

    openai_key = os.getenv("OPENAI_API_KEY")
    researcher = Researcher(openai_key, demo_mode=not openai_key)

    keyword = "Meta広告 BAN対策"

    # Extract trends
    print(f"\n🔍 Researching keyword: {keyword}")
    trends = researcher.extract_trends(keyword)

    # Analyze competitors
    print("\n📊 Analyzing competitors...")
    competitors = researcher.analyze_competitors(keyword, num_articles=3)

    # Generate titles
    print("\n✨ Generating title options...")
    titles = researcher.generate_titles(keyword, trends, competitors, num_titles=5)

    print("\n📝 Generated Titles:")
    for i, title in enumerate(titles, 1):
        print(f"{i}. {title}")


def example_full_article():
    """Example: Complete article generation"""
    print("=" * 60)
    print("Example 2: Full Article Generation")
    print("=" * 60)

    openai_key = os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    researcher = Researcher(openai_key, demo_mode=not openai_key)
    writer = Writer(openai_key, gemini_key, demo_mode=not (openai_key or gemini_key), prefer_gemini=True)

    keyword = "Meta広告 優遇アカウント"

    # Research
    print(f"\n🔍 Researching: {keyword}")
    trends = researcher.extract_trends(keyword)
    competitors = researcher.analyze_competitors(keyword, num_articles=2)
    titles = researcher.generate_titles(keyword, trends, competitors, num_titles=3)

    selected_title = titles[0]
    print(f"\n📝 Selected Title: {selected_title}")

    # Create structure
    print("\n🏗️  Creating article structure...")
    structure = writer.create_article_structure(selected_title, keyword, trends, competitors)

    # Write article
    print("\n✍️  Writing article...")
    article = writer.write_article(structure)

    print(f"\n✅ Article completed!")
    print(f"   - Sections: {len(structure.get('sections', []))}")
    print(f"   - Characters: {len(article)}")

    # Save
    os.makedirs("./outputs", exist_ok=True)
    with open("./outputs/example_article.md", "w", encoding="utf-8") as f:
        f.write(article)

    print(f"\n💾 Article saved to: ./outputs/example_article.md")


def example_with_visuals():
    """Example: Article with diagrams and images"""
    print("=" * 60)
    print("Example 3: Article with Visual Enhancement")
    print("=" * 60)

    openai_key = os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    unsplash_key = os.getenv("UNSPLASH_ACCESS_KEY")

    researcher = Researcher(openai_key, demo_mode=not openai_key)
    writer = Writer(openai_key, gemini_key, demo_mode=not (openai_key or gemini_key), prefer_gemini=True)
    visualizer = Visualizer(openai_key, gemini_key, unsplash_key, demo_mode=not (openai_key or gemini_key))

    keyword = "Meta広告 運用代行"

    # Quick research
    print(f"\n🔍 Quick research for: {keyword}")
    trends = {"trending_topics": ["BAN対策", "優遇アカウント", "代理店"]}
    competitors = []
    title = "Meta広告運用代行で成果を出す3つのポイント"

    # Create structure and article
    print("\n✍️  Creating article...")
    structure = writer.create_article_structure(title, keyword, trends, competitors)
    article = writer.write_article(structure)

    # Add visuals
    print("\n🎨 Adding diagram images with nanobanana and photos...")
    diagram_paths = visualizer.generate_diagram_images(article, structure, output_dir="./outputs/diagrams")
    images = visualizer.fetch_images(structure, num_images_per_section=1)
    enhanced = visualizer.enhance_article_with_visuals(article, structure, diagram_paths, images)

    print(f"\n✅ Enhanced article completed!")
    print(f"   - Diagram Images: {len(diagram_paths)}")
    print(f"   - Photos: {sum(len(imgs) for imgs in images.values())}")

    # Save
    os.makedirs("./outputs", exist_ok=True)
    with open("./outputs/example_enhanced.md", "w", encoding="utf-8") as f:
        f.write(enhanced)

    print(f"\n💾 Enhanced article saved to: ./outputs/example_enhanced.md")


def main():
    """Run examples"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║           📚 NoteAutoPilot - Examples                     ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝

Select an example to run:

1. Research & Title Generation (fastest)
2. Full Article Generation (moderate)
3. Article with Visual Enhancement (complete)
4. Run all examples

Enter choice (1-4): """)

    choice = input().strip()

    if choice == "1":
        example_research_only()
    elif choice == "2":
        example_full_article()
    elif choice == "3":
        example_with_visuals()
    elif choice == "4":
        example_research_only()
        print("\n" + "=" * 60 + "\n")
        example_full_article()
        print("\n" + "=" * 60 + "\n")
        example_with_visuals()
    else:
        print("❌ Invalid choice")

    print("\n✅ Example completed!\n")


if __name__ == "__main__":
    main()
