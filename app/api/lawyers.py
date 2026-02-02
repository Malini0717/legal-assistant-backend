"""
Lawyers Finder API
Find lawyers near user's location based on case type
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Optional
import requests

router = APIRouter(prefix="/lawyers", tags=["lawyers"])

# Simulated lawyer database (in production, use real database)
LAWYERS_DATABASE = {
    "employment": [
        {
            "name": "Adv. Rajesh Kumar",
            "specialization": "Employment & Labour Law",
            "experience_years": 15,
            "cases_won": 342,
            "success_rate": 87,
            "location": "T. Nagar, Chennai",
            "latitude": 13.0418,
            "longitude": 80.2341,
            "contact": "+91 98400 12345",
            "email": "rajesh.kumar@legalfirm.com",
            "languages": ["English", "Tamil", "Hindi"],
            "consultation_fee": 2000,
            "rating": 4.7,
            "reviews_count": 156,
            "bar_council_id": "TN/12345/2008",
            "notable_cases": [
                "Successfully defended wrongful termination case - ₹15L compensation",
                "Won landmark case on unpaid wages in IT sector"
            ]
        },
        {
            "name": "Adv. Priya Sharma",
            "specialization": "Employment & Corporate Law",
            "experience_years": 12,
            "cases_won": 289,
            "success_rate": 85,
            "location": "Adyar, Chennai",
            "latitude": 13.0067,
            "longitude": 80.2206,
            "contact": "+91 98401 23456",
            "email": "priya.sharma@lawassociates.com",
            "languages": ["English", "Tamil"],
            "consultation_fee": 2500,
            "rating": 4.8,
            "reviews_count": 203,
            "bar_council_id": "TN/23456/2011",
            "notable_cases": [
                "Recovered ₹8L in salary arrears case",
                "Specialist in IT/Tech employment disputes"
            ]
        }
    ],
    "tenancy": [
        {
            "name": "Adv. Suresh Iyer",
            "specialization": "Property & Tenancy Law",
            "experience_years": 18,
            "cases_won": 412,
            "success_rate": 89,
            "location": "Anna Nagar, Chennai",
            "latitude": 13.0850,
            "longitude": 80.2101,
            "contact": "+91 98402 34567",
            "email": "suresh.iyer@propertylaw.com",
            "languages": ["English", "Tamil", "Malayalam"],
            "consultation_fee": 1800,
            "rating": 4.6,
            "reviews_count": 178,
            "bar_council_id": "TN/34567/2005",
            "notable_cases": [
                "Won deposit recovery case - ₹45L settlement",
                "Expert in eviction matters"
            ]
        },
        {
            "name": "Adv. Meena Patel",
            "specialization": "Real Estate & Tenancy",
            "experience_years": 10,
            "cases_won": 234,
            "success_rate": 83,
            "location": "Velachery, Chennai",
            "latitude": 12.9750,
            "longitude": 80.2212,
            "contact": "+91 98403 45678",
            "email": "meena.patel@realestate.law",
            "languages": ["English", "Tamil", "Hindi"],
            "consultation_fee": 2000,
            "rating": 4.5,
            "reviews_count": 142,
            "bar_council_id": "TN/45678/2013",
            "notable_cases": [
                "Successfully handled commercial tenancy disputes",
                "Recovered security deposits in multiple cases"
            ]
        }
    ],
    "check_bounce": [
        {
            "name": "Adv. Ramesh Reddy",
            "specialization": "Criminal & Negotiable Instruments",
            "experience_years": 20,
            "cases_won": 567,
            "success_rate": 91,
            "location": "Mylapore, Chennai",
            "latitude": 13.0339,
            "longitude": 80.2619,
            "contact": "+91 98404 56789",
            "email": "ramesh.reddy@criminallaw.com",
            "languages": ["English", "Tamil", "Telugu"],
            "consultation_fee": 3000,
            "rating": 4.9,
            "reviews_count": 267,
            "bar_council_id": "TN/56789/2003",
            "notable_cases": [
                "100% success rate in Section 138 NI Act cases",
                "Recovered ₹2Cr+ in cheque bounce cases"
            ]
        }
    ],
    "consumer": [
        {
            "name": "Adv. Lakshmi Narayan",
            "specialization": "Consumer Protection & Civil",
            "experience_years": 14,
            "cases_won": 378,
            "success_rate": 86,
            "location": "Nungambakkam, Chennai",
            "latitude": 13.0569,
            "longitude": 80.2425,
            "contact": "+91 98405 67890",
            "email": "lakshmi.n@consumerlaw.com",
            "languages": ["English", "Tamil", "Hindi"],
            "consultation_fee": 1500,
            "rating": 4.7,
            "reviews_count": 189,
            "bar_council_id": "TN/67890/2009",
            "notable_cases": [
                "Won defective product case - ₹5L compensation",
                "Expert in online shopping disputes"
            ]
        }
    ],
    "family": [
        {
            "name": "Adv. Kavitha Menon",
            "specialization": "Family & Matrimonial Law",
            "experience_years": 16,
            "cases_won": 445,
            "success_rate": 88,
            "location": "Egmore, Chennai",
            "latitude": 13.0732,
            "longitude": 80.2609,
            "contact": "+91 98406 78901",
            "email": "kavitha.menon@familylaw.com",
            "languages": ["English", "Tamil", "Malayalam", "Hindi"],
            "consultation_fee": 2500,
            "rating": 4.8,
            "reviews_count": 234,
            "bar_council_id": "TN/78901/2007",
            "notable_cases": [
                "Handled 200+ divorce cases with settlements",
                "Expert in child custody matters"
            ]
        },
        {
            "name": "Adv. Vikram Singh",
            "specialization": "Family Law & Mediation",
            "experience_years": 13,
            "cases_won": 312,
            "success_rate": 84,
            "location": "Ashok Nagar, Chennai",
            "latitude": 13.0358,
            "longitude": 80.2111,
            "contact": "+91 98407 89012",
            "email": "vikram.singh@mediation.law",
            "languages": ["English", "Tamil", "Hindi"],
            "consultation_fee": 2000,
            "rating": 4.6,
            "reviews_count": 167,
            "bar_council_id": "TN/89012/2010",
            "notable_cases": [
                "Specialist in mutual consent divorces",
                "Secured favorable maintenance settlements"
            ]
        }
    ]
}

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two coordinates using Haversine formula"""
    from math import radians, sin, cos, sqrt, atan2
    
    R = 6371  # Earth's radius in km
    
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    
    return R * c

