"""
Document Type Definitions - UPDATED FOR EXCEL BATCH PROCESSING
Enhanced with all 14 document types matching Excel sheet requirements.

Changes from original:
1. Added issuing_officer to Professional Registration
2. Added 6 NEW document types: Disability, Matriculation, Name Change, Photo ID, Writing Extremity, EWS
3. Field names EXACTLY match Excel column headers (including spaces and capitalization)
"""

# =============================================================================
# DOCUMENT TYPES - KEYWORDS FOR CLASSIFICATION + EXCEL FIELD MAPPING
# =============================================================================

DOCUMENT_TYPES = {

    # =========================================================================
    # 1. DOB CERTIFICATE
    # =========================================================================
    "DOB Certificate": {
        "fields": ["name", "father_name", "mother_name", "date_of_birth"],
        "keywords": [
            "birth certificate", "date of birth", "born on", "municipality",
            "birth registration", "janm praman patra", "birth report",
            "certificate of birth", "live birth", "registration of birth",
            "date of birth (in figures)", "date of birth (in words)",
            "DOB", "D.O.B", "born at", "place of birth",
            "municipal corporation", "gram panchayat", "registrar of births",
            "birth and death registrar", "municipal council", "corporation",
            "registration number", "birth registration no", "child name",
            "sex of child", "hospital name", "informant", "birth place"
        ]
    },

    # =========================================================================
    # 2. EXPERIENCE CERTIFICATE
    # =========================================================================
    "Experience Certificate": {
        "fields": ["name", "FROM", "TO", "ORGANIZATION TYPE", "ISSUE DATE"],
        "keywords": [
            "experience certificate", "employment", "worked", "designation",
            "service period", "this is to certify", "employment certificate",
            "relieving certificate", "experience cum relieving", "worked as",
            "has been relieved", "duties on", "served as", "employed as",
            "joined on", "resigned on", "last working day", "tenure",
            "during his/her tenure", "satisfactory conduct", "good character",
            "best of our knowledge", "wish him/her success", "relieved from duties",
            "conduct was satisfactory", "no dues", "full and final settlement",
            "company stamp", "authorized signatory", "HR department"
        ]
    },

    # =========================================================================
    # 3. AGE RELAXATION CERTIFICATE
    # =========================================================================
    "Age Relaxation": {
        "fields": ["name", "date_of_birth", "ORGANIZATION TYPE", "ISSUE DATE"],
        "keywords": [
            "age relaxation", "relaxation certificate", "age concession",
            "age proof", "relaxation of upper age", "performa-VII", "performa VII",
            "central government servant", "claiming age relaxation", "regularly appointed",
            "government service", "continuous service", "public sector",
            "upper age limit", "age relaxation admissible", "years of service",
            "service rendered", "qualifying service", "age limit waiver",
            "as per recruitment rules", "eligible for relaxation", "service certificate"
        ]
    },

    # =========================================================================
    # 4. PROFESSIONAL REGISTRATION - UPDATED
    # =========================================================================
    "Professional Registration": {
        "fields": ["name", "father_name", "issuing_authority", "issuing_officer", 
                   "registration_number", "valid_from", "valid_upto"],
        "keywords": [
            "registration certificate", "professional registration", "license",
            "council", "medical council", "bar council", "nursing council",
            "updated registration", "WBMC", "MCI", "NMC", "dental council",
            "pharmacy council", "architects council", "engineering council",
            "registration number", "registration no", "reg no", "validity",
            "valid till", "valid upto", "valid from", "renewal",
            "permanent registration", "provisional registration", "temporary registration",
            "qualified", "eligible to practice", "authorized to practice",
            "professional license", "practice certificate", "fitness certificate"
        ]
    },

    # =========================================================================
    # 5. ST COMMUNITY CERTIFICATE
    # =========================================================================
    "ST Community": {
        "fields": ["name", "certificate_number", "Certificate Type", "ISSUING AUTHORITY", "ISSUE DATE", "Community/Caste"],
        "keywords": [
            "scheduled tribe", "ST certificate", "tribe certificate",
            "caste certificate", "community certificate", "tribal",
            "annexure-II", "annexure II", "annexure-2", "annexure 2",
            "FORMAT FOR SC/ST CERTIFICATE", "format for SC/ST",
            "scheduled tribes", "constitution order", "constitution (scheduled tribes)",
            "article 342", "tribal community", "indigenous people",
            "ordinarily resident", "resident of", "belongs to", "member of",
            "tribe/community", "tribal area", "notified tribe"
        ]
    },

    # =========================================================================
    # 6. OBC COMMUNITY CERTIFICATE
    # =========================================================================
    "OBC Community": {
        "fields": ["name", "fathername", "issue_date", "central", "state", "district", "caste"],
        "keywords": [
            "OBC", "other backward class", "backward class certificate",
            "caste certificate", "community certificate", "backward classes",
            "form VII A", "form vii", "form VII-A", "form 7A", "form no. VII",
            "annexure I", "format for OBC",
            "creamy layer", "non-creamy layer", "NCL", "NCL certificate",
            "not belonging to creamy layer", "does not belong to creamy layer",
            "central list", "state list", "backward class list"
        ]
    },

    # =========================================================================
    # 7. SC COMMUNITY CERTIFICATE
    # =========================================================================
    "SC Community": {
        "fields": ["name", "fathername", "issue_date", "central", "state", "district", "caste"],
        "keywords": [
            "scheduled caste", "SC certificate", "caste certificate",
            "community certificate", "SC/ST certificate",
            "annexure-II", "annexure II", "annexure-2", "annexure 2",
            "FORMAT FOR SC/ST CERTIFICATE", "format for SC/ST",
            "scheduled castes", "constitution order", "article 341",
            "ordinarily resident", "belongs to", "member of"
        ]
    },

    # =========================================================================
    # 8. EDUCATION CERTIFICATE
    # =========================================================================
    "Education Certificate": {
        "fields": ["CANDIDATE_NAME", "UNIVERSITY_NAME", "DEGREE_NAME", "DEGREE_DATE", "MARKSHEET_DATE"],
        "keywords": [
            "degree certificate", "university", "bachelor", "master",
            "diploma", "graduation", "convocation", "awarded",
            "examination", "marks", "grade", "division",
            "provisional certificate", "original certificate"
        ]
    },

    # =========================================================================
    # 9. PHOTO ID
    # =========================================================================
    "Photo ID": {
        "fields": ["Name", "Document Type", "Date of Birth", "Document Number", "Valid Till"],
        "keywords": [
            "photo identity", "identity card", "ID card", "identification",
            "PAN", "passport", "voter ID", "EPIC", "election card",
            "aadhaar", "driving license", "school ID", "college ID",
            "valid till", "date of birth", "DOB", "card number"
        ]
    },

    # =========================================================================
    # 10. WRITING EXTREMITY
    # =========================================================================
    "Writing Extremity": {
        "fields": ["Name", "Issuing Place", "Issuing Authority", "Date of Issue", "Document Number"],
        "keywords": [
            "writing extremity", "hand writing", "right hand", "left hand",
            "certificate of writing", "extremity certificate",
            "competent authority", "issued by", "certificate number"
        ]
    },

    # =========================================================================
    # 11. DISABILITY CERTIFICATE
    # =========================================================================
    "Disability Certificate": {
        "fields": ["name", "certificate_number", "Certificate Type", "ISSUING AUTHORITY",
                   "Location", "Medical Board", "ISSUE DATE", "DISABILITY TYPE",
                   "Percentage of Disability", "Reassessment Period/Valid Upto"],
        "keywords": [
            "disability certificate", "physically handicapped", "disabled person",
            "medical board", "disability percentage", "permanent disability",
            "temporary disability", "locomotor disability", "visual impairment",
            "hearing impairment", "mental disability", "multiple disabilities",
            "reassessment", "valid upto", "certificate number"
        ]
    },

    # =========================================================================
    # 12. MATRICULATION CERTIFICATE
    # =========================================================================
    "Matriculation Certificate": {
        "fields": ["name", "certificate_number", "Certificate Type", "ISSUING AUTHORITY",
                   "DATE OF BIRTH", "ROLL NUMBER/REGISTRATION NUMBER", "School Name", "MONTH/YEAR"],
        "keywords": [
            "matriculation", "10th standard", "secondary school", "SSLC",
            "board examination", "high school certificate", "SSC",
            "CBSE", "ICSE", "state board", "examination board",
            "roll number", "registration number", "passing year",
            "month and year", "school name", "date of birth"
        ]
    },

    # =========================================================================
    # 13. NAME CHANGE CERTIFICATE
    # =========================================================================
    "Name Change Certificate": {
        "fields": ["New Name", "Document Type", "Date of Publication", "Old Name"],
        "keywords": [
            "name change", "change of name", "gazette notification",
            "the gazette of india", "state gazette", "affidavit",
            "deed poll", "publication", "notified", "formerly known as",
            "new name", "old name", "date of publication"
        ]
    },

    # =========================================================================
    # 14. EWS COMMUNITY CERTIFICATE
    # =========================================================================
    "EWS Community": {
        "fields": ["name", "fathername", "caste", "central", "state", "district", "issue_date"],
        "keywords": [
            "EWS", "economically weaker section", "income certificate",
            "economic reservation", "EWS certificate", "economically backward",
            "income & asset certificate", "annual income", "family income",
            "below Rs.8 Lakh", "below 8 lakh", "less than 8 lakh",
            "does not own", "agricultural land", "residential property",
            "competent authority", "10% reservation"
        ]
    },

    # =========================================================================
    # 15. COMMUNITY CERTIFICATE - EWS (Community_certificate subfolder)
    # =========================================================================
    "Community Certificate - EWS": {
        "fields": ["name", "certificate_number", "Certificate Type", "ISSUING AUTHORITY",
                   "ISSUE DATE", "VALIDITY YEAR", "CASTE", "ISSUING PLACE",
                   "COMPUTER GENERATED DOCUMENT (YES/NO)?", "Digilocker Document (Yes/No)?"],
        "keywords": [
            "EWS", "economically weaker section", "income certificate",
            "EWS certificate", "economically backward", "annual income",
            "family income", "below Rs.8 Lakh", "competent authority",
            "income & asset certificate", "10% reservation"
        ]
    },

    # =========================================================================
    # 16. COMMUNITY CERTIFICATE - OBC (Community_certificate subfolder)
    # =========================================================================
    "Community Certificate - OBC": {
        "fields": ["name", "certificate_number", "Certificate Type", "ISSUING AUTHORITY",
                   "ISSUE DATE", "Validity",
                   "Is the certificate applicable to apply for government of india vacancies",
                   "Non Creamy Layer ?", "Community/Caste",
                   "COMPUTER GENERATED DOCUMENT (YES/NO)?", "Digilocker Document (Yes/No)?"],
        "keywords": [
            "OBC", "other backward class", "backward class certificate",
            "community certificate", "creamy layer", "non-creamy layer",
            "NCL certificate", "central list", "backward class list",
            "form VII", "annexure I"
        ]
    },

    # =========================================================================
    # 17. COMMUNITY CERTIFICATE - SC (Community_certificate subfolder)
    # =========================================================================
    "Community Certificate - SC": {
        "fields": ["name", "certificate_number", "Certificate Type", "ISSUING AUTHORITY",
                   "ISSUE DATE", "Community/Caste",
                   "COMPUTER GENERATED DOCUMENT (YES/NO)?", "Digilocker Document (Yes/No)?"],
        "keywords": [
            "scheduled caste", "SC certificate", "caste certificate",
            "community certificate", "SC/ST certificate", "constitution order",
            "article 341", "scheduled castes", "ordinarily resident"
        ]
    },

    # =========================================================================
    # 18. COMMUNITY CERTIFICATE - ST (Community_certificate subfolder)
    # =========================================================================
    "Community Certificate - ST": {
        "fields": ["name", "certificate_number", "Certificate Type", "ISSUING AUTHORITY",
                   "ISSUE DATE", "Community/Caste",
                   "COMPUTER GENERATED DOCUMENT (YES/NO)?", "Digilocker Document (Yes/No)?"],
        "keywords": [
            "scheduled tribe", "ST certificate", "tribe certificate",
            "community certificate", "tribal", "scheduled tribes",
            "constitution order", "article 342", "ordinarily resident"
        ]
    },
}


