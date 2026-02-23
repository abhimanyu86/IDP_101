"""
Document Prompts for LLM-based Field Extraction - UPDATED VERSION WITH FINE-TUNED OBC & DISABILITY
CRITICAL UPDATES:
1. Fine-tuned OBC Community prompts based on actual certificate analysis (5 PDFs)
2. Fine-tuned Disability Certificate prompts based on actual certificate analysis (4 PDFs)
3. Enhanced extraction hints for better field recognition
4. Updated validation rules for specific document patterns

Key improvements:
- Analyzed actual OBC certificates: Maharashtra, Odisha, Telangana formats
- Analyzed actual Disability certificates: UDID cards, medical board certificates
- Better handling of multi-page documents
- Improved creamy layer detection for OBC
- Better disability type and percentage extraction
- ALL 14 document types included
"""

import json
import re

# =============================================================================
# COMPLETE DOCUMENT TYPES WITH EXACT FIELDS FOR LLM EXTRACTION
# =============================================================================

ENHANCED_DOCUMENT_TYPES = {

    # =========================================================================
    # 1. DOB CERTIFICATE
    # =========================================================================
    "DOB Certificate": {
        "description": "Date of Birth proof - Birth Certificate, 10th Marksheet, SSLC, or Secondary School Leaving Certificate",
        "keywords": [
            "birth certificate", "date of birth", "born on", "municipality",
            "birth registration", "janm praman patra", "SSLC", "10th",
            "name of candidate", "date of birth (in figures)"
        ],
        "fields": {
            "name": {
                "description": "Full name of the person",
                "aliases": ["Name", "Name of Candidate", "Child's Name", "Full Name", "Student Name"],
                "extraction_hints": "Look for 'Name of Candidate:' or 'Name:'"
            },
            "father_name": {
                "description": "Father's full name",
                "aliases": ["Father's Name", "Name of Father", "Father", "S/O", "Son of", "D/O"],
                "extraction_hints": "Look for 'Name of Father:' or 'Father's Name:'"
            },
            "mother_name": {
                "description": "Mother's full name",
                "aliases": ["Mother's Name", "Name of Mother", "Mother"],
                "extraction_hints": "Look for 'Name of Mother:' or 'Mother's Name:'"
            },
            "date_of_birth": {
                "description": "Date of birth in any format",
                "aliases": ["Date of Birth", "DOB", "Born on", "Birth Date"],
                "extraction_hints": "May appear in figures (29/06/1996) or words"
            }
        },
        "example_extraction": {
            "input": "Name of Candidate: MALU K. M... Name of Father: MADHAVAN K. M... Name of Mother: SOBHANA... Date of Birth: 29/06/1996",
            "output": {
                "name": "MALU K. M",
                "father_name": "MADHAVAN K. M",
                "mother_name": "SOBHANA",
                "date_of_birth": "29/06/1996"
            }
        }
    },

    # =========================================================================
    # 2. EXPERIENCE CERTIFICATE - IMPROVED VERSION
    # =========================================================================
    "Experience Certificate": {
        "description": "Employment/Work experience certificate or relieving certificate (may span multiple pages)",
        "keywords": [
            "experience certificate", "employment", "worked", "relieving",
            "service period", "this is to certify", "worked as", "employed as",
            "duties performed", "character and conduct", "service certificate",
            "experience cum relieving", "has been relieved", "last working day"
        ],
        "fields": {
            "name": {
                "description": "Employee's full name (including titles like Dr., Mr., Mrs., Ms.)",
                "aliases": ["Name", "Employee Name", "Mr.", "Mrs.", "Ms.", "Dr.", "Shri", "Smt.", "S/O", "D/O"],
                "extraction_hints": """Extract the person's full name from phrases like:
                - 'This is to certify that [NAME]'
                - 'certify that Mr./Mrs./Dr. [NAME]'
                Include titles (Dr., Mr., Mrs., Ms., Prof.) if present.
                Examples: 'Dr. Rajneesh Kumar', 'Mrs. Debika Bhunia', 'Mr. Zakir Hussain Najar'
                If name includes father's name (S/O, D/O), extract main name only."""
            },
            "FROM": {
                "description": "Employment START date - when employment began",
                "aliases": ["From", "Joined on", "Start Date", "Period From", "W.E.F."],
                "extraction_hints": """This is the EARLIEST date when employment started.
                Look for phrases: 'from DD/MM/YYYY', 'joined on', 'worked from'.
                CRITICAL: If multiple positions are listed, extract the EARLIEST start date.
                Example: Position 1 (08/08/2018 to 07/08/2020), Position 2 (08/08/2020 to 07/08/2023)
                → FROM should be 08/08/2018 (earliest)
                Formats: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY"""
            },
            "TO": {
                "description": "Employment END date - when employment ended",
                "aliases": ["To", "Until", "Till", "End Date", "Relieved on", "Last working day"],
                "extraction_hints": """This is the LATEST date when employment ended.
                Look for phrases: 'to DD/MM/YYYY', 'relieved on', 'till date'.
                CRITICAL: If multiple positions are listed, extract the LATEST end date.
                If currently working: use 'Present' or the certificate issue date.
                Formats: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY"""
            },
            "ORGANIZATION TYPE": {
                "description": "Type of organization - MUST be: Government, Private, PSU, or Autonomous",
                "aliases": ["Organization Type", "Sector", "Type"],
                "extraction_hints": """Classify the organization into ONE category:

                GOVERNMENT:
                - Ministry of, Department of, Government of India/State
                - Government colleges/universities
                - Examples: 'Ministry of Environment', 'Zoological Survey of India', 'University of Kashmir'

                PRIVATE:
                - Private companies (Pvt. Ltd., Limited)
                - Private institutes, hospitals
                - Examples: 'Shri Ram Murti Smarak Institute', 'ABC Private Limited'

                PSU (Public Sector Undertaking):
                - Government-owned corporations
                - Contains: 'Corporation Limited', 'Undertaking'
                - Examples: 'National Textile Corporation Limited', 'BHEL', 'NTPC'

                AUTONOMOUS:
                - Autonomous bodies, councils, associations
                - Examples: 'Indian Association for the Cultivation of Science', 'ICMR'

                Return ONLY: Government, Private, PSU, or Autonomous"""
            },
            "ISSUE DATE": {
                "description": "Date when certificate was issued",
                "aliases": ["Date", "Issued on", "Date of Issue", "Dated"],
                "extraction_hints": """Date when the certificate was created/signed.
                Usually at top right ('Date: DD/MM/YYYY') or near signature.
                This is DIFFERENT from employment dates (FROM/TO).
                Formats: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY"""
            }
        },
        "example_extraction": {
            "input": """MINISTRY OF ENVIRONMENT
GOVERNMENT OF INDIA
ZOOLOGICAL SURVEY OF INDIA
Date: 06.10.2023

This is to certify that Mrs. Debika Bhunia has worked as Junior Research Fellow
from 08.08.2018 to 07.08.2020 and as Senior Research Fellow from 08.08.2020 to 07.08.2023.""",
            "output": {
                "name": "Mrs. Debika Bhunia",
                "FROM": "08.08.2018",
                "TO": "07.08.2023",
                "ORGANIZATION TYPE": "Government",
                "ISSUE DATE": "06.10.2023"
            }
        },
        "special_instructions": """
        MULTI-PAGE CERTIFICATES:
        - Read ALL pages to find employment periods
        - FROM = EARLIEST start date across ALL positions
        - TO = LATEST end date across ALL positions

        COMMON MISTAKES TO AVOID:
        1. Don't use organization name as ORGANIZATION TYPE
           Use: Government, Private, PSU, or Autonomous

        2. Don't take middle date when multiple positions exist
           Take EARLIEST start date and LATEST end date

        3. Don't confuse ISSUE DATE with employment dates
           ISSUE DATE is when certificate was printed/signed

        4. Don't include extra text in name
           Extract ONLY the person's name (with title if present)
        """
    },

    # =========================================================================
    # 3. AGE RELAXATION CERTIFICATE - SIGNIFICANTLY ENHANCED
    # =========================================================================
    "Age Relaxation": {
        "description": """Certificate for age relaxation in government recruitment (Performa-VII).

        These certificates are issued by Central/State Government organizations to employees
        who are eligible for age relaxation when applying for other government positions.

        Common formats:
        - Performa-VII (standard format)
        - Service Certificate for age concession
        - Certificate for claiming age relaxation by civilian central government servants
        """,
        "keywords": [
            # Primary identifiers
            "age relaxation", "relaxation certificate", "age concession",
            "performa-VII", "performa VII", "performa-7", "performa 7",
            "claiming age relaxation", "age relaxation certificate",
            # Service-related
            "central government servant", "regularly appointed employee",
            "permanent post", "substantively", "appointed against regular post",
            "service certificate", "employment certificate",
            # Official terminology
            "to whom it may concern", "to whomsoever it may concern",
            "this is to certify", "it is certified that",
            "regularly appointed", "permanent appointment",
            # Organization types
            "ministry of", "department of", "government of India",
            "central government", "state government",
            "ordnance factory", "munitions india", "zoological survey",
            "directorate of", "office of the",
            # Designation-related
            "holds substantively", "permanent post of",
            "appointed as", "designated as", "working as",
            "scientist", "assistant", "engineer", "officer",
            # Context phrases
            "applying for appointment", "recruitment", "selection",
            "upper age limit", "age limit relaxation",
            "qualifying service", "years of service"
        ],
        "fields": {
            "name": {
                "description": "Full name of the employee claiming age relaxation",
                "aliases": ["Name", "Shri", "Smt.", "Mr.", "Mrs.", "Ms.", "Dr.", "S/O", "D/O"],
                "extraction_hints": """Extract the complete name of the government servant.
                Common patterns:
                - "This is to certify that Shri [NAME]"
                - "It is certified that [TITLE] [NAME] (DOB-DD.MM.YYYY)"
                - "Shri [NAME], S/o Shri [FATHER NAME]"
                Extract person's name (not father's name). Look BEFORE "S/o", "son of"."""
            },
            "date_of_birth": {
                "description": "Date of birth of the employee",
                "aliases": ["DOB", "Date of Birth", "D.O.B", "Born on"],
                "extraction_hints": """Extract the date of birth. Often in parentheses after name: "(DOB-11.07.1983)".
                May NOT be present in all certificates - leave null if missing."""
            },
            "ORGANIZATION TYPE": {
                "description": "Type of government organization - MUST be: Government, PSU, or Autonomous",
                "aliases": ["Organization Type", "Organization", "Ministry", "Department"],
                "extraction_hints": """Classify the organization:
                - Government: Ministry of, Department of, Directorate of, Survey of India
                - PSU: Munitions India, Ordnance Factory, Govt. of India Enterprise
                - Autonomous: Research councils, autonomous bodies
                Return ONLY: Government, PSU, or Autonomous"""
            },
            "ISSUE DATE": {
                "description": "Date when certificate was issued/signed",
                "aliases": ["Date", "Dated", "Date of Issue", "Issued on", "Place and Date"],
                "extraction_hints": """Extract certificate issue date. Look for:
                - Top: "Dated-30.01.2024"
                - Bottom near signature: "Date: 31/01/2024"
                - Near place: "Place: New Delhi, Date: 31-01-2024" """
            }
        },
        "example_extraction": {
            "input": """GOVERNMENT OF INDIA
MINISTRY OF WATER RESOURCES
CENTRAL SOIL AND MATERIALS RESEARCH STATION
No. A-19011/4/2022-US(Admn)/50  Dated-30.01.2024
TO WHOMSOEVER IT MAY CONCERN
It is certified that Shri. N Janakiraman (DOB-11.07.1983), S/o Shri. K Narayana Rao
who is presently working as Scientist 'B' in Central Soil and Materials Research Station.""",
            "output": {
                "name": "Shri. N Janakiraman",
                "date_of_birth": "11.07.1983",
                "ORGANIZATION TYPE": "Government",
                "ISSUE DATE": "30.01.2024"
            }
        },
        "special_instructions": """
        CRITICAL GUIDELINES FOR AGE RELAXATION CERTIFICATES:
        1. NAME: Person's name BEFORE "S/o" or "son of". Don't include DOB in name.
        2. DOB: In parentheses "(DOB-DD.MM.YYYY)" or separate line. May be absent (null).
        3. ORGANIZATION TYPE: Ministry/Department → Government; Munitions India/Factory → PSU
        4. ISSUE DATE: Always present - top or bottom of document.
        5. Don't extract father's name, designation, or service period details.
        """
    },

    # =========================================================================
    # 4. PROFESSIONAL REGISTRATION
    # =========================================================================
    "Professional Registration": {
        "description": "Registration certificate from professional councils (Medical, Bar, etc.)",
        "keywords": [
            "registration certificate", "medical council", "license",
            "council", "WBMC", "MCI", "NMC"
        ],
        "fields": {
            "name": {
                "description": "Name of the registered professional",
                "aliases": ["Name", "Dr.", "Adv.", "Mr.", "Mrs.", "Ms."],
                "extraction_hints": "May be in format 'SURNAME, FIRSTNAME'"
            },
            "father_name": {
                "description": "Father's name",
                "aliases": ["Father's Name", "Father Name", "S/O", "Son of"],
                "extraction_hints": "Look for 'Father's Name:' or 'S/O'"
            },
            "issuing_authority": {
                "description": "Council/Board that issued the registration",
                "aliases": ["Issued by", "Authority", "Council", "Board"],
                "extraction_hints": "Usually in document header (e.g., 'West Bengal Medical Council')"
            },
            "issuing_officer": {
                "description": "Officer who signed the certificate",
                "aliases": ["Registrar", "Secretary", "Authorized Signatory"],
                "extraction_hints": "Look for signature designation"
            },
            "registration_number": {
                "description": "Registration/License number",
                "aliases": ["Registration No", "Reg. No", "License No", "Regn. No."],
                "extraction_hints": "Alphanumeric code like '74546'"
            },
            "valid_from": {
                "description": "Registration start/issue date",
                "aliases": ["Valid From", "From", "Dated", "Registered on"],
                "extraction_hints": "May appear as 'dated DD-MM-YYYY'"
            },
            "valid_upto": {
                "description": "Registration expiry date",
                "aliases": ["Valid Till", "Valid Upto", "Valid Until", "Expires on"],
                "extraction_hints": "Look for 'VALID TILL:' followed by date"
            }
        },
        "example_extraction": {
            "input": "WEST BENGAL MEDICAL COUNCIL... Registration No. 74546 dated 17-05-2016... Name: MODAK, DR. PARADARSHI... Father's Name: BISWANATH MODAK... VALID TILL: 31.12.2026... Registrar, WBMC",
            "output": {
                "name": "DR. PARADARSHI MODAK",
                "father_name": "BISWANATH MODAK",
                "issuing_authority": "West Bengal Medical Council",
                "issuing_officer": "Registrar, WBMC",
                "registration_number": "74546",
                "valid_from": "17-05-2016",
                "valid_upto": "31.12.2026"
            }
        }
    },

    # =========================================================================
    # 5. ST COMMUNITY CERTIFICATE - SIGNIFICANTLY ENHANCED
    # =========================================================================
    "ST Community": {
        "description": """Scheduled Tribe community certificate (Annexure-II format).
        Certifies that a person belongs to a Scheduled Tribe recognized under Constitution of India.
        Common formats: परिशिष्ट "व" (Annexure-II in Hindi), Form of Caste Certificate For Scheduled Tribe.
        """,
        "keywords": [
            # Primary identifiers
            "scheduled tribe", "ST certificate", "tribe certificate",
            "annexure-II", "annexure II", "annexure-2", "annexure 2",
            "परिशिष्ट", "अनुसूचित जनजाति", "जनजाति प्रमाण-पत्र",
            # Certificate types
            "certificate of scheduled tribe", "tribal certificate",
            "form of caste certificate for scheduled tribe",
            # Constitution references
            "constitution (scheduled tribes) order", "1950",
            "constitution order", "article 342",
            "scheduled tribes list", "modification order",
            # Tribe-specific terms
            "belongs to", "tribe", "tribal community",
            "recognized as scheduled tribe", "notified tribe",
            "ordinarily reside", "resident of",
            # Administrative
            "state/union territory", "district/division",
            "tehsildar", "sub divisional officer", "revenue officer",
            "district magistrate", "collector",
            # Specific tribes
            "mahadev koli", "kanaura", "mina", "bhil", "gond",
            "santhali", "meena", "oraon", "munda"
        ],
        "fields": {
            "name": {
                "description": "Full name of the person (ST community member)",
                "aliases": ["Name", "Shri", "Shrimati", "Kumari", "Smt.", "Mr.", "Mrs.", "Miss"],
                "extraction_hints": """Extract person's name BEFORE "son of" / "daughter of" / "S/O" / "D/O".
                Examples:
                - "NAIK SWARELI Son/Daughter of RAVINDRA" → "NAIK SWARELI"
                - "Sh. RANVIJAY SINGH S/o Sh. RANJEET SINGH" → "Sh. RANVIJAY SINGH"
                - "ASHOK KUMAR MEENA Son/daughter of SATYANARAYAN MEENA" → "ASHOK KUMAR MEENA" """
            },
            "fathername": {
                "description": "Father's full name",
                "aliases": ["Father's Name", "Father Name", "S/O", "son of", "daughter of", "D/O", "पिता"],
                "extraction_hints": """Extract father's name AFTER "Son/Daughter of", "S/O", "D/O".
                Examples:
                - "Son/Daughter of RAVINDRA" → "RAVINDRA"
                - "S/o Sh. RANJEET SINGH" → "Sh. RANJEET SINGH" """
            },
            "dob": {
                "description": "Date of birth",
                "aliases": ["Date of Birth", "DOB", "D.O.B", "Born on", "जन्म तिथि"],
                "extraction_hints": "DOB is NOT always present in ST certificates. Leave as null if not found."
            },
            "caste": {
                "description": "Specific tribe/caste name recognized as Scheduled Tribe",
                "aliases": ["Caste", "Tribe", "Caste/Tribe", "Caste/Tribes", "belongs to", "जाति", "जनजाति"],
                "extraction_hints": """Extract the specific tribe name from "belongs to the [TRIBE NAME] Caste/Tribe".
                Examples: "MAHADEV KOLI", "Kanaura", "MINA", "MEENA"
                Extract exact name, remove "Caste/Tribe" suffix."""
            },
            "central": {
                "description": "Whether tribe is in Central Government list (Yes/No)",
                "aliases": ["Central List", "Central Government List", "Constitution Order"],
                "extraction_hints": """Most ST certificates reference Constitution (ST) Order 1950 → "Yes".
                Return "Yes" if constitution orders mentioned, "No" if only state-level."""
            },
            "state": {
                "description": "State or Union Territory name",
                "aliases": ["State", "State/Union Territory", "State/UT", "राज्य"],
                "extraction_hints": """Extract state name. Normalize: "State of Maharashtra" → "Maharashtra"."""
            },
            "district": {
                "description": "District or division name",
                "aliases": ["District", "District/Division", "Dist.", "जिला"],
                "extraction_hints": """Extract district name. Remove "District" prefix: "District Jalgaon" → "Jalgaon"."""
            },
            "issue_date": {
                "description": "Date when certificate was issued",
                "aliases": ["Date", "Date of Issue", "Dated", "दिनांक"],
                "extraction_hints": "Usually at bottom with signature. Formats: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY."
            }
        },
        "example_extraction": {
            "input": """परिशिष्ट "व"
This to certify that Shri./Smt./Kum. NAIK SWARELI Son/Daughter of RAVINDRA in village/town-of
Jamner in District Jalgaon of the State of Maharashtra belongs to the MAHADEV KOLI Cast/Tribe
which is recognized as Scheduled Tribe under The Constitution (SCHEDULED TRIBE) ORDER 1950.
Place Jalgaon Dated - 25 JUN 2019""",
            "output": {
                "name": "NAIK SWARELI",
                "fathername": "RAVINDRA",
                "dob": None,
                "caste": "MAHADEV KOLI",
                "central": "Yes",
                "state": "Maharashtra",
                "district": "Jalgaon",
                "issue_date": "25/06/2019"
            }
        },
        "special_instructions": """
        CRITICAL GUIDELINES FOR ST COMMUNITY CERTIFICATES:
        1. NAME: Person's name BEFORE "son of" / "daughter of". Include title if present.
        2. FATHER NAME: AFTER "son of" / "daughter of" / "S/O" / "D/O".
        3. DOB: Often NOT present - leave null if missing.
        4. CASTE/TRIBE: Exact name from "belongs to the [TRIBE] Caste/Tribe". Remove suffix.
        5. CENTRAL: "Yes" if Constitution (ST) Order 1950 referenced.
        6. STATE: Normalize - remove "State of" prefix.
        7. DISTRICT: Remove "District" prefix.
        8. ISSUE DATE: Always present at bottom.
        9. Bilingual: Prioritize English. Hindi terms: जाति=caste, राज्य=state, जिला=district.
        """
    },

    # =========================================================================
    # 6. OBC COMMUNITY CERTIFICATE - FINE-TUNED VERSION
    # =========================================================================
    "OBC Community": {
        "description": "Other Backward Class community certificate - Based on actual analysis of Maharashtra, Odisha, Telangana, Rajasthan formats",
        "keywords": [
            "OBC", "other backward class", "backward class certificate",
            "form VII A", "creamy layer", "caste certificate", "form-9", "form 9",
            "annexure-b", "annexure b", "applying for appointment"
        ],
        "fields": {
            "name": {
                "description": "Full name of the person - Extract carefully from certificate body",
                "aliases": ["Name", "Shri", "Smt.", "Kumari", "Mr", "Miss", "Mrs"],
                "extraction_hints": """
                PATTERNS TO LOOK FOR:
                1. Maharashtra style: "This is to certify that Mr. Sonar Shyam Subhash Son of Mr. Sonar Subhash Popat"
                   → Extract: "Sonar Shyam Subhash" (person's name, not father's name)
                2. Odisha style: "Miss AHALYA BEHERA Daughter of Shri MADHABA BEHERA"
                   → Extract: "AHALYA BEHERA"
                3. Telangana style: "Shri JANAPATI SATNU son/daughter of JANAPATI NAGAMALLU"
                   → Extract: "JANAPATI SATNU"
                4. Rajasthan style: "Mr Shailendra kumar Son /Daughter of Mr TARACHAND"
                   → Extract: "Shailendra kumar"
                
                CRITICAL RULES:
                - Extract the FIRST name mentioned in the certificate (the person's name)
                - Include title if present (Mr, Miss, Shri, Smt, Kumari)
                - DON'T extract father's name as person's name
                - Look for "certify that [TITLE] [NAME] son/daughter of [FATHER_NAME]"
                - The name appears BEFORE "son of" / "daughter of" / "S/O" / "D/O"
                """
            },
            "fathername": {
                "description": "Father's full name - appears after son/daughter of",
                "aliases": ["Father's Name", "Father Name", "S/O", "Son of", "son/daughter of"],
                "extraction_hints": """
                PATTERNS TO LOOK FOR:
                1. "son of Mr. [FATHER NAME]" or "daughter of Shri [FATHER NAME]"
                2. "S/O [FATHER NAME]" or "D/O [FATHER NAME]"
                3. Appears AFTER the person's name in certificate
                
                EXAMPLES:
                - "Sonar Shyam Subhash Son of Mr. Sonar Subhash Popat" → Extract: "Sonar Subhash Popat"
                - "AHALYA BEHERA Daughter of Shri MADHABA BEHERA" → Extract: "MADHABA BEHERA"
                - "SATNU son/daughter of JANAPATI NAGAMALLU" → Extract: "JANAPATI NAGAMALLU"
                
                Remove prefixes like "Mr.", "Shri", "Sri" if present
                """
            },
            "issue_date": {
                "description": "Date when certificate was issued",
                "aliases": ["Date", "Date of Issue", "Issued on", "Dated"],
                "extraction_hints": """
                LOCATION PATTERNS:
                1. At bottom near signature: "Date: 20/04/2023" or "Place: Dhule Date: 20/04/2023"
                2. Top right corner: "Date :- [DATE]"
                3. Near authority signature
                4. In digitally signed section: "Date:20/04/2023"
                
                FORMAT HANDLING:
                - Accept: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY
                - Examples: "20/04/2023", "18-01-2018", "21.12.2017"
                """
            },
            "central": {
                "description": "Whether caste is in Central OBC List (Yes/No) - Based on resolution references",
                "aliases": ["Central List", "Central OBC List", "Government Resolution", "Ministry Resolution"],
                "extraction_hints": """
                CHECK FOR CENTRAL LIST INDICATORS:
                1. References to Government of India resolutions
                2. Ministry of Social Justice and Empowerment resolutions
                3. Multiple resolution numbers (indicates Central list)
                4. "Resolution No.12011/68/93-BCC", "Resolution No.12011/96/94-BCC" etc.
                5. Long list of government resolutions (Maharashtra pattern)
                
                Return "Yes" if:
                - Document mentions multiple Government of India resolutions
                - References Ministry of Social Justice and Empowerment
                - Explicitly states "Central List" or "Central Government"
                
                Return "No" if:
                - Only state-level authority mentioned
                - State-specific resolution only
                - No Government of India reference
                
                Maharashtra certificates typically have extensive resolution lists indicating Central coverage
                """
            },
            "state": {
                "description": "State name where certificate is issued",
                "aliases": ["State", "State/UT", "Maharashtra State", "Odisha State", "State of"],
                "extraction_hints": """
                EXTRACTION PATTERNS:
                1. Direct mention: "in the State of Maharashtra", "State Odisha", "State/Union Territory Telangana"
                2. From address: "Tahasildar, Basudevpur" → Odisha (if district is known)
                3. From seal/header: "GOVERNMENT OF ODISHA", "Government of Andhra Pradesh"
                4. From residence: "ordinarily reside(s) in the Bhadrak District of the Odisha State"
                
                NORMALIZE TO PROPER NAMES:
                - "Maharashtra State" → "Maharashtra"
                - "Odisha State" → "Odisha"
                - "Telangana State" → "Telangana"
                - "Andhra Pradesh" → "Andhra Pradesh"
                """
            },
            "district": {
                "description": "District name where person resides or certificate issued",
                "aliases": ["District", "Dist.", "Division", "in District", "of District"],
                "extraction_hints": """
                LOOK IN THESE LOCATIONS:
                1. Residence information: "Village/Town Dhule in District Dhule"
                2. Certificate header: "Office of the Tahasildar, Basudevpur"
                3. Explicit mention: "District Bhadrak", "District/Division JHUNJHUNU"
                4. Authority location: "District Magistrate or Deputy Collector Telangana"
                
                EXAMPLES:
                - "Village/Town Dhule in District Dhule in the State/Union Territory Maharashtra" → "Dhule"
                - "ordinarily reside(s) in the Bhadrak District" → "Bhadrak"
                - "MUNICIPALITY .Basudevpur" → "Basudevpur"
                - "JHUNJHUNU (Rajasthan)" → "JHUNJHUNU"
                """
            },
            "caste": {
                "description": "Specific caste/community name recognized as OBC",
                "aliases": ["Caste", "Community", "belongs to", "OBC Category", "Caste/Tribes"],
                "extraction_hints": """
                LOOK FOR THESE PATTERNS:
                1. "belongs to the [CASTE NAME] community which is recognized as a backward class"
                2. "which is recognized as a backward class under"
                3. Appears near Government Resolution references
                
                EXAMPLES FROM CERTIFICATES:
                1. Maharashtra: "Sonar Caste/Community which is recognized as a backward class under"
                   → Extract: "Sonar"
                2. Odisha: "belongs to the Kubera community which is recognized as a backward class"
                   → Extract: "Kubera"
                3. Telangana: "belongs to YADAVA(GOLLA) community"
                   → Extract: "YADAVA(GOLLA)"
                4. Rajasthan: "19 GURJAR (19 Gurjar) Community"
                   → Extract: "GURJAR" or "19 GURJAR"
                
                CRITICAL:
                - Extract the exact caste/community name as mentioned
                - Include variations in parentheses if present
                - Don't include words like "community", "caste" in the value
                """
            }
        },
        "example_extraction": {
            "input": """FORM - 9
[Rule No. 5 (f)]
Form of Caste Certificate for Other Backward Classes person applying for Appointment to post under
the Government of India or for the purpose of education under the Government of India.

This is to certify that Mr. Sonar Shyam Subhash Son of Mr. Sonar Subhash Popat of Village
Dhule (Municipal Corporation.), Tehsil Dhule, in District Dhule in the State of Maharashtra belongs to the
Sonar Caste/Community at Sr No. 134 which is recognized as a backward class under the

Government of India Resolution No.12011/68/93-BCC (C), dated the 10th September 1993 published
in the Gazette of India, Extraordinary, Part-I, Section-I, No.186, dated the 13th September 1993.

Mr. Sonar Shyam Subhash and/ or his family ordinarily reside(s) in Village Dhule (Municipal
Corporation.), Tehsil Dhule, in District Dhule of the Maharashtra State.

Place : Dhule
Date : 20/04/2023
(With the seal of Office)
                    Digitally Signed by
                    Trupti Bhoyate
                    Date:20/04/2023 04:26:31 PM
                    Dhule""",
            "output": {
                "name": "Mr. Sonar Shyam Subhash",
                "fathername": "Sonar Subhash Popat",
                "issue_date": "20/04/2023",
                "central": "Yes",
                "state": "Maharashtra",
                "district": "Dhule",
                "caste": "Sonar"
            }
        },
        "special_instructions": """
        MULTI-PAGE OBC CERTIFICATES:
        - Maharashtra certificates often span 3 pages with extensive resolution lists
        - Read all pages to find: name, father name, caste, district, state
        - Issue date typically on last page
        
        CREAMY LAYER DETECTION:
        - Look for phrases: "does not belong to the persons/sections (Creamy Layer)"
        - Reference to O.M. No. 36012/22/93-Estt.(SCT) dated 08.09.1993
        - Column 3 of Schedule reference
        
        COMMON FORMATS:
        1. FORM-9 / FORM - 9 (Maharashtra, Rajasthan)
        2. ANNEXURE-'B' (Odisha, Telangana)
        3. FORM OF CERTIFICATE TO BE PRODUCED BY OTHER BACKWARD CLASSES
        
        STATE-SPECIFIC PATTERNS:
        - Maharashtra: Long resolution lists, "Sonar Caste/Community at Sr No. 134"
        - Odisha: e-District system, digital signatures, "Kiosk Operator" mention
        - Telangana: "NALGONDA" format, specific district names
        - Rajasthan: "GURJAR" community common, JHUNJHUNU district
        
        CRITICAL VALIDATION:
        - Name appears BEFORE "son of" / "daughter of"
        - Father name appears AFTER "son of" / "daughter of"
        - Don't confuse person's name with father's name
        - Check for multiple resolution numbers → indicates Central list
        """
    },

    # =========================================================================
    # 7. SC COMMUNITY CERTIFICATE - SIGNIFICANTLY ENHANCED
    # =========================================================================
    "SC Community": {
        "description": """Scheduled Caste community certificate (Annexure-II format).
        Certifies that a person belongs to a Scheduled Caste recognized under Constitution of India.
        Similar to ST certificates but for Scheduled Castes. References Article 341.
        """,
        "keywords": [
            # Primary identifiers
            "scheduled caste", "SC certificate", "caste certificate",
            "annexure-II", "annexure II", "annexure-2", "annexure 2",
            "अनुसूचित जाति", "जाति प्रमाण-पत्र",
            # Certificate types
            "certificate of scheduled caste", "SC caste certificate",
            "form of caste certificate for scheduled caste",
            # Constitution references
            "constitution (scheduled castes) order", "1950",
            "article 341", "scheduled castes list",
            "modification order", "constitution order",
            # Caste-specific terms
            "belongs to", "caste", "scheduled caste community",
            "recognized as scheduled caste", "ordinarily reside",
            "resident of",
            # Administrative
            "state/union territory", "district/division",
            "tehsildar", "sub divisional officer", "revenue officer",
            "district magistrate", "collector", "executive magistrate",
            # Specific castes
            "lois", "chamar", "valmiki", "mahar", "dhobi",
            "bhangi", "mehtar", "jatav", "mochi"
        ],
        "fields": {
            "name": {
                "description": "Full name of the person (SC community member)",
                "aliases": ["Name", "Shri", "Shrimati", "Kumari", "Smt.", "Kum.", "Mr.", "Mrs.", "Miss", "Ms."],
                "extraction_hints": """Extract person's name BEFORE "son of" / "daughter of" / "S/O" / "D/O".
                Examples:
                - "MISS. HEISNAM-LAMJINGLEMBI CHANU D/O HEISNAM NILAKANT SINGH" → "MISS. HEISNAM-LAMJINGLEMBI CHANU"
                - "Deepak Kumar Satyaredhi son/daughter of Jageshwar Lal" → "Deepak Kumar Satyaredhi"
                May be in Hindi: extract from "यह प्रमाणित किया जाता है कि [NAME]"."""
            },
            "fathername": {
                "description": "Father's full name",
                "aliases": ["Father's Name", "Father Name", "S/O", "son of", "daughter of", "D/O", "W/O", "पिता का नाम", "सुपुत्र"],
                "extraction_hints": """Extract father's name AFTER "son of" / "daughter of" / "S/O" / "D/O".
                Examples:
                - "D/O HEISNAM NILAKANT SINGH" → "HEISNAM NILAKANT SINGH"
                - "son/daughter of Jageshwar Lal" → "Jageshwar Lal"
                In Hindi: "सुपुत्र/सुपुत्री [FATHER NAME]"."""
            },
            "issue_date": {
                "description": "Date when certificate was issued",
                "aliases": ["Date", "Date of Issue", "Dated", "Issued on", "दिनांक"],
                "extraction_hints": """Extract certificate issue date. Look at bottom near signature.
                Formats: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY. In Hindi: "दिनांक: DD/MM/YYYY"."""
            },
            "central": {
                "description": "Whether caste is in Central Government list (Yes/No)",
                "aliases": ["Central List", "Central Government List", "Constitution Order", "Article 341"],
                "extraction_hints": """Most SC certificates reference Constitution (SC) Order 1950 → "Yes".
                Return "Yes" if constitution orders mentioned, "No" if only state-level."""
            },
            "state": {
                "description": "State or Union Territory name",
                "aliases": ["State", "State/Union Territory", "State/UT", "राज्य"],
                "extraction_hints": """Extract state name. Normalize: "State of Manipur" → "Manipur".
                Expand abbreviations: "U.P." → "Uttar Pradesh"."""
            },
            "district": {
                "description": "District or division name",
                "aliases": ["District", "District/Division", "Dist.", "जिला"],
                "extraction_hints": """Extract district name. Remove "District" prefix.
                Examples: "BISHNUPUR District" → "BISHNUPUR", "जिला झुन्झुनू" → "Jhunjhunu"."""
            },
            "caste": {
                "description": "Specific caste name recognized as Scheduled Caste",
                "aliases": ["Caste", "Caste/Tribe", "belongs to", "जाति"],
                "extraction_hints": """Extract SC caste name from "belongs to [CASTE] Schedule Caste".
                Examples: "LOIS Schedule Caste" → "LOIS", "Jatav (SC)" → "Jatav"
                Remove "Schedule Caste", "SC", "Caste" suffix.
                Common castes: Lois, Chamar, Jatav, Valmiki, Mahar, Dhobi."""
            }
        },
        "example_extraction": {
            "input": """GOVERNMENT OF MANIPUR
SCHEDULED CASTE CERTIFICATE
This is to certify that MISS. HEISNAM-LAMJINGLEMBI CHANU D/O HEISNAM NILAKANT SINGH,
in BISHNUPUR District of Manipur State belongs to LOIS Schedule Caste which is
recognized as schedule Caste under The Constitution (Scheduled Castes) order, 1950.
Place: MOIRANG Date: 13-06-2018""",
            "output": {
                "name": "MISS. HEISNAM-LAMJINGLEMBI CHANU",
                "fathername": "HEISNAM NILAKANT SINGH",
                "issue_date": "13-06-2018",
                "central": "Yes",
                "state": "Manipur",
                "district": "BISHNUPUR",
                "caste": "LOIS"
            }
        },
        "special_instructions": """
        CRITICAL GUIDELINES FOR SC COMMUNITY CERTIFICATES:
        1. NAME: Person's name BEFORE "son of" / "daughter of". Include title if present.
        2. FATHER NAME: AFTER "son of" / "daughter of" / "S/O" / "D/O".
        3. ISSUE DATE: Always present at bottom. Formats: DD/MM/YYYY, DD-MM-YYYY.
        4. CASTE: Exact name from "belongs to [CASTE] Schedule Caste". Remove suffix.
        5. CENTRAL: "Yes" if Constitution (SC) Order 1950 referenced.
        6. STATE: Normalize - remove "State of" prefix. Expand "U.P." → "Uttar Pradesh".
        7. DISTRICT: Remove "District" prefix.
        8. Bilingual: Prioritize English. Hindi: अनुसूचित जाति=SC, राज्य=state, जिला=district.
        9. Don't confuse person's name with father's name.
        """
    },

    # =========================================================================
    # 8. EDUCATION CERTIFICATE
    # =========================================================================
    "Education Certificate": {
        "description": "University degree certificate or marksheet",
        "keywords": [
            "degree certificate", "university", "bachelor", "master",
            "diploma", "graduation", "marks"
        ],
        "fields": {
            "CANDIDATE_NAME": {
                "description": "Student's name",
                "aliases": ["Name", "Candidate Name", "Student Name"],
                "extraction_hints": "Name of the student"
            },
            "UNIVERSITY_NAME": {
                "description": "University name",
                "aliases": ["University", "Institute"],
                "extraction_hints": "Name of issuing university"
            },
            "DEGREE_NAME": {
                "description": "Degree awarded",
                "aliases": ["Degree", "Programme", "Course"],
                "extraction_hints": "B.Tech, M.Sc, etc."
            },
            "DEGREE_DATE": {
                "description": "Degree award date",
                "aliases": ["Date of Award", "Convocation Date"],
                "extraction_hints": "Date degree was awarded"
            },
            "MARKSHEET_DATE": {
                "description": "Marksheet issue date",
                "aliases": ["Issue Date", "Date"],
                "extraction_hints": "Date marksheet was issued"
            }
        },
        "example_extraction": {
            "input": "B.Tech in Computer Science... IIT Delhi... Awarded on 15/08/2020",
            "output": {
                "CANDIDATE_NAME": None,
                "UNIVERSITY_NAME": "IIT Delhi",
                "DEGREE_NAME": "B.Tech in Computer Science",
                "DEGREE_DATE": "15/08/2020",
                "MARKSHEET_DATE": None
            }
        }
    },

    # =========================================================================
    # 9. NAME CHANGE CERTIFICATE
    # =========================================================================
    "Name Change Certificate": {
        "description": "Gazette notification or affidavit for name change",
        "keywords": [
            "name change", "gazette", "affidavit", "formerly known as",
            "changed name", "new name"
        ],
        "fields": {
            "New Name": {
                "description": "New name after change",
                "aliases": ["New Name", "Changed to", "Now known as"],
                "extraction_hints": "The new name"
            },
            "Document Type": {
                "description": "Type of document",
                "aliases": ["Type", "Gazette", "Affidavit"],
                "extraction_hints": "Gazette Notification or Affidavit"
            },
            "Date of Publication": {
                "description": "Publication date",
                "aliases": ["Date", "Published on"],
                "extraction_hints": "Date of gazette publication"
            },
            "Old Name": {
                "description": "Previous name",
                "aliases": ["Old Name", "Formerly known as", "Previous Name"],
                "extraction_hints": "The old/former name"
            }
        },
        "example_extraction": {
            "input": "Changed from RAJESH KUMAR to RAJESH KUMAR SHARMA... Published on 15/03/2023",
            "output": {
                "New Name": "RAJESH KUMAR SHARMA",
                "Document Type": "Gazette Notification",
                "Date of Publication": "15/03/2023",
                "Old Name": "RAJESH KUMAR"
            }
        }
    },

    # =========================================================================
    # 10. PHOTO ID
    # =========================================================================
    "Photo ID": {
        "description": "Photo identity card - Aadhaar, PAN, Voter ID, etc.",
        "keywords": [
            "photo identity", "aadhaar", "PAN", "voter ID", "identity card",
            "EPIC", "passport"
        ],
        "fields": {
            "Name": {
                "description": "Name on ID",
                "aliases": ["Name"],
                "extraction_hints": "Person's name"
            },
            "Document Type": {
                "description": "Type of ID",
                "aliases": ["Type", "Document"],
                "extraction_hints": "Aadhaar, PAN, Voter ID, etc."
            },
            "Date of Birth": {
                "description": "Date of birth",
                "aliases": ["DOB", "Date of Birth"],
                "extraction_hints": "DOB on the ID"
            },
            "Document Number": {
                "description": "ID number",
                "aliases": ["Number", "ID Number"],
                "extraction_hints": "Unique ID number"
            },
            "Valid Till": {
                "description": "Validity date",
                "aliases": ["Valid Till", "Expiry"],
                "extraction_hints": "Expiry date if applicable"
            }
        },
        "example_extraction": {
            "input": "Aadhaar Card... Name: RAJESH SHARMA... Number: 1234 5678 9012",
            "output": {
                "Name": "RAJESH SHARMA",
                "Document Type": "Aadhaar Card",
                "Date of Birth": None,
                "Document Number": "1234 5678 9012",
                "Valid Till": None
            }
        }
    },

    # =========================================================================
    # 11. WRITING EXTREMITY - SIGNIFICANTLY ENHANCED (7 PDFs analyzed)
    # =========================================================================
    "Writing Extremity": {
        "description": """Medical certificate confirming physical limitation affecting writing ability.

        BASED ON 7 ACTUAL CERTIFICATES ANALYZED:
        - Formats: Appendix-I, Appendix-IV, Appendix-V, Annexure-1, नमूना क्रमांक-११
        - Quality: 70% handwritten (poor OCR), 30% typed (clear)
        - Languages: Hindi/English bilingual mixing common
        - Purpose: Certifies candidate has physical disability affecting writing in exams
        """,
        "keywords": [
            # Primary identifiers
            "writing extremity", "writing capability", "writing capabilities",
            "physical limitation in an examinee to write",
            "certificate regarding physical limitation",
            "examinee to write", "hampers writing", "hampers his/her writing",
            # Appendix/Format variations
            "appendix", "appendix-I", "appendix-IV", "appendix-V",
            "annexure", "annexure-1", "annexure-I",
            "नमूना", "नमूना क्रमांक", "नमूना क्रमांक-११",
            # Key certification phrases
            "physical limitation which hampers",
            "hampers his/her writing capabilities owing to his/her disability",
            "owing to his/her disability",
            "benchmark disability",
            "has physical limitation which hampers",
            # Disability-related
            "locomotor disability", "orthopedically challenged",
            "autism spectrum disorder", "physically challenged",
            "person with disability",
            # Medical certification
            "medical board", "medical officer", "civil surgeon",
            "chief medical officer", "medical superintendent",
            "dy. medical superintendent", "medical college",
            # Scribe/assistance related
            "use of scribe", "scribe assistance", "own scribe",
            "letter of undertaking", "using own scribe",
            # Hindi/bilingual
            "परीक्षा", "परीक्षार्थी", "शारीरिक", "विकलांगता",
            "प्रमाण पत्र", "अक्षमता", "लिखने",
            # Specific from actual PDFs
            "candidate with disability", "person with benchmark disability",
            "nature and percentage of disability",
            "specialist of the relevant stream"
        ],
        "fields": {
            "Name": {
                "description": "Full name of candidate with writing disability",
                "aliases": [
                    "Name", "Mr.", "Mrs.", "Ms.", "Mohd", "Shri", "Smt.",
                    "Mohd Sawan", "Chunijlal", "Yashodha Shimsh Yadu",
                    "J. ARAVIND SRINIVAS", "Priti Lal Meena", "Kaushik Ghosh",
                    "P. Kunaluesth"
                ],
                "extraction_hints": """Extract complete name of the candidate.
                Pattern: "examined Mr/Ms/Mrs [NAME]" or "certify that [NAME]"
                Name appears BEFORE "S/O" or "D/O" (father's name comes after).
                70% handwritten (OCR errors expected), 30% typed (clear).
                Examples: "Mohd Sawan", "J. ARAVIND SRINIVAS", "Kaushik Ghosh", "Priti Lal Meena"
                Don't extract father's name or disability info."""
            },
            "Issuing Place": {
                "description": "City/District where certificate was issued",
                "aliases": [
                    "Place", "Location", "District", "City",
                    "Jalgaon", "Chennai", "Burdwan", "Sawai Madhopur",
                    "Agra", "Dumdum", "Eluru"
                ],
                "extraction_hints": """Extract issuing location.
                Priority 1: "Place:" field at bottom of certificate.
                Priority 2: Hospital/medical college city name.
                Priority 3: Candidate residence location.
                Examples: "Jalgaon", "Chennai", "Burdwan", "Sawai Madhopur", "Eluru"."""
            },
            "Issuing Authority": {
                "description": "Medical authority/officer who issued the certificate",
                "aliases": [
                    "Authority", "Chief Medical Officer", "Medical Superintendent",
                    "Civil Surgeon", "Dy. Medical Superintendent"
                ],
                "extraction_hints": """Extract full designation + institution of issuing authority.
                Common: Chief Medical Officer/Civil Surgeon, Medical Superintendent.
                Include doctor name if present: "Dr. Tapas Ghosh, Medical Superintendent".
                Include institution: "Medical Superintendent, Burdwan Medical College"."""
            },
            "Date of Issue": {
                "description": "Date when certificate was issued",
                "aliases": ["Date", "Dated", "Date of Issue", "Issued on"],
                "extraction_hints": """Extract certificate issue date. Multiple formats:
                DD/MM/YY: "11/3/19", "5/3/23". DD/MM/YYYY: "25/09/2024".
                DD-MM-YYYY: "06-09-2021". Two-digit years assume 20XX.
                Usually at bottom near "Place:" field."""
            },
            "Document Number": {
                "description": "Certificate/Disability number (OPTIONAL - not always present)",
                "aliases": ["Certificate No", "Disability Certificate No", "D.No", "No.", "Document Number"],
                "extraction_hints": """Extract certificate number if present. OPTIONAL field.
                Examples: "Certificate No. 908", "D.No. 478/MA/19".
                Many certificates DON'T have a number - leave null if not found."""
            }
        },
        "example_extraction": {
            "input": """Annexure-I
Certificate regarding physical limitation in an examinee to write
This is to certify that, I have examined Mr/Ms/Mrs J. ARAVIND SRINIVAS
a person with Autism Spectrum Disorder with 60%, S/o/D/o S. Jayashankar
a resident of Chennai, Tamil Nadu and to state that he/she has physical
limitation which hampers his/her writing capabilities.
Dr. C.JAYAKRISHNAVENI, MD. (PSY), Associate Professor
Govt. Kilpauk Medical College and Hospital, Chennai
Place: CHENNAI Date: 25/09/2024""",
            "output": {
                "Name": "J. ARAVIND SRINIVAS",
                "Issuing Place": "Chennai",
                "Issuing Authority": "Dr. C. Jayakrishnaveni, MD (PSY), Associate Professor, Govt. Kilpauk Medical College and Hospital",
                "Date of Issue": "25/09/2024",
                "Document Number": None
            }
        },
        "special_instructions": """
        CRITICAL GUIDELINES FOR WRITING EXTREMITY CERTIFICATES (7 PDFs analyzed):

        1. DOCUMENT RECOGNITION:
           - "certificate regarding physical limitation in an examinee to write"
           - Headers: Appendix-I, IV, V, Annexure-1, नमूना क्रमांक
           - Key phrase: "physical limitation which hampers his/her writing capabilities"

        2. QUALITY: 70% handwritten (poor OCR), 30% typed. Accept OCR variations.

        3. NAME: BEFORE "S/O" or "D/O". After "examined Mr/Ms/Mrs [NAME]".
           Don't extract father's name or "candidate with disability".

        4. PLACE: Priority: Place field > Hospital city > Residence location.

        5. AUTHORITY: Full designation + institution. Include doctor name if present.

        6. DATE: Formats DD/MM/YY, DD/MM/YYYY, DD-MM-YYYY. Two-digit years = 20XX.

        7. DOCUMENT NUMBER: OPTIONAL. Many certificates don't have one. Null is OK.

        8. IGNORE: Disability type/percentage, scribe undertaking sections.
        """
    },

    # =========================================================================
    # 12. DISABILITY CERTIFICATE - FINE-TUNED VERSION
    # =========================================================================
    "Disability Certificate": {
        "description": "Official disability certificate from medical board - Based on analysis of UDID cards, Medical Board certificates, Government certificates",
        "keywords": [
            "disability certificate", "physically", "handicapped", "PWD",
            "divyang", "benchmark disability", "unique disability", "UDID",
            "locomotor disability", "visual impairment", "medical board",
            "persons with disabilities", "annexure", "standard format"
        ],
        "fields": {
            "name": {
                "description": "Full name of the person with disability",
                "aliases": ["Name", "Shri", "Smt.", "Ms.", "Mr.", "Kumari", "Miss"],
                "extraction_hints": """
                PATTERNS TO LOOK FOR:
                1. UDID Card: "नाम / Name" field followed by name in Hindi and English
                   Example: "रिषिका सैनी / Rishika saini"
                2. Medical Board Certificate: "This is to certify that Shri/Smt/Kum [NAME]"
                   Example: "Shri/Smt/Kum Niraj Kumar"
                3. Government Certificate: "certified that Shri [NAME]"
                   Example: "Shri Manthini Rajagopala Naidu"
                
                EXTRACT RULES:
                - Include titles if present (Shri, Smt, Miss, Mr)
                - Handle bilingual names (Hindi/English) - extract English name
                - Format: "Rishika saini", "Niraj Kumar", "Puja Kumari"
                """
            },
            "certificate_number": {
                "description": "Certificate number or UDID number",
                "aliases": ["Certificate No", "Cert. No", "No.", "UD ID", "UDID", "Unique Disability ID"],
                "extraction_hints": """
                NUMBER FORMATS:
                1. UDID Card: Long alphanumeric like "HR2210620030005442", "MP2731619980204857"
                2. State ID: "STATE ID: 303947499"
                3. Medical Certificate: "Certificate No.334", "JH1010620020115249"
                4. Registration: "Registration No. 2010/00000/2311/0416279"
                
                EXTRACT:
                - Full UDID number if present
                - Certificate number from medical board
                - State ID if UDID not available
                """
            },
            "Certificate Type": {
                "description": "Type of disability certificate - Permanent or Temporary",
                "aliases": ["Type", "Permanent", "Temporary", "Category"],
                "extraction_hints": """
                DETERMINATION LOGIC:
                1. Permanent if:
                   - Says "Permanent" or "Valid upto: Permanent"
                   - UDID card present (always permanent)
                   - No reassessment mentioned
                   - "This condition is progressive / Non progressive / Likely to improve / not liked to improve"
                   
                2. Temporary if:
                   - Mentions reassessment period
                   - "valid for X years"
                   - "Reassessment is recommended after"
                   - Has expiry date
                
                EXAMPLES:
                - "Valid upto: Permanent" → "Permanent"
                - "valid for 7 years" → "Temporary"
                - "Reassessment is not recommended" → "Permanent"
                """
            },
            "ISSUING AUTHORITY": {
                "description": "Authority/Officer who issued the certificate",
                "aliases": ["Issuing Authority", "Authority", "CMO", "Medical Officer", "Civil Surgeon", "Issued by"],
                "extraction_hints": """
                LOOK FOR:
                1. Title near signature: "Civil Surgeon", "Chief Medical Officer", "Medical Board Chairman"
                2. Full designation: "Civil Surgeon Cum Chief Medical Officer"
                3. UDID Card: "Card Issuing Authority" section
                4. Authority seal/stamp text
                
                EXAMPLES:
                - "Civil Surgeon Cum Chief Medical Officer"
                - "Chief Medical Officer"
                - "Civil Surgeon, Charki Dadri, Haryana"
                - "Dr.K.Seetharama Raju, MD Dermatology, Chairman, Medical Board"
                
                EXTRACT:
                - Designation/Title (not person's name)
                - Full authority title if present
                """
            },
            "Location": {
                "description": "Place/District/City where certificate was issued",
                "aliases": ["Location", "Place", "District", "City", "Taluka"],
                "extraction_hints": """
                LOCATION SOURCES:
                1. Explicit field: "Place: Bokaro", "Location: Vizianagaram"
                2. Authority address: "Civil Surgeon, Charki Dadri, Haryana"
                3. UDID Card: "Card Issuing Authority: Civil Surgeon, Bhopal, Madhya Pradesh"
                4. Header: "GOVERNMENT OF ODISHA, Office of the Tahasildar, Basudevpur"
                5. Signature section: "Place: Dhule"
                
                EXTRACT:
                - Primary district/city name
                - Examples: "Bokaro", "Vizianagaram", "Charki Dadri", "Bhopal"
                """
            },
            "Medical Board": {
                "description": "Medical board or hospital name that assessed disability",
                "aliases": ["Medical Board", "Hospital", "Medical College", "Health Center", "Medical Institution"],
                "extraction_hints": """
                LOOK FOR:
                1. Explicit mention: "Medical Board: District Hospital, Vizianagaram"
                2. Certificate header: "Civil Surgeon Cum C.M.O. (Bokaro)"
                3. Multiple doctors' signatures indicating board
                4. Hospital name in address
                
                EXAMPLES:
                - "Medical Board: District Hospital, Vizianagaram"
                - "Medical Board- Bokaro"
                - "Civil Surgeon Cum Chief Medical Officer, Bokaro, Jharkhand"
                
                If no specific board mentioned, extract issuing authority location
                """
            },
            "ISSUE DATE": {
                "description": "Date when certificate was issued",
                "aliases": ["Date", "Date of Issue", "Issued on", "Dated", "Date of Issue"],
                "extraction_hints": """
                DATE LOCATIONS:
                1. Near certificate number: "Certificate No.: JH1010620020115249 Date: 21/12/2017"
                2. Signature section: "Date: 21/12/2017"
                3. UDID Card: "Date of Issue" field: "27/08/2020"
                4. Bottom of certificate: "Dated: 21/12/2017"
                
                FORMAT HANDLING:
                - Accept: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY
                - Examples: "21/12/2017", "27-08-2020", "05.10.2019"
                """
            },
            "DISABILITY TYPE": {
                "description": "Specific type/nature of disability",
                "aliases": ["Disability Type", "Type of Disability", "Nature", "Diagnosis", "Disability", "Category"],
                "extraction_hints": """
                COMMON DISABILITY TYPES:
                1. Locomotor Disability:
                   - "Locomotor Disability"
                   - "Non functional right forearm and hand"
                   - "Physical Disability"
                   - "Orthopedic disability"
                   
                2. Visual Impairment:
                   - "Low Vision"
                   - "Blindness"
                   - "Visual Disability"
                   
                3. Hearing Impairment:
                   - "Hearing Impairment"
                   - "Deaf"
                   - "Speech & Hearing Disable"
                   
                4. Mental/Intellectual:
                   - "Mental Illness (Moderate)"
                   - "Intellectual Disability"
                   - "Autism"
                   
                5. Multiple:
                   - "Thalassemia"
                   - "Multiple Disabilities"
                
                EXTRACTION RULES:
                - Look for (A), (B) sections in medical certificates
                - Check "Disability Type" field in UDID cards
                - Extract full diagnosis if detailed
                - Format: "Locomotor Disability", "Low Vision", "Mental Illness (Moderate)"
                """
            },
            "Percentage of Disability": {
                "description": "Disability percentage (with % symbol)",
                "aliases": ["Percentage", "% of Disability", "Extent", "percent", "% Disability"],
                "extraction_hints": """
                PERCENTAGE FORMATS:
                1. Explicit: "50% (Fifty Percent)", "40% (Forty Percent)"
                2. In diagnosis: "has 56% Fifty Six percent permanent Disability"
                3. UDID Card: "% of Disability" field: "50% (Fifty Percent)"
                4. Text form: "Fifty Six percent" → convert to "56%"
                
                EXTRACTION RULES:
                - Always include % symbol
                - If text form given, extract number and add %
                - Examples: "50%", "56%", "40%", "75%"
                - Look for patterns: "X% (Text Percent)", "X% permanent", "has X%"
                """
            },
            "Reassessment Period/Valid Upto": {
                "description": "Reassessment requirement or validity period",
                "aliases": ["Reassessment", "Valid for", "Valid Upto", "Period", "Validity", "Valid till"],
                "extraction_hints": """
                DETERMINATION LOGIC:
                1. PERMANENT (no reassessment):
                   - "Permanent"
                   - "Valid upto: Permanent"
                   - "Reassessment is not recommended"
                   - "This condition is progressive / Non progressive"
                   
                2. TEMPORARY (with period):
                   - "valid for 7 years"
                   - "valid for 5 years"
                   - "Reassessment is recommended after 3 years"
                   - Has specific date: "23/04/2029"
                   
                3. DATE FORMAT:
                   - UDID: "Valid upto: 23/04/2029"
                   - Certificate: "Reassessment after 5 years"
                
                EXAMPLES:
                - "Permanent" → "Permanent"
                - "valid for 7 years" → "7 years"
                - "23/04/2029" → "23/04/2029"
                - "Reassessment not recommended" → "Permanent"
                - "Reassessment after 5 years" → "5 years"
                """
            }
        },
        "example_extraction": {
            "input": """UNIQUE DISABILITY ID
Government of India
नाम / Name
रिषिका सैनी
Rishika saini
UD ID
HR2210620030005442
Disability Type
Locomotor Disability
Year of Birth    % of Disability
2003             50% (Fifty Percent)
Date of Issue    Valid upto
27/08/2020       Permanent
Card Issuing Authority
Civil Surgeon, Charki Dadri, Haryana""",
            "output": {
                "name": "Rishika saini",
                "certificate_number": "HR2210620030005442",
                "Certificate Type": "Permanent",
                "ISSUING AUTHORITY": "Civil Surgeon",
                "Location": "Charki Dadri",
                "Medical Board": "Civil Surgeon, Charki Dadri, Haryana",
                "ISSUE DATE": "27/08/2020",
                "DISABILITY TYPE": "Locomotor Disability",
                "Percentage of Disability": "50%",
                "Reassessment Period/Valid Upto": "Permanent"
            }
        },
        "special_instructions": """
        DOCUMENT TYPE VARIATIONS:
        1. UDID Card (Front & Back):
           - Compact format with Hindi/English bilingual text
           - Key fields: UDID number, name, disability type, percentage, validity
           - Always has QR code and Aadhaar reference
           
        2. Medical Board Certificate:
           - Formal multi-page document
           - Detailed diagnosis and medical examination
           - Multiple doctor signatures
           - May have "Annexure-B" or "Standard Format" header
           
        3. Government Certificate:
           - Official letterhead with state emblem
           - Department seal and signature
           - Detailed disability assessment
           
        BILINGUAL HANDLING:
        - UDID cards have Hindi names above English names
        - Extract English name when both are present
        - Example: "रिषिका सैनी / Rishika saini" → Extract "Rishika saini"
        
        CRITICAL EXTRACTION RULES:
        1. Name: Extract from "certify that" phrase or name field
        2. Certificate Number: UDID takes priority over other numbers
        3. Disability Type: Look in diagnosis section or disability type field
        4. Percentage: Always include % symbol
        5. Validity: Check for "Permanent" vs years/date
        
        COMMON DISABILITY TYPES TO RECOGNIZE:
        - Locomotor Disability (most common)
        - Low Vision / Visual Impairment
        - Hearing Impairment / Speech & Hearing
        - Mental Illness (Moderate)
        - Thalassemia
        - Multiple Disabilities
        
        STATE-SPECIFIC FORMATS:
        - Haryana: UDID cards with "HR" prefix
        - Madhya Pradesh: UDID with "MP" prefix
        - Jharkhand: Medical board format with detailed diagnosis
        - Andhra Pradesh: Government letterhead format
        """
    },

    # =========================================================================
    # 13. MATRICULATION CERTIFICATE
    # =========================================================================
    "Matriculation Certificate": {
        "description": "10th/Secondary School Certificate",
        "keywords": [
            "matriculation", "10th", "secondary", "SSC", "CBSE",
            "high school"
        ],
        "fields": {
            "name": {
                "description": "Student's name",
                "aliases": ["Name", "Student Name"],
                "extraction_hints": "Student's full name"
            },
            "certificate_number": {
                "description": "Certificate number",
                "aliases": ["Certificate No", "No."],
                "extraction_hints": "Certificate identifier"
            },
            "Certificate Type": {
                "description": "Type of certificate",
                "aliases": ["Type", "Board"],
                "extraction_hints": "SSC, Matriculation, CBSE, etc."
            },
            "ISSUING AUTHORITY": {
                "description": "Board name",
                "aliases": ["Board", "Authority"],
                "extraction_hints": "CBSE, State Board, etc."
            },
            "DATE OF BIRTH": {
                "description": "Date of birth",
                "aliases": ["Date of Birth", "DOB"],
                "extraction_hints": "Student's DOB"
            },
            "ROLL NUMBER/REGISTRATION NUMBER": {
                "description": "Roll/Registration number",
                "aliases": ["Roll No", "Registration No"],
                "extraction_hints": "Exam roll number"
            },
            "School Name": {
                "description": "School name",
                "aliases": ["School", "Institution"],
                "extraction_hints": "Name of school"
            },
            "MONTH/YEAR": {
                "description": "Examination month/year",
                "aliases": ["Month/Year", "Examination"],
                "extraction_hints": "e.g., March 2020"
            }
        },
        "example_extraction": {
            "input": "CBSE Board... Roll No: 1234567... RAJESH KUMAR... DOB: 15/05/2005... March 2020",
            "output": {
                "name": "RAJESH KUMAR",
                "certificate_number": None,
                "Certificate Type": "Secondary",
                "ISSUING AUTHORITY": "CBSE",
                "DATE OF BIRTH": "15/05/2005",
                "ROLL NUMBER/REGISTRATION NUMBER": "1234567",
                "School Name": None,
                "MONTH/YEAR": "March 2020"
            }
        }
    },

    # =========================================================================
    # 14. EWS COMMUNITY CERTIFICATE
    # =========================================================================
    "EWS Community": {
        "description": "Economically Weaker Section certificate",
        "keywords": [
            "EWS", "economically weaker", "income certificate",
            "below Rs.8 Lakh"
        ],
        "fields": {
            "name": {
                "description": "Full name",
                "aliases": ["Name", "Shri", "Smt."],
                "extraction_hints": "Person's name"
            },
            "fathername": {
                "description": "Father's name",
                "aliases": ["Father's Name", "S/O"],
                "extraction_hints": "Father's name"
            },
            "caste": {
                "description": "Caste/Category",
                "aliases": ["Caste", "Category"],
                "extraction_hints": "General category"
            },
            "central": {
                "description": "For Central Govt (Yes/No)",
                "aliases": ["Central"],
                "extraction_hints": "Central govt applicability"
            },
            "state": {
                "description": "State name",
                "aliases": ["State"],
                "extraction_hints": "State"
            },
            "district": {
                "description": "District name",
                "aliases": ["District"],
                "extraction_hints": "District"
            },
            "issue_date": {
                "description": "Issue date",
                "aliases": ["Date", "Issued on"],
                "extraction_hints": "Date of issue"
            }
        },
        "example_extraction": {
            "input": "EWS Certificate... RAJESH SHARMA son of RAM SHARMA... General... Income below 8 Lakh... District: Delhi... Date: 10/05/2023",
            "output": {
                "name": "RAJESH SHARMA",
                "fathername": "RAM SHARMA",
                "caste": "General",
                "central": "Yes",
                "state": "Delhi",
                "district": "Delhi",
                "issue_date": "10/05/2023"
            }
        }
    }
}


