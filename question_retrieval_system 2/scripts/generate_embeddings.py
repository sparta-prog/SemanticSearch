"""
Generate Embeddings Script
One-time script to generate embeddings for all questions in questions.json
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.question_retriever import QuestionRetriever
import json


def main():
    print("=" * 70)
    print("GENERATING EMBEDDINGS FOR QUESTION BANK")
    print("=" * 70)
    
    questions_path = 'data/questions.json'
    embeddings_path = 'data/embeddings.npy'
    
    # Check if questions file exists
    if not os.path.exists(questions_path):
        print(f"\n❌ Error: {questions_path} not found!")
        print("\nPlease create your questions file first.")
        print("You can copy from data/sample_questions.json:")
        print("  cp data/sample_questions.json data/questions.json")
        return
    
    # Load questions to show count
    with open(questions_path, 'r') as f:
        questions = json.load(f)
    
    print(f"\nFound {len(questions)} questions in {questions_path}")
    
    # Check if embeddings already exist
    if os.path.exists(embeddings_path):
        response = input(f"\n⚠️  Embeddings already exist at {embeddings_path}")
        response = input("Do you want to regenerate them? (y/n): ")
        if response.lower() != 'y':
            print("Cancelled. Using existing embeddings.")
            return
        else:
            print("\nRegenerating embeddings...")
            os.remove(embeddings_path)
    
    # Initialize retriever (this will generate embeddings)
    print("\nInitializing question retriever...")
    print("This will generate embeddings for all questions...\n")
    
    retriever = QuestionRetriever(
        questions_path=questions_path,
        embeddings_path=embeddings_path
    )
    
    print("\n" + "=" * 70)
    print("✓ EMBEDDINGS GENERATED SUCCESSFULLY")
    print("=" * 70)
    print(f"\nEmbeddings saved to: {embeddings_path}")
    print(f"Shape: {retriever.embeddings.shape}")
    print(f"Size: {retriever.embeddings.nbytes / 1024 / 1024:.2f} MB")
    
    # Show statistics
    stats = retriever.get_statistics()
    print(f"\nDatabase Statistics:")
    print(f"  Total Questions: {stats['total_questions']}")
    print(f"  Categories: {len(stats['categories'])}")
    print(f"  Embedding Dimension: {stats['embedding_dimension']}")
    
    print("\n✓ You can now run app.py to build question templates!")


if __name__ == "__main__":
    main()
