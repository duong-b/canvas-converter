#!/usr/bin/env python3
"""
Test script for the RExams to Canvas Converter
"""

import requests
import json
import base64

def test_converter():
    base_url = "http://localhost:5001"
    
    print("Testing RExams to Canvas Converter...")
    print("=" * 50)
    
    # Test 1: Single file preview functionality
    print("\n1. Testing single file preview functionality...")
    with open('sample_rexams.Rmd', 'rb') as f:
        files = {'files': ('sample_rexams.Rmd', f, 'text/plain')}
        response = requests.post(f"{base_url}/preview", files=files)
    
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Single file preview successful: {result['total_questions']} questions found")
        print(f"  Preview shows {len(result['preview'])} questions")
    else:
        print(f"✗ Single file preview failed: {response.status_code}")
        return False
    
    # Test 2: Multiple file preview functionality
    print("\n2. Testing multiple file preview functionality...")
    with open('sample_rexams.Rmd', 'rb') as f1, open('sample_rexams_2.Rmd', 'rb') as f2:
        files = [
            ('files', ('sample_rexams.Rmd', f1, 'text/plain')),
            ('files', ('sample_rexams_2.Rmd', f2, 'text/plain'))
        ]
        response = requests.post(f"{base_url}/preview", files=files)
    
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Multiple file preview successful: {result['total_questions']} questions found")
        print(f"  Files processed: {len(result['files_processed'])}")
        print(f"  Preview shows {len(result['preview'])} questions")
    else:
        print(f"✗ Multiple file preview failed: {response.status_code}")
        return False
    
    # Test 3: Multiple file conversion functionality
    print("\n3. Testing multiple file conversion functionality...")
    with open('sample_rexams.Rmd', 'rb') as f1, open('sample_rexams_2.Rmd', 'rb') as f2:
        files = [
            ('files', ('sample_rexams.Rmd', f1, 'text/plain')),
            ('files', ('sample_rexams_2.Rmd', f2, 'text/plain'))
        ]
        response = requests.post(f"{base_url}/convert", files=files)
    
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Multiple file conversion successful: {result['message']}")
        print(f"  Output files available: {list(result['output_files'].keys())}")
        
        # Store the converted questions for download tests
        converted_questions = result
    else:
        print(f"✗ Multiple file conversion failed: {response.status_code}")
        return False
    
    # Test 4: Download Canvas CSV
    print("\n4. Testing Canvas CSV download...")
    response = requests.post(
        f"{base_url}/download/canvas_csv",
        json={'output_files': converted_questions['output_files']},
        headers={'Content-Type': 'application/json'}
    )
    
    if response.status_code == 200:
        print("✓ Canvas CSV download successful")
        # Save the CSV for inspection
        with open('test_output.csv', 'wb') as f:
            f.write(response.content)
        print("  Saved as 'test_output.csv'")
    else:
        print(f"✗ Canvas CSV download failed: {response.status_code}")
    
    # Test 4: Download QTI XML
    print("\n4. Testing QTI XML download...")
    response = requests.post(
        f"{base_url}/download/qti_xml",
        json={'output_files': converted_questions['output_files']},
        headers={'Content-Type': 'application/json'}
    )
    
    if response.status_code == 200:
        print("✓ QTI XML download successful")
        # Save the XML for inspection
        with open('test_output.qti', 'wb') as f:
            f.write(response.content)
        print("  Saved as 'test_output.qti'")
    else:
        print(f"✗ QTI XML download failed: {response.status_code}")
    
    # Test 5: Download ZIP package
    print("\n5. Testing ZIP package download...")
    response = requests.post(
        f"{base_url}/download/zip_package",
        json={'output_files': converted_questions['output_files']},
        headers={'Content-Type': 'application/json'}
    )
    
    if response.status_code == 200:
        print("✓ ZIP package download successful")
        # Save the ZIP for inspection
        with open('test_output.zip', 'wb') as f:
            f.write(response.content)
        print("  Saved as 'test_output.zip'")
    else:
        print(f"✗ ZIP package download failed: {response.status_code}")
    
    print("\n" + "=" * 50)
    print("All tests completed!")
    print("\nGenerated files:")
    print("- test_output.csv (Canvas CSV)")
    print("- test_output.qti (QTI XML)")
    print("- test_output.zip (Complete package)")
    
    return True

if __name__ == "__main__":
    try:
        test_converter()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the Flask app.")
        print("Make sure the app is running on http://localhost:5001")
    except Exception as e:
        print(f"Error during testing: {e}") 