# =============================================================================
# IMPROVED PROMPT GENERATION - PREVENTS INSTRUCTION COPYING
# =============================================================================

def generate_document_specific_prompt(doc_type, ocr_text, context=None):
    """
    Generate document-specific prompt with FIXED structure to prevent LLM
    from copying instructions.
    
    Args:
        doc_type: The classified document type
        ocr_text: The OCR-extracted text
        context: Additional context (e.g., for Name Change: {"new_name": "..."})
    
    Returns:
        Formatted prompt that prevents instruction copying
    """
    # Special handling for Name Change with context
    if doc_type == "Name Change Certificate" and context and "new_name" in context:
        return generate_name_change_prompt_with_context(ocr_text, context["new_name"])
    
    # Special handling for Professional Registration (table format)
    if doc_type == "Professional Registration":
        return generate_professional_registration_prompt(ocr_text)

    # Special handling for Experience Certificate (multi-page, multiple positions)
    if doc_type == "Experience Certificate":
        return generate_experience_certificate_prompt(ocr_text)
    
    # Special handling for Age Relaxation (enhanced)
    if doc_type == "Age Relaxation":
        return generate_age_relaxation_prompt(ocr_text)

    # Special handling for ST Community (enhanced)
    if doc_type == "ST Community":
        return generate_st_community_prompt(ocr_text)

    # Special handling for SC Community (enhanced)
    if doc_type == "SC Community":
        return generate_sc_community_prompt(ocr_text)

    # Special handling for Writing Extremity (enhanced)
    if doc_type == "Writing Extremity":
        return generate_writing_extremity_prompt(ocr_text)

    # Special handling for OBC Community (complex, multi-page)
    if doc_type == "OBC Community":
        return generate_obc_community_prompt(ocr_text)
    
    # Special handling for Disability Certificate (UDID cards, medical boards)
    if doc_type == "Disability Certificate":
        return generate_disability_certificate_prompt(ocr_text)

    # Community Certificate subfolder types
    if doc_type == "Community Certificate - EWS":
        return generate_community_ews_prompt(ocr_text)
    if doc_type == "Community Certificate - OBC":
        return generate_community_obc_prompt(ocr_text)
    if doc_type == "Community Certificate - SC":
        return generate_community_sc_prompt(ocr_text)
    if doc_type == "Community Certificate - ST":
        return generate_community_st_prompt(ocr_text)

    if doc_type not in ENHANCED_DOCUMENT_TYPES:
        return generate_generic_prompt(ocr_text)

    doc_info = ENHANCED_DOCUMENT_TYPES[doc_type]
    expected_fields = list(doc_info["fields"].keys())

    # Build clean JSON template (NO instructions inside)
    # CRITICAL: Return fields DIRECTLY, not wrapped in "fields" or "document_type"
    json_template = {}
    for field in expected_fields:
        json_template[field] = None

    # Build SEPARATE extraction guide (outside JSON)
    extraction_guide = "\n=== FIELD EXTRACTION GUIDE ===\n"
    for field_name, field_info in doc_info["fields"].items():
        aliases_str = ", ".join(field_info["aliases"][:4])
        extraction_guide += f"• {field_name}: Look for {aliases_str}\n"

    # Get example if available
    example_section = ""
    if "example_extraction" in doc_info:
        example = doc_info["example_extraction"]["output"]
        example_section = f"""
=== EXAMPLE OF CORRECT OUTPUT ===
{json.dumps(example, indent=2)}
"""

    # Build the complete prompt with CLEAR SEPARATION
    prompt = f"""You are extracting structured data from a {doc_type.upper()}.

=== JSON STRUCTURE TO RETURN ===
{json.dumps(json_template, indent=2)}

{extraction_guide}

=== CRITICAL RULES ===
1. Return ONLY the actual extracted values in the JSON
2. DO NOT return field descriptions or instructions
3. DO NOT return text like "Look for", "extract", or any guidance text
4. If a field is not found in the document, set it to null
5. Keep dates in their original format from the document
6. Return ONLY valid JSON with NO markdown formatting

{example_section}

=== WRONG EXAMPLES (DO NOT DO THIS) ===
{{"name": "Look for Name field"}}  ← WRONG
{{"father_name": "extract father's name"}}  ← WRONG
{{"name": "Name of the person"}}  ← WRONG

=== CORRECT EXAMPLES ===
{{"name": "DR. PARADARSHI MODAK"}}  ← CORRECT
{{"father_name": "BISWANATH MODAK"}}  ← CORRECT

=== OCR TEXT TO EXTRACT FROM ===
{ocr_text}

Return ONLY the JSON object with extracted values:"""

    return prompt


