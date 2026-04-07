"""
Template Export Utilities
Export question templates to various formats
"""

import json
from typing import Dict
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import csv
import os


def export_to_word(template: Dict, output_path: str):
    """
    Export template to Word document
    
    Args:
        template: Template dictionary from build_template()
        output_path: Path to save the Word document
    """
    doc = Document()
    
    # Add title
    title = doc.add_heading(f"Question Template: {template['topic']}", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Add summary
    summary = doc.add_paragraph()
    summary_run = summary.add_run(f"Total Questions: {template['total_questions']}\n")
    summary_run.bold = True
    summary_run.font.size = Pt(12)
    
    category_count = len(template['categories'])
    summary.add_run(f"Categories: {category_count}")
    
    # Add date
    from datetime import datetime
    date_para = doc.add_paragraph()
    date_para.add_run(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    date_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    
    doc.add_paragraph()  # Spacing
    
    # Add table of contents (category list)
    if len(template['categories']) > 1:
        toc_heading = doc.add_heading("Categories", level=1)
        for category, data in template['categories'].items():
            toc_item = doc.add_paragraph(style='List Bullet')
            toc_item.add_run(f"{category.replace('_', ' ').title()} ({data['count']} questions)")
        
        doc.add_page_break()
    
    # Questions by category
    for category, data in template['categories'].items():
        # Category heading
        category_heading = doc.add_heading(category.replace('_', ' ').title(), level=1)
        
        # Question count
        count_para = doc.add_paragraph()
        count_para.add_run(f"({data['count']} questions)").italic = True
        
        # Questions
        for i, question in enumerate(data['questions'], 1):
            p = doc.add_paragraph(style='List Number')
            p.add_run(question)
        
        doc.add_paragraph()  # Spacing between categories
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    
    # Save document
    doc.save(output_path)
    print(f"✓ Word document saved to {output_path}")


def export_to_markdown(template: Dict, output_path: str):
    """
    Export template to Markdown file
    
    Args:
        template: Template dictionary from build_template()
        output_path: Path to save the Markdown file
    """
    md_content = []
    
    # Title
    md_content.append(f"# Question Template: {template['topic']}\n")
    
    # Summary
    md_content.append(f"**Total Questions:** {template['total_questions']}  ")
    md_content.append(f"**Categories:** {len(template['categories'])}\n")
    
    # Date
    from datetime import datetime
    md_content.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n")
    
    md_content.append("---\n")
    
    # Table of contents
    if len(template['categories']) > 1:
        md_content.append("## Table of Contents\n")
        for category, data in template['categories'].items():
            category_name = category.replace('_', ' ').title()
            md_content.append(f"- [{category_name}](#{category.lower()}) ({data['count']} questions)")
        md_content.append("\n---\n")
    
    # Questions by category
    for category, data in template['categories'].items():
        category_name = category.replace('_', ' ').title()
        md_content.append(f"## {category_name}")
        md_content.append(f"*({data['count']} questions)*\n")
        
        for i, question in enumerate(data['questions'], 1):
            md_content.append(f"{i}. {question}")
        
        md_content.append("")  # Spacing
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    
    # Save file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md_content))
    
    print(f"✓ Markdown file saved to {output_path}")


def export_to_csv(template: Dict, output_path: str):
    """
    Export template to CSV file
    
    Args:
        template: Template dictionary from build_template()
        output_path: Path to save the CSV file
    """
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow(['Category', 'Question Number', 'Question Text'])
        
        # Data
        for category, data in template['categories'].items():
            for i, question in enumerate(data['questions'], 1):
                writer.writerow([category, i, question])
    
    print(f"✓ CSV file saved to {output_path}")


def export_to_json(template: Dict, output_path: str):
    """
    Export template to JSON file (for programmatic use)
    
    Args:
        template: Template dictionary from build_template()
        output_path: Path to save the JSON file
    """
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(template, f, indent=2, ensure_ascii=False)
    
    print(f"✓ JSON file saved to {output_path}")


def export_to_html(template: Dict, output_path: str):
    """
    Export template to HTML file
    
    Args:
        template: Template dictionary from build_template()
        output_path: Path to save the HTML file
    """
    from datetime import datetime
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Question Template: {template['topic']}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            margin: 0 0 10px 0;
        }}
        .stats {{
            display: flex;
            gap: 20px;
            margin-top: 15px;
        }}
        .stat {{
            background: rgba(255,255,255,0.2);
            padding: 10px 15px;
            border-radius: 5px;
        }}
        .category {{
            background: white;
            padding: 25px;
            margin-bottom: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .category h2 {{
            color: #667eea;
            margin-top: 0;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }}
        .question {{
            padding: 12px 0;
            border-bottom: 1px solid #e0e0e0;
        }}
        .question:last-child {{
            border-bottom: none;
        }}
        .question-number {{
            color: #667eea;
            font-weight: bold;
            margin-right: 10px;
        }}
        .footer {{
            text-align: center;
            color: #666;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Question Template: {template['topic']}</h1>
        <div class="stats">
            <div class="stat">
                <strong>Total Questions:</strong> {template['total_questions']}
            </div>
            <div class="stat">
                <strong>Categories:</strong> {len(template['categories'])}
            </div>
        </div>
    </div>
"""
    
    # Add categories and questions
    for category, data in template['categories'].items():
        category_name = category.replace('_', ' ').title()
        html_content += f"""
    <div class="category">
        <h2>{category_name}</h2>
        <p><em>{data['count']} questions</em></p>
"""
        
        for i, question in enumerate(data['questions'], 1):
            html_content += f"""
        <div class="question">
            <span class="question-number">{i}.</span>
            <span>{question}</span>
        </div>
"""
        
        html_content += """
    </div>
"""
    
    # Footer
    html_content += f"""
    <div class="footer">
        <p>Generated on {datetime.now().strftime('%Y-%m-%d at %H:%M')}</p>
    </div>
</body>
</html>
"""
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    
    # Save file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"✓ HTML file saved to {output_path}")


def export_all_formats(template: Dict, base_name: str, output_dir: str = 'outputs'):
    """
    Export template to all available formats
    
    Args:
        template: Template dictionary from build_template()
        base_name: Base filename (without extension)
        output_dir: Directory to save all files
    """
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"\nExporting template to all formats...")
    
    export_to_word(template, f"{output_dir}/{base_name}.docx")
    export_to_markdown(template, f"{output_dir}/{base_name}.md")
    export_to_csv(template, f"{output_dir}/{base_name}.csv")
    export_to_json(template, f"{output_dir}/{base_name}.json")
    export_to_html(template, f"{output_dir}/{base_name}.html")
    
    print(f"\n✓ All formats exported to {output_dir}/")


if __name__ == "__main__":
    # Test export functions
    test_template = {
        'topic': 'Environmental Compliance',
        'total_questions': 6,
        'categories': {
            'air_quality': {
                'questions': [
                    'What are the emission standards for industrial facilities?',
                    'How do I measure air quality?',
                    'What permits are required for air emissions?'
                ],
                'count': 3
            },
            'water_quality': {
                'questions': [
                    'What are the water discharge regulations?',
                    'How do I obtain a water permit?',
                    'What are the testing requirements?'
                ],
                'count': 3
            }
        }
    }
    
    print("Testing export functions...")
    export_all_formats(test_template, 'test_template', 'outputs')
