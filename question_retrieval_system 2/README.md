# Question Retrieval System for Environmental Compliance

A lightweight, file-based question retrieval system using semantic embeddings for building custom question templates.

## Features

- **Semantic Search**: Find questions by meaning, not just keywords
- **Template Building**: Generate question templates for specific topics
- **Category Filtering**: Organize questions by categories and tags
- **Multiple Export Formats**: Word, Markdown, CSV
- **Fast**: <10ms query time for 1000 questions
- **Zero Infrastructure**: No database required

## System Requirements

- Python 3.8+
- 8GB RAM (minimum)
- 500MB disk space

## Installation

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### 1. Prepare Your Data

Edit `data/questions.json` with your questions:

```json
[
    {
        "id": 1,
        "text": "What are the emission standards for industrial facilities?",
        "intent": "environmental_compliance",
        "category": "air_quality",
        "tags": ["emissions", "industrial", "standards"]
    }
]
```

### 2. Generate Embeddings

```bash
python scripts/generate_embeddings.py
```

This creates `data/embeddings.npy` (one-time operation).

### 3. Build Templates

```bash
python app.py
```

## Usage Examples

### Example 1: Build Environmental Compliance Template

```python
from models.question_retriever import QuestionRetriever

retriever = QuestionRetriever()

template = retriever.build_template(
    query="environmental compliance",
    categories=["air_quality", "water_quality", "waste_management"],
    questions_per_category=5
)

print(f"Total questions: {template['total_questions']}")
```

### Example 2: Semantic Search

```python
results = retriever.search_by_query(
    query="permit application requirements",
    top_k=10
)

for result in results:
    print(f"{result['text']} (similarity: {result['similarity']:.3f})")
```

### Example 3: Filter by Tags

```python
questions = retriever.get_questions_by_tags(
    tags=['regulations', 'penalties'],
    match_all=False
)
```

### Example 4: Export Templates

```python
from utils.template_exporter import export_to_word, export_to_markdown

export_to_word(template, 'outputs/compliance_template.docx')
export_to_markdown(template, 'outputs/compliance_template.md')
```

## Project Structure

```
question_retrieval_system/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── app.py                            # Main application
├── data/
│   ├── questions.json                # Question bank (EDIT THIS)
│   ├── embeddings.npy                # Generated embeddings
│   ├── question_templates/           # Exported templates
│   └── sample_questions.json         # Example data
├── models/
│   └── question_retriever.py        # Core retrieval logic
├── utils/
│   ├── __init__.py
│   └── template_exporter.py         # Export utilities
├── scripts/
│   ├── generate_embeddings.py       # Initial setup script
│   └── add_questions.py             # Batch add questions
├── outputs/                          # Generated templates go here
└── examples/
    ├── basic_usage.py               # Simple examples
    ├── advanced_usage.py            # Advanced features
    └── batch_operations.py          # Bulk operations
```

## Performance

For 1000 questions:
- **Initial embedding generation**: 5-10 seconds (one-time)
- **Query search**: <10ms per query
- **Template building**: <100ms
- **Memory usage**: ~15 MB
- **Storage**: ~5 MB

## Scaling Guide

| Questions | Approach | Expected Performance |
|-----------|----------|---------------------|
| < 1,000 | This system (file-based) | <10ms queries |
| 1K - 10K | This system + FAISS | <5ms queries |
| 10K - 100K | Add FAISS indexing | <10ms queries |
| > 100K | Migrate to Elasticsearch | <10ms queries |

## Migration Path

As your question bank grows:

1. **10K+ questions**: Add FAISS indexing (see `examples/faiss_integration.py`)
2. **100K+ questions**: Consider Elasticsearch (see `docs/elasticsearch_migration.md`)

## Troubleshooting

### Embeddings are slow to generate
- Use GPU if available: `model = SentenceTransformer('all-MiniLM-L6-v2').to('cuda')`
- Reduce batch size if running out of memory

### Out of memory errors
- Use smaller embedding model: `all-MiniLM-L6-v2` (384 dims) instead of `all-mpnet-base-v2` (768 dims)
- Process questions in batches

### Search results aren't relevant
- Try different embedding models (see `docs/model_comparison.md`)
- Add more descriptive tags and categories
- Use category filters to narrow search

## Contributing

To add new questions:

```bash
python scripts/add_questions.py --file new_questions.json
```

## License

MIT License - Feel free to use for commercial or personal projects.

## Support

For issues or questions, see the `docs/` folder or create an issue.

## Changelog

### v1.0.0 (2024)
- Initial release
- Support for 1000 questions
- Semantic search and template building
- Export to Word, Markdown, CSV
