"""
Advanced Usage Examples
Advanced features and use cases for the question retrieval system
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.question_retriever import QuestionRetriever
from utils.template_exporter import export_all_formats
import json


def example_1_multi_category_template():
    """Example 1: Build template with multiple specific categories"""
    print("=" * 70)
    print("EXAMPLE 1: Multi-Category Template Generation")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Build comprehensive template across multiple categories
    template = retriever.build_template(
        query="comprehensive environmental compliance",
        categories=[
            "air_quality",
            "water_quality",
            "waste_management",
            "soil_contamination",
            "noise_pollution"
        ],
        questions_per_category=8,
        min_similarity=0.2
    )
    
    print(f"\nGenerated template: {template['topic']}")
    print(f"Total questions: {template['total_questions']}")
    print(f"Categories covered: {len(template['categories'])}\n")
    
    # Show summary
    for category, data in template['categories'].items():
        print(f"  - {category}: {data['count']} questions")
    
    # Export in all formats
    os.makedirs('outputs/advanced', exist_ok=True)
    export_all_formats(template, 'comprehensive_compliance', 'outputs/advanced')


def example_2_similarity_threshold():
    """Example 2: Using similarity thresholds to filter results"""
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Similarity Threshold Filtering")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    query = "hazardous material handling"
    
    # Search with different similarity thresholds
    thresholds = [0.0, 0.3, 0.5, 0.7]
    
    for threshold in thresholds:
        results = retriever.search_by_query(
            query=query,
            top_k=20,
            min_similarity=threshold
        )
        
        print(f"\nThreshold {threshold:.1f}: Found {len(results)} results")
        if results:
            print(f"  Top result: {results[0]['text'][:60]}...")
            print(f"  Similarity: {results[0]['similarity']:.3f}")


def example_3_custom_template_structure():
    """Example 3: Create custom template with specific structure"""
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Custom Template Structure")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Create custom template structure
    custom_template = {
        'topic': 'Environmental Compliance Audit Checklist',
        'sections': {},
        'total_questions': 0
    }
    
    # Define sections with custom queries
    sections = {
        'Pre-Audit Preparation': 'documentation requirements audit preparation',
        'Air Quality Assessment': 'air emissions monitoring testing',
        'Water Management': 'water discharge treatment wastewater',
        'Waste Handling': 'waste disposal storage hazardous',
        'Reporting Requirements': 'reporting compliance documentation'
    }
    
    for section_name, section_query in sections.items():
        results = retriever.search_by_query(
            query=section_query,
            top_k=5,
            min_similarity=0.2
        )
        
        custom_template['sections'][section_name] = {
            'questions': [r['text'] for r in results],
            'count': len(results)
        }
        custom_template['total_questions'] += len(results)
    
    # Show structure
    print(f"\nCustom Template: {custom_template['topic']}")
    print(f"Total Questions: {custom_template['total_questions']}\n")
    
    for section, data in custom_template['sections'].items():
        print(f"\n{section} ({data['count']} questions):")
        for i, q in enumerate(data['questions'][:3], 1):
            print(f"  {i}. {q}")
    
    # Save custom template
    os.makedirs('outputs/advanced', exist_ok=True)
    with open('outputs/advanced/custom_audit_checklist.json', 'w') as f:
        json.dump(custom_template, f, indent=2)
    print("\n✓ Custom template saved to outputs/advanced/custom_audit_checklist.json")


def example_4_comparative_analysis():
    """Example 4: Compare questions across different topics"""
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Comparative Topic Analysis")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    topics = [
        "air quality monitoring",
        "water quality testing",
        "waste management procedures"
    ]
    
    print("\nComparing question coverage across topics:\n")
    
    for topic in topics:
        results = retriever.search_by_query(query=topic, top_k=10)
        
        categories = {}
        for r in results:
            cat = r['category']
            categories[cat] = categories.get(cat, 0) + 1
        
        print(f"{topic}:")
        print(f"  Total results: {len(results)}")
        print(f"  Categories: {', '.join(categories.keys())}")
        print(f"  Top question: {results[0]['text'][:50]}...")
        print()


def example_5_batch_template_generation():
    """Example 5: Generate multiple templates for different use cases"""
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Batch Template Generation")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Define different use case scenarios
    scenarios = {
        'new_facility_setup': {
            'query': 'new facility environmental permits licensing',
            'categories': ['licensing', 'permits', 'assessment']
        },
        'annual_compliance_audit': {
            'query': 'annual compliance audit reporting',
            'categories': ['auditing', 'reporting', 'documentation']
        },
        'incident_response': {
            'query': 'environmental incident response emergency',
            'categories': ['incident_reporting', 'emergency_procedures']
        }
    }
    
    os.makedirs('outputs/advanced/scenarios', exist_ok=True)
    
    for scenario_name, config in scenarios.items():
        print(f"\nGenerating template for: {scenario_name}")
        
        template = retriever.build_template(
            query=config['query'],
            categories=config.get('categories'),
            questions_per_category=7
        )
        
        # Save as JSON
        output_path = f"outputs/advanced/scenarios/{scenario_name}.json"
        with open(output_path, 'w') as f:
            json.dump(template, f, indent=2)
        
        print(f"  ✓ Saved {template['total_questions']} questions to {output_path}")


def example_6_tag_based_clustering():
    """Example 6: Cluster questions by tags for topic discovery"""
    print("\n" + "=" * 70)
    print("EXAMPLE 6: Tag-Based Question Clustering")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Get all unique tags
    all_tags = set()
    for q in retriever.questions:
        all_tags.update(q.get('tags', []))
    
    print(f"\nTotal unique tags: {len(all_tags)}\n")
    
    # Find questions for top tags
    stats = retriever.get_statistics()
    top_tags = sorted(stats['tags'].items(), key=lambda x: x[1], reverse=True)[:5]
    
    print("Top tags and their question counts:")
    for tag, count in top_tags:
        questions = retriever.get_questions_by_tags([tag])
        print(f"\n{tag} ({count} questions):")
        for i, q in enumerate(questions[:3], 1):
            print(f"  {i}. {q['text'][:60]}...")


def example_7_progressive_refinement():
    """Example 7: Progressive query refinement"""
    print("\n" + "=" * 70)
    print("EXAMPLE 7: Progressive Query Refinement")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    # Start broad, then refine
    queries = [
        "environmental compliance",
        "environmental compliance waste",
        "environmental compliance hazardous waste disposal"
    ]
    
    print("\nShowing how query refinement narrows results:\n")
    
    for query in queries:
        results = retriever.search_by_query(query, top_k=5)
        
        print(f"Query: '{query}'")
        print(f"  Results: {len(results)}")
        if results:
            print(f"  Top match: {results[0]['text'][:50]}...")
            print(f"  Similarity: {results[0]['similarity']:.3f}")
        print()


if __name__ == "__main__":
    print("\nRUNNING ADVANCED USAGE EXAMPLES")
    print("=" * 70)
    
    try:
        example_1_multi_category_template()
        example_2_similarity_threshold()
        example_3_custom_template_structure()
        example_4_comparative_analysis()
        example_5_batch_template_generation()
        example_6_tag_based_clustering()
        example_7_progressive_refinement()
        
        print("\n" + "=" * 70)
        print("✓ ALL ADVANCED EXAMPLES COMPLETED SUCCESSFULLY")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
