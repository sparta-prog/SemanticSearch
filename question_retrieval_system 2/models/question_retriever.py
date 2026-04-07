"""
Question Retrieval System
Core module for semantic search and template building
"""

import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Optional
import os


class QuestionRetriever:
    """
    Main class for question retrieval and template building
    
    Features:
    - Semantic search using embeddings
    - Category and tag filtering
    - Template generation
    - Add/update questions dynamically
    """
    
    def __init__(self, 
                 questions_path='data/questions.json',
                 embeddings_path='data/embeddings.npy',
                 model_name='all-MiniLM-L6-v2'):
        """
        Initialize the question retrieval system
        
        Args:
            questions_path: Path to questions JSON file
            embeddings_path: Path to embeddings numpy file
            model_name: Sentence transformer model to use
                       Options: 'all-MiniLM-L6-v2' (fast, 384 dims)
                               'all-mpnet-base-v2' (better quality, 768 dims)
        """
        print(f"Initializing QuestionRetriever with model: {model_name}")
        
        self.model = SentenceTransformer(model_name)
        self.questions_path = questions_path
        self.embeddings_path = embeddings_path
        
        # Load questions
        self.questions = self._load_questions()
        print(f"Loaded {len(self.questions)} questions")
        
        # Load or generate embeddings
        self.embeddings = self._load_or_generate_embeddings()
        print(f"Embeddings shape: {self.embeddings.shape}")
    
    def _load_questions(self) -> List[Dict]:
        """Load questions from JSON file"""
        if not os.path.exists(self.questions_path):
            print(f"Warning: {self.questions_path} not found. Creating empty question bank.")
            return []
        
        with open(self.questions_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _load_or_generate_embeddings(self) -> np.ndarray:
        """Load existing embeddings or generate new ones"""
        if os.path.exists(self.embeddings_path) and len(self.questions) > 0:
            print("Loading existing embeddings...")
            embeddings = np.load(self.embeddings_path)
            
            # Verify dimensions match
            if embeddings.shape[0] == len(self.questions):
                return embeddings
            else:
                print(f"Warning: Embedding count ({embeddings.shape[0]}) doesn't match question count ({len(self.questions)})")
                print("Regenerating embeddings...")
        
        if len(self.questions) == 0:
            print("No questions found. Returning empty embeddings.")
            return np.array([])
        
        # Generate embeddings
        print("Generating embeddings for all questions...")
        question_texts = [q['text'] for q in self.questions]
        embeddings = self.model.encode(
            question_texts, 
            show_progress_bar=True,
            batch_size=32
        )
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(self.embeddings_path), exist_ok=True)
        
        # Save embeddings
        np.save(self.embeddings_path, embeddings)
        print(f"Embeddings saved to {self.embeddings_path}")
        return embeddings
    
    def search_by_query(self, 
                        query: str, 
                        top_k: int = 10,
                        intent: Optional[str] = None,
                        category: Optional[str] = None,
                        min_similarity: float = 0.0) -> List[Dict]:
        """
        Search for questions similar to the query
        
        Args:
            query: Search query (e.g., "environmental compliance")
            top_k: Number of results to return
            intent: Filter by intent (optional)
            category: Filter by category (optional)
            min_similarity: Minimum similarity threshold (0-1)
        
        Returns:
            List of questions with similarity scores
        """
        if len(self.questions) == 0:
            print("No questions in database.")
            return []
        
        # Encode query
        query_embedding = self.model.encode([query])
        
        # Calculate similarities
        similarities = cosine_similarity(query_embedding, self.embeddings)[0]
        
        # Get indices sorted by similarity
        sorted_indices = np.argsort(similarities)[::-1]
        
        # Filter and collect results
        results = []
        for idx in sorted_indices:
            question = self.questions[idx]
            similarity_score = float(similarities[idx])
            
            # Apply filters
            if similarity_score < min_similarity:
                continue
            if intent and question.get('intent') != intent:
                continue
            if category and question.get('category') != category:
                continue
            
            results.append({
                'id': question['id'],
                'text': question['text'],
                'intent': question.get('intent'),
                'category': question.get('category'),
                'tags': question.get('tags', []),
                'similarity': similarity_score
            })
            
            if len(results) == top_k:
                break
        
        return results
    
    def get_questions_by_intent(self, intent: str) -> List[Dict]:
        """Get all questions for a specific intent"""
        return [q for q in self.questions if q.get('intent') == intent]
    
    def get_questions_by_category(self, category: str) -> List[Dict]:
        """Get all questions for a specific category"""
        return [q for q in self.questions if q.get('category') == category]
    
    def get_questions_by_tags(self, tags: List[str], match_all: bool = False) -> List[Dict]:
        """
        Get questions matching given tags
        
        Args:
            tags: List of tags to search for
            match_all: If True, question must have ALL tags. If False, ANY tag matches.
        """
        results = []
        for q in self.questions:
            q_tags = set(q.get('tags', []))
            search_tags = set(tags)
            
            if match_all:
                if search_tags.issubset(q_tags):
                    results.append(q)
            else:
                if q_tags.intersection(search_tags):
                    results.append(q)
        
        return results
    
    def build_template(self, 
                      query: str,
                      categories: Optional[List[str]] = None,
                      questions_per_category: int = 5,
                      min_similarity: float = 0.3) -> Dict:
        """
        Build a question template based on query and categories
        
        Args:
            query: Main topic (e.g., "environmental compliance")
            categories: List of categories to include (optional)
            questions_per_category: Number of questions per category
            min_similarity: Minimum similarity threshold
        
        Returns:
            Dictionary with structured template
        """
        template = {
            'topic': query,
            'categories': {},
            'total_questions': 0
        }
        
        if categories:
            # Get questions for each category
            for category in categories:
                category_questions = self.search_by_query(
                    query=query,
                    category=category,
                    top_k=questions_per_category,
                    min_similarity=min_similarity
                )
                
                template['categories'][category] = {
                    'questions': [q['text'] for q in category_questions],
                    'count': len(category_questions)
                }
                template['total_questions'] += len(category_questions)
        else:
            # Get top questions across all categories
            all_questions = self.search_by_query(
                query, 
                top_k=50,
                min_similarity=min_similarity
            )
            
            # Group by category
            category_groups = {}
            for q in all_questions:
                cat = q.get('category', 'uncategorized')
                if cat not in category_groups:
                    category_groups[cat] = []
                category_groups[cat].append(q['text'])
            
            template['categories'] = {
                cat: {'questions': questions, 'count': len(questions)}
                for cat, questions in category_groups.items()
            }
            template['total_questions'] = len(all_questions)
        
        return template
    
    def add_question(self, text: str, intent: str, category: str, tags: List[str]) -> Dict:
        """
        Add a new question to the database
        
        Args:
            text: Question text
            intent: Question intent/purpose
            category: Question category
            tags: List of tags
        
        Returns:
            The newly created question dict
        """
        new_id = max([q['id'] for q in self.questions]) + 1 if self.questions else 1
        
        new_question = {
            'id': new_id,
            'text': text,
            'intent': intent,
            'category': category,
            'tags': tags
        }
        
        # Add to questions list
        self.questions.append(new_question)
        
        # Generate embedding for new question
        new_embedding = self.model.encode([text])
        
        # Append to embeddings
        if len(self.embeddings) == 0:
            self.embeddings = new_embedding
        else:
            self.embeddings = np.vstack([self.embeddings, new_embedding])
        
        # Save updated data
        self._save_questions()
        self._save_embeddings()
        
        print(f"Added question ID {new_id}: {text[:50]}...")
        return new_question
    
    def add_questions_batch(self, questions: List[Dict]) -> List[Dict]:
        """
        Add multiple questions at once
        
        Args:
            questions: List of question dicts with 'text', 'intent', 'category', 'tags'
        
        Returns:
            List of newly created question dicts
        """
        added_questions = []
        
        for q in questions:
            new_q = self.add_question(
                text=q['text'],
                intent=q['intent'],
                category=q['category'],
                tags=q['tags']
            )
            added_questions.append(new_q)
        
        print(f"Batch added {len(added_questions)} questions")
        return added_questions
    
    def get_statistics(self) -> Dict:
        """Get statistics about the question bank"""
        intents = {}
        categories = {}
        tags = {}
        
        for q in self.questions:
            # Count intents
            intent = q.get('intent', 'unknown')
            intents[intent] = intents.get(intent, 0) + 1
            
            # Count categories
            category = q.get('category', 'unknown')
            categories[category] = categories.get(category, 0) + 1
            
            # Count tags
            for tag in q.get('tags', []):
                tags[tag] = tags.get(tag, 0) + 1
        
        return {
            'total_questions': len(self.questions),
            'intents': intents,
            'categories': categories,
            'tags': tags,
            'embedding_dimension': self.embeddings.shape[1] if len(self.embeddings) > 0 else 0
        }
    
    def _save_questions(self):
        """Save questions to JSON file"""
        os.makedirs(os.path.dirname(self.questions_path), exist_ok=True)
        with open(self.questions_path, 'w', encoding='utf-8') as f:
            json.dump(self.questions, f, indent=2, ensure_ascii=False)
    
    def _save_embeddings(self):
        """Save embeddings to numpy file"""
        os.makedirs(os.path.dirname(self.embeddings_path), exist_ok=True)
        np.save(self.embeddings_path, self.embeddings)


if __name__ == "__main__":
    # Quick test
    print("Testing QuestionRetriever...")
    retriever = QuestionRetriever()
    
    if len(retriever.questions) > 0:
        print("\nRunning test search...")
        results = retriever.search_by_query("environmental compliance", top_k=3)
        for i, result in enumerate(results, 1):
            print(f"{i}. {result['text'][:60]}... (similarity: {result['similarity']:.3f})")
    else:
        print("\nNo questions found. Please add questions to data/questions.json")
