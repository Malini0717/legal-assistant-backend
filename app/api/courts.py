from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
import requests
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import time

router = APIRouter(prefix="/courts", tags=["Courts"])

# Initialize geocoder
geolocator = Nominatim(user_agent="legal_strategist_ai")


class Court(BaseModel):
    name: str
    address: str
    latitude: float
    longitude: float
    distance_km: float
    phone: Optional[str] = None
    court_type: Optional[str] = None
    osm_id: Optional[str] = None
    openstreetmap_url: str


class CourtsResponse(BaseModel):
    courts: List[Court]
    location_name: str
    user_latitude: float
    user_longitude: float
    total_found: int


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two coordinates in kilometers"""
    return round(geodesic((lat1, lon1), (lat2, lon2)).kilometers, 2)


def is_valid_courthouse(name: str, tags: dict = None) -> bool:
    """
    Filter out non-courthouse results (like baseball courts, tennis courts, etc.)
    Only return actual legal courthouses
    """
    if not name:
        return False
    
    name_lower = name.lower()
    
    # REJECT: Sports/recreational courts
    sports_keywords = [
        'basketball', 'tennis', 'badminton', 'squash', 'volleyball',
        'sports', 'athletic', 'recreation', 'playground', 'stadium',
        'arena', 'golf', 'cricket', 'baseball', 'football', 'soccer',
        'gym', 'fitness', 'club', 'hotel', 'resort', 'food court'
    ]
    
    if any(keyword in name_lower for keyword in sports_keywords):
        return False
    
    # REJECT: Non-legal buildings that might have "court" in the name
    reject_keywords = [
        'apartment', 'housing', 'residence', 'shopping', 'mall',
        'restaurant', 'cafe', 'hotel', 'motel', 'inn'
    ]
    
    if any(keyword in name_lower for keyword in reject_keywords):
        return False
    
    # ACCEPT: Legal court keywords
    legal_keywords = [
        'supreme court', 'high court', 'district court', 'session',
        'magistrate', 'civil court', 'criminal court', 'family court',
        'consumer court', 'tribunal', 'judicial', 'judiciary',
        'nyaya', 'nyayalaya', 'adalat', 'lok adalat'
    ]
    
    has_legal_keyword = any(keyword in name_lower for keyword in legal_keywords)
    
    # If tags exist, check amenity
    if tags:
        amenity = tags.get('amenity', '').lower()
        if amenity == 'courthouse':
            return True
    
    # Accept if has legal keywords
    if has_legal_keyword:
        return True
    
    # If name just says "court" but has courthouse amenity tag, accept
    if tags and tags.get('amenity') == 'courthouse' and 'court' in name_lower:
        return True
    
    # Reject generic "court" without legal context
    if name_lower == 'court' or name_lower == 'courthouse':
        return False
    
    return False


def get_court_type(name: str, tags: dict = None) -> str:
    """Determine court type from name or OSM tags"""
    name_lower = name.lower() if name else ""
    
    # Check OSM tags first
    if tags:
        amenity = tags.get('amenity', '').lower()
        if amenity == 'courthouse':
            # Try to determine specific type from name
            if 'supreme' in name_lower:
                return 'Supreme Court'
            elif 'high' in name_lower:
                return 'High Court'
            elif 'district' in name_lower:
                return 'District Court'
            elif 'session' in name_lower:
                return 'Sessions Court'
            return 'Court'
    
    # Fallback to name-based detection
    if 'supreme' in name_lower:
        return 'Supreme Court'
    elif 'high' in name_lower:
        return 'High Court'
    elif 'district' in name_lower:
        return 'District Court'
    elif 'session' in name_lower or 'sessions' in name_lower:
        return 'Sessions Court'
    elif 'magistrate' in name_lower:
        return 'Magistrate Court'
    elif 'consumer' in name_lower:
        return 'Consumer Court'
    elif 'civil' in name_lower:
        return 'Civil Court'
    elif 'family' in name_lower:
        return 'Family Court'
    elif 'small cause' in name_lower:
        return 'Small Causes Court'
    elif 'tribunal' in name_lower:
        return 'Tribunal'
    else:
        return 'Court'


async def geocode_location(location: str) -> tuple:
    """Convert location string to latitude and longitude using Nominatim"""
    try:
        location_data = geolocator.geocode(location, country_codes='in')
        if location_data:
            return location_data.latitude, location_data.longitude, location_data.address
        
        raise HTTPException(status_code=404, detail=f"Location '{location}' not found in India")
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Geocoding error: {str(e)}")


async def search_courts_overpass(latitude: float, longitude: float, radius_km: int = 10) -> List[dict]:
    """
    Search for LEGAL courthouses only using Overpass API (OpenStreetMap)
    Filters out sports courts and other non-legal venues
    """
    try:
        # Convert radius to meters
        radius_meters = radius_km * 1000
        
        # Overpass API query - ONLY for legal courthouses
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        # More specific query for legal courthouses only
        overpass_query = f"""
        [out:json][timeout:25];
        (
          // Only nodes/ways/relations with amenity=courthouse
          node["amenity"="courthouse"](around:{radius_meters},{latitude},{longitude});
          way["amenity"="courthouse"](around:{radius_meters},{latitude},{longitude});
          relation["amenity"="courthouse"](around:{radius_meters},{latitude},{longitude});
          
          // Buildings tagged as courthouse
          node["building"="courthouse"](around:{radius_meters},{latitude},{longitude});
          way["building"="courthouse"](around:{radius_meters},{latitude},{longitude});
          
          // Explicitly tagged judicial buildings
          node["building"="government"]["government"="judiciary"](around:{radius_meters},{latitude},{longitude});
          way["building"="government"]["government"="judiciary"](around:{radius_meters},{latitude},{longitude});
        );
        out center;
        """
        
        response = requests.post(
            overpass_url,
            data={'data': overpass_query},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            return data.get('elements', [])
        else:
            print(f"Overpass API error: {response.status_code}")
            return []
    
    except Exception as e:
        print(f"Overpass API error: {str(e)}")
        return []


def get_fallback_courts() -> List[dict]:
    """Comprehensive fallback court data for major Indian cities - LEGAL COURTS ONLY"""
    fallback_courts = [
        # DELHI
        {
            'name': 'Supreme Court of India',
            'address': 'Tilak Marg, New Delhi, Delhi 110001',
            'lat': 28.6173,
            'lng': 77.2410,
            'phone': '+91-11-23388922',
            'type': 'Supreme Court'
        },
        {
            'name': 'Delhi High Court',
            'address': 'Sher Shah Road, New Delhi, Delhi 110003',
            'lat': 28.6261,
            'lng': 77.2410,
            'phone': '+91-11-23782404',
            'type': 'High Court'
        },
        {
            'name': 'Tis Hazari Courts Complex',
            'address': 'Tis Hazari, Delhi 110054',
            'lat': 28.6699,
            'lng': 77.2232,
            'phone': '+91-11-23940732',
            'type': 'District Court'
        },
        {
            'name': 'Saket District Court',
            'address': 'Saket, New Delhi, Delhi 110017',
            'lat': 28.5244,
            'lng': 77.2066,
            'phone': '+91-11-29536000',
            'type': 'District Court'
        },
        {
            'name': 'Patiala House Courts',
            'address': 'Tilak Marg, New Delhi, Delhi 110001',
            'lat': 28.6132,
            'lng': 77.2183,
            'phone': '+91-11-23386011',
            'type': 'District Court'
        },
        {
            'name': 'Karkardooma Courts',
            'address': 'Karkardooma, Delhi 110092',
            'lat': 28.6519,
            'lng': 77.2993,
            'type': 'District Court'
        },
        {
            'name': 'Rohini Courts Complex',
            'address': 'Rohini, Delhi 110085',
            'lat': 28.7458,
            'lng': 77.0677,
            'type': 'District Court'
        },
        {
            'name': 'Dwarka Courts',
            'address': 'Dwarka, New Delhi, Delhi 110075',
            'lat': 28.5921,
            'lng': 77.0460,
            'type': 'District Court'
        },
        
        # MUMBAI
        {
            'name': 'Bombay High Court',
            'address': 'Fort, Mumbai, Maharashtra 400001',
            'lat': 18.9292,
            'lng': 72.8346,
            'phone': '+91-22-22621685',
            'type': 'High Court'
        },
        {
            'name': 'City Civil Court, Mumbai',
            'address': 'DN Road, Fort, Mumbai 400001',
            'lat': 18.9321,
            'lng': 72.8349,
            'type': 'Civil Court'
        },
        {
            'name': 'Andheri Metropolitan Magistrate Court',
            'address': 'Andheri West, Mumbai, Maharashtra 400058',
            'lat': 19.1197,
            'lng': 72.8464,
            'type': 'Magistrate Court'
        },
        {
            'name': 'Bandra Metropolitan Magistrate Court',
            'address': 'Bandra East, Mumbai, Maharashtra 400051',
            'lat': 19.0596,
            'lng': 72.8421,
            'type': 'Magistrate Court'
        },
        {
            'name': 'Esplanade Court',
            'address': 'Esplanade, Mumbai, Maharashtra 400001',
            'lat': 18.9320,
            'lng': 72.8347,
            'type': 'Magistrate Court'
        },
        
        # BANGALORE
        {
            'name': 'Karnataka High Court',
            'address': 'Ambedkar Veedhi, Bengaluru, Karnataka 560001',
            'lat': 12.9767,
            'lng': 77.5905,
            'phone': '+91-80-22212121',
            'type': 'High Court'
        },
        {
            'name': 'City Civil Court',
            'address': 'Mayo Hall, MG Road, Bengaluru 560001',
            'lat': 12.9750,
            'lng': 77.6042,
            'type': 'Civil Court'
        },
        {
            'name': 'Bangalore City Civil and Sessions Court',
            'address': 'KR Market, Bengaluru, Karnataka 560002',
            'lat': 12.9626,
            'lng': 77.5750,
            'type': 'Sessions Court'
        },
        {
            'name': 'Jayanagar Court Complex',
            'address': 'Jayanagar 4th Block, Bengaluru 560041',
            'lat': 12.9250,
            'lng': 77.5920,
            'type': 'District Court'
        },
        
        # CHENNAI
        {
            'name': 'Madras High Court',
            'address': 'High Court Buildings, Chennai, Tamil Nadu 600104',
            'lat': 13.0878,
            'lng': 80.2868,
            'phone': '+91-44-25345444',
            'type': 'High Court'
        },
        {
            'name': 'Chennai City Civil Court',
            'address': 'Parry\'s Corner, Chennai, Tamil Nadu 600001',
            'lat': 13.0915,
            'lng': 80.2847,
            'type': 'Civil Court'
        },
        {
            'name': 'Egmore Court',
            'address': 'Egmore, Chennai, Tamil Nadu 600008',
            'lat': 13.0732,
            'lng': 80.2609,
            'type': 'District Court'
        },
        {
            'name': 'Saidapet Court',
            'address': 'Saidapet, Chennai, Tamil Nadu 600015',
            'lat': 13.0214,
            'lng': 80.2231,
            'type': 'District Court'
        },
        
        # KOLKATA
        {
            'name': 'Calcutta High Court',
            'address': '3, Esplanade Row, Kolkata, West Bengal 700001',
            'lat': 22.5645,
            'lng': 88.3477,
            'phone': '+91-33-22435241',
            'type': 'High Court'
        },
        {
            'name': 'Alipore Court',
            'address': 'Alipore, Kolkata, West Bengal 700027',
            'lat': 22.5336,
            'lng': 88.3316,
            'type': 'District Court'
        },
        {
            'name': 'Bankshall Court',
            'address': 'Bankshall Street, Kolkata, West Bengal 700001',
            'lat': 22.5697,
            'lng': 88.3514,
            'type': 'Civil Court'
        },
        {
            'name': 'Barasat Court',
            'address': 'Barasat, North 24 Parganas, West Bengal 700124',
            'lat': 22.7210,
            'lng': 88.4810,
            'type': 'District Court'
        },
        
        # HYDERABAD
        {
            'name': 'Telangana High Court',
            'address': 'High Court Road, Hyderabad, Telangana 500195',
            'lat': 17.4094,
            'lng': 78.4784,
            'phone': '+91-40-23452200',
            'type': 'High Court'
        },
        {
            'name': 'Nampally Courts',
            'address': 'Nampally, Hyderabad, Telangana 500001',
            'lat': 17.3850,
            'lng': 78.4639,
            'type': 'District Court'
        },
        {
            'name': 'LB Nagar Court',
            'address': 'LB Nagar, Hyderabad, Telangana 500074',
            'lat': 17.3456,
            'lng': 78.5522,
            'type': 'District Court'
        },
        
        # PUNE
        {
            'name': 'Pune District Court',
            'address': 'Shivajinagar, Pune, Maharashtra 411005',
            'lat': 18.5314,
            'lng': 73.8466,
            'type': 'District Court'
        },
        {
            'name': 'Pune Civil Court',
            'address': 'Shivajinagar, Pune, Maharashtra 411004',
            'lat': 18.5320,
            'lng': 73.8450,
            'type': 'Civil Court'
        },
        
        # AHMEDABAD
        {
            'name': 'Gujarat High Court',
            'address': 'Sola, Ahmedabad, Gujarat 380060',
            'lat': 23.0678,
            'lng': 72.5394,
            'phone': '+91-79-23251501',
            'type': 'High Court'
        },
        {
            'name': 'Ahmedabad City Civil Court',
            'address': 'Mirzapur, Ahmedabad, Gujarat 380001',
            'lat': 23.0245,
            'lng': 72.5847,
            'type': 'Civil Court'
        },
        
        # JAIPUR
        {
            'name': 'Rajasthan High Court',
            'address': 'Jaipur, Rajasthan 302001',
            'lat': 26.9196,
            'lng': 75.8070,
            'phone': '+91-141-2227532',
            'type': 'High Court'
        },
        {
            'name': 'Jaipur District Court',
            'address': 'Jaipur, Rajasthan 302005',
            'lat': 26.9124,
            'lng': 75.7873,
            'type': 'District Court'
        },
        
        # LUCKNOW
        {
            'name': 'Allahabad High Court (Lucknow Bench)',
            'address': 'Lucknow, Uttar Pradesh 226001',
            'lat': 26.8489,
            'lng': 80.9462,
            'type': 'High Court'
        },
        {
            'name': 'Lucknow District Court',
            'address': 'Qaiserbagh, Lucknow, Uttar Pradesh 226001',
            'lat': 26.8467,
            'lng': 80.9462,
            'type': 'District Court'
        },
        
        # CHANDIGARH
        {
            'name': 'Punjab and Haryana High Court',
            'address': 'Sector 1, Chandigarh 160001',
            'lat': 30.7550,
            'lng': 76.8030,
            'phone': '+91-172-2740245',
            'type': 'High Court'
        },
        {
            'name': 'Chandigarh District Court',
            'address': 'Sector 43, Chandigarh 160022',
            'lat': 30.7124,
            'lng': 76.7654,
            'type': 'District Court'
        },
        
        # KOCHI
        {
            'name': 'Kerala High Court',
            'address': 'Ernakulam, Kochi, Kerala 682031',
            'lat': 9.9674,
            'lng': 76.2814,
            'phone': '+91-484-2395537',
            'type': 'High Court'
        },
        
        # PATNA
        {
            'name': 'Patna High Court',
            'address': 'Patna, Bihar 800001',
            'lat': 25.6093,
            'lng': 85.1376,
            'phone': '+91-612-2235145',
            'type': 'High Court'
        },
        
        # BHOPAL
        {
            'name': 'Madhya Pradesh High Court',
            'address': 'Bhopal, Madhya Pradesh 462003',
            'lat': 23.2369,
            'lng': 77.4008,
            'phone': '+91-755-2661011',
            'type': 'High Court'
        }
    ]
    
    return fallback_courts


@router.get("/nearby", response_model=CourtsResponse)
async def get_nearby_courts(
    location: Optional[str] = Query(None, description="Location name (e.g., 'Chennai', 'Mumbai')"),
    latitude: Optional[float] = Query(None, description="User's latitude"),
    longitude: Optional[float] = Query(None, description="User's longitude"),
    radius_km: int = Query(10, ge=1, le=50, description="Search radius in kilometers")
):
    """
    Get nearby LEGAL courts only (filters out sports courts, basketball courts, etc.)
    
    - **location**: City or area name (used if lat/lng not provided)
    - **latitude**: User's latitude coordinate
    - **longitude**: User's longitude coordinate
    - **radius_km**: Search radius in kilometers (default: 10km, max: 50km)
    
    Uses OpenStreetMap/Overpass API - completely free, no API key required
    """
    
    # Determine user coordinates
    if latitude and longitude:
        user_lat = latitude
        user_lng = longitude
        location_name = f"{latitude}, {longitude}"
        
        # Try to get location name from coordinates
        try:
            location_data = geolocator.reverse(f"{latitude}, {longitude}", language='en')
            if location_data:
                location_name = location_data.address
        except:
            pass
    
    elif location:
        user_lat, user_lng, location_name = await geocode_location(location)
    
    else:
        raise HTTPException(
            status_code=400, 
            detail="Either 'location' or both 'latitude' and 'longitude' must be provided"
        )
    
    courts_list = []
    
    # Try OpenStreetMap Overpass API first
    osm_courts = await search_courts_overpass(user_lat, user_lng, radius_km)
    
    if osm_courts:
        for place in osm_courts:
            try:
                # Get coordinates
                if 'lat' in place and 'lon' in place:
                    place_lat = float(place['lat'])
                    place_lng = float(place['lon'])
                elif 'center' in place:
                    place_lat = float(place['center']['lat'])
                    place_lng = float(place['center']['lon'])
                else:
                    continue
                
                # Calculate distance
                distance = calculate_distance(user_lat, user_lng, place_lat, place_lng)
                
                # Only include courts within radius
                if distance <= radius_km:
                    tags = place.get('tags', {})
                    court_name = tags.get('name', tags.get('operator', 'Court'))
                    
                    # ✅ CRITICAL: Validate this is actually a legal courthouse
                    if not is_valid_courthouse(court_name, tags):
                        print(f"   ❌ Filtered out: '{court_name}' (not a legal courthouse)")
                        continue
                    
                    # Build address
                    address_parts = []
                    if 'addr:street' in tags:
                        address_parts.append(tags['addr:street'])
                    if 'addr:city' in tags:
                        address_parts.append(tags['addr:city'])
                    if 'addr:postcode' in tags:
                        address_parts.append(tags['addr:postcode'])
                    
                    address = ', '.join(address_parts) if address_parts else 'Address not available'
                    
                    courts_list.append(Court(
                        name=court_name,
                        address=address,
                        latitude=place_lat,
                        longitude=place_lng,
                        distance_km=distance,
                        phone=tags.get('phone'),
                        court_type=get_court_type(court_name, tags),
                        osm_id=str(place.get('id', '')),
                        openstreetmap_url=f"https://www.openstreetmap.org/?mlat={place_lat}&mlon={place_lng}#map=18/{place_lat}/{place_lng}"
                    ))
                    print(f"   ✅ Valid courthouse: '{court_name}'")
            except Exception as e:
                print(f"Error processing OSM court: {str(e)}")
                continue
    
    # Fallback to static court database if OSM returns insufficient results
    if len(courts_list) < 3:
        fallback_courts = get_fallback_courts()
        
        for court in fallback_courts:
            distance = calculate_distance(
                user_lat, user_lng, 
                court['lat'], court['lng']
            )
            
            # Only include courts within reasonable distance (100km for fallback)
            if distance <= 100:
                # Check if already exists in OSM results
                exists = any(
                    c.name == court['name'] for c in courts_list
                )
                
                if not exists:
                    courts_list.append(Court(
                        name=court['name'],
                        address=court['address'],
                        latitude=court['lat'],
                        longitude=court['lng'],
                        distance_km=distance,
                        phone=court.get('phone'),
                        court_type=court.get('type', 'Court'),
                        openstreetmap_url=f"https://www.openstreetmap.org/?mlat={court['lat']}&mlon={court['lng']}#map=18/{court['lat']}/{court['lng']}"
                    ))
    
    # Sort by distance
    courts_list.sort(key=lambda x: x.distance_km)
    
    # Limit results
    courts_list = courts_list[:20]
    
    if not courts_list:
        raise HTTPException(
            status_code=404,
            detail=f"No legal courts found within {radius_km}km of {location_name}. Try increasing the search radius."
        )
    
    return CourtsResponse(
        courts=courts_list,
        location_name=location_name,
        user_latitude=user_lat,
        user_longitude=user_lng,
        total_found=len(courts_list)
    )


@router.get("/types")
async def get_court_types():
    """Get list of court types available in India"""
    return {
        "court_types": [
            "Supreme Court",
            "High Court",
            "District Court",
            "Sessions Court",
            "Magistrate Court",
            "Consumer Court",
            "Civil Court",
            "Family Court",
            "Small Causes Court",
            "Tribunal"
        ]
    }