# =============================================================================
# FOLDER TO DOCUMENT TYPE MAPPING
# =============================================================================

FOLDER_TO_DOCTYPE = {
    "age_relaxation": "Age Relaxation",
    "Disability_certificate": "Disability Certificate",
    "dob": "DOB Certificate",
    "education": "Education Certificate",
    "experience": "Experience Certificate",
    "Matriculation": "Matriculation Certificate",
    "Name change": "Name Change Certificate",
    "obc": "OBC Community",
    "Photo ID": "Photo ID",
    "professional_registration": "Professional Registration",
    "sc": "SC Community",
    "st": "ST Community",
    "Writing_extremity": "Writing Extremity",
    "Community_certificate/EWS": "Community Certificate - EWS",
    "Community_certificate/OBC": "Community Certificate - OBC",
    "Community_certificate/SC": "Community Certificate - SC",
    "Community_certificate/ST": "Community Certificate - ST"
}

FOLDER_TO_EXCEL = {
    "age_relaxation": "OCR-SHEET_AGE_RELAX_RESULT_FORMAT.xlsx",
    "Disability_certificate": "OCR_Disability_certificate.xlsx",
    "dob": "DOB-SHEET-RESULT-FORMAT.xlsx",
    "education": "edu_sheet.xlsx",
    "experience": "OCR-SHEET_EXP.xlsx",
    "Matriculation": "OCR_Matriculation_certificate.xlsx",
    "Name change": "OCR_Name_change_certificate.xlsx",
    "obc": "OBC_sheet.xlsx",
    "Photo ID": "OCR_Photo_ID.xlsx",
    "professional_registration": "professional_sheet.xlsx",
    "sc": "sc_sheet.xlsx",
    "st": "st_sheet.xlsx",
    "Writing_extremity": "Writing_Extremity_OCR.xlsx",
    "Community_certificate/EWS": "OCR-EWS-Community_Certificate.xlsx",
    "Community_certificate/OBC": "OCR_OBC_COMMUNITY_Certificate.xlsx",
    "Community_certificate/SC": "OCR_SC_COMMUNITY_Certificate.xlsx",
    "Community_certificate/ST": "OCR_ST_COMMUNITY_Certificate.xlsx"
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_all_document_types():
    """Return list of all document type names"""
    return list(DOCUMENT_TYPES.keys())


def get_document_fields(doc_type):
    """Get fields for a specific document type"""
    return DOCUMENT_TYPES.get(doc_type, {}).get("fields", [])


def get_document_keywords(doc_type):
    """Get keywords for a specific document type"""
    return DOCUMENT_TYPES.get(doc_type, {}).get("keywords", [])


def get_doctype_from_folder(folder_name):
    """Get document type from folder name"""
    return FOLDER_TO_DOCTYPE.get(folder_name)


def get_excel_filename(folder_name):
    """Get Excel filename from folder name"""
    return FOLDER_TO_EXCEL.get(folder_name)


if __name__ == "__main__":
    print("=" * 80)
    print("DOCUMENT TYPES - UPDATED FOR EXCEL BATCH PROCESSING")
    print("=" * 80)
    print(f"\nTotal document types: {len(DOCUMENT_TYPES)}")
    
    print("\n" + "=" * 80)
    print("DOCUMENT TYPES AND THEIR EXCEL FIELDS")
    print("=" * 80)
    
    for doc_type, info in DOCUMENT_TYPES.items():
        fields = info.get("fields", [])
        print(f"\n{doc_type}:")
        print(f"  Fields ({len(fields)}): {', '.join(fields)}")
    
    print("\n" + "=" * 80)
    print("FOLDER MAPPINGS")
    print("=" * 80)
    for folder, dtype in FOLDER_TO_DOCTYPE.items():
        excel = FOLDER_TO_EXCEL[folder]
        print(f"{folder:30} → {dtype:30} → {excel}")