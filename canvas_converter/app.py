from flask import Flask, render_template, request, jsonify, send_file
import os
import tempfile
import zipfile
from werkzeug.utils import secure_filename
import json
import re
from PIL import Image, ImageDraw, ImageFont
import io
import base64
from datetime import datetime

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'Rmd', 'rmd', 'txt', 'md'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/convert', methods=['POST'])
def convert_file():
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'error': 'No files selected'}), 400
    
    # Validate all files
    invalid_files = [f.filename for f in files if not allowed_file(f.filename)]
    if invalid_files:
        return jsonify({'error': f'Invalid file types: {", ".join(invalid_files)}. Please upload .Rmd, .rmd, .txt, or .md files.'}), 400
    
    try:
        all_questions = []
        file_results = []
        
        for file in files:
            try:
                # Read and parse the file
                content = file.read().decode('utf-8')
                questions = parse_rexams_file(content)
                
                file_results.append({
                    'filename': file.filename,
                    'questions_count': len(questions),
                    'status': 'success'
                })
                
                all_questions.extend(questions)
                
            except Exception as e:
                file_results.append({
                    'filename': file.filename,
                    'questions_count': 0,
                    'status': 'error',
                    'error': str(e)
                })
        
        if not all_questions:
            return jsonify({'error': 'No valid questions found in any files'}), 400
        
        # Convert all questions to Canvas format
        canvas_questions = convert_to_canvas_format(all_questions)
        
        # Generate output files
        output_files = generate_output_files(canvas_questions)
        
        return jsonify({
            'success': True,
            'message': f'Successfully converted {len(all_questions)} questions from {len([f for f in file_results if f["status"] == "success"])} files',
            'total_questions': len(all_questions),
            'files_processed': file_results,
            'output_files': output_files
        })
        
    except Exception as e:
        return jsonify({'error': f'Conversion failed: {str(e)}'}), 500

@app.route('/download/<file_type>', methods=['POST'])
def download_file(file_type):
    try:
        data = request.get_json()
        
        # Check if we have output_files data (from single file) or questions data (from multiple files)
        if data and 'output_files' in data:
            # Single file case - use existing output files
            output_files = data['output_files']
        elif data and 'questions' in data:
            # Multiple files case - regenerate output files from questions
            questions = data['questions']
            canvas_questions = convert_to_canvas_format(questions)
            output_files = generate_output_files(canvas_questions)
        else:
            return jsonify({'error': 'No output files or questions data provided'}), 400
        
        if file_type not in output_files:
            return jsonify({'error': 'Invalid file type'}), 400
        
        file_data = output_files[file_type]
        
        # Create response with file
        response = app.response_class(
            response=base64.b64decode(file_data['content']),
            status=200,
            mimetype=file_data['content_type']
        )
        response.headers['Content-Disposition'] = f'attachment; filename={file_data["filename"]}'
        
        return response
        
    except Exception as e:
        return jsonify({'error': f'Download failed: {str(e)}'}), 500

@app.route('/preview', methods=['POST'])
def preview_questions():
    """Preview converted questions without downloading"""
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'error': 'No files selected'}), 400
    
    try:
        all_questions = []
        file_results = []
        
        for file in files:
            try:
                content = file.read().decode('utf-8')
                questions = parse_rexams_file(content)
                
                file_results.append({
                    'filename': file.filename,
                    'questions_count': len(questions),
                    'status': 'success'
                })
                
                all_questions.extend(questions)
                
            except Exception as e:
                file_results.append({
                    'filename': file.filename,
                    'questions_count': 0,
                    'status': 'error',
                    'error': str(e)
                })
        
        if not all_questions:
            return jsonify({'error': 'No valid questions found in any files'}), 500
        
        # Convert first few questions for preview (max 6 total)
        preview_questions = all_questions[:6] if len(all_questions) > 6 else all_questions
        canvas_preview = convert_to_canvas_format(preview_questions)
        
        return jsonify({
            'success': True,
            'total_questions': len(all_questions),
            'files_processed': file_results,
            'preview': canvas_preview
        })
        
    except Exception as e:
        return jsonify({'error': f'Preview failed: {str(e)}'}), 500

