"""
Dubai real estate domain knowledge.
Neighbourhood descriptions, lifestyle context, selling points, and
platform-specific templates for the world's most active property market.
"""

# ── Neighbourhood profiles ─────────────────────────────────────────────────────
# Used to add authentic local context to listings — no generic descriptions.
DUBAI_NEIGHBOURHOODS = {
    "downtown_dubai": {
        "display_name": "Downtown Dubai",
        "lifestyle": "Urban luxury at the heart of the city. Burj Khalifa and Dubai Mall at your doorstep.",
        "buyer_profile": "High-net-worth individuals, professionals, international investors",
        "highlights": [
            "Walking distance to Burj Khalifa and Dubai Fountain",
            "Dubai Mall — world's largest mall — minutes away",
            "Central location with easy access to Sheikh Zayed Road",
            "Vibrant dining and entertainment scene",
            "Strong rental demand from corporate tenants",
        ],
        "property_types": ["apartment", "penthouse", "hotel_apartment"],
        "avg_service_charge": "AED 25–35 per sqft/year",
    },
    "dubai_marina": {
        "display_name": "Dubai Marina",
        "lifestyle": "Waterfront living with a buzzing promenade, yacht clubs, and a cosmopolitan community.",
        "buyer_profile": "Expat professionals, young families, short-term rental investors",
        "highlights": [
            "Direct marina views and waterfront promenade",
            "Tram and Metro connectivity",
            "JBR Beach within walking distance",
            "Hundreds of dining and nightlife options",
            "High Airbnb/short-term rental yield",
        ],
        "property_types": ["apartment", "penthouse", "studio"],
        "avg_service_charge": "AED 15–22 per sqft/year",
    },
    "palm_jumeirah": {
        "display_name": "Palm Jumeirah",
        "lifestyle": "Dubai's most iconic address. Exclusive island living with private beach access.",
        "buyer_profile": "Ultra high-net-worth, celebrity buyers, luxury investors",
        "highlights": [
            "Private beach access for most properties",
            "Iconic Palm Jumeirah address — globally recognised",
            "Home to Atlantis, Nakheel Mall, and top-tier hotels",
            "Capital appreciation historically strong",
            "Monorail and ferry connections to mainland",
        ],
        "property_types": ["villa", "townhouse", "apartment", "penthouse"],
        "avg_service_charge": "AED 20–45 per sqft/year",
    },
    "business_bay": {
        "display_name": "Business Bay",
        "lifestyle": "Dubai's commercial and residential hub. Canal views, modern towers, city energy.",
        "buyer_profile": "Investors, young professionals, corporate tenants",
        "highlights": [
            "Dubai Canal views from many units",
            "Metro connected via Business Bay station",
            "Minutes from Downtown Dubai",
            "Strong rental yields (6–8% typical)",
            "Rapidly developing dining and retail scene",
        ],
        "property_types": ["apartment", "studio", "office"],
        "avg_service_charge": "AED 15–20 per sqft/year",
    },
    "jumeirah_village_circle": {
        "display_name": "Jumeirah Village Circle (JVC)",
        "lifestyle": "Affordable, community-focused living. Great value for families and first-time buyers.",
        "buyer_profile": "First-time buyers, budget-conscious investors, families",
        "highlights": [
            "One of Dubai's most affordable freehold areas",
            "Family-friendly with parks and schools nearby",
            "Strong rental demand from mid-market tenants",
            "Good connectivity to Sheikh Mohammed Bin Zayed Road",
            "New retail and F&B options expanding rapidly",
        ],
        "property_types": ["apartment", "townhouse", "villa", "studio"],
        "avg_service_charge": "AED 10–15 per sqft/year",
    },
    "arabian_ranches": {
        "display_name": "Arabian Ranches",
        "lifestyle": "Established villa community with golf course. Quiet, suburban, family-first.",
        "buyer_profile": "Families with children, professionals seeking suburban lifestyle",
        "highlights": [
            "Gated community with 24/7 security",
            "Arabian Ranches Golf Club on-site",
            "Top international schools nearby",
            "Large plots and private gardens",
            "Community pools and sports facilities",
        ],
        "property_types": ["villa", "townhouse"],
        "avg_service_charge": "AED 8–12 per sqft/year",
    },
    "difc": {
        "display_name": "Dubai International Financial Centre (DIFC)",
        "lifestyle": "Prestige address. Dubai's financial heart with world-class restaurants and galleries.",
        "buyer_profile": "Finance professionals, corporate executives, high-end investors",
        "highlights": [
            "DIFC address — premium for finance sector tenants",
            "Gate Avenue — luxury retail and dining destination",
            "Proximity to federal courts and business HQ",
            "Excellent capital preservation historically",
            "Walking distance to Downtown Dubai",
        ],
        "property_types": ["apartment", "penthouse"],
        "avg_service_charge": "AED 30–45 per sqft/year",
    },
    "emaar_beachfront": {
        "display_name": "Emaar Beachfront",
        "lifestyle": "Private island. Direct beach access, resort-style amenities, master-planned by Emaar.",
        "buyer_profile": "Luxury buyers, holiday home investors, high-net-worth individuals",
        "highlights": [
            "Private 1.5km beach — residents only",
            "Sea views from most units",
            "Emaar-managed quality assurance",
            "Connected to Dubai Marina and Sheikh Zayed Road",
            "High short-term rental appeal",
        ],
        "property_types": ["apartment", "penthouse"],
        "avg_service_charge": "AED 20–30 per sqft/year",
    },
    "creek_harbour": {
        "display_name": "Dubai Creek Harbour",
        "lifestyle": "Next-generation Dubai. Waterfront master development set to host the world's new tallest tower.",
        "buyer_profile": "Forward-thinking investors, off-plan buyers, long-term hold strategy",
        "highlights": [
            "Home to the upcoming Dubai Creek Tower (taller than Burj Khalifa)",
            "Ras Al Khor Wildlife Sanctuary views",
            "Emaar master development — high build quality",
            "Strong off-plan capital gains potential",
            "Direct Creek and skyline views",
        ],
        "property_types": ["apartment", "penthouse", "townhouse"],
        "avg_service_charge": "AED 15–22 per sqft/year",
    },
    "other": {
        "display_name": "Dubai",
        "lifestyle": "Dubai real estate — one of the world's most dynamic and cosmopolitan property markets.",
        "buyer_profile": "Local residents, GCC investors, international buyers",
        "highlights": [
            "0% income tax and capital gains tax",
            "Strong rental yields compared to global markets",
            "World-class infrastructure and lifestyle",
            "Golden Visa eligibility for qualifying properties",
            "AED currency pegged to USD — stable investment",
        ],
        "property_types": ["apartment", "villa", "townhouse", "penthouse", "studio"],
        "avg_service_charge": "Varies by community",
    },
}