def get_coordinates_from_location(location: str) -> tuple:
    """Get coordinates from location name using Nominatim API"""
    try:
        # Use Nominatim (OpenStreetMap) API
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": f"{location}, India",
            "format": "json",
            "limit": 1
        }
        headers = {
            "User-Agent": "LegalStrategistApp/1.0"
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=5)
        
        if response.status_code == 200 and response.json():
            data = response.json()[0]
            return float(data["lat"]), float(data["lon"])
        
        # Default to Chennai if location not found
        return 13.0827, 80.2707
        
    except Exception as e:
        print(f"Error getting coordinates: {str(e)}")
        # Default to Chennai
        return 13.0827, 80.2707

@router.get("/nearby")
async def find_nearby_lawyers(
    location: str = Query(..., description="User's location (city/area name)"),
    case_type: str = Query(..., description="Type of case: employment, tenancy, check_bounce, consumer, family"),
    radius_km: int = Query(10, ge=1, le=50, description="Search radius in kilometers")
):
    """
    Find lawyers near user's location for specific case type
    
    - **location**: User's location (e.g., "Chennai", "Bangalore")
    - **case_type**: employment, tenancy, check_bounce, consumer, family
    - **radius_km**: Search radius (1-50 km)
    """
    try:
        # Validate case type
        valid_case_types = ["employment", "tenancy", "check_bounce", "consumer", "family"]
        if case_type not in valid_case_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid case_type. Must be one of: {', '.join(valid_case_types)}"
            )
        
        # Get user coordinates
        user_lat, user_lon = get_coordinates_from_location(location)
        
        # Get lawyers for case type
        lawyers = LAWYERS_DATABASE.get(case_type, [])
        
        # Calculate distances and filter by radius
        nearby_lawyers = []
        for lawyer in lawyers:
            distance = calculate_distance(
                user_lat, user_lon,
                lawyer["latitude"], lawyer["longitude"]
            )
            
            if distance <= radius_km:
                lawyer_copy = lawyer.copy()
                lawyer_copy["distance_km"] = round(distance, 1)
                nearby_lawyers.append(lawyer_copy)
        
        # Sort by distance
        nearby_lawyers.sort(key=lambda x: x["distance_km"])
        
        return {
            "search_location": location,
            "case_type": case_type,
            "radius_km": radius_km,
            "total_found": len(nearby_lawyers),
            "lawyers": nearby_lawyers
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error finding lawyers: {str(e)}"
        )

@router.get("/specializations")
async def get_specializations():
    """Get list of available legal specializations"""
    return {
        "specializations": [
            {
                "id": "employment",
                "name": "Employment & Labour Law",
                "description": "Wrongful termination, unpaid salary, workplace disputes"
            },
            {
                "id": "tenancy",
                "name": "Property & Tenancy Law",
                "description": "Deposit recovery, eviction, rental disputes"
            },
            {
                "id": "check_bounce",
                "name": "Negotiable Instruments (Check Bounce)",
                "description": "Section 138 NI Act, dishonored cheques"
            },
            {
                "id": "consumer",
                "name": "Consumer Protection",
                "description": "Defective products, service deficiency"
            },
            {
                "id": "family",
                "name": "Family & Matrimonial Law",
                "description": "Divorce, custody, maintenance, alimony"
            }
        ]
    }