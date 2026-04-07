"""
Production-Ready Flask API for Question Retrieval System
RESTful API with authentication, rate limiting, and monitoring
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from functools import wraps
import logging
import time
import os
from datetime import datetime
from typing import Dict, List

# Import our production components
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.production_retriever import ProductionQuestionRetriever, SearchError
from config.logging_config import ProductionLogger
from config.config import get_config
from monitoring.metrics import PerformanceMonitor, AlertManager


# Initialize Flask app
app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Load configuration
config = get_config()

# CORS configuration for Spring Boot
CORS(app, resources={
    r"/api/*": {
        "origins": os.getenv('ALLOWED_ORIGINS', '*').split(','),
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-API-Key"]
    }
})

# Rate limiting (prevent abuse)
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per minute", "1000 per hour"],
    storage_uri="memory://"  # Use Redis in production: "redis://localhost:6379"
)

# Initialize logging
ProductionLogger(
    app_name="question_retrieval_api",
    log_level=config.logging.log_level
)
logger = logging.getLogger(__name__)

# Initialize performance monitoring
perf_monitor = PerformanceMonitor()
alert_manager = AlertManager(error_rate_threshold=5.0)

# Initialize retriever (singleton)
retriever = None


def get_retriever() -> ProductionQuestionRetriever:
    """Get or create retriever instance (singleton)"""
    global retriever
    if retriever is None:
        logger.info("Initializing Question Retriever...")
        retriever = ProductionQuestionRetriever(
            questions_path=config.database.questions_path,
            embeddings_path=config.database.embeddings_path,
            model_name=config.model.model_name,
            log_level=config.logging.log_level
        )
        logger.info("✓ Question Retriever initialized")
    return retriever


# ============================================================================
# AUTHENTICATION & AUTHORIZATION
# ============================================================================

def require_api_key(f):
    """
    Decorator to require API key authentication
    
    Usage:
        @app.route('/api/search')
        @require_api_key
        def search():
            ...
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get API key from header or query parameter
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        
        # Get valid API keys from environment
        valid_keys = os.getenv('API_KEYS', '').split(',')
        
        # Skip validation if no keys configured (development only)
        if not valid_keys or valid_keys == ['']:
            logger.warning("No API keys configured - authentication disabled")
            return f(*args, **kwargs)
        
        # Validate API key
        if not api_key or api_key not in valid_keys:
            logger.warning(f"Invalid API key attempt from {request.remote_addr}")
            return jsonify({
                'error': 'Unauthorized',
                'message': 'Valid API key required',
                'code': 'INVALID_API_KEY'
            }), 401
        
        return f(*args, **kwargs)
    
    return decorated_function


# ============================================================================
# REQUEST VALIDATION
# ============================================================================

def validate_search_request(data: Dict) -> tuple[bool, str]:
    """
    Validate search request parameters
    
    Returns:
        (is_valid, error_message)
    """
    # Required field
    if 'query' not in data:
        return False, "Missing required field: 'query'"
    
    query = data.get('query', '')
    
    # Validate query
    if not query or not query.strip():
        return False, "Query cannot be empty"
    
    if len(query) > config.security.max_query_length:
        return False, f"Query too long (max {config.security.max_query_length} characters)"
    
    # Validate optional parameters
    top_k = data.get('top_k', 10)
    if not isinstance(top_k, int) or top_k < 1 or top_k > config.search.max_results:
        return False, f"top_k must be between 1 and {config.search.max_results}"
    
    min_similarity = data.get('min_similarity', 0.0)
    if not isinstance(min_similarity, (int, float)) or not 0 <= min_similarity <= 1:
        return False, "min_similarity must be between 0 and 1"
    
    return True, ""


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(400)
def bad_request(e):
    """Handle bad request errors"""
    logger.warning(f"Bad request: {str(e)}")
    return jsonify({
        'error': 'Bad Request',
        'message': str(e),
        'code': 'BAD_REQUEST'
    }), 400


@app.errorhandler(401)
def unauthorized(e):
    """Handle unauthorized errors"""
    return jsonify({
        'error': 'Unauthorized',
        'message': 'Authentication required',
        'code': 'UNAUTHORIZED'
    }), 401


