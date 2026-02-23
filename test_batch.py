"""
Test Script for Excel Batch Processor
Tests the batch processing system with a single folder.
"""

import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from batch_processor import ExcelBatchProcessor


def test_batch_processor(folder_path):
    """
    Test the batch processor with a specific folder.
    
    Args:
        folder_path: Path to folder containing PDFs and Excel file
    """
    print("\n" + "=" * 80)
    print("BATCH PROCESSOR TEST")
    print("=" * 80)
    print(f"Testing with folder: {folder_path}\n")
    
    try:
        # Initialize processor
        processor = ExcelBatchProcessor(folder_path)
        
        # Show configuration
        print("Configuration:")
        print(f"  Folder Name: {processor.folder_name}")
        print(f"  Document Type: {processor.doc_type}")
        print(f"  Excel File: {processor.excel_filename}")
        print(f"  Expected Fields: {processor.expected_fields}")
        print(f"  LLM Available: {processor.llm_processor.available}")
        
        if processor.llm_processor.available:
            print(f"  LLM Model: {processor.llm_processor.model_name}")
        
        print("\nPress Enter to start processing (or Ctrl+C to cancel)...")
        input()
        
        # Run processing
        results = processor.run()
        
        # Display results
        print("\n" + "=" * 80)
        print("TEST RESULTS")
        print("=" * 80)
        
        if results['success']:
            print(f"✓ Processing completed successfully!")
            print(f"  Total rows: {results['total_rows']}")
            print(f"  Successful: {results['successful']}")
            print(f"  Failed: {results['failed']}")
            print(f"  Duration: {results['duration_seconds']:.1f} seconds")
            print(f"  Excel saved: {results['excel_path']}")
        else:
            print(f"✗ Processing failed!")
            print(f"  Error: {results.get('error', 'Unknown error')}")
        
        print("=" * 80)
        
        return results['success']
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def list_available_folders(base_path):
    """
    List all available document folders in the base path.
    
    Args:
        base_path: Base directory containing document folders
    """
    base = Path(base_path)
    
    if not base.exists():
        print(f"Base path not found: {base_path}")
        return []
    
    from document_types_updated import FOLDER_TO_DOCTYPE
    
    print("\nAvailable folders:")
    print("-" * 80)
    
    folders = []
    for folder_name in FOLDER_TO_DOCTYPE.keys():
        folder_path = base / folder_name
        if folder_path.exists():
            doc_type = FOLDER_TO_DOCTYPE[folder_name]
            from document_types_updated import FOLDER_TO_EXCEL
            excel_file = FOLDER_TO_EXCEL[folder_name]
            excel_path = folder_path / excel_file
            
            status = "✓" if excel_path.exists() else "✗ (Excel missing)"
            print(f"{status} {folder_name:30} → {doc_type}")
            
            if excel_path.exists():
                folders.append(str(folder_path))
    
    print("-" * 80)
    return folders


if __name__ == "__main__":
    print("=" * 80)
    print("EXCEL BATCH PROCESSOR - TEST SCRIPT")
    print("=" * 80)
    
    if len(sys.argv) < 2:
        print("\nUsage:")
        print("  python test_batch.py <folder_path>")
        print("\nExamples:")
        print("  python test_batch.py D:/IDP_101/data/professional_registration")
        print("  python test_batch.py /path/to/experience")
        print("\nOr to list available folders:")
        print("  python test_batch.py --list <base_path>")
        print("  Example: python test_batch.py --list D:/IDP_101/data")
        sys.exit(1)
    
    # Check for --list option
    if sys.argv[1] == "--list":
        if len(sys.argv) < 3:
            print("Please provide base path")
            print("Example: python test_batch.py --list D:/IDP_101/data")
            sys.exit(1)
        
        base_path = sys.argv[2]
        folders = list_available_folders(base_path)
        
        if folders:
            print(f"\nFound {len(folders)} ready-to-process folders")
            print("\nTo process a folder, run:")
            print(f"  python test_batch.py <folder_path>")
        else:
            print("\nNo processable folders found")
        
        sys.exit(0)
    
    # Normal processing
    folder_path = sys.argv[1]
    
    # Check if folder exists
    if not Path(folder_path).exists():
        print(f"\n❌ Folder not found: {folder_path}")
        sys.exit(1)
    
    # Run test
    success = test_batch_processor(folder_path)
    
    if success:
        print("\n✓ Test completed successfully!")
        sys.exit(0)
    else:
        print("\n✗ Test failed!")
        sys.exit(1)