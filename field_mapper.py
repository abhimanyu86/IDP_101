"""
Field Mapper - Maps LLM extracted fields to Excel column format
Handles field name normalization and metadata column filling.
"""

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FieldMapper:
    """
    Maps LLM extracted fields to Excel column names and adds metadata.
    
    Handles:
    1. Field name matching (case-insensitive, underscore/space handling)
    2. Metadata columns (COMPUTER GENERATED, Digilocker)
    3. Missing field handling
    """
    
    def __init__(self):
        pass
    
    def normalize_field_name(self, field_name):
        """
        Normalize field name for matching.
        
        Examples:
            "ORGANIZATION_TYPE" → "organization type"
            "ISSUE_DATE" → "issue date"
            "fathername" → "fathername"
        
        Args:
            field_name: Field name to normalize
        
        Returns:
            Normalized field name (lowercase, spaces instead of underscores)
        """
        return field_name.lower().replace('_', ' ').strip()
    
    def find_matching_column(self, llm_field_name, excel_columns):
        """
        Find matching Excel column for an LLM field.

        Args:
            llm_field_name: Field name from LLM extraction
            excel_columns: List of Excel column names

        Returns:
            Matching Excel column name or None
        """
        normalized_llm = self.normalize_field_name(llm_field_name)

        # Pass 1: Exact normalized match
        for excel_col in excel_columns:
            normalized_excel = self.normalize_field_name(excel_col)
            if normalized_llm == normalized_excel:
                return excel_col

        # Pass 2: Exact match (case-sensitive)
        if llm_field_name in excel_columns:
            return llm_field_name

        # Pass 3: Excel column starts with the LLM field name
        # Handles cases like LLM returns "Document Type" and Excel has
        # "Document Type (The Gazette of India/State Gazette/Affidavit)"
        for excel_col in excel_columns:
            normalized_excel = self.normalize_field_name(excel_col)
            if normalized_excel.startswith(normalized_llm + " ") or normalized_excel.startswith(normalized_llm + "("):
                return excel_col

        # Pass 4: LLM field name is contained within Excel column name (before any parenthesis)
        for excel_col in excel_columns:
            # Strip parenthetical descriptions from Excel column
            base_excel = excel_col.split('(')[0].strip()
            if self.normalize_field_name(base_excel) == normalized_llm:
                return excel_col

        return None
    
    def map_to_excel_row(self, llm_fields, excel_columns, doc_type):
        """
        Map LLM extracted fields to Excel row format.
        
        Args:
            llm_fields: Dictionary of LLM extracted fields
            excel_columns: List of Excel column names (from header row)
            doc_type: Document type name
        
        Returns:
            Dictionary mapping Excel column names to values
        """
        excel_row = {}
        
        # Map each LLM field to corresponding Excel column
        for llm_field, value in llm_fields.items():
            matching_col = self.find_matching_column(llm_field, excel_columns)
            
            if matching_col:
                excel_row[matching_col] = value
                logger.debug(f"Mapped: {llm_field} → {matching_col} = {value}")
            else:
                logger.warning(f"No matching Excel column for LLM field: {llm_field}")
        
        # Add default metadata columns
        excel_row = self.add_metadata_columns(excel_row, excel_columns)
        
        return excel_row
    
    def add_metadata_columns(self, excel_row, excel_columns):
        """
        Add default values for metadata columns.
        
        Args:
            excel_row: Partially filled Excel row
            excel_columns: List of all Excel column names
        
        Returns:
            Excel row with metadata filled
        """
        # Define metadata columns and their default values
        metadata_defaults = {
            "COMPUTER GENERATED DOCUMENT (YES/NO)?": "NO",
            "Digilocker Document (Yes/No)?": "YES"  # Always YES for Digilocker
        }
        
        for col_name, default_value in metadata_defaults.items():
            # Find matching column (case-insensitive)
            matching_col = None
            for excel_col in excel_columns:
                if self.normalize_field_name(excel_col) == self.normalize_field_name(col_name):
                    matching_col = excel_col
                    break
            
            if matching_col:
                # Only set if not already present
                if matching_col not in excel_row or excel_row[matching_col] is None:
                    excel_row[matching_col] = default_value
                    logger.debug(f"Added metadata: {matching_col} = {default_value}")
        
        return excel_row
    
    def validate_mapping(self, excel_row, excel_columns, required_fields=None):
        """
        Validate that critical fields were mapped.
        
        Args:
            excel_row: Mapped Excel row
            excel_columns: All Excel columns
            required_fields: List of field names that MUST be present
        
        Returns:
            (is_valid: bool, missing_fields: list)
        """
        if not required_fields:
            # No validation needed
            return True, []
        
        missing = []
        for field in required_fields:
            matching_col = self.find_matching_column(field, excel_columns)
            if not matching_col or matching_col not in excel_row or not excel_row[matching_col]:
                missing.append(field)
        
        is_valid = len(missing) == 0
        return is_valid, missing
    
    def merge_with_existing_row(self, existing_row, new_data, excel_columns, overwrite=False):
        """
        Merge new extracted data with existing Excel row data.
        
        Args:
            existing_row: Dictionary of existing row values (column_name: value)
            new_data: Dictionary of newly extracted values
            excel_columns: List of Excel column names
            overwrite: If True, overwrite existing values; if False, keep existing
        
        Returns:
            Merged row dictionary
        """
        merged = existing_row.copy()
        
        for col_name in excel_columns:
            # Skip registrationid and file_name - never overwrite these
            if col_name.lower() in ['registrationid', 'registration id', 'file_name', 'filename']:
                continue
            
            # If column has value in new_data
            if col_name in new_data and new_data[col_name] is not None:
                # Check if we should update
                if overwrite or not merged.get(col_name):
                    merged[col_name] = new_data[col_name]
        
        return merged