def generate_professional_registration_prompt(ocr_text):
    """
    FIXED: Professional Registration prompt without confusing bracket placeholders.
    Works better with smaller LLMs like qwen2:1.5b
    """
    
    prompt = f"""You are extracting data from a PROFESSIONAL REGISTRATION CERTIFICATE.

=== YOUR TASK ===
Extract 7 specific fields from the OCR text below and return ONLY a JSON object with ACTUAL VALUES.

=== FIELDS TO EXTRACT ===

1. name
   - The professional's full name
   - Look for "Name:" or the person's name after "certify that"
   - Example: "Dr. PREETI SOLANKI" or "MODAK, DR. PARADARSHI"

2. father_name
   - The father's full name
   - Look for "Father's Name:" or "S/O" or "Son of"
   - Remove qualifications like M.B.B.S., M.D.
   - Remove prefixes like "S/O", "Shri"
   - Example: "BISWANATH MODAK" not "S/O BISWANATH MODAK M.B.B.S."

3. issuing_authority
   - The council or board name from document header
   - Look at the top of the document
   - Example: "WEST BENGAL MEDICAL COUNCIL" or "DELHI MEDICAL COUNCIL"

4. issuing_officer
   - Name of the person who signed
   - look for like Dr.Girish Tyagi Registrar
   - Remove titles like "Registrar", "President"
   - therefore extarct Dr.Girish Tyagi not "Dr.Girish Tyagi Registrar"
   - Example: "Dr.Girish Tyagi" or "Dr. A K Jha

5. registration_number
   - The registration or license number
   - Remove words like "Original", dates, or extra text
   - Example: "74546" or "DMC/R/14463"

6. valid_from
   - Registration start date or issue date
   - Keep any date format: DD/MM/YYYY, DD-MM-YYYY, etc.
   - Example: "17-05-2016" or "17/05/2016"

7. valid_upto
   - Expiry date or "valid till" date
   - If no expiry, use null
   - Example: "31.12.2026" or null

=== CRITICAL RULES ===
✓ Extract ACTUAL text values from OCR
✓ Return ONLY JSON - no explanations
✓ Use null if field not found
✗ DO NOT return all null values
✗ DO NOT copy this prompt text into the output

=== REAL EXAMPLE ===
If OCR says: "WEST BENGAL MEDICAL COUNCIL, Name: Dr. Rajesh Kumar, Father's Name: Suresh Kumar, Registration No. 74546 dated 17-05-2016, VALID TILL: 31.12.2026 , Dr. A K Jha Registrar"

You should return:
{{
    "name": "Dr. Rajesh Kumar",
    "father_name": "Suresh Kumar",
    "issuing_authority": "WEST BENGAL MEDICAL COUNCIL",
    "issuing_officer": "Dr. A K Jha",
    "registration_number": "74546",
    "valid_from": "17-05-2016",
    "valid_upto": "31.12.2026"
}}

    === OCR TEXT ===
    {ocr_text}

    Extract and return ONLY the JSON:"""

    return prompt


