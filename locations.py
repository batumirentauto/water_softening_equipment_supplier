"""
Comprehensive list of all 50 US States + DC and their top metropolitan areas / cities.
Provides structured location search matrices to maximize Water Softening Equipment Supplier discovery nationwide.
"""

from typing import List, Dict
from config import niche

US_STATES_AND_CITIES: Dict[str, List[str]] = {
    "AL": ["Birmingham", "Huntsville", "Mobile", "Montgomery", "Tuscaloosa", "Auburn"],
    "AK": ["Anchorage", "Fairbanks", "Juneau", "Wasilla"],
    "AZ": ["Phoenix", "Tucson", "Mesa", "Chandler", "Scottsdale", "Gilbert", "Tempe", "Glendale"],
    "AR": ["Little Rock", "Fayetteville", "Fort Smith", "Springdale", "Jonesboro", "Bentonville"],
    "CA": [
        "Los Angeles", "San Diego", "San Jose", "San Francisco", "Fresno",
        "Sacramento", "Long Beach", "Oakland", "Bakersfield", "Anaheim",
        "Riverside", "Irvine", "Santa Ana", "San Bernardino", "Modesto", "San Mateo"
    ],
    "CO": ["Denver", "Colorado Springs", "Aurora", "Fort Collins", "Lakewood", "Boulder", "Thornton"],
    "CT": ["Bridgeport", "New Haven", "Stamford", "Hartford", "Waterbury", "Norwalk", "Danbury"],
    "DE": ["Wilmington", "Dover", "Newark", "Middletown", "Rehoboth Beach"],
    "DC": ["Washington DC"],
    "FL": [
        "Miami", "Tampa", "Orlando", "Jacksonville", "St. Petersburg",
        "Fort Lauderdale", "Tallahassee", "Cape Coral", "Sarasota", "Naples",
        "Gainesville", "West Palm Beach", "Pensacola", "Clearwater", "Lakeland"
    ],
    "GA": ["Atlanta", "Augusta", "Columbus", "Macon", "Savannah", "Athens", "Sandy Springs", "Roswell", "Alpharetta"],
    "HI": ["Honolulu", "Pearl City", "Hilo", "Kailua"],
    "ID": ["Boise", "Meridian", "Nampa", "Idaho Falls", "Caldwell", "Coeur d'Alene"],
    "IL": ["Chicago", "Aurora", "Naperville", "Joliet", "Rockford", "Springfield", "Peoria", "Elgin"],
    "IN": ["Indianapolis", "Fort Wayne", "Evansville", "South Bend", "Carmel", "Fishers", "Bloomington"],
    "IA": ["Des Moines", "Cedar Rapids", "Davenport", "Sioux City", "Iowa City", "Waterloo", "Ames"],
    "KS": ["Wichita", "Overland Park", "Kansas City", "Olathe", "Topeka", "Lawrence"],
    "KY": ["Louisville", "Lexington", "Bowling Green", "Owensboro", "Covington"],
    "LA": ["New Orleans", "Baton Rouge", "Shreveport", "Lafayette", "Lake Charles", "Metairie"],
    "ME": ["Portland", "Lewiston", "Bangor", "South Portland", "Auburn"],
    "MD": ["Baltimore", "Columbia", "Germantown", "Silver Spring", "Waldorf", "Frederick", "Rockville", "Bethesda"],
    "MA": ["Boston", "Worcester", "Springfield", "Cambridge", "Lowell", "Brockton", "Quincy", "Newton"],
    "MI": ["Detroit", "Grand Rapids", "Warren", "Sterling Heights", "Ann Arbor", "Lansing", "Flint", "Troy"],
    "MN": ["Minneapolis", "St. Paul", "Rochester", "Duluth", "Bloomington", "Brooklyn Park", "Plymouth"],
    "MS": ["Jackson", "Gulfport", "Southaven", "Hattiesburg", "Biloxi", "Meridian"],
    "MO": ["Kansas City", "St. Louis", "Springfield", "Columbia", "Independence", "Lee's Summit"],
    "MT": ["Billings", "Missoula", "Great Falls", "Bozeman", "Helena"],
    "NE": ["Omaha", "Lincoln", "Bellevue", "Grand Island", "Kearney"],
    "NV": ["Las Vegas", "Henderson", "Reno", "North Las Vegas", "Sparks"],
    "NH": ["Manchester", "Nashua", "Concord", "Dover", "Rochester"],
    "NJ": ["Newark", "Jersey City", "Paterson", "Elizabeth", "Edison", "Woodbridge", "Lakewood", "Toms River", "Cherry Hill"],
    "NM": ["Albuquerque", "Las Cruces", "Rio Rancho", "Santa Fe", "Roswell"],
    "NY": [
        "New York", "Buffalo", "Rochester", "Yonkers", "Syracuse",
        "Albany", "White Plains", "Long Island", "Hempstead", "Islip"
    ],
    "NC": ["Charlotte", "Raleigh", "Greensboro", "Durham", "Winston-Salem", "Fayetteville", "Cary", "Wilmington", "Asheville"],
    "ND": ["Fargo", "Bismarck", "Grand Forks", "Minot"],
    "OH": ["Columbus", "Cleveland", "Cincinnati", "Toledo", "Akron", "Dayton", "Canton"],
    "OK": ["Oklahoma City", "Tulsa", "Norman", "Broken Arrow", "Edmond", "Lawton"],
    "OR": ["Portland", "Eugene", "Salem", "Gresham", "Hillsboro", "Beaverton", "Bend"],
    "PA": ["Philadelphia", "Pittsburgh", "Allentown", "Reading", "Erie", "Scranton", "Bethlehem", "Lancaster"],
    "RI": ["Providence", "Warwick", "Cranston", "Pawtucket", "East Providence"],
    "SC": ["Charleston", "Columbia", "Greenville", "Mount Pleasant", "Rock Hill", "Myrtle Beach", "Summerville"],
    "SD": ["Sioux Falls", "Rapid City", "Aberdeen", "Brookings"],
    "TN": ["Nashville", "Memphis", "Knoxville", "Chattanooga", "Clarksville", "Murfreesboro", "Franklin"],
    "TX": [
        "Houston", "San Antonio", "Dallas", "Austin", "Fort Worth",
        "El Paso", "Arlington", "Plano", "Lubbock", "Irving",
        "Frisco", "McKinney", "The Woodlands", "Round Rock"
    ],
    "UT": ["Salt Lake City", "West Valley City", "Provo", "West Jordan", "Orem", "Sandy", "Ogden"],
    "VT": ["Burlington", "South Burlington", "Rutland", "Barre"],
    "VA": ["Virginia Beach", "Norfolk", "Chesapeake", "Richmond", "Newport News", "Alexandria", "Arlington", "Roanoke"],
    "WA": ["Seattle", "Spokane", "Tacoma", "Vancouver", "Bellevue", "Kent", "Everett", "Renton", "Olympia"],
    "WV": ["Charleston", "Huntington", "Morgantown", "Parkersburg", "Wheeling"],
    "WI": ["Milwaukee", "Madison", "Green Bay", "Kenosha", "Racine", "Appleton", "Waukesha"],
    "WY": ["Cheyenne", "Casper", "Laramie", "Gillette"]
}

SEARCH_TEMPLATES: List[str] = niche.core_templates


def generate_search_targets(
    states: List[str] = None,
    max_cities_per_state: int = None,
    extended: bool = False,
    priority_only: bool = False,
) -> List[Dict[str, str]]:
    """
    Generates a list of targeted search items:
    [{'state': 'FL', 'city': 'Tampa', 'query': 'land surveyor Tampa FL'}, ...]
    """
    targets = []
    if states:
        selected_states = states
    elif priority_only:
        selected_states = niche.priority_states
    else:
        selected_states = list(US_STATES_AND_CITIES.keys())

    templates = list(niche.core_templates)
    if extended:
        templates.extend(niche.extended_templates)

    for state in selected_states:
        state_upper = state.upper()
        if state_upper not in US_STATES_AND_CITIES:
            continue
        cities = US_STATES_AND_CITIES[state_upper]
        if max_cities_per_state:
            cities = cities[:max_cities_per_state]

        for city in cities:
            for tmpl in templates:
                query = tmpl.format(city=city, state=state_upper)
                targets.append({
                    "state": state_upper,
                    "city": city,
                    "query": query
                })
    return targets