# =============================================================================
# TESTING
# =============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("FIELD MAPPER - TESTING")
    print("=" * 80)
    
    # Test data
    llm_fields = {
        "name": "ZAKIR HUSSAIN NAJAR",
        "FROM": "31.12.2018",
        "TO": "31.01.2024",
        "ORGANIZATION_TYPE": "KASHMIR STATE",
        "ISSUE_DATE": "31.01.2024"
    }
    
    excel_columns = [
        "registrationid",
        "file_name",
        "name",
        "FROM",
        "TO",
        "ORGANIZATION TYPE",  # Note: space, not underscore
        "ISSUE DATE",
        "COMPUTER GENERATED DOCUMENT (YES/NO)?",
        "Digilocker Document (Yes/No)?"
    ]
    
    mapper = FieldMapper()
    
    print("\n--- Test 1: Field Mapping ---")
    print(f"LLM Fields: {llm_fields}")
    print(f"Excel Columns: {excel_columns}")
    
    mapped = mapper.map_to_excel_row(llm_fields, excel_columns, "Experience Certificate")
    
    print("\n--- Mapped Result ---")
    for col, value in mapped.items():
        print(f"  {col}: {value}")
    
    print("\n--- Test 2: Merge with Existing Row ---")
    existing_row = {
        "registrationid": "3b9q8ea9",
        "file_name": "3b9q8ea9_exp_52313_2342.pdf",
        "name": "",  # Empty, should be filled
        "FROM": "01.01.2020",  # Has value, should NOT be overwritten
        "TO": "",
        "ORGANIZATION TYPE": "",
        "ISSUE DATE": "",
        "COMPUTER GENERATED DOCUMENT (YES/NO)?": "",
        "Digilocker Document (Yes/No)?": ""
    }
    
    merged = mapper.merge_with_existing_row(existing_row, mapped, excel_columns, overwrite=False)
    
    print("Merged Result:")
    for col, value in merged.items():
        print(f"  {col}: {value}")
    
    print("\n--- Test 3: Field Name Normalization ---")
    test_names = [
        "ORGANIZATION_TYPE",
        "ORGANIZATION TYPE",
        "organization type",
        "Organization_Type"
    ]
    
    for name in test_names:
        normalized = mapper.normalize_field_name(name)
        print(f"  {name:25} → {normalized}")