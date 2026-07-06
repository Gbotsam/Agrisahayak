import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger("AgriSahayak.SchemeTool")

# Local knowledge base for Indian Government Agriculture Schemes
GOVERNMENT_SCHEMES_DB = [
    {
        "name": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
        "abbr": "PM-KISAN",
        "eligibility": "All landholding farmer families in India who own cultivable land in their names (subject to certain exclusion criteria like institutional landholders, income tax payers, retired pensioners with high pensions).",
        "benefits": "Direct income support of INR 6,000 per year, paid in three equal installments of INR 2,000 directly into the bank accounts of the farmers.",
        "documents": [
            "Land ownership papers (Jamabandi / RoR)",
            "Aadhaar Card (mandatory)",
            "Bank Account details (linked with Aadhaar)",
            "Mobile number"
        ],
        "application_process": "Apply online through the PM-KISAN portal (pmkisan.gov.in) via the 'Farmers Corner', or visit the nearest Common Service Centre (CSC) / State Agriculture Department office."
    },
    {
        "name": "PMFBY (Pradhan Mantri Fasal Bima Yojana)",
        "abbr": "PMFBY",
        "eligibility": "All farmers growing notified crops in notified areas, including sharecroppers and tenant farmers. Voluntary for non-loanee farmers, and previously mandatory for loanee farmers holding Kisan Credit Cards.",
        "benefits": "Crop insurance cover against non-preventable natural risks (drought, flood, pests, storms). Premium paid by farmers is capped at low rates: 2% for Kharif crops, 1.5% for Rabi crops, and 5% for commercial/horticultural crops. The rest of the premium is subsidized by the government.",
        "documents": [
            "Land possession certificate or sowing certificate from Patwari/Revenue officer",
            "Aadhaar Card",
            "Bank Passbook copy",
            "Tenant agreement (if applicable)"
        ],
        "application_process": "Register via the PMFBY portal (pmfby.gov.in) during the crop sowing season window, or through banks, local insurance agents, or Common Service Centres."
    },
    {
        "name": "KCC (Kisan Credit Card Scheme)",
        "abbr": "KCC",
        "eligibility": "All owner-cultivators, tenant farmers, sharecroppers, oral lessees, self-help groups (SHGs), and joint liability groups of farmers. Now also extended to animal husbandry and fisheries farmers.",
        "benefits": "Access to hassle-free short-term crop loans with simplified procedures. Interest rate as low as 4% after prompt repayment incentives. Credit is valid for 5 years and provides insurance coverage against accidental death/disability.",
        "documents": [
            "Completed application form",
            "Identity proof (Aadhaar, Voter ID, PAN)",
            "Address proof",
            "Land records verified by Revenue authority",
            "Crop sowing certificate"
        ],
        "application_process": "Visit any public sector bank, co-operative bank, or regional rural bank and fill out the KCC application. It can also be applied online through many banking portals or the PM-KISAN portal."
    },
    {
        "name": "Soil Health Card Scheme",
        "abbr": "SHC",
        "eligibility": "All farmers across the country are eligible to have their soil tested and receive a Soil Health Card once every 2 years.",
        "benefits": "Free testing of soil samples for 12 parameters (N, P, K, Sulphur, Zinc, Iron, Copper, Manganese, Boron, pH, EC, Organic Carbon). The card provides customized recommendations on chemical fertilizer dosages and organic inputs needed to improve soil health.",
        "documents": [
            "Farmer Aadhaar card",
            "Mobile number",
            "Khasra/Khewat number of the land parcel"
        ],
        "application_process": "State Agriculture Department officers collect soil samples from the farmer's field (depth of 15cm). The samples are analyzed in local soil testing laboratories, and the Soil Health Card is generated and distributed directly to the farmer or downloadable from soilhealth.dac.gov.in."
    },
    {
        "name": "PM-KUSUM (Pradhan Mantri Kisan Urja Suraksha evam Utthaan Mahabhiyan)",
        "abbr": "PM-KUSUM",
        "eligibility": "Individual farmers, groups of farmers, cooperatives, panchayats, and water user associations having agricultural lands.",
        "benefits": "Subsidies up to 60% for installing solar-powered water pumps (standalone or grid-connected). Farmers can also generate solar power on barren lands and sell the excess electricity to the power grid for additional income.",
        "documents": [
            "Land ownership certificate / lease agreement",
            "Aadhaar Card",
            "Bank details",
            "Authorized declaration of water source"
        ],
        "application_process": "Apply online through the respective state's renewable energy agency portal (DISCOM portal links available on mnre.gov.in)."
    }
]

def search_schemes(query: str) -> List[Dict[str, Any]]:
    """
    Searches the scheme database for matching keywords in titles, eligibility, or benefits.
    """
    clean_query = query.strip().lower()
    if not clean_query:
        return GOVERNMENT_SCHEMES_DB

    results = []
    for scheme in GOVERNMENT_SCHEMES_DB:
        if (clean_query in scheme["name"].lower() or 
            clean_query in scheme["abbr"].lower() or
            clean_query in scheme["eligibility"].lower() or 
            clean_query in scheme["benefits"].lower()):
            results.append(scheme)
            
    # If no results found, return all as options
    if not results:
        logger.info(f"No direct matches for scheme query: '{query}'. Returning all schemes.")
        return GOVERNMENT_SCHEMES_DB
        
    return results

def get_scheme_by_abbr(abbr: str) -> Optional[Dict[str, Any]]:
    """Retrieves a specific scheme detail by its abbreviation code."""
    for scheme in GOVERNMENT_SCHEMES_DB:
        if scheme["abbr"].lower() == abbr.strip().lower():
            return scheme
    return None
