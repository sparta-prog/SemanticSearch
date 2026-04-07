# System Architecture Documentation

## Overview

The Question Retrieval System is a lightweight, file-based semantic search system designed for building question templates based on user queries. It uses sentence embeddings to enable semantic (meaning-based) search rather than keyword matching.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                    (app.py / examples/*.py)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      CORE RETRIEVAL LAYER                       │
│                  (models/question_retriever.py)                 │
│                                                                 │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐ │
│  │ Semantic Search  │  │ Template Builder │  │ Statistics   │ │
│  └──────────────────┘  └──────────────────┘  └──────────────┘ │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           SentenceTransformer Embedding Model            │  │
│  │              (all-MiniLM-L6-v2, 384 dims)                │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     EXPORT/OUTPUT LAYER                         │
│                  (utils/template_exporter.py)                   │
│                                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │   Word   │  │ Markdown │  │   CSV    │  │   JSON   │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                       STORAGE LAYER                             │
│                      (File-based Storage)                       │
│                                                                 │
│  ┌────────────────────┐          ┌──────────────────────┐      │
│  │  questions.json    │          │  embeddings.npy      │      │
│  │  ----------------  │          │  ---------------     │      │
│  │  - id              │          │  NumPy array:        │      │
│  │  - text            │◄─────────┤  [1000 x 384]        │      │
│  │  - intent          │  Maps to │  float32 vectors     │      │
│  │  - category        │          │                      │      │
│  │  - tags            │          │                      │      │
│  └────────────────────┘          └──────────────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

## Component Breakdown

### 1. Data Storage Layer

#### questions.json
- **Purpose**: Stores question metadata
- **Format**: JSON array of objects
- **Schema**:
  ```json
  {
    "id": <integer>,
    "text": <string>,
    "intent": <string>,
    "category": <string>,
    "tags": [<string>, ...]
  }
  ```
- **Size**: ~500KB for 1000 questions
- **Access Pattern**: Loaded entirely into memory at startup

#### embeddings.npy
- **Purpose**: Stores dense vector representations
- **Format**: NumPy binary format (.npy)
- **Dimensions**: N questions × 384 features
- **Data Type**: float32
- **Size**: ~3MB for 1000 questions (1000 × 384 × 4 bytes)
- **Generation**: Created once via SentenceTransformer model
- **Access Pattern**: Loaded entirely into memory for fast similarity search

### 2. Core Retrieval Layer

#### QuestionRetriever Class
Location: `models/question_retriever.py`

**Key Methods:**

```python
class QuestionRetriever:
    def __init__(self, questions_path, embeddings_path, model_name)
        # Initialize model and load data
    
    def search_by_query(query, top_k, intent, category, min_similarity)
        # Semantic search with filtering
    
    def build_template(query, categories, questions_per_category)
        # Generate question templates
    
    def add_question(text, intent, category, tags)
        # Add new questions dynamically
    
    def get_statistics()
        # Database statistics
```

**Data Flow:**

1. **Initialization**:
   ```
   Load questions.json → Parse JSON → Store in memory list
   Load embeddings.npy → Load NumPy array → Store in memory
   Initialize SentenceTransformer model → Load from cache
   ```

2. **Search Process**:
   ```
   User query (text)
        ↓
   Encode query using SentenceTransformer → [384-dim vector]
        ↓
   Calculate cosine similarity with all embeddings
        ↓
   Sort by similarity (NumPy argsort)
        ↓
   Apply filters (intent, category, min_similarity)
        ↓
   Return top-k results with metadata
   ```

3. **Template Building**:
   ```
   Query + Categories
        ↓
   For each category:
       → Search with category filter
       → Collect top N questions
        ↓
   Aggregate into template structure
        ↓
   Return formatted template
   ```

### 3. Embedding Model

#### SentenceTransformer
- **Model**: `all-MiniLM-L6-v2`
- **Provider**: sentence-transformers library
- **Architecture**: Transformer-based (distilled from MPNet)
- **Input**: Text string (any length)
- **Output**: 384-dimensional dense vector
- **Performance**: ~1000 sentences/second on CPU
- **Memory**: ~90MB model size

**Why This Model:**
- Fast inference on CPU
- Good balance of speed vs. quality
- Compact embeddings (384 dims vs. 768)
- Pre-trained on diverse text corpus

### 4. Export/Output Layer

#### Template Exporters
Location: `utils/template_exporter.py`

**Supported Formats:**

| Format | Use Case | Library | Features |
|--------|----------|---------|----------|
| **Word (.docx)** | Professional documents | python-docx | Headers, numbering, styling |
| **Markdown (.md)** | Documentation | Built-in | Clean text, version control friendly |
| **CSV (.csv)** | Data analysis | Built-in csv | Spreadsheet import |
| **JSON (.json)** | Programmatic use | Built-in json | Machine-readable |
| **HTML (.html)** | Web viewing | Built-in | Styled, self-contained |

### 5. User Interface Layer

#### Primary Interfaces

1. **app.py**: Main application
   - Demonstrates full workflow
   - Generates example templates
   - Shows all features

2. **examples/basic_usage.py**: Simple examples
   - Search
   - Filter
   - Export

3. **examples/advanced_usage.py**: Advanced features
   - Multi-category templates
   - Similarity thresholds
   - Batch operations

4. **scripts/**: Utility scripts
   - `generate_embeddings.py`: One-time setup
   - `add_questions.py`: Add new questions

## Data Flow Examples

### Example 1: Simple Search Query

```
User: "What are the permit requirements?"
  ↓
app.py calls: retriever.search_by_query("permit requirements", top_k=5)
  ↓
QuestionRetriever:
  1. Encode query → [0.23, -0.45, ..., 0.12] (384 dims)
  2. Load embeddings from memory → [1000 x 384] matrix
  3. Cosine similarity → [0.78, 0.65, 0.54, ..., 0.02] (1000 scores)
  4. argsort descending → [342, 156, 789, 23, ...]
  5. Get top 5 indices → [342, 156, 789, 23, 901]
  6. Fetch question metadata for these IDs
  ↓
Return: [
  {text: "How do I obtain...", similarity: 0.78, ...},
  {text: "What permits are...", similarity: 0.65, ...},
  ...
]
  ↓
Display to user
```

### Example 2: Template Building with Export

```
User: Build template for "environmental compliance"
  ↓
app.py calls: retriever.build_template(
    query="environmental compliance",
    categories=["air_quality", "water_quality"],
    questions_per_category=5
)
  ↓
QuestionRetriever:
  For "air_quality":
    → search_by_query("environmental compliance", category="air_quality", top_k=5)
    → Returns 5 air quality questions
  For "water_quality":
    → search_by_query("environmental compliance", category="water_quality", top_k=5)
    → Returns 5 water quality questions
  
  Aggregate into template structure:
  {
    topic: "environmental compliance",
    categories: {
      air_quality: {questions: [...], count: 5},
      water_quality: {questions: [...], count: 5}
    },
    total_questions: 10
  }
  ↓
Return template
  ↓
export_to_word(template, "output.docx")
  ↓
Document library creates Word document:
  - Title
  - Table of contents
  - Numbered questions by category
  - Formatting
  ↓
Save to outputs/output.docx
  ↓
User downloads/opens file
```

## Performance Characteristics

### Time Complexity

| Operation | Complexity | Typical Time (1000 questions) |
|-----------|-----------|-------------------------------|
| Load questions | O(n) | ~10ms |
| Load embeddings | O(n × d) | ~5ms |
| Encode query | O(L) | ~20ms (L = query length) |
| Similarity calculation | O(n × d) | ~5ms |
| Sort results | O(n log n) | ~1ms |
| **Total search** | **O(n × d)** | **~30ms** |
| Template building (k categories) | O(k × n × d) | ~100ms |
| Add question | O(d) | ~25ms |

where:
- n = number of questions (1000)
- d = embedding dimension (384)
- L = query text length
- k = number of categories

### Space Complexity

| Component | Space | For 1000 Questions |
|-----------|-------|-------------------|
| Questions JSON | O(n × avg_text_length) | ~500KB |
| Embeddings array | O(n × d × 4 bytes) | ~3MB |
| Model weights | Constant | ~90MB |
| Runtime memory | O(n × d) | ~15MB |
| **Total** | **O(n × d)** | **~108MB** |

### Scalability Analysis

| Questions | Embeddings Size | Memory | Query Time | Recommendation |
|-----------|----------------|---------|-----------|----------------|
| 100 | 300KB | ~11MB | <5ms | Perfect fit |
| 1,000 | 3MB | ~15MB | ~10ms | ✅ **Current system** |
| 10,000 | 30MB | ~120MB | ~50ms | Works well |
| 100,000 | 300MB | ~400MB | ~200ms | Consider FAISS indexing |
| 1,000,000 | 3GB | ~3.5GB | ~2s | ❌ Need Elasticsearch |

## System Requirements

### Minimum Requirements
- **CPU**: 2 cores, 2.0 GHz
- **RAM**: 8GB
- **Storage**: 500MB free space
- **OS**: Windows 10, macOS 10.14+, or Linux

### Recommended Requirements
- **CPU**: 4 cores, 2.5 GHz+
- **RAM**: 16GB
- **Storage**: 1GB free space
- **OS**: Latest version of Windows/macOS/Linux

### Optional Enhancements
- **GPU**: NVIDIA GPU with CUDA for 10x faster encoding
- **SSD**: For faster model loading

## Design Decisions & Rationale

### 1. Why File-Based Storage?

**Decision**: Use JSON + NumPy files instead of a database

**Rationale**:
- ✅ Zero infrastructure (no database server)
- ✅ Portable (just copy files)
- ✅ Fast enough for 1000 questions (<10ms queries)
- ✅ Simple to understand and debug
- ✅ Version control friendly
- ✅ Easy backup (just copy files)

**Trade-offs**:
- ❌ No concurrent write access
- ❌ Everything must fit in memory
- ❌ No ACID transactions

### 2. Why SentenceTransformers?

**Decision**: Use sentence-transformers library with all-MiniLM-L6-v2

**Rationale**:
- ✅ Pre-trained on diverse text (no training needed)
- ✅ Fast CPU inference (~1000 sentences/sec)
- ✅ Compact embeddings (384 dims)
- ✅ Easy to use (2 lines of code)
- ✅ Well-maintained library

**Trade-offs**:
- ❌ Model can't be customized without retraining
- ❌ ~90MB model download required

### 3. Why Cosine Similarity?

**Decision**: Use cosine similarity for vector comparison

**Rationale**:
- ✅ Scale-invariant (works with vectors of different magnitudes)
- ✅ Fast to compute (dot product + normalization)
- ✅ Intuitive scores (0-1 range)
- ✅ Standard in semantic search

**Alternatives Considered**:
- Euclidean distance: Not scale-invariant
- Dot product: Sensitive to vector magnitude

### 4. Why No Database?

**Decision**: Avoid PostgreSQL, MongoDB, Elasticsearch for 1000 questions

**Rationale**:
- Setup time: 0 minutes vs. hours
- Operational complexity: None vs. high
- Performance: Fast enough (10ms vs. 5ms)
- Cost: $0 vs. infrastructure costs

**When to Migrate**:
- > 100,000 questions
- Multiple concurrent users
- Need hybrid keyword + semantic search
- Real-time collaborative editing

## Security Considerations

### Data Privacy
- All data stored locally (no cloud uploads)
- No network calls except model download (one-time)
- No telemetry or tracking

### Input Validation
- JSON schema validation on question load
- Type checking on function parameters
- Safe file path handling (no directory traversal)

### Dependency Security
- All dependencies from PyPI
- Requirements pinned to specific versions
- Regular updates recommended

## Future Enhancement Paths

### Short Term (Maintain Simple Architecture)
1. Add more export formats (PDF, Excel)
2. Command-line interface (CLI)
3. Web UI using Streamlit or Gradio
4. Question duplication detection

### Medium Term (Optimize Performance)
1. Add FAISS indexing for 10K+ questions
2. Batch embedding generation
3. Caching layer for frequent queries
4. Multi-language support

### Long Term (Scale to Production)
1. Migrate to PostgreSQL with pgvector
2. Add API layer (FastAPI/Flask)
3. Multi-user support
4. Cloud deployment option
5. Integration with Elasticsearch for hybrid search

## Maintenance Guide

### Regular Maintenance Tasks

**Monthly**:
- Review and update question categories
- Check for duplicate questions
- Update tags for better organization

**Quarterly**:
- Review embedding model for updates
- Check Python dependencies for security updates
- Backup questions.json and embeddings.npy

**Annually**:
- Consider re-embedding all questions if model improves
- Review system performance and scale decisions
- Archive old/unused questions

### Troubleshooting Checklist

1. **Slow queries**: Check question count, consider FAISS
2. **Poor results**: Review similarity thresholds, check categories
3. **Memory issues**: Reduce batch size, use smaller model
4. **Missing questions**: Verify questions.json format, regenerate embeddings

## Conclusion

This architecture is optimized for:
- **Simplicity**: Easy to understand and modify
- **Performance**: Fast enough for 1000 questions
- **Portability**: Works anywhere Python runs
- **Maintainability**: Minimal dependencies, clear code

It deliberately avoids over-engineering while providing a solid foundation that can scale when needed.