def parse_rexams_file(content):
    """Parse RExams file content and extract questions"""
    questions = []
    
    # Try to parse as new RExams format first (with Question/Answerlist sections)
    if 'Question' in content and 'Answerlist' in content:
        questions.extend(parse_new_rexams_format(content))
    
    # Also try to parse as old RExams format (with question=, answer= fields)
    if 'question =' in content or 'answer =' in content:
        questions.extend(parse_old_rexams_format(content))
    
    return questions

def parse_new_rexams_format(content):
    """Parse new RExams format with Question/Answerlist sections"""
    questions = []
    
    # Look for Question section
    question_match = re.search(r'Question\s*\n=+\s*\n(.*?)\n\nAnswerlist', content, flags=re.DOTALL)
    if not question_match:
        return questions
    
    question_text = question_match.group(1).strip()
    
    # Extract answer choices from Answerlist section
    answerlist_match = re.search(r'Answerlist\s*\n-+\s*\n(.*?)\n\nSolution', content, flags=re.DOTALL)
    if not answerlist_match:
        return questions
    
    answer_section = answerlist_match.group(1)
    answer_matches = re.findall(r'\*\s*(.+?)(?=\n\*|\n\n|\n$|$)', answer_section, flags=re.DOTALL)
    
    if not answer_matches:
        return questions
    
    # Clean up answer choices (remove LaTeX and extra whitespace)
    answer_choices = []
    for choice in answer_matches:
        # Remove LaTeX math notation and clean up
        clean_choice = re.sub(r'\$[^$]*\$', '', choice)  # Remove $...$ math
        clean_choice = re.sub(r'\\[a-zA-Z]+', '', choice)  # Remove LaTeX commands
        clean_choice = re.sub(r'^\s*:\s*', '', choice)  # Remove leading ": "
        clean_choice = clean_choice.strip()
        if clean_choice:
            answer_choices.append(clean_choice)
    
    # Extract correct answer from Solution section
    solution_match = re.search(r'exsolution:\s*(\d+)', content)
    if solution_match:
        # Convert binary solution (e.g., 1000) to correct answer index
        solution_binary = solution_match.group(1)
        correct_answer = 0
        for i, char in enumerate(solution_binary):
            if char == '1':
                correct_answer = i + 1
                break
    else:
        correct_answer = 1  # Default to first answer
    
    if question_text and answer_choices:
        questions.append({
            'text': question_text,
            'choices': answer_choices,
            'correct': correct_answer,
            'type': 'multiple_choice'
        })
    
    return questions

def parse_old_rexams_format(content):
    """Parse old RExams format with question=, answer= fields"""
    questions = []
    
    # Split content into sections
    sections = re.split(r'```{r.*?}', content, flags=re.DOTALL)
    
    for section in sections:
        if not section.strip():
            continue
            
        # Look for question patterns
        question_match = re.search(r'question\s*=\s*["\']([^"\']+)["\']', section)
        if question_match:
            question_text = question_match.group(1)
            
            # Extract answer choices
            answer_choices = []
            choice_pattern = r'answer\s*=\s*["\']([^"\']+)["\']'
            choices = re.findall(choice_pattern, section)
            
            for choice in choices:
                answer_choices.append(choice)
            
            # Extract correct answer
            correct_match = re.search(r'correct\s*=\s*(\d+)', section)
            correct_answer = int(correct_match.group(1)) if correct_match else 1
            
            questions.append({
                'text': question_text,
                'choices': answer_choices,
                'correct': correct_answer,
                'type': 'multiple_choice'
            })
    
    return questions

