"""
Production-Grade Question Retriever
With comprehensive logging, exception handling, and monitoring
"""

import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Optional
import os
import logging
from datetime import datetime
from functools import wraps
import time

# Import our logging configuration
from config.logging_config import ProductionLogger, log_function_call, log_exceptions


class QuestionRetrieverError(Exception):
    """Base exception for QuestionRetriever errors"""
    pass


class DataLoadError(QuestionRetrieverError):
    """Raised when data files cannot be loaded"""
    pass


class EmbeddingError(QuestionRetrieverError):
    """Raised when embedding operations fail"""
    pass


class SearchError(QuestionRetrieverError):
    """Raised when search operations fail"""
    pass


class ProductionQuestionRetriever:
    """
    Production-grade question retrieval system with:
    - Comprehensive logging
    - Exception handling
    - Input validation
    - Performance monitoring
    - Error recovery
    """
    
    def __init__(self, 
                 questions_path: str = 'data/questions.json',
                 embeddings_path: str = 'data/embeddings.npy',
                 model_name: str = 'all-MiniLM-L6-v2',
                 log_level: str = 'INFO'):
        """
        Initialize the production question retrieval system
        
        Args:
            questions_path: Path to questions JSON file
            embeddings_path: Path to embeddings numpy file
            model_name: Sentence transformer model name
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        
        Raises:
            DataLoadError: If questions or embeddings cannot be loaded
            EmbeddingError: If model initialization fails
        """
        # Initialize logging
        ProductionLogger(app_name="question_retrieval", log_level=log_level)
        self.logger = logging.getLogger(__name__)
        
        self.logger.info("=" * 70)
        self.logger.info("Initializing Production Question Retrieval System")
        self.logger.info("=" * 70)
        
        # Store configuration
        self.questions_path = questions_path
        self.embeddings_path = embeddings_path
        self.model_name = model_name
        
        # Performance metrics
        self.metrics = {
            'total_queries': 0,
            'failed_queries': 0,
            'avg_query_time': 0.0,
            'last_query_time': None
        }
        
        try:
            # Initialize model
            self.logger.info(f"Loading sentence transformer model: {model_name}")
            self.model = self._load_model(model_name)
            self.logger.info("✓ Model loaded successfully")
            
            # Load questions
            self.logger.info(f"Loading questions from: {questions_path}")
            self.questions = self._load_questions()
            self.logger.info(f"✓ Loaded {len(self.questions)} questions")
            
            # Load or generate embeddings
            self.logger.info("Loading embeddings...")
            self.embeddings = self._load_or_generate_embeddings()
            self.logger.info(f"✓ Embeddings loaded: shape {self.embeddings.shape}")
            
            # Validate data consistency
            self._validate_data_consistency()
            
            self.logger.info("=" * 70)
            self.logger.info("✓ System initialized successfully")
            self.logger.info("=" * 70)
            
        except Exception as e:
            self.logger.critical(f"Failed to initialize system: {str(e)}", exc_info=True)
            raise
    
    def _load_model(self, model_name: str) -> SentenceTransformer:
        """
        Load sentence transformer model with error handling
        
        Args:
            model_name: Name of the model to load
        
        Returns:
            Loaded SentenceTransformer model
        
        Raises:
            EmbeddingError: If model cannot be loaded
        """
        try:
            start_time = time.time()
            model = SentenceTransformer(model_name)
            load_time = time.time() - start_time
            
            self.logger.info(f"Model loaded in {load_time:.2f}s")
            return model
            
        except Exception as e:
            self.logger.error(f"Failed to load model {model_name}: {str(e)}", exc_info=True)
            raise EmbeddingError(f"Could not load model {model_name}: {str(e)}") from e
    
    def _load_questions(self) -> List[Dict]:
        """
        Load questions from JSON file with validation
        
        Returns:
            List of question dictionaries
        
        Raises:
            DataLoadError: If file cannot be loaded or is invalid
        """
        try:
            if not os.path.exists(self.questions_path):
                self.logger.error(f"Questions file not found: {self.questions_path}")
                raise DataLoadError(f"Questions file not found: {self.questions_path}")
            
            with open(self.questions_path, 'r', encoding='utf-8') as f:
                questions = json.load(f)
            
            # Validate structure
            if not isinstance(questions, list):
                raise DataLoadError("Questions file must contain a JSON array")
            
            # Validate each question has required fields
            for i, q in enumerate(questions):
                if 'id' not in q or 'text' not in q:
                    self.logger.warning(f"Question {i} missing required fields: {q}")
            
            self.logger.debug(f"Validated {len(questions)} questions")
            return questions
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in questions file: {str(e)}", exc_info=True)
            raise DataLoadError(f"Invalid JSON format: {str(e)}") from e
        
        except Exception as e:
            self.logger.error(f"Error loading questions: {str(e)}", exc_info=True)
            raise DataLoadError(f"Failed to load questions: {str(e)}") from e
    
    def _load_or_generate_embeddings(self) -> np.ndarray:
        """
        Load existing embeddings or generate new ones
        
        Returns:
            NumPy array of embeddings
        
        Raises:
            EmbeddingError: If embeddings cannot be loaded or generated
        """
        try:
            # Try to load existing embeddings
            if os.path.exists(self.embeddings_path) and len(self.questions) > 0:
                self.logger.info("Loading existing embeddings from disk")
                embeddings = np.load(self.embeddings_path)
                
                # Validate dimensions
                if embeddings.shape[0] == len(self.questions):
                    self.logger.info(f"✓ Embeddings loaded: {embeddings.shape}")
                    return embeddings
                else:
                    self.logger.warning(
                        f"Embedding count mismatch: {embeddings.shape[0]} embeddings "
                        f"for {len(self.questions)} questions. Regenerating..."
                    )
            
            # Generate new embeddings
            if len(self.questions) == 0:
                self.logger.warning("No questions found. Returning empty embeddings.")
                return np.array([])
            
            return self._generate_embeddings()
            
        except Exception as e:
            self.logger.error(f"Error with embeddings: {str(e)}", exc_info=True)
            raise EmbeddingError(f"Failed to load/generate embeddings: {str(e)}") from e
    
    def _generate_embeddings(self) -> np.ndarray:
        """
        Generate embeddings for all questions
        
        Returns:
            NumPy array of embeddings
        
        Raises:
            EmbeddingError: If generation fails
        """
        try:
            self.logger.info("Generating embeddings for all questions...")
            question_texts = [q['text'] for q in self.questions]
            
            start_time = time.time()
            embeddings = self.model.encode(
                question_texts, 
                show_progress_bar=True,
                batch_size=32
            )
            generation_time = time.time() - start_time
            
            self.logger.info(
                f"✓ Generated {len(embeddings)} embeddings in {generation_time:.2f}s "
                f"({len(embeddings)/generation_time:.1f} questions/sec)"
            )
            
            # Save embeddings
            os.makedirs(os.path.dirname(self.embeddings_path), exist_ok=True)
            np.save(self.embeddings_path, embeddings)
            self.logger.info(f"✓ Embeddings saved to {self.embeddings_path}")
            
            return embeddings
            
        except Exception as e:
            self.logger.error(f"Failed to generate embeddings: {str(e)}", exc_info=True)
            raise EmbeddingError(f"Embedding generation failed: {str(e)}") from e
    
    def _validate_data_consistency(self):
        """
        Validate that questions and embeddings are consistent
        
        Raises:
            DataLoadError: If data is inconsistent
        """
        if len(self.questions) != len(self.embeddings):
            error_msg = (
                f"Data inconsistency: {len(self.questions)} questions but "
                f"{len(self.embeddings)} embeddings"
            )
            self.logger.error(error_msg)
            raise DataLoadError(error_msg)
        
        self.logger.debug("✓ Data consistency validated")
    
    @log_function_call
    def search_by_query(self, 
                        query: str, 
                        top_k: int = 10,
                        intent: Optional[str] = None,
                        category: Optional[str] = None,
                        min_similarity: float = 0.0) -> List[Dict]:
        """
        Search for questions similar to the query with comprehensive error handling
        
        Args:
            query: Search query
            top_k: Number of results to return
            intent: Filter by intent (optional)
            category: Filter by category (optional)
            min_similarity: Minimum similarity threshold (0-1)
        
        Returns:
            List of matching questions with similarity scores
        
        Raises:
            SearchError: If search fails
            ValueError: If parameters are invalid
        """
        # Input validation
        if not query or not query.strip():
            self.logger.warning("Empty query provided")
            raise ValueError("Query cannot be empty")
        
        if top_k < 1:
            self.logger.warning(f"Invalid top_k: {top_k}")
            raise ValueError("top_k must be at least 1")
        
        if not 0 <= min_similarity <= 1:
            self.logger.warning(f"Invalid min_similarity: {min_similarity}")
            raise ValueError("min_similarity must be between 0 and 1")
        
        # Log search parameters
        self.logger.info(
            f"Search query: '{query}' | top_k={top_k} | "
            f"intent={intent} | category={category} | min_similarity={min_similarity}"
        )
        
        start_time = time.time()
        
        try:
            # Check if system is ready
            if len(self.questions) == 0:
                self.logger.warning("No questions in database")
                return []
            
            # Encode query
            self.logger.debug(f"Encoding query: '{query}'")
            query_embedding = self.model.encode([query])
            
            # Calculate similarities
            self.logger.debug("Calculating similarities...")
            similarities = cosine_similarity(query_embedding, self.embeddings)[0]
            
            # Get sorted indices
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
            
            # Update metrics
            query_time = time.time() - start_time
            self._update_metrics(query_time, success=True)
            
            self.logger.info(
                f"✓ Search completed in {query_time:.3f}s | "
                f"Found {len(results)} results"
            )
            
            return results
            
        except Exception as e:
            query_time = time.time() - start_time
            self._update_metrics(query_time, success=False)
            
            self.logger.error(
                f"Search failed after {query_time:.3f}s: {str(e)}",
                exc_info=True,
                extra={'query': query, 'top_k': top_k}
            )
            raise SearchError(f"Search operation failed: {str(e)}") from e
    
    @log_exceptions
    def build_template(self, 
                      query: str,
                      categories: Optional[List[str]] = None,
                      questions_per_category: int = 5,
                      min_similarity: float = 0.3) -> Dict:
        """
        Build a question template with error handling
        
        Args:
            query: Main topic
            categories: List of categories to include
            questions_per_category: Number of questions per category
            min_similarity: Minimum similarity threshold
        
        Returns:
            Template dictionary
        
        Raises:
            SearchError: If template building fails
            ValueError: If parameters are invalid
        """
        # Input validation
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        
        if questions_per_category < 1:
            raise ValueError("questions_per_category must be at least 1")
        
        self.logger.info(
            f"Building template for '{query}' | "
            f"categories={categories} | questions_per_cat={questions_per_category}"
        )
        
        start_time = time.time()
        
        try:
            template = {
                'topic': query,
                'categories': {},
                'total_questions': 0,
                'generated_at': datetime.now().isoformat()
            }
            
            if categories:
                # Get questions for each category
                for category in categories:
                    self.logger.debug(f"Processing category: {category}")
                    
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
                    
                    self.logger.debug(
                        f"  - {category}: {len(category_questions)} questions"
                    )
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
            
            build_time = time.time() - start_time
            
            self.logger.info(
                f"✓ Template built in {build_time:.3f}s | "
                f"Total questions: {template['total_questions']} | "
                f"Categories: {len(template['categories'])}"
            )
            
            return template
            
        except Exception as e:
            build_time = time.time() - start_time
            self.logger.error(
                f"Template building failed after {build_time:.3f}s: {str(e)}",
                exc_info=True
            )
            raise SearchError(f"Template building failed: {str(e)}") from e
    
    @log_exceptions
    def add_question(self, 
                    text: str, 
                    intent: str, 
                    category: str, 
                    tags: List[str]) -> Dict:
        """
        Add a new question with validation and error handling
        
        Args:
            text: Question text
            intent: Question intent
            category: Question category
            tags: List of tags
        
        Returns:
            The newly created question
        
        Raises:
            ValueError: If input is invalid
            DataLoadError: If save fails
        """
        # Input validation
        if not text or not text.strip():
            raise ValueError("Question text cannot be empty")
        
        if not intent or not intent.strip():
            raise ValueError("Intent cannot be empty")
        
        if not category or not category.strip():
            raise ValueError("Category cannot be empty")
        
        if not isinstance(tags, list):
            raise ValueError("Tags must be a list")
        
        self.logger.info(f"Adding new question: '{text[:50]}...'")
        
        try:
            # Generate new ID
            new_id = max([q['id'] for q in self.questions]) + 1 if self.questions else 1
            
            new_question = {
                'id': new_id,
                'text': text.strip(),
                'intent': intent.strip(),
                'category': category.strip(),
                'tags': [tag.strip() for tag in tags],
                'created_at': datetime.now().isoformat()
            }
            
            # Add to questions list
            self.questions.append(new_question)
            
            # Generate embedding
            self.logger.debug("Generating embedding for new question")
            new_embedding = self.model.encode([text])
            
            # Append to embeddings
            if len(self.embeddings) == 0:
                self.embeddings = new_embedding
            else:
                self.embeddings = np.vstack([self.embeddings, new_embedding])
            
            # Save to disk
            self._save_questions()
            self._save_embeddings()
            
            self.logger.info(f"✓ Question added successfully with ID {new_id}")
            return new_question
            
        except Exception as e:
            self.logger.error(f"Failed to add question: {str(e)}", exc_info=True)
            raise DataLoadError(f"Could not add question: {str(e)}") from e
    
    def _save_questions(self):
        """Save questions to JSON file with error handling"""
        try:
            os.makedirs(os.path.dirname(self.questions_path), exist_ok=True)
            with open(self.questions_path, 'w', encoding='utf-8') as f:
                json.dump(self.questions, f, indent=2, ensure_ascii=False)
            self.logger.debug(f"✓ Questions saved to {self.questions_path}")
        except Exception as e:
            self.logger.error(f"Failed to save questions: {str(e)}", exc_info=True)
            raise DataLoadError(f"Could not save questions: {str(e)}") from e
    
    def _save_embeddings(self):
        """Save embeddings to numpy file with error handling"""
        try:
            os.makedirs(os.path.dirname(self.embeddings_path), exist_ok=True)
            np.save(self.embeddings_path, self.embeddings)
            self.logger.debug(f"✓ Embeddings saved to {self.embeddings_path}")
        except Exception as e:
            self.logger.error(f"Failed to save embeddings: {str(e)}", exc_info=True)
            raise DataLoadError(f"Could not save embeddings: {str(e)}") from e
    
    def _update_metrics(self, query_time: float, success: bool):
        """Update performance metrics"""
        self.metrics['total_queries'] += 1
        if not success:
            self.metrics['failed_queries'] += 1
        
        # Update average query time (rolling average)
        total = self.metrics['total_queries']
        old_avg = self.metrics['avg_query_time']
        self.metrics['avg_query_time'] = (old_avg * (total - 1) + query_time) / total
        self.metrics['last_query_time'] = datetime.now().isoformat()
    
    def get_metrics(self) -> Dict:
        """
        Get system performance metrics
        
        Returns:
            Dictionary of metrics
        """
        success_rate = (
            (self.metrics['total_queries'] - self.metrics['failed_queries']) / 
            self.metrics['total_queries'] * 100
            if self.metrics['total_queries'] > 0 else 0
        )
        
        return {
            **self.metrics,
            'success_rate': f"{success_rate:.2f}%",
            'total_questions': len(self.questions),
            'embedding_dimension': self.embeddings.shape[1] if len(self.embeddings) > 0 else 0
        }
    
    def health_check(self) -> Dict:
        """
        Perform system health check
        
        Returns:
            Health status dictionary
        """
        self.logger.info("Performing health check...")
        
        health = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'checks': {}
        }
        
        try:
            # Check questions loaded
            health['checks']['questions_loaded'] = len(self.questions) > 0
            
            # Check embeddings loaded
            health['checks']['embeddings_loaded'] = len(self.embeddings) > 0
            
            # Check data consistency
            health['checks']['data_consistent'] = len(self.questions) == len(self.embeddings)
            
            # Check model loaded
            health['checks']['model_loaded'] = self.model is not None
            
            # Check files exist
            health['checks']['questions_file_exists'] = os.path.exists(self.questions_path)
            health['checks']['embeddings_file_exists'] = os.path.exists(self.embeddings_path)
            
            # Overall status
            if all(health['checks'].values()):
                health['status'] = 'healthy'
                self.logger.info("✓ Health check passed")
            else:
                health['status'] = 'degraded'
                self.logger.warning("⚠ Health check found issues")
                
        except Exception as e:
            health['status'] = 'unhealthy'
            health['error'] = str(e)
            self.logger.error(f"Health check failed: {str(e)}", exc_info=True)
        
        return health


# Example usage
if __name__ == "__main__":
    try:
        # Initialize with production logging
        retriever = ProductionQuestionRetriever(log_level="DEBUG")
        
        # Perform health check
        health = retriever.health_check()
        print(f"\nHealth Status: {health['status']}")
        
        # Run test search
        if health['status'] == 'healthy':
            results = retriever.search_by_query("environmental compliance", top_k=3)
            print(f"\nFound {len(results)} results")
            
            # Get metrics
            metrics = retriever.get_metrics()
            print(f"\nSystem Metrics: {metrics}")
        
    except Exception as e:
        logging.critical(f"System failure: {str(e)}", exc_info=True)
        raise