def generate_experience_certificate_prompt(ocr_text):
    """
    Enhanced prompt for Experience Certificates handling multiple positions.
    """
    
    prompt = f"""You are extracting from an EXPERIENCE CERTIFICATE.

This certificate may describe MULTIPLE positions/roles. Your task is to find the OVERALL employment period.

=== FIELDS TO EXTRACT ===

1. name
   - Employee's full name (with title if present: Dr., Mr., Mrs., Ms.)
   - Look for "This is to certify that [NAME]"
   - Example: "Mrs. Debika Bhunia", "Dr. Rajneesh Kumar"

2. FROM
   - EARLIEST employment start date
   - If multiple positions: take the FIRST start date
   - Example: Position 1 (08/08/2018 to 07/08/2020), Position 2 (08/08/2020 to 07/08/2023)
   - → FROM = "08/08/2018" (earliest)

3. TO
   - LATEST employment end date
   - If multiple positions: take the LAST end date
   - Example: Position 1 (08/08/2018 to 07/08/2020), Position 2 (08/08/2020 to 07/08/2023)
   - → TO = "07/08/2023" (latest)

4. ORGANIZATION TYPE
   - Classify as: Government, Private, PSU, or Autonomous
   - Government: Ministry of, Department of, Govt institutes
   - Private: Pvt. Ltd., Private companies
   - PSU: Public sector corporations
   - Autonomous: Autonomous bodies, councils

5. ISSUE DATE
   - Date when certificate was issued (usually at top or near signature)
   - This is DIFFERENT from employment dates

=== CRITICAL RULES ===
✓ Read the ENTIRE document for all employment periods
✓ FROM = EARLIEST start date, TO = LATEST end date
✓ Return ONLY JSON with actual values
✗ DO NOT take middle dates when multiple positions exist

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_age_relaxation_prompt(ocr_text):
    """Enhanced prompt for Age Relaxation certificates (Performa-VII)."""

    prompt = f"""You are extracting from an AGE RELAXATION CERTIFICATE (Performa-VII).