def convert_to_canvas_format(questions):
    """Convert questions to Canvas-compatible format"""
    canvas_questions = []
    
    for i, question in enumerate(questions):
        # Convert question text to image
        question_image = text_to_image(question['text'], f"Question_{i+1}")
        
        # Create Canvas question format
        canvas_question = {
            'question_text': question_image,
            'question_type': 'multiple_choice_question',
            'points_possible': 1,
            'answers': []
        }
        
        # Add answer choices
        for j, choice in enumerate(question['choices']):
            is_correct = (j + 1) == question['correct']
            canvas_question['answers'].append({
                'text': choice,
                'weight': 100 if is_correct else 0
            })
        
        canvas_questions.append(canvas_question)
    
    return canvas_questions

def text_to_image(text, filename):
    """Convert text to image using PIL"""
    # Create image with white background
    img = Image.new('RGB', (800, 200), color='white')
    draw = ImageDraw.Draw(img)
    
    # Try to use a default font, fallback to basic if not available
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 16)
    except:
        font = ImageFont.load_default()
    
    # Wrap text to fit image width
    words = text.split()
    lines = []
    current_line = []
    
    for word in words:
        current_line.append(word)
        # Check if current line fits
        test_line = ' '.join(current_line)
        bbox = draw.textbbox((0, 0), test_line, font=font)
        if bbox[2] > 750:  # Leave some margin
            current_line.pop()
            lines.append(' '.join(current_line))
            current_line = [word]
    
    if current_line:
        lines.append(' '.join(current_line))
    
    # Draw text lines
    y_position = 20
    for line in lines:
        draw.text((20, y_position), line, fill='black', font=font)
        y_position += 25
    
    # Save image to bytes
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    
    return {
        'filename': f"{filename}.png",
        'data': base64.b64encode(img_byte_arr.getvalue()).decode('utf-8'),
        'content_type': 'image/png'
    }

def generate_output_files(canvas_questions):
    """Generate various output formats for Canvas import"""
    output_files = {}
    
    # Generate Canvas CSV format
    csv_content = generate_canvas_csv(canvas_questions)
    output_files['canvas_csv'] = {
        'filename': 'canvas_questions.csv',
        'content': csv_content,
        'content_type': 'text/csv'
    }
    
    # Generate QTI XML format
    qti_content = generate_qti_xml(canvas_questions)
    output_files['qti_xml'] = {
        'filename': 'questions.qti',
        'content': qti_content,
        'content_type': 'application/xml'
    }
    
    # Generate ZIP with images and metadata
    zip_content = generate_zip_package(canvas_questions)
    output_files['zip_package'] = {
        'filename': 'canvas_questions.zip',
        'content': zip_content,
        'content_type': 'application/zip'
    }
    
    return output_files

def generate_canvas_csv(canvas_questions):
    """Generate Canvas-compatible CSV format"""
    csv_lines = [
        'question_type,question_name,question_text,points_possible,correct_comments,incorrect_comments,answer_1,answer_2,answer_3,answer_4,answer_5,answer_6,answer_7,answer_8,answer_9,answer_10,answer_1_weight,answer_2_weight,answer_3_weight,answer_4_weight,answer_5_weight,answer_6_weight,answer_7_weight,answer_8_weight,answer_9_weight,answer_10_weight'
    ]
    
    for i, question in enumerate(canvas_questions):
        row = [
            question['question_type'],
            f'Question_{i+1}',
            f'<img src="Question_{i+1}.png" alt="Question {i+1}" />',
            str(question['points_possible']),
            '',  # correct_comments
            '',  # incorrect_comments
        ]
        
        # Add answer choices
        for j in range(10):
            if j < len(question['answers']):
                row.append(question['answers'][j]['text'])
            else:
                row.append('')
        
        # Add answer weights
        for j in range(10):
            if j < len(question['answers']):
                row.append(str(question['answers'][j]['weight']))
            else:
                row.append('')
        
        csv_lines.append(','.join(f'"{field}"' for field in row))
    
    return '\n'.join(csv_lines)

