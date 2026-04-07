"""
Add Questions Script
Easily add new questions to the question bank
"""

import sys
import os
import json

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.question_retriever import QuestionRetriever


def add_interactive():
    """Add questions interactively via command line"""
    print("=" * 70)
    print("ADD QUESTIONS INTERACTIVELY")
    print("=" * 70)
    
    retriever = QuestionRetriever()
    
    print("\nEnter questions one at a time. Type 'done' when finished.")
    print("Leave a field blank to skip (will use default values)\n")
    
    added_count = 0
    
    while True:
        print("-" * 70)
        text = input("Question text (or 'done' to finish): ").strip()
        
        if text.lower() == 'done':
            break
        
        if not text:
            print("Question text cannot be empty!")
            continue
        
        intent = input("Intent [environmental_compliance]: ").strip()
        if not intent:
            intent = "environmental_compliance"
        
        category = input("Category [general]: ").strip()
        if not category:
            category = "general"
        
        tags_input = input("Tags (comma-separated): ").strip()
        tags = [tag.strip() for tag in tags_input.split(',')] if tags_input else []
        
        # Add question
        new_q = retriever.add_question(
            text=text,
            intent=intent,
            category=category,
            tags=tags
        )
        
        print(f"✓ Added question ID {new_q['id']}")
        added_count += 1
    
    print(f"\n✓ Successfully added {added_count} questions!")


def add_from_file(filepath):
    """Add questions from a JSON file"""
    print("=" * 70)
    print(f"ADDING QUESTIONS FROM FILE: {filepath}")
    print("=" * 70)
    
    if not os.path.exists(filepath):
        print(f"\n❌ Error: File not found: {filepath}")
        return
    
    # Load questions from file
    with open(filepath, 'r', encoding='utf-8') as f:
        new_questions = json.load(f)
    
    print(f"\nFound {len(new_questions)} questions in file")
    
    # Initialize retriever
    retriever = QuestionRetriever()
    
    # Add questions
    print("\nAdding questions...")
    for q in new_questions:
        retriever.add_question(
            text=q['text'],
            intent=q.get('intent', 'environmental_compliance'),
            category=q.get('category', 'general'),
            tags=q.get('tags', [])
        )
    
    print(f"\n✓ Successfully added {len(new_questions)} questions!")


def add_from_csv(filepath):
    """Add questions from a CSV file"""
    import csv
    
    print("=" * 70)
    print(f"ADDING QUESTIONS FROM CSV: {filepath}")
    print("=" * 70)
    
    if not os.path.exists(filepath):
        print(f"\n❌ Error: File not found: {filepath}")
        return
    
    # Read CSV
    questions = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            questions.append({
                'text': row['text'],
                'intent': row.get('intent', 'environmental_compliance'),
                'category': row.get('category', 'general'),
                'tags': [tag.strip() for tag in row.get('tags', '').split(',') if tag.strip()]
            })
    
    print(f"\nFound {len(questions)} questions in CSV")
    
    # Initialize retriever
    retriever = QuestionRetriever()
    
    # Add questions
    print("\nAdding questions...")
    for q in questions:
        retriever.add_question(
            text=q['text'],
            intent=q['intent'],
            category=q['category'],
            tags=q['tags']
        )
    
    print(f"\n✓ Successfully added {len(questions)} questions!")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Add questions to the question bank')
    parser.add_argument('--file', help='JSON file with questions to add')
    parser.add_argument('--csv', help='CSV file with questions to add')
    parser.add_argument('--interactive', action='store_true', help='Add questions interactively')
    
    args = parser.parse_args()
    
    if args.file:
        add_from_file(args.file)
    elif args.csv:
        add_from_csv(args.csv)
    elif args.interactive:
        add_interactive()
    else:
        # Default to interactive if no arguments
        add_interactive()


if __name__ == "__main__":
    main()
