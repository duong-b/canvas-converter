# RExams to Canvas Converter

A web application that converts RExams test banks into Canvas-compatible formats. The converter transforms question text into images while preserving answer choices as text, making it easy to import into Canvas LMS.

## Features

- **RExams Parser**: Automatically extracts questions, answer choices, and correct answers from RExams files
- **Multiple File Processing**: Process multiple RExams files simultaneously for batch conversion
- **Text-to-Image Conversion**: Converts question text to PNG images for Canvas compatibility
- **Multiple Output Formats**: Generates Canvas CSV, QTI XML, and complete ZIP packages
- **Web Interface**: User-friendly drag-and-drop interface with preview functionality
- **Canvas Integration**: Ready-to-import formats for Canvas Quiz Import and QTI Import features

## Supported Input Formats

- `.Rmd` - R Markdown files
- `.rmd` - R Markdown files (lowercase)
- `.txt` - Plain text files
- `.md` - Markdown files

## Supported Output Formats

1. **Canvas CSV**: Direct import via Canvas Quiz Import
2. **QTI XML**: Standard QTI format for Canvas QTI Import
3. **Complete Package (ZIP)**: Contains all images, CSV, QTI, and instructions

## Installation

1. **Clone or download the repository**
   ```bash
   git clone <repository-url>
   cd canvas_converter
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Open your browser**
   Navigate to `http://localhost:5000`

## Usage

### 1. Upload RExams Files
- Drag and drop your RExams files onto the upload area, or click to browse
- **Multiple files supported**: Select multiple files at once for batch processing
- Supported formats: `.Rmd`, `.rmd`, `.txt`, `.md`
- All questions from all files will be combined into a single Canvas import

### 2. Preview Questions (Optional)
- Click "Preview Questions" to see how your questions will appear
- **File Processing Summary**: See which files were processed successfully and how many questions each contains
- Review the generated images and answer choices
- Preview shows up to 6 questions total across all files

### 3. Convert to Canvas Format
- Click "Convert to Canvas" to process your file
- The converter will generate question images and Canvas-compatible formats

### 4. Download Output Files
- **Canvas CSV**: Use with Canvas Quiz Import
- **QTI XML**: Use with Canvas QTI Import
- **Complete Package**: Extract and follow included instructions

## RExams File Format

Your RExams file should follow this structure:

```r
```{r}
question = "Your question text here?"
answer = "First answer choice"
answer = "Second answer choice"
answer = "Third answer choice"
answer = "Fourth answer choice"
correct = 2
```
```

### Required Fields:
- `question`: The question text (will be converted to image)
- `answer`: Answer choices (can have multiple)
- `correct`: The index of the correct answer (1-based)

## Canvas Import Instructions

### Method 1: Canvas Quiz Import (Recommended)
1. Download the Canvas CSV file
2. In Canvas, go to your course → Quizzes → + Quiz
3. Click "Import Quiz" → "Choose File" → Select the CSV
4. Upload the question images to your Canvas course files
5. Update image paths in the CSV if needed

### Method 2: QTI Import
1. Download the QTI XML file
2. In Canvas, go to Settings → Import Course Content
3. Choose "QTI .zip file" and upload the XML
4. Upload the question images to your Canvas course files

### Method 3: Complete Package
1. Download and extract the ZIP file
2. Follow the README.txt instructions included in the package
3. Upload images to Canvas course files
4. Import using either CSV or QTI method

## Technical Details

### Multiple File Processing
- **Batch Conversion**: Process multiple RExams files in a single operation
- **Combined Output**: All questions from all files are merged into one Canvas import
- **Error Handling**: Individual file errors don't stop the entire process
- **File Summary**: Detailed report of processing results for each file
- **Memory Efficient**: Processes files sequentially to manage memory usage

### Question Image Generation
- **Format**: PNG with transparent background
- **Dimensions**: 800x200 pixels (auto-adjusts for text length)
- **Font**: System default font (Arial on macOS, fallback to default)
- **Text Wrapping**: Automatic line wrapping for long questions

### File Processing
- **Maximum file size**: 16MB
- **Supported encodings**: UTF-8
- **Image storage**: Base64 encoded in memory (not saved to disk)

## Troubleshooting

### Common Issues

1. **File not uploading**
   - Check file size (max 16MB)
   - Ensure file format is supported
   - Verify file encoding is UTF-8

2. **Questions not parsing**
   - Check RExams syntax (question, answer, correct fields)
   - Ensure proper R code block formatting
   - Verify no special characters in field names

3. **Images not displaying**
   - Check browser console for errors
   - Ensure JavaScript is enabled
   - Try refreshing the page

4. **Canvas import fails**
   - Verify image files are uploaded to Canvas
   - Check CSV format in Canvas import
   - Ensure image paths match Canvas file structure

### Performance Notes
- Large files (>100 questions) may take longer to process
- Image generation is memory-intensive
- Consider processing files in smaller batches for very large test banks

## Development

### Project Structure
```
canvas_converter/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── templates/          # HTML templates
│   └── index.html     # Main web interface
├── uploads/           # Temporary file storage
├── outputs/           # Generated output files
└── README.md          # This file
```

### Adding New Output Formats
To add new output formats, modify the `generate_output_files()` function in `app.py` and add corresponding download endpoints.

### Customizing Image Generation
Modify the `text_to_image()` function to change:
- Image dimensions
- Font styles and sizes
- Background colors
- Text positioning

## License

This project is open source and available under the MIT License.

## Support

For issues, questions, or feature requests, please:
1. Check the troubleshooting section above
2. Review the RExams file format requirements
3. Ensure your Canvas import method is correct
4. Contact the development team with specific error messages

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for:
- Bug fixes
- New output formats
- UI improvements
- Performance optimizations
- Additional RExams format support 