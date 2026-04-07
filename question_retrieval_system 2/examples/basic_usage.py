"""
Basic Usage Examples
Simple examples to get started with the question retrieval system
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.question_retriever import QuestionRetriever
from utils.template_exporter import export_to_word


def example_1_simple_search():
    """Example 1: Simple semantic search"""
    print("=" * 70)
    print("EXAMPLE 1: Simple Semantic Search")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Search for questions about permits
    query = "permit requirements"
    results = retriever.search_by_query(query, top_k=5)
    
    print(f"\nSearching for: '{query}'")
    print(f"Found {len(results)} results:\n")
    
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['text']}")
        print(f"   Similarity: {result['similarity']:.3f}")
        print(f"   Category: {result['category']}\n")


def example_2_category_filtering():
    """Example 2: Search within a specific category"""
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Search Within Specific Category")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Search only in waste_management category
    query = "disposal procedures"
    results = retriever.search_by_query(
        query=query,
        category="waste_management",
        top_k=5
    )
    
    print(f"\nSearching for: '{query}' in category 'waste_management'")
    print(f"Found {len(results)} results:\n")
    
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['text']}")
        print(f"   Similarity: {result['similarity']:.3f}\n")


def example_3_build_template():
    """Example 3: Build a question template"""
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Build Question Template")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Build template for environmental compliance
    template = retriever.build_template(
        query="environmental compliance procedures",
        questions_per_category=3
    )
    
    print(f"\nTopic: {template['topic']}")
    print(f"Total Questions: {template['total_questions']}")
    print(f"Categories: {len(template['categories'])}\n")
    
    # Show questions by category
    for category, data in template['categories'].items():
        print(f"\n{category.upper()}:")
        for i, question in enumerate(data['questions'], 1):
            print(f"  {i}. {question}")


def example_4_export_template():
    """Example 4: Build and export template to Word"""
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Build and Export Template")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Build template
    template = retriever.build_template(
        query="waste management compliance",
        categories=["waste_management"],
        questions_per_category=10
    )
    
    # Export to Word
    os.makedirs('outputs', exist_ok=True)
    output_path = 'outputs/waste_management_example.docx'
    export_to_word(template, output_path)
    
    print(f"\n✓ Template exported to {output_path}")
    print(f"  Total questions: {template['total_questions']}")


def example_5_get_by_tags():
    """Example 5: Find questions by tags"""
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Find Questions by Tags")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Find questions with specific tags
    tags = ['permits', 'licensing']
    questions = retriever.get_questions_by_tags(tags, match_all=False)
    
    print(f"\nQuestions with tags: {tags}")
    print(f"Found {len(questions)} questions:\n")
    
    for i, q in enumerate(questions[:5], 1):
        print(f"{i}. {q['text']}")
        print(f"   Tags: {', '.join(q['tags'])}\n")


def example_6_statistics():
    """Example 6: View database statistics"""
    print("\n" + "=" * 70)
    print("EXAMPLE 6: Database Statistics")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    stats = retriever.get_statistics()
    
    print(f"\nTotal Questions: {stats['total_questions']}")
    print(f"\nCategories ({len(stats['categories'])}):")
    for category, count in sorted(stats['categories'].items(), key=lambda x: x[1], reverse=True):
        print(f"  - {category}: {count}")
    
    print(f"\nIntents ({len(stats['intents'])}):")
    for intent, count in sorted(stats['intents'].items(), key=lambda x: x[1], reverse=True):
        print(f"  - {intent}: {count}")
    
    print(f"\nTop Tags:")
    top_tags = sorted(stats['tags'].items(), key=lambda x: x[1], reverse=True)[:10]
    for tag, count in top_tags:
        print(f"  - {tag}: {count}")


if __name__ == "__main__":
    print("\nRUNNING BASIC USAGE EXAMPLES")
    print("=" * 70)
    
    try:
        example_1_simple_search()
        example_2_category_filtering()
        example_3_build_template()
        example_4_export_template()
        example_5_get_by_tags()
        example_6_statistics()
        
        print("\n" + "=" * 70)
        print("✓ ALL EXAMPLES COMPLETED SUCCESSFULLY")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