def generate_qti_xml(canvas_questions):
    """Generate QTI XML format for Canvas import"""
    xml_parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<questestinterop xmlns="http://www.imsglobal.org/xsd/ims_qtiasiv1p2" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.imsglobal.org/xsd/ims_qtiasiv1p2 http://www.imsglobal.org/xsd/ims_qtiasiv1p2p1.xsd">',
        '  <objectbank>'
    ]
    
    for i, question in enumerate(canvas_questions):
        xml_parts.extend([
            '    <item ident="Question_' + str(i+1) + '" title="Question ' + str(i+1) + '">',
            '      <qticomment>Converted from RExams</qticomment>',
            '      <duration>P0Y0M0DT0H5M0S</duration>',
            '      <itemmetadata>',
            '        <qtimetadata>',
            '          <qtimetadatafield>',
            '            <fieldlabel>question_type</fieldlabel>',
            '            <fieldentry>multiple_choice_question</fieldentry>',
            '          </qtimetadatafield>',
            '        </qtimetadata>',
            '      </itemmetadata>',
            '      <presentation>',
            '        <material>',
            '          <mattext texttype="text/html"><img src="Question_' + str(i+1) + '.png" alt="Question ' + str(i+1) + '" /></mattext>',
            '        </material>',
            '        <response_lid ident="response1" rcardinality="Single">',
            '          <render_choice>'
        ])
        
        for j, answer in enumerate(question['answers']):
            xml_parts.append(f'            <response_label ident="choice{j+1}">')
            xml_parts.append(f'              <material><mattext texttype="text/plain">{answer["text"]}</mattext></material>')
            xml_parts.append(f'            </response_label>')
        
        xml_parts.extend([
            '          </render_choice>',
            '        </response_lid>',
            '      </presentation>',
            '      <resprocessing>',
            '        <outcomes>',
            '          <decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/>',
            '        </outcomes>',
            '        <respcondition continue="No">',
            '          <conditionvar>'
        ])
        
        # Add correct answer condition
        for j, answer in enumerate(question['answers']):
            if answer['weight'] == 100:
                xml_parts.append(f'            <varequal respident="response1">choice{j+1}</varequal>')
                break
        
        xml_parts.extend([
            '          </conditionvar>',
            '          <setvar action="Set" varname="SCORE">100</setvar>',
            '        </respcondition>',
            '      </resprocessing>',
            '    </item>'
        ])
    
    xml_parts.extend([
        '  </objectbank>',
        '</questestinterop>'
    ])
    
    return '\n'.join(xml_parts)

def generate_zip_package(canvas_questions):
    """Generate ZIP package with images and metadata"""
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Add images
        for i, question in enumerate(canvas_questions):
            image_data = base64.b64decode(question['question_text']['data'])
            zip_file.writestr(f"Question_{i+1}.png", image_data)
        
        # Add Canvas CSV
        csv_content = generate_canvas_csv(canvas_questions)
        zip_file.writestr('canvas_questions.csv', csv_content)
        
        # Add QTI XML
        qti_content = generate_qti_xml(canvas_questions)
        zip_file.writestr('questions.qti', qti_content)
        
        # Add README
        readme_content = """Canvas Import Instructions:

1. Extract all files from this ZIP
2. Import the images into your Canvas course files
3. Use the canvas_questions.csv file to import questions via Canvas Quiz Import
4. Or use the questions.qti file for QTI import

Note: Make sure to update image paths in the CSV file to match your Canvas file structure.
"""
        zip_file.writestr('README.txt', readme_content)
    
    zip_buffer.seek(0)
    return base64.b64encode(zip_buffer.getvalue()).decode('utf-8')

if __name__ == '__main__':
    app.run(debug=True, port=5001) 