@app.errorhandler(429)
def ratelimit_handler(e):
    """Handle rate limit exceeded"""
    logger.warning(f"Rate limit exceeded from {request.remote_addr}")
    return jsonify({
        'error': 'Too Many Requests',
        'message': 'Rate limit exceeded. Please try again later.',
        'code': 'RATE_LIMIT_EXCEEDED'
    }), 429


@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors"""
    logger.error(f"Internal error: {str(e)}", exc_info=True)
    return jsonify({
        'error': 'Internal Server Error',
        'message': 'An unexpected error occurred',
        'code': 'INTERNAL_ERROR'
    }), 500


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health():
    """
    Health check endpoint
    
    Returns:
        200: System is healthy
        503: System is unhealthy
    """
    try:
        ret = get_retriever()
        health_status = ret.health_check()
        
        status_code = 200 if health_status['status'] == 'healthy' else 503
        
        return jsonify(health_status), status_code
        
    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 503


@app.route('/api/metrics', methods=['GET'])
@require_api_key
def metrics():
    """
    Get system performance metrics
    
    Requires authentication
    
    Returns:
        Performance statistics
    """
    try:
        ret = get_retriever()
        
        # Combine retriever metrics with API metrics
        retriever_metrics = ret.get_metrics()
        api_stats = perf_monitor.get_stats()
        
        return jsonify({
            'retriever': retriever_metrics,
            'api': api_stats,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/search', methods=['POST'])
@require_api_key
@limiter.limit("30 per minute")  # Per-endpoint rate limit
def search():
    """
    Search for questions using semantic similarity
    
    Request Body (JSON):
        {
            "query": "environmental compliance",
            "top_k": 10,                    // optional, default 10
            "intent": "compliance",          // optional filter
            "category": "air_quality",       // optional filter
            "min_similarity": 0.3            // optional, default 0.0
        }
    
    Response (200 OK):
        {
            "query": "environmental compliance",
            "results": [
                {
                    "id": 1,
                    "text": "What are the emission standards...",
                    "category": "air_quality",
                    "similarity": 0.85,
                    "tags": ["emissions", "standards"]
                }
            ],
            "count": 10,
            "processing_time_ms": 45.2
        }
    
    Error Responses:
        400: Invalid request
        401: Unauthorized
        429: Rate limit exceeded
        500: Internal error
    """
    start_time = time.time()
    
    try:
        # Get request data
        if not request.is_json:
            return jsonify({
                'error': 'Content-Type must be application/json'
            }), 400
        
        data = request.get_json()
        
        # Validate request
        is_valid, error_msg = validate_search_request(data)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Extract parameters
        query = data.get('query').strip()
        top_k = data.get('top_k', config.search.default_top_k)
        intent = data.get('intent')
        category = data.get('category')
        min_similarity = data.get('min_similarity', config.search.min_similarity_threshold)
        
        logger.info(
            f"Search request: query='{query}' top_k={top_k} "
            f"intent={intent} category={category} from={request.remote_addr}"
        )
        
        # Perform search
        ret = get_retriever()
        results = ret.search_by_query(
            query=query,
            top_k=top_k,
            intent=intent,
            category=category,
            min_similarity=min_similarity
        )
        
        # Calculate processing time
        processing_time = (time.time() - start_time) * 1000  # Convert to ms
        
        # Record metrics
        perf_monitor.record_query(processing_time, success=True, query=query)
        
        # Build response
        response = {
            'query': query,
            'results': results,
            'count': len(results),
            'processing_time_ms': round(processing_time, 2),
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"Search completed: {len(results)} results in {processing_time:.2f}ms")
        
        return jsonify(response), 200
        
    except SearchError as e:
        processing_time = (time.time() - start_time) * 1000
        perf_monitor.record_query(processing_time, success=False)
        
        logger.error(f"Search error: {e}", exc_info=True)
        return jsonify({
            'error': 'Search failed',
            'message': str(e),
            'code': 'SEARCH_ERROR'
        }), 500
        
    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        perf_monitor.record_query(processing_time, success=False)
        
        logger.error(f"Unexpected error in search: {e}", exc_info=True)
        return jsonify({
            'error': 'Internal error',
            'message': 'An unexpected error occurred',
            'code': 'INTERNAL_ERROR'
        }), 500


@app.route('/api/search/suggestions', methods=['POST'])
@require_api_key
@limiter.limit("60 per minute")
def suggestions():
    """
    Get search suggestions (autocomplete)
    
    Request Body (JSON):
        {
            "query": "permit",
            "limit": 5
        }
    
    Response (200 OK):
        {
            "query": "permit",
            "suggestions": [
                "How do I obtain a water discharge permit?",
                "What are the air permit renewal procedures?",
                "How do I obtain a NPDES permit?"
            ]
        }
    """
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        limit = min(data.get('limit', 5), 10)
        
        if not query:
            return jsonify({'error': 'Query required'}), 400
        
        ret = get_retriever()
        results = ret.search_by_query(query=query, top_k=limit, min_similarity=0.3)
        
        suggestions = [r['text'] for r in results]
        
        return jsonify({
            'query': query,
            'suggestions': suggestions
        }), 200
        
    except Exception as e:
        logger.error(f"Suggestions error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/categories', methods=['GET'])
@require_api_key
def get_categories():
    """
    Get available question categories
    
    Response (200 OK):
        {
            "categories": [
                {"name": "air_quality", "count": 15},
                {"name": "water_quality", "count": 12}
            ]
        }
    """
    try:
        ret = get_retriever()
        stats = ret.get_statistics()
        
        categories = [
            {'name': cat, 'count': count}
            for cat, count in sorted(
                stats['categories'].items(),
                key=lambda x: x[1],
                reverse=True
            )
        ]
        
        return jsonify({'categories': categories}), 200
        
    except Exception as e:
        logger.error(f"Categories error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/template', methods=['POST'])
@require_api_key
@limiter.limit("10 per minute")  # More restrictive for expensive operation
def build_template():
    """
    Build a question template for a topic
    
    Request Body (JSON):
        {
            "query": "environmental compliance",
            "categories": ["air_quality", "water_quality"],
            "questions_per_category": 5
        }
    
    Response (200 OK):
        {
            "topic": "environmental compliance",
            "categories": {
                "air_quality": {
                    "questions": [...],
                    "count": 5
                }
            },
            "total_questions": 10
        }
    """
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        categories = data.get('categories')
        questions_per_category = min(data.get('questions_per_category', 5), 20)
        
        if not query:
            return jsonify({'error': 'Query required'}), 400
        
        ret = get_retriever()
        template = ret.build_template(
            query=query,
            categories=categories,
            questions_per_category=questions_per_category
        )
        
        return jsonify(template), 200
        
    except Exception as e:
        logger.error(f"Template building error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def stats():
    """
    Get database statistics (public endpoint)
    
    Response (200 OK):
        {
            "total_questions": 100,
            "categories_count": 12,
            "intents_count": 1
        }
    """
    try:
        ret = get_retriever()
        statistics = ret.get_statistics()
        
        # Return only public stats
        return jsonify({
            'total_questions': statistics['total_questions'],
            'categories_count': len(statistics['categories']),
            'intents_count': len(statistics['intents'])
        }), 200
        
    except Exception as e:
        logger.error(f"Stats error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


# ============================================================================
# REQUEST/RESPONSE LOGGING MIDDLEWARE
# ============================================================================

@app.before_request
def log_request():
    """Log incoming requests"""
    logger.info(
        f"{request.method} {request.path} from {request.remote_addr} "
        f"user_agent={request.user_agent.string[:50]}"
    )


@app.after_request
def log_response(response):
    """Log outgoing responses"""
    logger.info(
        f"{request.method} {request.path} → {response.status_code} "
        f"size={response.content_length or 0}B"
    )
    
    # Add security headers
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    return response


# ============================================================================
# STARTUP
# ============================================================================

def initialize_app():
    """Initialize application on startup"""
    logger.info("=" * 70)
    logger.info("Question Retrieval API Starting")
    logger.info("=" * 70)
    
    # Pre-load retriever
    try:
        get_retriever()
        logger.info("✓ Retriever initialized successfully")
    except Exception as e:
        logger.critical(f"Failed to initialize retriever: {e}", exc_info=True)
        raise
    
    logger.info(f"Environment: {config.env}")
    logger.info(f"Log Level: {config.logging.log_level}")
    logger.info(f"Rate Limiting: {config.security.rate_limit_enabled}")
    logger.info("=" * 70)


if __name__ == '__main__':
    # Initialize
    initialize_app()
    
    # Run server
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info(f"Starting Flask server on port {port}")
    logger.info(f"Debug mode: {debug}")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug,
        threaded=True  # Handle concurrent requests
    )