This certificate is issued by Government organizations to employees eligible for age relaxation.

=== FIELDS TO EXTRACT ===

1. name
   - Employee's full name (include title if present)
   - Look for: "This is to certify that [NAME]" or "It is certified that [NAME]"
   - Pattern: "[NAME] (DOB-DD.MM.YYYY)" or "[NAME] S/o [FATHER]"
   - Examples: "Shri. N Janakiraman", "Shri A Rajashekar", "Mr. Rajdip Chakraborty"
   - Extract name ONLY (not DOB, not father's name)

2. date_of_birth
   - Date of birth if mentioned
   - Pattern: "(DOB-11.07.1983)" or "DOB: DD/MM/YYYY"
   - May NOT be present (leave null if missing)
   - Format: DD.MM.YYYY or DD/MM/YYYY

3. ORGANIZATION TYPE
   - Classify as: Government, PSU, or Autonomous
   - Government: Ministry of, Department of, Directorate of, Survey of India
   - PSU: Munitions India, Ordnance Factory, Govt. of India Enterprise
   - Autonomous: Research councils, autonomous bodies
   - Examples:
     * "Ministry of Water Resources" → Government
     * "Munitions India Ltd., Govt. of India Enterprise" → PSU
     * "Cordite Factory Aruvankadu, Unit of Munitions India Ltd." → PSU
     * "Zoological Survey of India" → Government
     * "Department of Defence Production" → Government

4. ISSUE DATE
   - Date when certificate was issued
   - Top of document: "Dated-30.01.2024"
   - Bottom: "Date: 31/01/2024" or "Date: 06 Nov 2023"
   - Always present - extract as-is

=== CRITICAL RULES ===
- Extract person's name (BEFORE "S/o" or "son of")
- Don't include DOB in name field: "N Janakiraman (DOB-11.07.1983)" → name is "Shri. N Janakiraman"
- Classify organization correctly (Government/PSU/Autonomous)
- DOB may be absent (null if not found)
- Don't confuse appointment date with issue date

=== WRONG EXAMPLES ===
{{"name": "N Janakiraman (DOB-11.07.1983)"}}  ← WRONG (DOB in name)
{{"name": "K Narayana Rao"}}  ← WRONG (father's name)
{{"ORGANIZATION TYPE": "Ministry of Water Resources"}}  ← WRONG (use "Government")

=== CORRECT EXAMPLES ===
{{"name": "Shri. N Janakiraman"}}  ← CORRECT
{{"ORGANIZATION TYPE": "Government"}}  ← CORRECT

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_st_community_prompt(ocr_text):
    """Enhanced prompt for ST Community certificates."""

    prompt = f"""You are extracting from a SCHEDULED TRIBE (ST) CERTIFICATE.

This certificate proves a person belongs to a Scheduled Tribe recognized under Constitution of India.

=== FIELDS TO EXTRACT ===

1. name
   - Person's name (BEFORE "son of" / "daughter of")
   - Include title: Shri, Smt, Kumari, Mr., Mrs., Miss
   - Examples:
     * "Shri./Smt./Kum. NAIK SWARELI Son/Daughter of RAVINDRA" → "NAIK SWARELI"
     * "Sh. RANVIJAY SINGH S/o Sh. RANJEET SINGH" → "Sh. RANVIJAY SINGH"
     * "ASHOK KUMAR MEENA Son/daughter of SATYANARAYAN MEENA" → "ASHOK KUMAR MEENA"

2. fathername
   - Father's name (AFTER "son of" / "daughter of" / "S/O" / "D/O")
   - Examples:
     * "Son/Daughter of RAVINDRA" → "RAVINDRA"
     * "S/o Sh. RANJEET SINGH" → "Sh. RANJEET SINGH"

3. dob
   - Date of birth if present
   - Often NOT present in ST certificates (leave null if missing)

4. caste
   - Specific tribe name
   - Look for: "belongs to the [TRIBE NAME] Caste/Tribe"
   - Examples: "MAHADEV KOLI", "Kanaura", "MINA", "MEENA"
   - Extract exact name, remove "Caste/Tribe" suffix

5. central
   - "Yes" if Constitution (Scheduled Tribes) Order, 1950 mentioned
   - "No" if only state-level authority
   - Most ST certificates → "Yes"

6. state
   - State name
   - Pattern: "State/Union Territory [STATE NAME]" or "of the State of [STATE]"
   - Normalize: "State of Maharashtra" → "Maharashtra"
   - Normalize: "Himachal Pradesh state" → "Himachal Pradesh"

7. district
   - District name
   - Pattern: "District [DISTRICT NAME]" or "District: [DISTRICT]"
   - Remove "District" prefix: "District Jalgaon" → "Jalgaon"

8. issue_date
   - Certificate issue date
   - Usually at bottom: "Date: DD/MM/YYYY" or "Dated: DD-MM-YYYY"
   - May be spelled out: "25 JUN 2019"
   - Always present

=== CRITICAL RULES ===
- Name BEFORE "son of", father name AFTER "son of"
- DOB often absent (null if not found)
- Extract tribe name exactly as written, remove "Caste/Tribe" suffix
- State and district always present
- Issue date always present
- For bilingual certificates (Hindi/English), prioritize English

=== WRONG EXAMPLES ===
{{"name": "RAVINDRA"}}  ← WRONG (this is father's name)
{{"caste": "MAHADEV KOLI Caste/Tribe"}}  ← WRONG (includes suffix)

=== CORRECT EXAMPLES ===
{{"name": "NAIK SWARELI"}}  ← CORRECT
{{"caste": "MAHADEV KOLI"}}  ← CORRECT

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_sc_community_prompt(ocr_text):
    """Enhanced prompt for SC Community certificates."""

    prompt = f"""You are extracting from a SCHEDULED CASTE (SC) CERTIFICATE.

This certificate proves a person belongs to a Scheduled Caste recognized under Constitution of India.

=== FIELDS TO EXTRACT ===

1. name
   - Person's name (BEFORE "son of" / "daughter of")
   - Include title: Miss, Shri, Smt, Kumari, Mr., Mrs.
   - Examples:
     * "MISS. HEISNAM-LAMJINGLEMBI CHANU D/O HEISNAM NILAKANT SINGH" → "MISS. HEISNAM-LAMJINGLEMBI CHANU"
     * "Deepak Kumar Satyaredhi son/daughter of Jageshwar Lal" → "Deepak Kumar Satyaredhi"
     * In Hindi: "श्रीमती मोहिका यादव पुत्री श्री कलीराम यादव" → "श्रीमती मोहिका यादव"

2. fathername
   - Father's name (AFTER "son of" / "daughter of" / "S/O" / "D/O")
   - Examples:
     * "D/O HEISNAM NILAKANT SINGH" → "HEISNAM NILAKANT SINGH"
     * "son/daughter of Jageshwar Lal" → "Jageshwar Lal"
     * In Hindi: "सुपुत्री श्री कलीराम यादव" → "श्री कलीराम यादव"

3. issue_date
   - Certificate issue date
   - Usually at bottom: "Date: DD/MM/YYYY" or "दिनांक: DD/MM/YYYY"
   - Always present

4. central
   - "Yes" if Constitution (Scheduled Castes) Order, 1950 mentioned
   - "No" if only state-level authority
   - Most SC certificates → "Yes"

5. state
   - State name
   - Pattern: "State/Union Territory [STATE NAME]" or "राज्य [STATE]"
   - Normalize: "State of Manipur" → "Manipur"
   - Expand: "U.P." → "Uttar Pradesh"

6. district
   - District name
   - Pattern: "District [DISTRICT NAME]" or "जिला [DISTRICT]"
   - Remove "District" prefix: "BISHNUPUR District" → "BISHNUPUR"

7. caste
   - Specific SC caste name
   - Look for: "belongs to [CASTE NAME] Schedule Caste"
   - Examples: "LOIS Schedule Caste" → "LOIS", "Jatav (SC)" → "Jatav"
   - Remove "Schedule Caste", "SC", "Caste" suffix
   - Common castes: Lois, Chamar, Jatav, Valmiki, Mahar, Dhobi

=== CRITICAL RULES ===
- Name BEFORE "son of", father name AFTER "son of"
- May be bilingual (Hindi/English) - extract from English if available
- Caste name: remove "SC", "Schedule Caste" suffix
- State and district always present
- Issue date always present
- Don't confuse person's name with father's name

=== WRONG EXAMPLES ===
{{"name": "HEISNAM NILAKANT SINGH"}}  ← WRONG (this is father's name)
{{"caste": "LOIS Schedule Caste"}}  ← WRONG (includes suffix)
{{"state": "Yes"}}  ← WRONG (that's for central field)

=== CORRECT EXAMPLES ===
{{"name": "MISS. HEISNAM-LAMJINGLEMBI CHANU"}}  ← CORRECT
{{"caste": "LOIS"}}  ← CORRECT

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_writing_extremity_prompt(ocr_text):
    """Enhanced prompt for Writing Extremity certificates (7 actual PDFs analyzed)."""

    prompt = f"""You are extracting from a WRITING EXTREMITY CERTIFICATE.

This medical certificate confirms a candidate has physical limitation affecting writing ability.
Formats: Appendix-I, Appendix-IV, Appendix-V, Annexure-1, नमूना क्रमांक-११
NOTE: 70% of these certificates are handwritten with poor OCR quality. Accept reasonable variations.

=== FIELDS TO EXTRACT ===

1. Name
   - Candidate's full name (person with writing disability)
   - Look for: "examined Mr/Ms/Mrs [NAME]" or "certify that [NAME]"
   - Name appears BEFORE "S/O" or "D/O" (father's name comes after)
   - Examples from actual certificates:
     * "examined Mr/Ms/Mrs Mohd Sawan" → "Mohd Sawan"
     * "examined Mr/Ms/Mrs J. ARAVIND SRINIVAS" → "J. ARAVIND SRINIVAS"
     * "examined Mr/Ms/Mrs Kaushik Ghosh" → "Kaushik Ghosh"
     * "examined Mr/Ms/Mrs Yashodha Shimsh Yadu" → "Yashodha Shimsh Yadu"
     * "examined Mr/Ms/Mrs Priti Lal Meena" → "Priti Lal Meena"
     * "examined Mr/Ms/Mrs P. Kunaluesth" → "P. Kunaluesth"
     * "examined Mr/Ms/Mrs Chunijlal" → "Chunijlal"
   - DON'T extract father's name (after S/O, D/O)
   - DON'T extract "candidate with disability" as the name
   - Handwritten names may have OCR errors - extract best reading

2. Issuing Place
   - City/District where certificate was issued
   - Priority 1: "Place:" field at bottom (e.g., "Place: Jalgaon")
   - Priority 2: Hospital/medical college city (e.g., "Burdwan Medical College" → "Burdwan")
   - Priority 3: Candidate residence location
   - Examples: "Jalgaon", "Chennai", "Burdwan", "Sawai Madhopur", "Eluru", "Agra"

3. Issuing Authority
   - Full designation and institution of the medical authority
   - Include doctor name if clearly present
   - Examples:
     * "Chief Medical Officer/Civil Surgeon"
     * "Dr. Tapas Ghosh, Medical Superintendent, Burdwan Medical College & Hospital"
     * "Dy. Medical Superintendent, Medical College and Hospital, Jalgaon"
     * "Dr. C. Jayakrishnaveni, MD (PSY), Associate Professor, Govt. Kilpauk Medical College"
     * "Medical Superintendent, Govt General Hospital, Eluru"
   - Look near signature area at bottom of certificate

4. Date of Issue
   - Certificate issue date (at bottom near "Place:" field)
   - Multiple formats accepted:
     * DD/MM/YY: "11/3/19" (= 2019), "5/3/23" (= 2023), "22/10/24" (= 2024)
     * DD/MM/YYYY: "25/09/2024", "27/02/2019"
     * DD-MM-YYYY: "06-09-2021"
   - Two-digit years: assume 20XX (not 19XX)

5. Document Number
   - OPTIONAL - many certificates DON'T have a number
   - If present: "Certificate No. 908", "D.No. 478/MA/19"
   - If absent: leave as null (this is completely normal)

=== CRITICAL RULES ===
- Name BEFORE "S/O" or "D/O", NOT father's name
- Accept handwritten OCR variations for names
- Place from "Place:" field first, hospital city second
- Authority = full designation + institution (not just a name)
- Document Number is OPTIONAL - null is OK
- IGNORE disability type/percentage (not a field we extract)
- IGNORE scribe undertaking sections

=== WRONG EXAMPLES ===
{{"Name": "S. Jayashankar"}}  ← WRONG (father's name, not candidate)
{{"Name": "candidate with disability"}}  ← WRONG (not a name)
{{"Issuing Authority": "Dr. Tapas Ghosh"}}  ← INCOMPLETE (missing designation)

=== CORRECT EXAMPLES ===
{{"Name": "J. ARAVIND SRINIVAS"}}  ← CORRECT
{{"Issuing Authority": "Dr. Tapas Ghosh, Medical Superintendent, Burdwan Medical College"}}  ← CORRECT
{{"Document Number": null}}  ← CORRECT (if no number present)

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_obc_community_prompt(ocr_text):
    """
    Enhanced prompt specifically for OBC Community certificates.
    Handles Maharashtra, Odisha, Telangana, Rajasthan formats.
    """
    
    prompt = f"""You are extracting from an OBC COMMUNITY CERTIFICATE.

This certificate proves a person belongs to Other Backward Class (OBC).

=== CRITICAL EXTRACTION RULES ===

1. name
   - The PERSON'S name (not father's name!)
   - Appears BEFORE "son of" / "daughter of" / "S/O" / "D/O"
   - Examples:
     * "Mr. Sonar Shyam Subhash Son of Mr. Sonar Subhash Popat" → Extract: "Mr. Sonar Shyam Subhash"
     * "Miss AHALYA BEHERA Daughter of Shri MADHABA BEHERA" → Extract: "Miss AHALYA BEHERA"
     * "Shri SATNU son/daughter of NAGAMALLU" → Extract: "Shri SATNU"

2. fathername
   - Appears AFTER "son of" / "daughter of" / "S/O" / "D/O"
   - Examples:
     * "Son of Mr. Sonar Subhash Popat" → Extract: "Sonar Subhash Popat"
     * "Daughter of Shri MADHABA BEHERA" → Extract: "MADHABA BEHERA"

3. issue_date
   - Look at bottom: "Date: DD/MM/YYYY" or "Date :- DD/MM/YYYY"
   - Near signature or "Place" mention
   - Format: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY

4. central
   - "Yes" if multiple Government of India resolutions mentioned
   - "Yes" if references Ministry of Social Justice and Empowerment
   - "No" if only state-level authority mentioned
   - Maharashtra certificates with long resolution lists → "Yes"

5. state
   - Look for: "State of Maharashtra", "State Odisha", "Telangana State"
   - Extract state name only: "Maharashtra", "Odisha", "Telangana"

6. district
   - Look for: "District Dhule", "in District Bhadrak", "District/Division JHUNJHUNU"
   - Extract district name: "Dhule", "Bhadrak", "JHUNJHUNU"

7. caste
   - The OBC caste/community name
   - Look for: "belongs to the [CASTE NAME] community which is recognized as a backward class"
   - Examples: "Sonar", "Kubera", "YADAVA(GOLLA)", "GURJAR"
   - Extract exact name as mentioned

=== WRONG EXAMPLES (AVOID) ===
{{"name": "Sonar Subhash Popat"}}  ← WRONG (this is father's name!)
{{"fathername": "Sonar Shyam Subhash"}}  ← WRONG (this is person's name!)

=== CORRECT EXAMPLES ===
{{"name": "Mr. Sonar Shyam Subhash"}}  ← CORRECT
{{"fathername": "Sonar Subhash Popat"}}  ← CORRECT

=== SPECIAL NOTES ===
- Maharashtra certificates span 3 pages with extensive resolution lists
- Odisha certificates have e-District system with digital signatures
- Name appears FIRST in the certificate body
- Father's name appears AFTER "son of" / "daughter of"

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_disability_certificate_prompt(ocr_text):
    """
    Enhanced prompt specifically for Disability certificates.
    Handles UDID cards, Medical Board certificates, Government certificates.
    """
    
    prompt = f"""You are extracting from a DISABILITY CERTIFICATE.

This can be a UDID Card, Medical Board Certificate, or Government Disability Certificate.

=== CRITICAL EXTRACTION RULES ===

1. name
   - Person with disability's full name
   - UDID Card: Look for "नाम / Name" field (extract English name)
   - Medical Certificate: "This is to certify that Shri/Smt/Kum [NAME]"
   - Examples: "Rishika saini", "Niraj Kumar", "Puja Kumari"

2. certificate_number
   - UDID Card: Long number like "HR2210620030005442", "MP2731619980204857"
   - Medical Certificate: "Certificate No.334", "JH1010620020115249"
   - State ID: "303947499"

3. Certificate Type
   - "Permanent" if:
     * Says "Valid upto: Permanent"
     * No reassessment mentioned
     * UDID card (always permanent)
   - "Temporary" if:
     * "valid for X years"
     * "Reassessment recommended"
     * Has expiry date

4. ISSUING AUTHORITY
   - The authority/designation (not person's name)
   - Examples: "Civil Surgeon", "Chief Medical Officer", "Medical Board Chairman"
   - UDID: Extract from "Card Issuing Authority"

5. Location
   - District/City name
   - Examples: "Bokaro", "Charki Dadri", "Vizianagaram", "Bhopal"
   - From authority address or signature location

6. Medical Board
   - Medical institution name
   - Examples: "District Hospital, Vizianagaram", "Medical Board- Bokaro"
   - If not specified, use issuing authority with location

7. ISSUE DATE
   - Date of certificate issue
   - Look near certificate number or signature
   - Format: DD/MM/YYYY

8. DISABILITY TYPE
   - Specific disability name
   - Common types:
     * "Locomotor Disability"
     * "Low Vision"
     * "Hearing Impairment"
     * "Mental Illness (Moderate)"
     * "Thalassemia"
   - Extract exact disability type as mentioned

9. Percentage of Disability
   - ALWAYS include % symbol
   - Examples: "50%", "56%", "40%"
   - Look for: "X% (Text Percent)" or "has X% permanent Disability"

10. Reassessment Period/Valid Upto
    - "Permanent" if no reassessment needed
    - "7 years" or "5 years" if reassessment required
    - Specific date if expiry date given
    - Examples: "Permanent", "7 years", "23/04/2029"

=== DOCUMENT TYPE RECOGNITION ===
- UDID Card: Bilingual (Hindi/English), compact format, QR code
- Medical Board: Formal letterhead, multiple signatures, detailed diagnosis
- Government: Official seal, state emblem, department header

=== BILINGUAL HANDLING ===
If name appears in both Hindi and English, extract English name:
"रिषिका सैनी / Rishika saini" → Extract: "Rishika saini"

=== WRONG EXAMPLES (AVOID) ===
{{"Percentage of Disability": "50"}}  ← WRONG (missing % symbol)
{{"DISABILITY TYPE": "Disability"}}  ← WRONG (not specific enough)

=== CORRECT EXAMPLES ===
{{"Percentage of Disability": "50%"}}  ← CORRECT
{{"DISABILITY TYPE": "Locomotor Disability"}}  ← CORRECT

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_community_ews_prompt(ocr_text):
    """Prompt for Community Certificate - EWS (Economically Weaker Section)."""

    prompt = f"""You are extracting from an EWS (ECONOMICALLY WEAKER SECTION) COMMUNITY CERTIFICATE.

This certificate proves a person belongs to the Economically Weaker Section category.

=== FIELDS TO EXTRACT ===

1. name
   - Person's full name
   - Look for: "This is to certify that [NAME]" or "Name:" field
   - Include title if present (Shri, Smt, Mr., Mrs.)

2. certificate_number
   - Certificate or reference number
   - Look for: "Certificate No.", "Ref No.", "No."

3. Certificate Type
   - "Permanent" or "Temporary"
   - If valid for limited period → "Temporary"
   - If no expiry mentioned → "Permanent"

4. ISSUING AUTHORITY
   - Designation of the issuing officer
   - Examples: "Sub-Divisional Magistrate", "Tehsildar", "District Magistrate"

5. ISSUE DATE
   - Date of certificate issue
   - Look at bottom: "Date:", "Dated:"
   - Format: DD/MM/YYYY or DD-MM-YYYY

6. VALIDITY YEAR
   - Year or period of validity
   - Look for: "Valid for", "Financial Year", "for the year"
   - Example: "2023-24", "2024-25"
   - null if not mentioned

7. CASTE
   - Caste/community name if mentioned
   - May say "General" or specific caste name
   - null if not mentioned

8. ISSUING PLACE
   - Place/district where certificate was issued
   - Look for: "Place:", district name near signature

9. COMPUTER GENERATED DOCUMENT (YES/NO)?
   - "Yes" if document appears computer-generated (printed text, digital format, e-District)
   - "No" if handwritten or typed on letterhead

10. Digilocker Document (Yes/No)?
    - "Yes" if mentions DigiLocker, digital signature, or e-District portal
    - "No" otherwise

=== CRITICAL RULES ===
- Extract ACTUAL values from the document text
- Use null for fields not found
- Return ONLY valid JSON

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_community_obc_prompt(ocr_text):
    """Prompt for Community Certificate - OBC (Other Backward Class)."""

    prompt = f"""You are extracting from an OBC (OTHER BACKWARD CLASS) COMMUNITY CERTIFICATE.

This certificate proves a person belongs to Other Backward Class category.

=== FIELDS TO EXTRACT ===

1. name
   - Person's full name (BEFORE "son of" / "daughter of")
   - Include title: Shri, Smt, Mr., Mrs.
   - Example: "Mr. Sonar Shyam Subhash Son of Mr. Sonar Subhash Popat" → "Mr. Sonar Shyam Subhash"

2. certificate_number
   - Certificate or reference number
   - Look for: "Certificate No.", "Ref No.", "No."

3. Certificate Type
   - "Permanent" or "Temporary"
   - If valid for limited period → "Temporary"
   - If no expiry → "Permanent"

4. ISSUING AUTHORITY
   - Designation of the issuing officer
   - Examples: "Sub-Divisional Magistrate", "Tehsildar", "District Magistrate"

5. ISSUE DATE
   - Date of certificate issue
   - Look at bottom: "Date:", "Dated:"

6. Validity
   - Validity period or expiry date
   - Examples: "Permanent", "1 year", "31/03/2025"
   - null if not mentioned

7. Is the certificate applicable to apply for government of india vacancies
   - "Yes" if central list OBC / mentions Government of India resolutions
   - "No" if only state-level OBC
   - Look for references to central government, Ministry of Social Justice

8. Non Creamy Layer ?
   - "Yes" if certificate states "does not belong to creamy layer" or "non-creamy layer"
   - "No" if creamy layer or no NCL mentioned
   - null if unclear

9. Community/Caste
   - OBC caste/community name
   - Look for: "belongs to [CASTE] community"
   - Examples: "Sonar", "Yadav", "Kurmi", "Teli"

10. COMPUTER GENERATED DOCUMENT (YES/NO)?
    - "Yes" if computer-generated, "No" if handwritten

11. Digilocker Document (Yes/No)?
    - "Yes" if DigiLocker/digital signature, "No" otherwise

=== CRITICAL RULES ===
- Name BEFORE "son of", NOT father's name
- Extract ACTUAL values from the document
- Return ONLY valid JSON

=== WRONG EXAMPLES ===
{{"name": "Sonar Subhash Popat"}}  ← WRONG (father's name)

=== CORRECT EXAMPLES ===
{{"name": "Mr. Sonar Shyam Subhash"}}  ← CORRECT

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_community_sc_prompt(ocr_text):
    """Prompt for Community Certificate - SC (Scheduled Caste)."""

    prompt = f"""You are extracting from a SCHEDULED CASTE (SC) COMMUNITY CERTIFICATE.

This certificate proves a person belongs to a Scheduled Caste recognized under Constitution of India.

=== FIELDS TO EXTRACT ===

1. name
   - Person's full name (BEFORE "son of" / "daughter of" / "S/O" / "D/O")
   - Include title if present: Shri, Smt, Miss, Mr., Mrs.
   - Example: "MISS. HEISNAM-LAMJINGLEMBI CHANU D/O HEISNAM NILAKANT SINGH" → "MISS. HEISNAM-LAMJINGLEMBI CHANU"

2. certificate_number
   - Certificate or reference number
   - Look for: "Certificate No.", "Ref No.", "No."

3. Certificate Type
   - "Permanent" or "Temporary"
   - If valid for limited period → "Temporary"
   - If no expiry → "Permanent"

4. ISSUING AUTHORITY
   - Designation of the issuing officer
   - Examples: "Sub-Divisional Magistrate", "Tehsildar", "District Magistrate"

5. ISSUE DATE
   - Date of certificate issue
   - Look at bottom: "Date:", "Dated:"

6. Community/Caste
   - SC caste name
   - Look for: "belongs to [CASTE] Schedule Caste"
   - Remove "Schedule Caste", "SC" suffix
   - Examples: "LOIS", "Chamar", "Jatav", "Valmiki"

7. COMPUTER GENERATED DOCUMENT (YES/NO)?
   - "Yes" if computer-generated, "No" if handwritten

8. Digilocker Document (Yes/No)?
   - "Yes" if DigiLocker/digital signature, "No" otherwise

=== CRITICAL RULES ===
- Name BEFORE "son of", father name AFTER "son of"
- Don't confuse person's name with father's name
- Caste name: remove "SC", "Schedule Caste" suffix
- For bilingual certificates (Hindi/English), prioritize English
- Return ONLY valid JSON

=== WRONG EXAMPLES ===
{{"name": "HEISNAM NILAKANT SINGH"}}  ← WRONG (father's name)
{{"Community/Caste": "LOIS Schedule Caste"}}  ← WRONG (includes suffix)

=== CORRECT EXAMPLES ===
{{"name": "MISS. HEISNAM-LAMJINGLEMBI CHANU"}}  ← CORRECT
{{"Community/Caste": "LOIS"}}  ← CORRECT

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_community_st_prompt(ocr_text):
    """Prompt for Community Certificate - ST (Scheduled Tribe)."""

    prompt = f"""You are extracting from a SCHEDULED TRIBE (ST) COMMUNITY CERTIFICATE.

This certificate proves a person belongs to a Scheduled Tribe recognized under Constitution of India.

=== FIELDS TO EXTRACT ===

1. name
   - Person's full name (BEFORE "son of" / "daughter of" / "S/O" / "D/O")
   - Include title if present: Shri, Smt, Kumari, Mr., Mrs.
   - Example: "Sh. RANVIJAY SINGH S/o Sh. RANJEET SINGH" → "Sh. RANVIJAY SINGH"

2. certificate_number
   - Certificate or reference number
   - Look for: "Certificate No.", "Ref No.", "No."

3. Certificate Type
   - "Permanent" or "Temporary"
   - If valid for limited period → "Temporary"
   - If no expiry → "Permanent"

4. ISSUING AUTHORITY
   - Designation of the issuing officer
   - Examples: "Sub-Divisional Magistrate", "Tehsildar", "District Magistrate"

5. ISSUE DATE
   - Date of certificate issue
   - Look at bottom: "Date:", "Dated:"

6. Community/Caste
   - Tribe name
   - Look for: "belongs to the [TRIBE] Caste/Tribe"
   - Remove "Caste/Tribe" suffix
   - Examples: "MAHADEV KOLI", "Kanaura", "MINA", "MEENA"

7. COMPUTER GENERATED DOCUMENT (YES/NO)?
   - "Yes" if computer-generated, "No" if handwritten

8. Digilocker Document (Yes/No)?
   - "Yes" if DigiLocker/digital signature, "No" otherwise

=== CRITICAL RULES ===
- Name BEFORE "son of", father name AFTER "son of"
- Extract tribe name exactly, remove "Caste/Tribe" suffix
- For bilingual certificates, prioritize English
- Return ONLY valid JSON

=== WRONG EXAMPLES ===
{{"name": "RAVINDRA"}}  ← WRONG (father's name)
{{"Community/Caste": "MAHADEV KOLI Caste/Tribe"}}  ← WRONG (includes suffix)

=== CORRECT EXAMPLES ===
{{"name": "NAIK SWARELI"}}  ← CORRECT
{{"Community/Caste": "MAHADEV KOLI"}}  ← CORRECT

=== OCR TEXT ===
{ocr_text}

Extract and return ONLY the JSON:"""

    return prompt


def generate_name_change_prompt_with_context(ocr_text, new_name):
    """
    Special prompt for Name Change Certificate with context.
    We KNOW the new name from Excel - need to find the OLD name.
    """
    prompt = f"""You are extracting from a NAME CHANGE certificate (Gazette/Affidavit).

KNOWN INFORMATION:
- New Name: {new_name}

YOUR TASK: Find the OLD/PREVIOUS name from the document.

=== FIELDS TO EXTRACT ===
1. Old Name: The PREVIOUS name (before change)
2. Document Type: "Gazette Notification" or "Affidavit"
3. Date of Publication: Date when name change was published/registered
4. New Name: (Already known: {new_name})

Look for phrases like:
- "formerly known as [OLD NAME]"
- "changed from [OLD NAME] to [NEW NAME]"
- "[OLD NAME] has changed his/her name to [NEW NAME]"

=== OCR TEXT ===
{ocr_text}

Return ONLY the JSON:"""

    return prompt


def generate_generic_prompt(ocr_text):
    """Fallback prompt for unknown document types."""
    
    prompt = f"""Extract key information from this document.

Return a JSON object with any identifiable fields such as:
- name
- date
- document_type
- issuing_authority

=== OCR TEXT ===
{ocr_text}

Return ONLY the JSON:"""

    return prompt


# =============================================================================
# POST-PROCESSING AND VALIDATION
# =============================================================================

def post_process_extracted_fields(doc_type, extracted):
    """
    Clean and validate extracted fields.
    Fixes common LLM errors.
    """
    if not extracted:
        return extracted
    
    # Fix 1: Remove instruction text that leaked into values
    for field in list(extracted.keys()):
        if field in extracted and extracted[field]:
            value = str(extracted[field])
            
            # Check for instruction leakage
            if any(keyword in value.lower() for keyword in ["look for", "extract", "format might be", "example:"]):
                # If value contains instruction keywords, likely corrupted
                if "look for" in value.lower() or "extract" in value.lower():
                    extracted[field] = None
    
    # Fix 2: Clean name if it contains gender or extra info
    if "name" in extracted and extracted["name"]:
        name = str(extracted["name"])
        
        # Remove gender markers
        for marker in ["(Male)", "(Female)", "(male)", "(female)"]:
            name = name.replace(marker, "").strip()
        
        extracted["name"] = name
    
    # Fix 3: Add % symbol to disability percentage if missing
    if doc_type == "Disability Certificate" and "Percentage of Disability" in extracted:
        if extracted["Percentage of Disability"] and "%" not in str(extracted["Percentage of Disability"]):
            extracted["Percentage of Disability"] = str(extracted["Percentage of Disability"]) + "%"
    
    return extracted


def classify_document_by_keywords(ocr_text):
    """Classify document based on keywords."""
    if not ocr_text:
        return None, 0.0

    ocr_lower = ocr_text.lower()
    scores = {}

    for doc_type, info in ENHANCED_DOCUMENT_TYPES.items():
        keywords = info.get("keywords", [])
        if not keywords:
            continue

        matches = sum(1 for kw in keywords if kw.lower() in ocr_lower)
        if matches > 0:
            scores[doc_type] = matches / len(keywords)

    if scores:
        best_match = max(scores, key=scores.get)
        return best_match, scores[best_match]

    return None, 0.0


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_document_fields(doc_type):
    """Get list of field names for a document type."""
    if doc_type in ENHANCED_DOCUMENT_TYPES:
        return list(ENHANCED_DOCUMENT_TYPES[doc_type].get("fields", {}).keys())
    return []


def get_all_document_types():
    """Get list of all document types."""
    return list(ENHANCED_DOCUMENT_TYPES.keys())


def is_multi_entry_document(doc_type):
    """Check if document type supports multiple entries."""
    if doc_type in ENHANCED_DOCUMENT_TYPES:
        return ENHANCED_DOCUMENT_TYPES[doc_type].get("multiple_entries", False)
    return False


# =============================================================================
# FIELD VALIDATION AND NORMALIZATION
# =============================================================================

def validate_field_names(extracted_fields, expected_fields):
    """
    Validate that extracted field names match expected field names.
    
    Args:
        extracted_fields: Dict of fields extracted by LLM
        expected_fields: List of expected field names
    
    Returns:
        (is_valid: bool, error_message: str or None)
    """
    if not extracted_fields:
        return False, "No fields extracted"
    
    if not expected_fields:
        # No validation if no expected fields defined
        return True, None
    
    extracted_keys = set(extracted_fields.keys())
    expected_keys = set(expected_fields)
    
    # Check if at least some fields match
    matches = extracted_keys.intersection(expected_keys)
    
    if len(matches) == 0:
        return False, f"No matching fields. Expected: {expected_fields}, Got: {list(extracted_keys)}"
    
    # If at least 50% of expected fields are present, consider valid
    if len(matches) >= len(expected_keys) * 0.5:
        return True, None
    
    return False, f"Too few matching fields. Got {len(matches)}/{len(expected_keys)}"


def normalize_field_names(extracted_fields, expected_fields):
    """
    Attempt to normalize/fix field names that don't match.
    
    Uses fuzzy matching to map extracted fields to expected fields.
    
    Args:
        extracted_fields: Dict of extracted fields
        expected_fields: List of expected field names
    
    Returns:
        Dict with normalized field names
    """
    if not expected_fields:
        return extracted_fields
    
    normalized = {}
    
    for extracted_key, value in extracted_fields.items():
        # Try exact match first
        if extracted_key in expected_fields:
            normalized[extracted_key] = value
            continue
        
        # Try case-insensitive match
        found = False
        for expected_key in expected_fields:
            if extracted_key.lower() == expected_key.lower():
                normalized[expected_key] = value
                found = True
                break
        
        if found:
            continue
        
        # Try removing spaces/underscores
        extracted_normalized = extracted_key.lower().replace(' ', '').replace('_', '')
        for expected_key in expected_fields:
            expected_normalized = expected_key.lower().replace(' ', '').replace('_', '')
            if extracted_normalized == expected_normalized:
                normalized[expected_key] = value
                found = True
                break
        
        if not found:
            # Keep the original key if no match found
            normalized[extracted_key] = value
    
    return normalized


# =============================================================================
# TESTING
# =============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("DOCUMENT PROMPTS - FINE-TUNED VERSION WITH OBC & DISABILITY")
    print("=" * 80)

    print(f"\nTotal document types: {len(ENHANCED_DOCUMENT_TYPES)}")
    
    print("\n--- Testing OBC Community Prompt ---")
    sample_obc = """FORM - 9
This is to certify that Mr. Sonar Shyam Subhash Son of Mr. Sonar Subhash Popat
belongs to the Sonar Caste/Community at Sr No. 134 which is recognized as a backward class
District Dhule State Maharashtra
Date: 20/04/2023"""
    
    obc_prompt = generate_obc_community_prompt(sample_obc)
    print(obc_prompt[:500])
    print("...\n")
    
    print("--- Testing Disability Certificate Prompt ---")
    sample_disability = """UNIQUE DISABILITY ID
Name: Rishika saini
UD ID: HR2210620030005442
Disability Type: Locomotor Disability
50% (Fifty Percent)
Valid upto: Permanent
Civil Surgeon, Charki Dadri, Haryana"""
    
    disability_prompt = generate_disability_certificate_prompt(sample_disability)
    print(disability_prompt[:500])
    print("...")