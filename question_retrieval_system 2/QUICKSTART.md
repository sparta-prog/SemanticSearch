# Quick Start Guide

Get up and running in 5 minutes!

## Step 1: Extract & Navigate

```bash
# Extract the archive
tar -xzf question_retrieval_system.tar.gz
cd question_retrieval_system

# Or if you have the folder directly
cd question_retrieval_system
```

## Step 2: Install Dependencies (2 minutes)

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

## Step 3: Set Up Sample Data (30 seconds)

```bash
# Copy sample questions
# On Windows:
copy data\sample_questions.json data\questions.json
# On macOS/Linux:
cp data/sample_questions.json data/questions.json

# Generate embeddings
python scripts/generate_embeddings.py
```

## Step 4: Run the Application (10 seconds)

```bash
python app.py
```

You should see:
- Database statistics
- Example searches
- Generated templates
- Files created in `outputs/` directory

## Step 5: View Your Results

Open the `outputs/` folder to find:
- `environmental_compliance_template.docx` - Word document
- `environmental_compliance_template.md` - Markdown file
- `environmental_compliance_template.csv` - CSV file
- `waste_management_template.docx` - Another template

## What You Can Do Now

### 1. Search for Questions

```python
from models.question_retriever import QuestionRetriever

retriever = QuestionRetriever()
results = retriever.search_by_query("permit requirements", top_k=5)

for r in results:
    print(f"{r['text']} (similarity: {r['similarity']:.2f})")
```

### 2. Build Custom Templates

```python
template = retriever.build_template(
    query="environmental compliance",
    categories=["air_quality", "water_quality"],
    questions_per_category=10
)
```

### 3. Add Your Own Questions

```bash
# Interactive mode
python scripts/add_questions.py --interactive

# Or edit data/questions.json directly
```

### 4. Export in Different Formats

```python
from utils.template_exporter import export_to_word, export_to_markdown

export_to_word(template, 'outputs/my_template.docx')
export_to_markdown(template, 'outputs/my_template.md')
```

## Next Steps

1. **Replace sample data** with your 1000 questions in `data/questions.json`
2. **Regenerate embeddings**: `python scripts/generate_embeddings.py`
3. **Run the app**: `python app.py`
4. **Explore examples**: `python examples/basic_usage.py`

## Common Tasks

### Update Questions
```bash
# Edit data/questions.json, then:
python scripts/generate_embeddings.py
```

### Generate Multiple Templates
```bash
python app.py  # Generates default templates
python examples/advanced_usage.py  # More examples
```

### Check Statistics
```python
from models.question_retriever import QuestionRetriever
retriever = QuestionRetriever()
stats = retriever.get_statistics()
print(f"Total questions: {stats['total_questions']}")
```

## Troubleshooting

**Problem**: "No module named 'sentence_transformers'"
**Solution**: `pip install sentence-transformers`

**Problem**: "No questions found"
**Solution**: Copy sample data: `cp data/sample_questions.json data/questions.json`

**Problem**: Slow performance
**Solution**: System is optimized for 1000 questions. For more, see ARCHITECTURE.md

## File Structure

```
question_retrieval_system/
├── app.py                    ← Run this
├── data/
│   ├── questions.json        ← Your questions go here
│   ├── embeddings.npy        ← Auto-generated
│   └── sample_questions.json ← Example data
├── outputs/                  ← Your templates appear here
├── examples/                 ← More examples
│   ├── basic_usage.py
│   └── advanced_usage.py
└── scripts/
    ├── generate_embeddings.py
    └── add_questions.py
```

## Support Files

- `README.md` - Complete documentation
- `INSTALLATION.md` - Detailed setup guide
- `ARCHITECTURE.md` - System design explained

## That's It!

You now have a working question retrieval system. Start by running the examples, then customize with your own data.

For more details, see:
- `README.md` - Full documentation
- `examples/basic_usage.py` - Simple examples
- `examples/advanced_usage.py` - Advanced features
