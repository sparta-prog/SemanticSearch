"""
Main Application - Question Retrieval System
Demonstrates core functionality and template building
"""

from models.question_retriever import QuestionRetriever
from utils.template_exporter import export_to_word, export_to_markdown, export_to_csv, export_all_formats
import os


def main():
    print("=" * 70)
    print("QUESTION RETRIEVAL SYSTEM - ENVIRONMENTAL COMPLIANCE")
    print("=" * 70)
    
    # Initialize retriever
    print("\nInitializing system...")
    retriever = QuestionRetriever()
    
    # Show statistics
    print("\n" + "-" * 70)
    print("DATABASE STATISTICS")
    print("-" * 70)
    stats = retriever.get_statistics()
    print(f"Total Questions: {stats['total_questions']}")
    print(f"\nCategories ({len(stats['categories'])}):")
    for category, count in sorted(stats['categories'].items(), key=lambda x: x[1], reverse=True):
        print(f"  - {category}: {count}")
    
    if len(retriever.questions) == 0:
        print("\n⚠️  No questions found!")
        print("Please add questions to data/questions.json")
        print("You can copy from data/sample_questions.json to get started")
        return
    
    # Example 1: Build comprehensive environmental compliance template
    print("\n" + "=" * 70)
    print("EXAMPLE 1: Building Environmental Compliance Template")
    print("=" * 70)
    
    template = retriever.build_template(
        query="environmental compliance",
        categories=["air_quality", "water_quality", "waste_management"],
        questions_per_category=5
    )
    
    print(f"\nTopic: {template['topic']}")
    print(f"Total Questions: {template['total_questions']}\n")
    
    for category, data in template['categories'].items():
        print(f"\n{category.upper().replace('_', ' ')} ({data['count']} questions):")
        print("-" * 60)
        for i, question in enumerate(data['questions'], 1):
            print(f"{i}. {question}")
    
    # Create outputs directory
    os.makedirs('outputs', exist_ok=True)
    os.makedirs('data/question_templates', exist_ok=True)
    
    # Export template
    print("\n" + "-" * 70)
    print("Exporting template to multiple formats...")
    print("-" * 70)
    
    export_to_word(template, 'outputs/environmental_compliance_template.docx')
    export_to_markdown(template, 'outputs/environmental_compliance_template.md')
    export_to_csv(template, 'outputs/environmental_compliance_template.csv')
    
    # Save JSON for programmatic use
    import json
    with open('data/question_templates/environmental_compliance.json', 'w') as f:
        json.dump(template, f, indent=2)
    print("✓ JSON template saved to data/question_templates/environmental_compliance.json")
    
    
    # Example 2: Semantic search for specific topics
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Searching for Permit-Related Questions")
    print("=" * 70)
    
    results = retriever.search_by_query(
        query="permit application requirements",
        top_k=5
    )
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result['text']}")
        print(f"   Category: {result['category']}")
        print(f"   Tags: {', '.join(result['tags'])}")
        print(f"   Similarity: {result['similarity']:.3f}")
    
    
    # Example 3: Filter by tags
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Questions Tagged with 'regulations' or 'penalties'")
    print("=" * 70)
    
    tagged_questions = retriever.get_questions_by_tags(
        tags=['regulations', 'penalties'],
        match_all=False  # Match ANY tag
    )
    
    print(f"\nFound {len(tagged_questions)} questions:")
    for i, q in enumerate(tagged_questions[:5], 1):
        print(f"\n{i}. {q['text']}")
        print(f"   Tags: {', '.join(q['tags'])}")
    
    
    # Example 4: Build focused template
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Building Waste Management Template")
    print("=" * 70)
    
    waste_template = retriever.build_template(
        query="waste management procedures",
        categories=["waste_management"],
        questions_per_category=10
    )
    
    print(f"\nTopic: {waste_template['topic']}")
    print(f"Total Questions: {waste_template['total_questions']}")
    
    # Export this template too
    export_to_word(waste_template, 'outputs/waste_management_template.docx')
    print("\n✓ Waste management template exported")
    
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"\n✓ Generated {len(os.listdir('outputs'))} output files in outputs/")
    print("✓ Templates saved to data/question_templates/")
    print("\nYou can now:")
    print("  1. Review templates in the outputs/ directory")
    print("  2. Customize searches by modifying the examples above")
    print("  3. Add more questions using scripts/add_questions.py")
    print("  4. See examples/ directory for more advanced usage")
    print("\n" + "=" * 70)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