# ── Platform templates ─────────────────────────────────────────────────────────
PLATFORM_CONFIGS = {
    "property_finder": {
        "name": "Property Finder",
        "title_max": 100,
        "description_max": 5000,
        "tone": "professional, detailed, search-optimised",
        "instructions": (
            "Write for Property Finder UAE. Lead with the most important feature in the title. "
            "Description should be detailed: layout, views, finishes, building amenities, community. "
            "Include Dubai-relevant keywords buyers search for. "
            "Structure: opening hook → key features → lifestyle → investment angle → CTA."
        ),
    },
    "bayut": {
        "name": "Bayut",
        "title_max": 80,
        "description_max": 4000,
        "tone": "descriptive, neighbourhood-focused, slightly lifestyle-forward",
        "instructions": (
            "Write for Bayut UAE. Similar to Property Finder but lean more into lifestyle and neighbourhood context. "
            "Buyers on Bayut research areas heavily — give them rich local detail. "
            "SEO-friendly but written for humans."
        ),
    },
    "dubizzle": {
        "name": "Dubizzle",
        "title_max": 70,
        "description_max": 3000,
        "tone": "practical, clear, value-forward",
        "instructions": (
            "Write for Dubizzle. More casual than Property Finder. "
            "Lead with value and practical details. "
            "Dubai expat audience — focus on what matters day-to-day: commute, schools, parking, lease flexibility."
        ),
    },
    "instagram_caption": {
        "name": "Instagram",
        "title_max": 0,  # no title, just caption
        "description_max": 2000,
        "tone": "aspirational, visual, lifestyle-driven",
        "instructions": (
            "Write an Instagram caption for a real estate post. "
            "Paint a picture — what does it feel like to live here? "
            "First line must stop the scroll. Use line breaks and 1-2 relevant emojis. "
            "End with a CTA (DM for details, link in bio). "
            "8-12 hashtags after a blank line."
        ),
    },
    "whatsapp_brief": {
        "name": "WhatsApp Brief",
        "title_max": 0,
        "description_max": 800,
        "tone": "punchy, mobile-friendly, conversational",
        "instructions": (
            "Write a WhatsApp message an agent sends to a prospect. "
            "Short, scannable, no markdown. "
            "Key details only: property type, size, price, location, 2-3 best features. "
            "End with a direct question or CTA."
        ),
    },
    "email": {
        "name": "Email",
        "title_max": 60,
        "description_max": 1000,
        "tone": "professional, personalised, concise",
        "instructions": (
            "Write a short email from an agent to a prospect. "
            "Subject line is the title field. "
            "Body: 3-4 short paragraphs — introduction, property highlights, why it fits the investor/buyer, CTA. "
            "Professional but not stiff."
        ),
    },
}


def get_neighbourhood(location: str) -> dict:
    """Find the best matching neighbourhood profile for a given location string."""
    location_lower = location.lower()
    for key, profile in DUBAI_NEIGHBOURHOODS.items():
        if key in location_lower or profile["display_name"].lower() in location_lower:
            return profile
    # Fuzzy: check if any key word from neighbourhood name is in location
    for key, profile in DUBAI_NEIGHBOURHOODS.items():
        words = profile["display_name"].lower().split()
        if any(w in location_lower for w in words if len(w) > 3):
            return profile
    return DUBAI_NEIGHBOURHOODS["other"]


def get_platform_config(platform: str) -> dict:
    key = platform.lower().strip()
    if key not in PLATFORM_CONFIGS:
        available = ", ".join(PLATFORM_CONFIGS.keys())
        raise ValueError(f"Unknown platform '{platform}'. Available: {available}")
    return PLATFORM_CONFIGS[key]
