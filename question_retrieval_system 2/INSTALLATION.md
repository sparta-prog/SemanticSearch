# Installation and Setup Guide

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- 8GB RAM minimum
- 500MB free disk space

## Step-by-Step Installation

### 1. Extract the Project

Extract the `question_retrieval_system` folder to your desired location.

### 2. Open Terminal/Command Prompt

Navigate to the project directory:

```bash
cd question_retrieval_system
```

### 3. Create Virtual Environment (Recommended)

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` appear in your terminal prompt.

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- `sentence-transformers` - For generating embeddings
- `numpy` - For efficient array operations
- `scikit-learn` - For similarity calculations
- `python-docx` - For Word document export

**Note:** First installation may take 5-10 minutes as it downloads the embedding model (~500MB).

### 5. Prepare Your Questions

**Option A: Use Sample Data (for testing)**

Copy the sample questions to get started:

```bash
# On Windows
copy data\sample_questions.json data\questions.json

# On macOS/Linux
cp data/sample_questions.json data/questions.json
```

**Option B: Create Your Own Questions**

Edit `data/questions.json` with your questions in this format:

```json
[
    {
        "id": 1,
        "text": "Your question here?",
        "intent": "environmental_compliance",
        "category": "air_quality",
        "tags": ["tag1", "tag2"]
    }
]
```

### 6. Generate Embeddings

Run the embedding generation script:

```bash
python scripts/generate_embeddings.py
```

This creates `data/embeddings.npy` (one-time operation, takes ~5-10 seconds for 1000 questions).

### 7. Run the Application

```bash
python app.py
```

You should see output showing:
- Database statistics
- Generated templates
- Example searches
- Exported files in `outputs/` directory

## Verification

To verify everything is working:

```bash
# Run basic examples
python examples/basic_usage.py

# Run advanced examples
python examples/advanced_usage.py
```

## Troubleshooting

### Issue: "No module named 'sentence_transformers'"

**Solution:**
```bash
pip install sentence-transformers
```

### Issue: "No questions found"

**Solution:**
Ensure `data/questions.json` exists and contains valid JSON. Try copying the sample:
```bash
cp data/sample_questions.json data/questions.json
python scripts/generate_embeddings.py
```

### Issue: Out of memory error

**Solution:**
Use a smaller embedding model. Edit `models/question_retriever.py`:

Change:
```python
model_name='all-MiniLM-L6-v2'  # Default, 384 dimensions
```

This model is already the lightweight option.

### Issue: Embeddings generation is slow

**Solution:**
- Reduce batch size in `models/question_retriever.py` (line with `batch_size=32`)
- If you have a GPU, install PyTorch with CUDA support
- Process questions in smaller batches

### Issue: ModuleNotFoundError for 'docx'

**Solution:**
```bash
pip install python-docx
```

Note: The module name is `python-docx` but you import it as `docx`.

## Next Steps

1. **Add your questions** to `data/questions.json`
2. **Regenerate embeddings**: `python scripts/generate_embeddings.py`
3. **Build templates**: `python app.py`
4. **Explore examples** in the `examples/` directory

## Updating the System

### Add New Questions

```bash
# Interactive mode
python scripts/add_questions.py --interactive

# From JSON file
python scripts/add_questions.py --file new_questions.json

# From CSV file
python scripts/add_questions.py --csv new_questions.csv
```

### Regenerate Embeddings After Major Changes

```bash
python scripts/generate_embeddings.py
```

## Directory Structure After Setup

```
question_retrieval_system/
├── data/
│   ├── questions.json          ✓ Your questions
│   ├── embeddings.npy          ✓ Generated embeddings
│   ├── sample_questions.json   
│   └── question_templates/     ✓ Saved templates
├── outputs/                    ✓ Exported files (Word, Markdown, CSV)
├── models/
├── utils/
├── scripts/
├── examples/
├── venv/                       ✓ Virtual environment
└── README.md
```

## Getting Help

- Check `README.md` for usage examples
- Review `examples/basic_usage.py` for simple examples
- Review `examples/advanced_usage.py` for complex use cases
- Check error messages carefully - they usually indicate the issue

## Performance Benchmarks

For 1000 questions:
- Embedding generation: 5-10 seconds (one-time)
- Single query: <10ms
- Template building: <100ms
- Memory usage: ~15MB
- Disk space: ~5MB

## Uninstallation

To remove the system:

1. Deactivate virtual environment: `deactivate`
2. Delete the entire `question_retrieval_system` folder
3. No system-wide changes were made
