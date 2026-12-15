"""
Indian Bird Species Reference Database
======================================
Authoritative ornithological reference data for bird species recorded in India,
including native residents, winter migrants, summer migrants, and passage visitors.

Reference sources:
- eBird India & Bird Count India (https://ebird.org/india)
- Salim Ali, "The Book of Indian Birds" (Bombay Natural History Society)
- IUCN Red List of Threatened Species (https://www.iucnredlist.org)
- Praveen J. et al., "A checklist of the birds of India" (Indian Birds)

Note on Design:
In accordance with ecological best practices, bird species recognition (visual AI)
is decoupled from migration status. The visual model recognizes the species taxon,
and this reference registry provides the verified ecological status in India.
"""

import io
import html
import datetime
from typing import Dict, Any, List, Optional

try:
    import reportlab
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


INDIAN_BIRDS_DATABASE: Dict[str, Dict[str, Any]] = {
    # -------------------------------------------------------------
    # 1. Iconic Resident Birds of India
    # -------------------------------------------------------------
    "Indian Peafowl": {
        "scientific_name": "Pavo cristatus",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Native year-round resident across most of India. National Bird of India.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Open scrub, deciduous forests, agricultural lands, and village outskirts.",
        "diet": "Omnivorous (seeds, grains, insects, small reptiles).",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'; Wildlife Protection Act (Schedule I)."
    },
    "House Sparrow": {
        "scientific_name": "Passer domesticus",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Widespread resident species closely associated with human settlements across India.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Urban areas, suburban gardens, agricultural villages, farmlands.",
        "diet": "Granivorous; feeds on grains, seeds, and small insects.",
        "reference_source": "eBird India; State of India's Birds Report."
    },
    "Common Myna": {
        "scientific_name": "Acridotheres tristis",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Highly adaptable, abundant year-round resident throughout the Indian subcontinent.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Urban centres, farmlands, open woodlands, scrublands.",
        "diet": "Omnivorous; scavenges on scraps, insects, fruits, and seeds.",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'."
    },
    "Asian Koel": {
        "scientific_name": "Eudynamys scolopaceus",
        "status_in_india": "Resident Breeder / Local Altitudinal Movement",
        "category": "Resident",
        "migration_details": "Common resident cuckoo across India; exhibits local movements according to fruiting seasons.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Canopy of dense trees, gardens, parks, suburban groves.",
        "diet": "Frugivorous (figs, banyan, peepal fruits) and insects.",
        "reference_source": "eBird India; Salim Ali (BNHS)."
    },
    "Red-vented Bulbul": {
        "scientific_name": "Pycnonotus cafer",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Ubiquitous resident across all Indian states up to Himalayan foothills.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Dry scrub, open forest, gardens, orchards, urban roadside plantings.",
        "diet": "Frugivorous and insectivorous; feeds on nectar, berries, spiders.",
        "reference_source": "Handbook of the Birds of India and Pakistan (Ali & Ripley)."
    },
    "Indian Robin": {
        "scientific_name": "Copsychus fulicatus",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Endemic and widespread resident across peninsular India and dry plains.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Dry open scrub, stony areas, cultivated plains, urban borders.",
        "diet": "Insectivorous; ground feeder foraging on termites, ants, beetles.",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'."
    },
    "Black Drongo": {
        "scientific_name": "Dicrurus macrocercus",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Common resident; performs short seasonal movements following agricultural insect swarms.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Agricultural fields, open country, roadside utility poles, open scrub.",
        "diet": "Carnivorous/Insectivorous; aerial flycatcher feeding on grasshoppers, moths, bees.",
        "reference_source": "eBird India Checklist."
    },
    "Rose-ringed Parakeet": {
        "scientific_name": "Psittacula krameri",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Abundant resident parakeet found in nearly every ecological zone of India.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Woodlands, agricultural farmland, parks, urban tall trees.",
        "diet": "Granivorous and frugivorous; grains, fruits, nuts, berries.",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'."
    },
    "White-throated Kingfisher": {
        "scientific_name": "Halcyon smyrnensis",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Abundant resident tree-kingfisher frequently found far from open water bodies.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Paddy fields, pond margins, canals, electric perches, dry scrub, gardens.",
        "diet": "Carnivorous; hunts fish, lizards, frogs, earthworms, large beetles.",
        "reference_source": "eBird India; Salim Ali (BNHS)."
    },
    "Spotted Dove": {
        "scientific_name": "Spilopelia chinensis",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Common, sedentary resident pigeon across Indian plains and hill forests.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Light forests, scrub jungles, agricultural edges, suburban gardens.",
        "diet": "Granivorous; feeds on grass seeds, grains, fallen agricultural seeds.",
        "reference_source": "Handbook of the Birds of India and Pakistan."
    },
    "Indian Grey Hornbill": {
        "scientific_name": "Ocyceros birostris",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Common endemic resident hornbill of the Indian plains, known for cavity nesting in mature fig trees.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Urban parks, mature roadside avenue trees, deciduous forests, rural groves.",
        "diet": "Frugivorous and omnivorous; wild figs (Ficus), berries, insects, small lizards.",
        "reference_source": "State of India's Birds; BNHS."
    },
    "Coppersmith Barbet": {
        "scientific_name": "Psilopogon haemacephalus",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Resident across India; famous for its metronomic 'tuk... tuk... tuk' call.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Gardens, groves, urban green spaces, deciduous open woodlands.",
        "diet": "Frugivorous; specialized in wild figs, drupes, and occasional termites.",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'."
    },
    "Purple Sunbird": {
        "scientific_name": "Cinnyris asiaticus",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Widespread resident nectarivore; males exhibit eclipse plumage during non-breeding seasons.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Dry deciduous scrub, gardens, cultivated areas, flowering hedges.",
        "diet": "Nectarivorous and insectivorous; feeds on flower nectar and small spiders.",
        "reference_source": "eBird India."
    },
    "Greater Coucal": {
        "scientific_name": "Centropus sinensis",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Non-parasitic resident cuckoo; conspicuous ground forager with deep booming call.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Tall grass, thick undergrowth, reedbeds, bamboo brakes, edge of cultivation.",
        "diet": "Carnivorous; feeds on insects, caterpillars, snails, small snakes, eggs.",
        "reference_source": "Salim Ali (BNHS)."
    },
    "Indian Roller": {
        "scientific_name": "Coracias benghalensis",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "State bird of multiple Indian states (Karnataka, Odisha, Telangana). Year-round resident.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Open grassland, agricultural cultivation, highway perches, semi-desert scrub.",
        "diet": "Insectivorous; perches on wires to dive for beetles, grasshoppers, scorpions.",
        "reference_source": "eBird India; Salim Ali."
    },
    "Brahminy Kite": {
        "scientific_name": "Haliastur indus",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Resident raptor associated with coastal waterways, inland lakes, and river estuaries.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Coastal mangrove swamps, estuaries, large rivers, freshwater reservoirs.",
        "diet": "Opportunistic scavenger; dead fish, crabs, carrion, insects.",
        "reference_source": "Raptors of India (BNHS)."
    },
    "Shikra": {
        "scientific_name": "Accipiter badius",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Common, small resident woodland hawk across the entire Indian subcontinent.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Open woods, farmland trees, urban gardens, village groves.",
        "diet": "Carnivorous; hunts garden lizards (Calotes), small birds, rodents, locusts.",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'."
    },
    "Jungle Babbler": {
        "scientific_name": "Argya striata",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Highly gregarious resident bird, popularly called the 'Seven Sisters' for communal foraging.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Dry scrub, village woodlands, bamboo groves, residential gardens.",
        "diet": "Omnivorous; leaf-litter invertebrates, insects, nectar, fallen grains.",
        "reference_source": "Salim Ali (BNHS)."
    },
    "Cattle Egret": {
        "scientific_name": "Bubulcus ibis",
        "status_in_india": "Resident Breeder",
        "category": "Resident",
        "migration_details": "Abundant resident heron; frequently accompanies grazing livestock to feed on disturbed insects.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Pastures, flooded paddy fields, marshes, garbage dumps.",
        "diet": "Insectivorous; grasshoppers, crickets, flies, frogs, ticks.",
        "reference_source": "eBird India."
    },

    # -------------------------------------------------------------
    # 2. Migratory Birds & Seasonal Visitors Recorded in India
    # -------------------------------------------------------------
    "Bar-headed Goose": {
        "scientific_name": "Anser indicus",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Famous trans-Himalayan migrant. Breeds on high-altitude Central Asian lakes (Mongolia, Tibet) and flies over Mount Everest / Himalayas to winter in Indian wetlands (e.g. Koonthankulam, Magadi, Pong Dam).",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Large freshwater wetlands, shallow lakes, reservoirs, river banks, stubble fields.",
        "diet": "Herbivorous; aquatic vegetation, marsh grasses, winter cereal crops.",
        "reference_source": "Salim Ali (BNHS); eBird India; Central Asian Flyway Study."
    },
    "Greater Flamingo": {
        "scientific_name": "Phoenicopterus roseus",
        "status_in_india": "Winter Migrant / Regional Resident Breeder",
        "category": "Migratory",
        "migration_details": "Massive seasonal visitor to Indian coastal wetlands, salt pans, and estuaries. Breeds notably in the Great Rann of Kutch ('Flamingo City'), with winter influxes from the Middle East and Central Asia.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Hypersaline lagoons, salt pans, mudflats, shallow brackish coastal waters.",
        "diet": "Filter-feeder; micro-algae, brine shrimp, aquatic crustaceans, molluscs.",
        "reference_source": "Bombay Natural History Society (BNHS); eBird India."
    },
    "Amur Falcon": {
        "scientific_name": "Falco amurensis",
        "status_in_india": "Passage Migrant",
        "category": "Migratory",
        "migration_details": "Legendary long-distance passage migrant. Breeds in southeastern Siberia and northern China; roosts by the millions at Doyang Lake (Nagaland) and Northeast India during October–November before flying non-stop over the Arabian Sea to Southern Africa.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Forest edges, open grasslands, reservoirs during stopover; roosts in tall trees.",
        "diet": "Insectivorous; feeds primarily on termite swarms and large insects on the wing.",
        "reference_source": "Wildlife Institute of India (WII); Convention on Migratory Species (CMS)."
    },
    "Demoiselle Crane": {
        "scientific_name": "Grus virgo",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Known as 'Kurjan' in folklore. Breeds in Mongolia and Central Eurasia; migrates across the Hindu Kush and Himalayas to winter in northwestern and central India (e.g. Khichan, Rajasthan).",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Desert flatlands, agricultural crop fields, shallow reservoirs, saline flats.",
        "diet": "Omnivorous; sorghum, bajra grains, sprouted seeds, tubers, small insects.",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'; eBird India."
    },
    "Rosy Starling": {
        "scientific_name": "Pastor roseus",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Gregarious winter migrant from Central Asian steppes (Kazakhstan, Afghanistan). Arrives in peninsular and western India in huge flocks from August through April.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Open grasslands, agricultural fields, scrub country, flowering trees.",
        "diet": "Frugivorous, nectarivorous, and insectivorous; locusts, mulberries, neem fruit, nectar.",
        "reference_source": "eBird India; Salim Ali (BNHS)."
    },
    "Northern Shoveler": {
        "scientific_name": "Spatula clypeata",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Widespread winter migrant duck from northern Eurasia. Arrives in large numbers across Indian freshwater tanks, wetlands, and lakes between October and March.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Shallow freshwater wetlands, marshes, reedbeds, open lakes with submerged flora.",
        "diet": "Filter-feeder; uses specialized spatulate bill for zooplankton, seeds, aquatic insects.",
        "reference_source": "Wetlands International; Asian Waterbird Census (AWC); eBird India."
    },
    "Common Teal": {
        "scientific_name": "Anas crecca",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "One of the most abundant wintering dabbling ducks in India, travelling along the Central Asian Flyway from northern Siberia.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Shallow marshes, flooded fields, river margins, village ponds.",
        "diet": "Herbivorous/Invertebrate; wetland grass seeds, aquatic sedges, small snails.",
        "reference_source": "Asian Waterbird Census; BNHS."
    },
    "Ruff": {
        "scientific_name": "Calidris pugnax",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Wader / shorebird breeding in Arctic and sub-Arctic tundra. Winters along the Indian coastline, coastal lagoons (Chilika Lake), and inland wetlands.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Muddy margins of lakes, marshy grasslands, coastal tidal flats, sewage lagoons.",
        "diet": "Invertebrates, worms, insect larvae, aquatic beetles, plant seeds.",
        "reference_source": "eBird India; Salim Ali (BNHS)."
    },
    "Osprey": {
        "scientific_name": "Pandion haliaetus",
        "status_in_india": "Winter Migrant / Rare Resident",
        "category": "Migratory",
        "migration_details": "Specialized fish-eating raptor. Majority seen in India are winter migrants from northern Palearctic breeding grounds, recorded along major reservoirs and coasts.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Large rivers, lakes, reservoirs, coastal lagoons, mangrove estuaries.",
        "diet": "Piscivorous (almost exclusively live fish caught via steep aerial plunges).",
        "reference_source": "Raptor Research & Conservation Foundation; eBird India."
    },
    "Peregrine Falcon": {
        "scientific_name": "Falco peregrinus",
        "status_in_india": "Winter Migrant & Resident Subspecies",
        "category": "Migratory",
        "migration_details": "Both the northern migratory tundra race (Falco peregrinus calidus) winters in India, and the resident Shaheen Falcon (F. p. peregrinator) breeds on rocky cliffs.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Cliffs, river valleys, coastal marshes, tall monuments, high-tension towers.",
        "diet": "Carnivorous; hunts aerial birds (pigeons, parakeets, waterbirds) via high-speed dives.",
        "reference_source": "Salim Ali; Raptors of India."
    },
    "Siberian Stonechat": {
        "scientific_name": "Saxicola maurus",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Breeds across northern Asia and Siberia; winters commonly in northern, central, and peninsular India in open scrub and reedbeds from October to April.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Open grassland, agricultural field edges, scrubby marshes, riverside bushes.",
        "diet": "Insectivorous; pounces on ground insects from low bush or fence perches.",
        "reference_source": "eBird India Checklist."
    },
    "Bluethroat": {
        "scientific_name": "Luscinia svecica",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Small skulking passerine. Migrates from northern Europe and Siberia across the Himalayas to winter in marshy thickets across northern and peninsular India.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Marshy reedbeds, canal vegetation, mustard fields, damp agricultural ditches.",
        "diet": "Insectivorous; searches dense leaf litter for beetles, ants, diptera larvae.",
        "reference_source": "Salim Ali, 'The Book of Indian Birds'."
    },
    "Yellow Wagtail": {
        "scientific_name": "Motacilla flava",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Multiple subspecies migrate along the Central Asian Flyway to winter in wet pastures, sewage ponds, and marshes across India.",
        "iucn_status": "Least Concern (LC)",
        "habitat": "Damp meadows, muddy margins of lakes, livestock grazing grounds, marshes.",
        "diet": "Insectivorous; active runner catching flies, midges, and small beetles.",
        "reference_source": "eBird India; Asian Waterbird Census."
    },
    "Black-tailed Godwit": {
        "scientific_name": "Limosa limosa",
        "status_in_india": "Winter Migrant",
        "category": "Migratory",
        "migration_details": "Large wader that breeds in temperate Eurasian wetlands and winters in Indian coastal mudflats and shallow freshwater reservoirs.",
        "iucn_status": "Near Threatened (NT)",
        "habitat": "Inland wetlands, tidal mudflats, flooded paddy fields, shallow brackish waters.",
        "diet": "Probes mud for polychaete worms, molluscs, crustacea, and aquatic seeds.",
        "reference_source": "IUCN Red List; eBird India; CMS Central Asian Flyway."
    }
}


# Mapping from true taxonomic synonyms / legacy labels to canonical Indian species.
# Biologically distinct species must NOT be merged into Indian species aliases.
TAXONOMIC_ALIASES: Dict[str, str] = {
    "PEACOCK": "Indian Peafowl",
    "INDIAN PEAFOWL": "Indian Peafowl",
    "PAVO CRISTATUS": "Indian Peafowl",
    "HOUSE SPARROW": "House Sparrow",
    "COMMON MYNA": "Common Myna",
    "INDIAN MYNA": "Common Myna",
    "COPPERSMITH BARBET": "Coppersmith Barbet",
    "DEMOISELLE CRANE": "Demoiselle Crane",
    "NORTHERN SHOVELER": "Northern Shoveler",
    "COMMON TEAL": "Common Teal",
    "EURASIAN TEAL": "Common Teal",
    "RED-VENTED BULBUL": "Red-vented Bulbul",
    "ROSE-RINGED PARAKEET": "Rose-ringed Parakeet",
    "GREATER FLAMINGO": "Greater Flamingo",
    "WHITE-THROATED KINGFISHER": "White-throated Kingfisher",
    "PEREGRINE FALCON": "Peregrine Falcon",
    "OSPREY": "Osprey",
    "RUFF": "Ruff",
    "INDIAN GREY HORNBILL": "Indian Grey Hornbill",
    "PURPLE SUNBIRD": "Purple Sunbird",
    "SPOTTED DOVE": "Spotted Dove",
}


def get_canonical_species_name(raw_name: str) -> str:
    """Map a raw model output class to canonical Indian bird species if recognized."""
    upper = raw_name.strip().upper()
    if upper in TAXONOMIC_ALIASES:
        return TAXONOMIC_ALIASES[upper]
    
    # Direct case-insensitive match
    for canonical in INDIAN_BIRDS_DATABASE:
        if canonical.upper() == upper:
            return canonical
            
    return raw_name.strip().title()


def get_species_metadata(species_name: str) -> Optional[Dict[str, Any]]:
    """
    Look up authoritative ornithological reference information for an Indian bird species.
    Returns None if the species is not in the curated Indian reference registry.
    """
    if not species_name:
        return None

    # Check direct match
    if species_name in INDIAN_BIRDS_DATABASE:
        return INDIAN_BIRDS_DATABASE[species_name]
    
    # Check canonical mapping
    canonical = get_canonical_species_name(species_name)
    if canonical in INDIAN_BIRDS_DATABASE:
        return INDIAN_BIRDS_DATABASE[canonical]
    
    # Case-insensitive or partial match fallback
    cleaned = species_name.strip().lower()
    for name, data in INDIAN_BIRDS_DATABASE.items():
        if name.lower() == cleaned:
            return data
    
    return None


def get_all_supported_species() -> List[str]:
    """Return a sorted list of all supported Indian bird species in the registry."""
    return sorted(list(INDIAN_BIRDS_DATABASE.keys()))


def get_category_counts() -> Dict[str, int]:
    """Return the counts of Resident vs Migratory species in the registry."""
    counts = {"Resident": 0, "Migratory": 0}
    for data in INDIAN_BIRDS_DATABASE.values():
        cat = data.get("category", "Resident")
        counts[cat] = counts.get(cat, 0) + 1
    return counts


# =============================================================================
# EXTENDED ORNITHOLOGICAL DOSSIERS & HISTORICAL DISCOVERY DATA (ALL 33 TAXA)
# =============================================================================
SPECIES_EXTENDED_DOSSIERS: Dict[str, Dict[str, Any]] = {
    "Indian Peafowl": {
        "order": "Galliformes",
        "family": "Phasianidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Mor / Mayur | Sanskrit: Mayura | Tamil: Mayil | Kannada: Navilu",
        "body_length": "Male: 100–115 cm (195–225 cm including train); Female: 86–100 cm",
        "wingspan": "130–160 cm",
        "body_mass": "Male: 4.0–6.0 kg; Female: 2.75–4.0 kg",
        "lifespan": "15–20 years in the wild",
        "plumage_and_dimorphism": "Marked sexual dimorphism. Adult male (peacock) possesses iridescent cobalt-blue neck and breast, fan-shaped crest of spatula-tipped feathers, and an elongated upper-tail covert train (150+ feathers) adorned with ocelli (eye-spots). Female (peahen) is brownish-grey with a white belly, metallic green lower neck, and lacks the elongated train.",
        "indian_distribution": "Pan-Indian distribution across plains and peninsular hills up to 1,800 m; particularly abundant in Rajasthan, Gujarat, Haryana, Tamil Nadu, Karnataka, and central Indian deciduous reserves.",
        "vocalizations": "Loud, trumpeting 'may-awe... may-awe' or 'kea-ow' alarm and territorial calls carried over 1–2 km, especially before monsoon showers and at dawn/dusk.",
        "breeding_biology": "Polygynous lek breeder (April–September, peaking in monsoon). Males fan and vibrate their train in courtship dances. Ground-scrape nest lined with dry leaves under thorny scrub; clutch size 4–8 buff-white eggs; incubation 28–30 days by female alone.",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972 (Highest statutory protection)",
        "soib_trend": "Long-term & Current Annual Trend: Rapidly Increasing (+150% range & abundance expansion across India per State of India's Birds 2023)",
        "ecological_role": "Regulates agricultural insect pests, grasshoppers, termites, and small venomous snakes; serves as prey base for apex predators (leopards, tigers, dholes).",
        "discovery_history": "Formally described by Carl Linnaeus in Systema Naturae (10th ed., 1758) as Pavo cristatus (Type locality: India). Documented since Indus Valley pottery (2500 BCE), Ashokan edicts, and scientifically catalogued by T.C. Jerdon (1864) and Dr. Salim Ali (BNHS). Designated National Bird of India in 1963."
    },
    "House Sparrow": {
        "order": "Passeriformes",
        "family": "Passeridae",
        "authority": "Linnaeus, 1758 (Indian subspecies: P. d. indicus, Jardine & Selby, 1831)",
        "vernacular_names": "Hindi: Gauraiya | Tamil: Chittukuruvi | Kannada: Gubbachi | Bengali: Charui",
        "body_length": "14–16 cm",
        "wingspan": "19–25 cm",
        "body_mass": "24–38 g",
        "lifespan": "3–5 years in the wild (max recorded >12 years)",
        "plumage_and_dimorphism": "Male has a grey crown, chestnut nape, black throat/upper-breast bib (larger in breeding season), and white cheeks. Female and juvenile are warm buff-brown above with a pale supercilium behind the eye and unstreaked greyish underparts.",
        "indian_distribution": "Widespread across all Indian states from coastal plains to Himalayan towns up to 2,500 m; P. d. parkini breeds at high altitudes in Ladakh and Kashmir.",
        "vocalizations": "Incessant, cheerful 'cheep-cheep' or 'chirrup' social contact calls; rapid rattling alarm chatter when predators approach.",
        "breeding_biology": "Breeds almost year-round in India (peak February–August). Builds untidy domed nests of dry grass, feathers, and fibres in wall crevices, eaves, and nest boxes. Clutch: 3–6 speckled greenish-white eggs; incubation 11–14 days; nestlings fed protein-rich caterpillars.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Roughly stable in rural villages, but notable localized declines in dense metropolitan cores (SoIB 2023).",
        "ecological_role": "Human-commensal bio-indicator of urban environmental quality; adults consume weed seeds while broods regulate soft-bodied garden insect larvae.",
        "discovery_history": "Described by Linnaeus (1758); Indian subspecies P. d. indicus described by Jardine & Selby (1831). Declared State Bird of Delhi (2012) and Bihar to spearhead urban conservation and World Sparrow Day (March 20)."
    },
    "Common Myna": {
        "order": "Passeriformes",
        "family": "Sturnidae",
        "authority": "Linnaeus, 1766",
        "vernacular_names": "Hindi: Desi Myna | Sanskrit: Sari | Tamil: Naganavaai Pullu | Kannada: Goravanka",
        "body_length": "23–26 cm",
        "wingspan": "33–42 cm",
        "body_mass": "109–140 g",
        "lifespan": "4–8 years in the wild",
        "plumage_and_dimorphism": "Sexes alike. Rich vinous-brown body, glossy black head and throat, bright yellow bill, yellow legs, and diagnostic bare yellow orbital skin patch behind the eye. Large white wing-patches flash prominently in flight.",
        "indian_distribution": "Ubiquitous native resident throughout the Indian mainland from Kanyakumari to the lower Himalayas up to 3,000 m.",
        "vocalizations": "Rich repertoire of gurgles, whistles, clicks, squawks, and mimicry ('keek-keek-keek', 'kok-kok-kok'); loud communal roosting chorus at dusk.",
        "breeding_biology": "Monogamous, territorial pairs (March–August). Cavity nester in tree hollows, building walls, and drainage pipes, often incorporating snakeskin and plastic wrappers. Clutch: 4–5 glossy turquoise-blue eggs; incubation 14–18 days.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable to Moderately Increasing across Indian urban and agricultural landscapes (SoIB 2023).",
        "ecological_role": "Important pollinator of Salmalia/Erythrina blossoms, seed disperser of fruiting trees, and agricultural predator of armyworms and grasshoppers.",
        "discovery_history": "Described by Linnaeus (1766) as Paradisea tristis from specimens collected in South Asia; transferred to genus Acridotheres by Vieillot (1816). Extensively studied by Salim Ali for its agricultural insectivory."
    },
    "Asian Koel": {
        "order": "Cuculiformes",
        "family": "Cuculidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Koel / Kokila | Sanskrit: Kokila | Tamil: Kuyil | Bengali: Kokil",
        "body_length": "39–46 cm",
        "wingspan": "54–60 cm",
        "body_mass": "190–320 g",
        "lifespan": "10–14 years",
        "plumage_and_dimorphism": "Striking sexual dimorphism. Adult male is glossy bluish-black overall with a pale greenish bill and brilliant crimson-red iris. Adult female is brown above, heavily spotted and barred with white and buff, with a crimson eye.",
        "indian_distribution": "Widespread across all of India in wooded groves, orchards, and urban avenues; performs local movements tracking ripening Ficus and mango trees.",
        "vocalizations": "Male produces the iconic, crescendoing flute-like 'ku-oo... ku-oo... ku-oo!' that rises in pitch and intensity; female utters a sharp, rhythmic 'kik-kik-kik'.",
        "breeding_biology": "Obligate brood parasite (March–August), parasitizing nests of House Crows (Corvus splendens) and Large-billed Crows. Male distracts host crows while female lays 1–2 greyish-green blotched eggs; incubation 13–14 days (shorter than crow eggs).",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Increasing across India (+50% long-term abundance trend, correlated with expanding crow populations; SoIB 2023).",
        "ecological_role": "Major long-distance disperser of large-seeded canopy figs (Ficus benghalensis, F. religiosa) and sandalwood (Santalum album).",
        "discovery_history": "Described by Linnaeus (1758) as Cuculus scolopaceus from Bengal. Celebrated for millennia in Indian classical poetry and documented scientifically by Blyth, Jerdon, and Salim Ali."
    },
    "Red-vented Bulbul": {
        "order": "Passeriformes",
        "family": "Pycnonotidae",
        "authority": "Linnaeus, 1766",
        "vernacular_names": "Hindi: Bulbul | Tamil: Kondai Kuruvi | Kannada: Kempujeena | Marathi: Lalbudya Bulbul",
        "body_length": "20–21 cm",
        "wingspan": "25–28 cm",
        "body_mass": "28–45 g",
        "lifespan": "8–11 years",
        "plumage_and_dimorphism": "Sexes alike. Sooty-brown body with dark scaly feather edgings on breast and back, glossy black crested head, white rump, and diagnostic crimson-red undertail coverts (vent). Tail is blackish tipped with white.",
        "indian_distribution": "Found across the entire Indian subcontinent up to 1,800 m in the Himalayas, represented by regional subspecies (P. c. cafer, P. c. humayuni, P. c. bengalensis).",
        "vocalizations": "Cheery, liquid warbling phrases often rendered as 'be-care-ful' or 'ginger-beer'; sharp 'peep' alarm notes.",
        "breeding_biology": "Breeds February–October. Constructs a neat cup-shaped nest of rootlets, twigs, and cobwebs in bushes or verandas (1–3 m height). Clutch: 2–3 pinkish-white eggs blotched with purplish-red; incubation 12–14 days.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable and abundant generalist across India (SoIB 2023).",
        "ecological_role": "Key seed disperser of scrubland shrubs and pollinator of Erythrina and Bombax flowers. (Also one of the few vertebrates unable to synthesize Vitamin C endogenously).",
        "discovery_history": "Described by Linnaeus (1766) as Turdus cafer. Extensively studied in Indian physiology and behavioural ecology by BNHS."
    },
    "Indian Robin": {
        "order": "Passeriformes",
        "family": "Muscicapidae",
        "authority": "Linnaeus, 1766",
        "vernacular_names": "Hindi: Kalchuri | Tamil: Karunchittu | Kannada: Karichitte | Telugu: Nalanchi",
        "body_length": "17–19 cm",
        "wingspan": "21–24 cm",
        "body_mass": "16–22 g",
        "lifespan": "6–9 years",
        "plumage_and_dimorphism": "Northern males have brown backs and glossy black underparts; southern peninsular males are entirely glossy black above and below. Both show a white wing-shoulder patch and rusty-chestnut undertail coverts held cocked upright over the back. Females are brownish-grey without the white shoulder patch.",
        "indian_distribution": "Endemic to the Indian subcontinent; widespread across dry stony scrub, deciduous edges, and rural villages from Gujarat and Uttar Pradesh to Tamil Nadu.",
        "vocalizations": "Sweet, melodious whistling phrases during breeding dawn chorus; harsh 'churr' scolding notes when disturbed.",
        "breeding_biology": "Breeds March–July. Nests in rock crevices, earthen banks, tin cans, or wall holes, often lining the cup with sloughed snakeskin. Clutch: 2–4 pale greenish eggs speckled with reddish-brown; incubation 11–13 days.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable across peninsular scrublands (SoIB 2023).",
        "ecological_role": "Ground-foraging insectivore regulating harvester termites (Odontotermes), ants, and tenebrionid beetles in arid agro-ecosystems.",
        "discovery_history": "Described by Linnaeus (1766) as Motacilla fulicata; formerly placed in genus Saxicoloides before molecular phylogenetics reassigned it to Copsychus."
    },
    "Black Drongo": {
        "order": "Passeriformes",
        "family": "Dicruridae",
        "authority": "Vieillot, 1817",
        "vernacular_names": "Hindi: Bhujanga / Kotwal | Tamil: Karunguravi | Kannada: Kari Bhujanga",
        "body_length": "28–31 cm",
        "wingspan": "40–45 cm",
        "body_mass": "40–60 g",
        "lifespan": "8–12 years",
        "plumage_and_dimorphism": "Sexes alike. Entirely glossy jet-black plumage with a metallic blue-green sheen, deep fork in the long tail, dark red iris, and a small white rictal spot at the base of the bill.",
        "indian_distribution": "Widespread across open agricultural plains, grasslands, and wetlands throughout India up to 2,000 m.",
        "vocalizations": "Metallic, whistling 'ti-tiu' or harsh 'cheece-cheece-chichuk'; skilled mimic of shikras and other raptors.",
        "breeding_biology": "Breeds April–August. Builds a sturdy saucer-shaped nest bound with cobwebs in horizontal forks of isolated trees (e.g., Babul, Neem). Fearlessly mobs crows, kites, and eagles entering its nest tree ('Kotwal' = watchman). Clutch: 3–4 whitish-pink spotted eggs.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable; highly resilient agricultural bird across India (SoIB 2023).",
        "ecological_role": "Provides natural biological pest control in paddy, cotton, and millet fields; offers protective umbrella to milder birds (doves, orioles) nesting in the same tree.",
        "discovery_history": "Described by Louis Pierre Vieillot (1817) as Dicrurus macrocercus (split from African Fork-tailed Drongo D. adsimilis based on taxonomic revision)."
    },
    "Rose-ringed Parakeet": {
        "order": "Psittaciformes",
        "family": "Psittaculidae",
        "authority": "Scopoli, 1769 (Indian subspecies: P. k. manillensis & P. k. borealis)",
        "vernacular_names": "Hindi: Tota / Rai Tota | Sanskrit: Shuka | Tamil: Kili | Kannada: Gini",
        "body_length": "40–42 cm (including long graduated tail)",
        "wingspan": "42–48 cm",
        "body_mass": "115–140 g",
        "lifespan": "15–25 years",
        "plumage_and_dimorphism": "Bright grass-green plumage with a hooked coral-red bill and long blue-green central tail feathers. Adult male displays a diagnostic black chin stripe meeting a rose-pink collar around the nape; female and immature lack the black-and-rose neck ring.",
        "indian_distribution": "Abundant resident across all Indian states in woodlands, orchards, temple architecture, and urban parks.",
        "vocalizations": "Loud, piercing 'kee-ak... kee-ak' flight and perched calls; forms massive noisy communal roosts.",
        "breeding_biology": "Breeds December–May. Secondary cavity nester using natural tree hollows, old barbet/woodpecker holes, or masonry crevices. Clutch: 3–5 pure white oval eggs; incubation 22–24 days.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972 (Capture/caging strictly prohibited by law)",
        "soib_trend": "Stable to Increasing across India (SoIB 2023).",
        "ecological_role": "Canopy seed predator and disperser; shapes cavity-nesting guild dynamics in urban and woodland ecosystems.",
        "discovery_history": "Described by Giovanni Antonio Scopoli (1769); Indian races documented by Bechstein (1800) and Neumann (1915). State Bird of Andhra Pradesh."
    },
    "White-throated Kingfisher": {
        "order": "Coraciiformes",
        "family": "Alcedinidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Kilkila / Kourilla | Tamil: Vichuli | Kannada: Minchulli | Bengali: Machranga",
        "body_length": "27–28 cm",
        "wingspan": "40–43 cm",
        "body_mass": "65–95 g",
        "lifespan": "7–11 years",
        "plumage_and_dimorphism": "Sexes alike. Brilliant turquoise-blue back, rump, and tail; rich chestnut-brown head, shoulders, and belly; dazzling white chin, throat, and breast patch; massive dagger-like coral-red bill and red legs. White wing-patches conspicuous in flight.",
        "indian_distribution": "Ubiquitous resident throughout India from coastal mangroves to Himalayan foothills (1,800 m), often hunting far from water.",
        "vocalizations": "Loud, rattling, laughing 'chake-ake-ake-ake-ake' delivered from an exposed perch or in flight.",
        "breeding_biology": "Breeds March–July. Excavates a horizontal tunnel (50–100 cm long) ending in a widened egg chamber in vertical earthen riverbanks, road cuttings, or well walls. Clutch: 4–7 spherical glossy white eggs.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Long-term Increasing (+35% abundance growth across India; SoIB 2023).",
        "ecological_role": "Generalist meso-predator controlling field crabs, locusts, mole crickets, skinks, frogs, and small rodents in agro-wetland landscapes.",
        "discovery_history": "Described by Carl Linnaeus (1758) as Alcedo smyrnensis. State Bird of West Bengal."
    },
    "Spotted Dove": {
        "order": "Columbiformes",
        "family": "Columbidae",
        "authority": "Scopoli, 1786 (Indian subspecies: S. c. suratensis, Gmelin, 1789)",
        "vernacular_names": "Hindi: Chitroka Fakhta | Tamil: Pulli Pura | Kannada: Chukkiode Hakki",
        "body_length": "28–32 cm",
        "wingspan": "43–48 cm",
        "body_mass": "110–160 g",
        "lifespan": "6–10 years",
        "plumage_and_dimorphism": "Sexes alike. Pinkish-buff head and underparts; diagnostic black half-collar on the hindneck finely spotted with white ('chessboard' pattern); brown upperparts spotted with rufous-buff; outer tail feathers broadly tipped white (visible on takeoff).",
        "indian_distribution": "Widespread across moist deciduous forests, gardens, and farmlands throughout peninsular, central, eastern, and northern India.",
        "vocalizations": "Soft, mournful, trisyllabic 'krookruk-kroo... kroo-kroo-kroo'.",
        "breeding_biology": "Breeds year-round. Constructs a flimsy platform of crisscrossed twigs in low bushes, bamboo clumps, or building ledges. Clutch: 2 pure white elliptical eggs; both parents feed squabs 'crop milk'.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable and widespread across India (SoIB 2023).",
        "ecological_role": "Ground-foraging granivore aiding seed bank turnover and serving as key prey for woodland accipiters and falcons.",
        "discovery_history": "Described by Scopoli (1786); Indian race suratensis named after Surat, Gujarat by J.F. Gmelin (1789)."
    },
    "Indian Grey Hornbill": {
        "order": "Bucerotiformes",
        "family": "Bucerotidae",
        "authority": "Scopoli, 1786",
        "vernacular_names": "Hindi: Dhanesh | Tamil:ambalaki | Kannada: Boodu Kodukokku | Marathi: Bhura Dhanesh",
        "body_length": "50–61 cm",
        "wingspan": "65–75 cm",
        "body_mass": "300–400 g",
        "lifespan": "12–18 years",
        "plumage_and_dimorphism": "Brownish-grey plumage overall with paler grey belly and a long graduated tail featuring a black subterminal band and white tip. Heavy curved blackish-and-yellow bill surmounted by a pointed casque (larger in males; females have a smaller casque and paler bill tip).",
        "indian_distribution": "Endemic to the Indian subcontinent; occurs across dry deciduous plains and wooded urban avenues from the Himalayan foothills south to Karnataka and Tamil Nadu.",
        "vocalizations": "High-pitched, kite-like squealing 'k-k-k-ka-e-e' and cackling contact calls.",
        "breeding_biology": "Unique cavity-sealing breeding strategy (March–June). Female enters a hollow in a tall avenue/forest tree (e.g., Arjun, Mahua, Neem) and seals the entrance with droppings and mud pulps, leaving a narrow vertical slit through which the male feeds her and the chicks for ~7–8 weeks. Clutch: 2–4 dull white eggs.",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Increasing across wooded Indian cities and plains (SoIB 2023).",
        "ecological_role": "'Farmers of the Forest' — indispensable disperser of large-seeded native canopy trees (Ficus, Syzygium, Strychnos, Santalum).",
        "discovery_history": "Described by Scopoli (1786) from Coromandel Coast specimens collected by Pierre Sonnerat."
    },
    "Coppersmith Barbet": {
        "order": "Piciformes",
        "family": "Megalaimidae",
        "authority": "Müller, 1776 (Indian race: P. h. indicus, Latham, 1790)",
        "vernacular_names": "Hindi: Chota Basantha / Tambayat | Tamil: Chinna Kukkuruvan | Marathi: Tambat",
        "body_length": "16–17 cm",
        "wingspan": "24–27 cm",
        "body_mass": "30–52 g",
        "lifespan": "6–10 years",
        "plumage_and_dimorphism": "Sexes alike. Plump grass-green arboreal bird with a bright crimson-red forehead and breast patch, vibrant lemon-yellow throat and eye-ring (spectacles), black malar stripe, and yellowish-green streaked underparts.",
        "indian_distribution": "Common resident across all wooded plains, temple banyan groves, and urban parks throughout India up to 1,200 m.",
        "vocalizations": "Monotonous, metallic 'tuk... tuk... tuk' (100–120 notes/minute) sounding like a coppersmith hammering metal, delivered with head nodding from side to side while bill remains closed.",
        "breeding_biology": "Breeds January–June. Excavates a neat circular hole on the underside of dead horizontal branches of Gulmohar, Drumstick, or Fig trees. Clutch: 3–4 white eggs; both sexes excavate and incubate (14 days).",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable across Indian urban and rural landscapes (SoIB 2023).",
        "ecological_role": "Primary cavity excavator whose abandoned tree holes provide essential nesting microhabitats for parakeets, owlets, tits, and magpie-robins; obligate fig disperser.",
        "discovery_history": "Described by Philipp Ludwig Statius Müller (1776); Indian subspecies P. h. indicus described by John Latham (1790)."
    },
    "Purple Sunbird": {
        "order": "Passeriformes",
        "family": "Nectariniidae",
        "authority": "Bechstein, 1793",
        "vernacular_names": "Hindi: Shakarkhora | Tamil: Thenkittan | Kannada:unchi Hakki | Bengali: Moutushi",
        "body_length": "10 cm",
        "wingspan": "14–16 cm",
        "body_mass": "6–11 g",
        "lifespan": "5–8 years",
        "plumage_and_dimorphism": "Strong seasonal and sexual dimorphism. Breeding male is wholly iridescent metallic dark purple and blue-green with bright yellow-and-scarlet pectoral tufts under the wings. Non-breeding ('eclipse') male is olive-brown above and yellow below with a broad central purple-black stripe down the throat and breast. Female is olive-brown above and pale canary-yellow below.",
        "indian_distribution": "Widespread across deciduous scrub, gardens, and cultivation throughout India up to 1,700 m.",
        "vocalizations": "Sharp, rapid metallic 'cheewit-cheewit-cheewit' song delivered from exposed thorny twigs.",
        "breeding_biology": "Breeds January–July. Female builds an oblong, hanging purse-like pouch nest of fibres, cobwebs, bark flakes, and caterpillar frass with a small porch over the side entrance. Clutch: 2–3 greyish-white speckled eggs.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable and abundant across India (SoIB 2023).",
        "ecological_role": "Primary avian pollinator of tubular native flowers including Butea monosperma (Flame of the Forest), Calotropis, Woodfordia, and Loranthus mistletoes.",
        "discovery_history": "Described by Johann Matthäus Bechstein (1793) as Certhia asiatica. Pollinator-plant coevolution documented in depth by Salim Ali (1931)."
    },
    "Greater Coucal": {
        "order": "Cuculiformes",
        "family": "Cuculidae",
        "authority": "Stephens, 1815",
        "vernacular_names": "Hindi: Mahoka / Bhardwaj | Tamil: Shenbagam | Kannada: Kempu Kage | Malayalam:Uppan",
        "body_length": "47–52 cm",
        "wingspan": "58–66 cm",
        "body_mass": "230–380 g",
        "lifespan": "10–14 years",
        "plumage_and_dimorphism": "Sexes alike (female slightly larger). Glossy purplish-black head, breast, belly, and long broad tail, contrasting with bright chestnut-rufous wings and mantle, and fiery crimson-red eyes. Hind-toe carries a long, straight spur-like claw.",
        "indian_distribution": "Common resident across scrub jungles, reedbeds, tall grass, and gardens throughout India.",
        "vocalizations": "Deep, resonant, booming 'coop-coop-coop-coop-coop' duet that carries far across scrublands.",
        "breeding_biology": "Non-parasitic cuckoo (breeds February–September). Constructs a large globular dome of twigs, grass, and green leaves hidden deep inside thorny bushes or bamboo clumps. Clutch: 3–5 chalky white eggs; both parents incubate (15–16 days) and feed young.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Long-term Increasing across India (SoIB 2023).",
        "ecological_role": "Voracious ground predator of giant African land snails, hairy caterpillars, locusts, lizards, and small vipers.",
        "discovery_history": "Described by James Francis Stephens (1815); southern Indian subspecies C. s. parroti described by Stresemann (1913)."
    },
    "Indian Roller": {
        "order": "Coraciiformes",
        "family": "Coraciidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Neelkanth | Sanskrit: Chasha | Kannada: Neelakantha | Odia: Bhadabhadalia",
        "body_length": "30–34 cm",
        "wingspan": "65–74 cm",
        "body_mass": "155–180 g",
        "lifespan": "8–12 years",
        "plumage_and_dimorphism": "Sexes alike. Tawny-brown back and breast, rufous-pink streaked throat, turquoise-blue crown, and dazzling bands of Oxford-blue and Cambridge-blue across the wings and tail that flash brilliantly during acrobatic rolling flights.",
        "indian_distribution": "Resident across open farmlands, scrub, and grasslands from northern and central India through the southern peninsula.",
        "vocalizations": "Harsh, grating 'chack-chack-chack' and raucous screaming calls during aerial tumbling displays.",
        "breeding_biology": "Breeds March–June; performs dramatic aerial 'rolling' courtship dives. Nests in unlined natural tree hollows or building cavities. Clutch: 3–5 glossy white rounded eggs; incubation 17–19 days.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Moderate Decline (~30% decline over the last two decades due to intensive pesticide use and roadside tree loss; SoIB 2023).",
        "ecological_role": "Indicator of healthy open grassland and low-input agriculture; consumes large coleopteran beetles, crickets, locusts, and scorpions.",
        "discovery_history": "Described by Linnaeus (1758) as Corvus benghalensis. Revered as 'Neelkanth' and designated State Bird of Karnataka, Telangana, and Odisha."
    },
    "Brahminy Kite": {
        "order": "Accipitriformes",
        "family": "Accipitridae",
        "authority": "Boddaert, 1783",
        "vernacular_names": "Hindi: Dhobora Cheel | Sanskrit: Garuda | Tamil: Semparunthu | Kannada: Garuda",
        "body_length": "44–51 cm",
        "wingspan": "110–125 cm",
        "body_mass": "500–700 g",
        "lifespan": "12–18 years",
        "plumage_and_dimorphism": "Sexes alike. Unmistakable bright chestnut-maroon plumage with a snow-white head, neck, breast, and upper belly finely streaked with black shafts; black primary wingtips and rounded chestnut tail tipped with white. Juveniles are mottled brown-and-buff.",
        "indian_distribution": "Widespread across Indian coastlines, mangrove estuaries, backwaters, major river systems, and inland reservoirs.",
        "vocalizations": "Plaintive, nasal, wheezing 'keeyew' or mewing whistle.",
        "breeding_biology": "Breeds December–April. Builds a stick platform lined with mud, leaves, and wool in tall coastal mangroves, casuarinas, or banyan trees near water. Clutch: 2 greyish-white eggs speckled with reddish-brown; incubation 26–27 days.",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable along coasts, with localized declines at inland freshwater wetlands (SoIB 2023).",
        "ecological_role": "Aquatic scavenger and predator keeping estuaries and reservoirs clear of dead fish, crabs, and organic carrion.",
        "discovery_history": "Described by Pieter Boddaert (1783) as Falco indus from Puducherry, India. Culturally revered as the mount (vahana) of Lord Vishnu (Garuda)."
    },
    "Shikra": {
        "order": "Accipitriformes",
        "family": "Accipitridae",
        "authority": "Gmelin, 1788",
        "vernacular_names": "Hindi: Shikra / Chipka | Tamil: Valluru | Kannada: Chikkagiduga",
        "body_length": "26–36 cm",
        "wingspan": "50–65 cm",
        "body_mass": "Male: 100–190 g; Female: 130–260 g",
        "lifespan": "8–12 years",
        "plumage_and_dimorphism": "Adult has pale blue-grey upperparts, white underparts closely barred with fine rufous-orange crossbars, a dark central throat stripe (mesial stripe), and fierce ruby-red (male) or deep orange-yellow (female) eyes. Short rounded wings and long banded tail adapted for woodland maneuvering.",
        "indian_distribution": "Ubiquitous woodland and urban-garden hawk across the entire Indian mainland up to 1,500 m.",
        "vocalizations": "Sharp, piercing two-note whistle 'titu-titu' (often mimicked by Black Drongos and Greater Racket-tailed Drongos).",
        "breeding_biology": "Breeds March–June. Builds a crow-like twig platform high in densely foliaged Neem, Mango, or Tamarind trees. Clutch: 3–4 pale bluish-white eggs; incubation 18–21 days.",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable and widespread raptor across India (SoIB 2023).",
        "ecological_role": "Apex small-vertebrate regulator in urban and rural groves, preying on Calotes garden lizards, palm squirrels, rodents, and locusts.",
        "discovery_history": "Described by Johann Friedrich Gmelin (1788) as Falco badius from Sri Lanka/South India. Historically prized in medieval Indian falconry ('Shikra' = hunter)."
    },
    "Jungle Babbler": {
        "order": "Passeriformes",
        "family": "Leiothrichidae",
        "authority": "Dumont, 1823",
        "vernacular_names": "Hindi: Satbhai ('Seven Brothers') | English: Seven Sisters | Tamil: Kaattu Puluni | Kannada: Hagarana Hakki",
        "body_length": "25–26 cm",
        "wingspan": "31–35 cm",
        "body_mass": "55–85 g",
        "lifespan": "8–13 years",
        "plumage_and_dimorphism": "Sexes alike. Earthy greyish-brown overall with a mottled breast, pale creamy-yellow iris, yellowish bill and legs, and loose, rounded wings and tail.",
        "indian_distribution": "Endemic to the Indian subcontinent; abundant across deciduous forests, scrub, villages, and city gardens throughout mainland India.",
        "vocalizations": "Noisy, nasal squeaks, harsh 'ack-ack-ack' chattering, and synchronized mobbing chorus.",
        "breeding_biology": "Cooperative breeder living in cohesive territorial flocks of 6–12 birds ('Seven Sisters'). Breeds year-round (peak March–September); non-breeding helpers assist in nest defense and feeding chicks. Bowl nest in forks of medium trees; clutch: 3–5 bright turquoise-blue eggs (frequently parasitized by Pied Cuckoo).",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Long-term Increasing across India (SoIB 2023).",
        "ecological_role": "Leaf-litter turner controlling soil-borne grubs, spiders, termites, and caterpillars; classic model species in Indian sociobiology and cooperative breeding research.",
        "discovery_history": "Described by Charles Henri Frédéric Dumont de Sainte-Croix (1823) from Bengal; extensively studied by Dr. M.I. Andrews and Dr. Salim Ali."
    },
    "Cattle Egret": {
        "order": "Pelecaniformes",
        "family": "Ardeidae",
        "authority": "Linnaeus, 1758 (Eastern subspecies: B. i. coromandus, Boddaert, 1783)",
        "vernacular_names": "Hindi: Gai Bagula / Surkhia Bagla | Tamil: Unni Kokku | Kannada: गोವು ಬೆಳ್ಳಕ್ಕಿ (Govu Bellakki)",
        "body_length": "46–56 cm",
        "wingspan": "88–96 cm",
        "body_mass": "300–420 g",
        "lifespan": "10–15 years",
        "plumage_and_dimorphism": "Sexes alike. Stocky white heron with a short yellow bill and dark greenish-yellow legs. In breeding plumage (May–August in India), the entire head, neck, breast, and mantle acquire rich golden-orange buff plumes, and the bill turns bright reddish-orange.",
        "indian_distribution": "Ubiquitous across damp pastures, paddy fields, and wetlands throughout India.",
        "vocalizations": "Guttural 'rick-rack' and croaking 'kok-kok' at communal heronry nests.",
        "breeding_biology": "Colonial breeder during monsoon (May–September) in mixed heronries with cormorants, night-herons, and ibises in waterside trees. Stick platform nest; clutch: 3–5 pale skim-milk blue eggs; incubation 21–24 days.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Long-term Increasing across Indian agricultural plains (SoIB 2023).",
        "ecological_role": "Commensal foraging partner of grazing cattle, buffaloes, and wild ungulates — captures grasshoppers, tabanid horseflies, and cattle ticks flushed by livestock.",
        "discovery_history": "Described by Linnaeus (1758); Asian subspecies coromandus described by Boddaert (1783) from the Coromandel Coast of India."
    },
    "Bar-headed Goose": {
        "order": "Anseriformes",
        "family": "Anatidae",
        "authority": "Latham, 1790",
        "vernacular_names": "Hindi: Rajhans / Kareyee Hans | Tamil: VariThalai Vaathu | Kannada: Patteleya Bathu",
        "body_length": "71–76 cm",
        "wingspan": "140–160 cm",
        "body_mass": "1.8–3.2 kg",
        "lifespan": "15–20 years",
        "plumage_and_dimorphism": "Sexes alike. Pale silver-grey body with a white head and two diagnostic jet-black horizontal bars across the back of the crown; white stripe down the side of the dark hindneck; yellow-orange bill tipped with black and bright orange legs.",
        "indian_distribution": "Breeds in Ladakh (Tso Moriri, Pangong Tso) and high Tibetan-Mongolian lakes; winters across northern, central, and southern Indian wetlands (Pong Dam, Keoladeo, Chilika, Magadi Tank in Karnataka, Koonthankulam in Tamil Nadu).",
        "vocalizations": "Deep, nasal, musical honking 'aang-aang' uttered in V-formation flight.",
        "breeding_biology": "Monogamous colonial breeder (May–July on high-altitude Tibetan/Ladakh plateaus). Ground nest lined with down on lake islands; clutch: 4–6 creamy white eggs; incubation 27–30 days.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972; CMS Appendix II",
        "soib_trend": "Moderate Wintering Decline in parts of peninsular India due to wetland disturbance (SoIB 2023).",
        "ecological_role": "World's highest-flying trans-Himalayan migrant (documented by GPS telemetry crossing the Himalayas at 6,000–7,290 m where oxygen partial pressure is <1/3 of sea level, aided by specialized high-affinity hemoglobin alpha-D subunits).",
        "discovery_history": "Described by John Latham (1790) as Anas indica from winter specimens collected in India; satellite telemetry led by BNHS, Bangor University, and WII."
    },
    "Greater Flamingo": {
        "order": "Phoenicopteriformes",
        "family": "Phoenicopteridae",
        "authority": "Pallas, 1811",
        "vernacular_names": "Hindi: Bada Hansawar / Agnipankh | Gujarati: Surkhab | Tamil: Poo Narai | Marathi: Rohhit",
        "body_length": "120–145 cm (Standing height up to 150 cm)",
        "wingspan": "140–170 cm",
        "body_mass": "2.0–4.0 kg",
        "lifespan": "30–40+ years in the wild",
        "plumage_and_dimorphism": "Tallest wading bird in India. Pinkish-white body plumage, brilliant crimson-red wing coverts with black primary flight feathers, long pink legs, and a large downward-kinked pale pink bill with a broad black tip.",
        "indian_distribution": "Breeds in massive colonies in the Great Rann of Kutch ('Flamingo City', Gujarat); winters in lakhs across Thane Creek (Mumbai), Pulicat Lake, Point Calimere, Chilika Lake, Bhigwan, and Sambhar Salt Lake.",
        "vocalizations": "Goose-like honking 'ka-haunk' chorus from dense foraging and roosting flocks.",
        "breeding_biology": "Colonial breeder on hypersaline mudflats after monsoon flooding. Constructs a truncated mud-cone mound (30–40 cm high) to protect the single chalky-white egg from thermal heat and flooding; incubation 27–31 days; chicks fed carotenoid-rich crimson crop milk.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972; CMS Appendix II",
        "soib_trend": "Stable to Increasing at protected coastal mudflats (SoIB 2023).",
        "ecological_role": "Flagship indicator of coastal mudflat and salt-pan ecosystem health; filter-feeds on Artemia brine shrimp, diatoms, and cyanobacteria.",
        "discovery_history": "Described by Peter Simon Pallas (1811). The legendary breeding colony at the Great Rann of Kutch was first scientifically discovered by Maharao Khengarji III of Kutch (1893) and documented worldwide by Dr. Salim Ali (1945)."
    },
    "Amur Falcon": {
        "order": "Falconiformes",
        "family": "Falconidae",
        "authority": "Radde, 1863",
        "vernacular_names": "Hindi: Amur Baaz | Naga (Lotha): Akhuipuina",
        "body_length": "28–31 cm",
        "wingspan": "63–71 cm",
        "body_mass": "100–188 g",
        "lifespan": "8–12 years",
        "plumage_and_dimorphism": "Male is dark slaty-grey above and below with diagnostic pure white underwing coverts, rufous-chestnut thighs and vent, and bright orange-red cere, eye-ring, and feet. Female has slaty upperparts and white underparts heavily barred and streaked with black.",
        "indian_distribution": "Spectacular passage migrant (October–November) staging in millions in Nagaland (Doyang Reservoir, Pangti), Manipur (Tamenglong), and Assam before crossing peninsular India and the Arabian Sea.",
        "vocalizations": "Clear, shrill, repetitive 'kew-kew-kew' at communal roosts.",
        "breeding_biology": "Breeds May–August in East Asia (Amur River basin of Russia/China) in abandoned magpie/crow nests; migrates 22,000 km round-trip to winter in Southern Africa — the longest trans-oceanic migration of any raptor (3,500 km non-stop over the Arabian Sea).",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972; CMS Appendix I & II",
        "soib_trend": "Protected & Recovering following community conservation in Nagaland (SoIB 2023).",
        "ecological_role": "Consumes billions of winged alate termites (Macrotermes) during its autumn stopover in Northeast India, building lipid reserves for trans-oceanic flight.",
        "discovery_history": "Described by Gustav Radde (1863). Satellite-tracking by Wildlife Institute of India (WII) and CMS (falcons 'Naga', 'Pangti', 'Wokha') transformed Pangti village into the 'Falcon Capital of the World' (UNEP Conservation Award)."
    },
    "Demoiselle Crane": {
        "order": "Gruiformes",
        "family": "Gruidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi / Rajasthani: Kurjan / Koonj | Gujarati: Karkara | Kannada: Koonja",
        "body_length": "85–100 cm",
        "wingspan": "155–180 cm",
        "body_mass": "2.0–3.0 kg",
        "lifespan": "20–25 years",
        "plumage_and_dimorphism": "Smallest species of crane. Delicate pearl-grey plumage with a black head and neck, long black breast plumes hanging like an apron, ruby-red eyes, and striking long snow-white ear-tufts extending backward from behind the eye.",
        "indian_distribution": "Abundant winter migrant (October–March) across Rajasthan (notably Khichan village near Phalodi, Tal Chhapar), Gujarat (Little & Great Rann of Kutch, Nal Sarovar), and parts of Maharashtra and North Karnataka.",
        "vocalizations": "Resonant, trumpeting 'gar-ooo' higher-pitched than Common Crane, audible from high-altitude migratory V-formations.",
        "breeding_biology": "Breeds April–July in Eurasian steppes and Mongolian semi-deserts; lays 2 olive-buff blotched eggs directly on pebble ground.",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972; CMS Appendix II",
        "soib_trend": "Locally Stable in Rajasthan/Gujarat strongholds, but vulnerable to high-tension powerline collisions (SoIB 2023).",
        "ecological_role": "Steppe-to-arid-farmland migrant connecting Central Asian grasslands with Thar Desert agro-ecosystems.",
        "discovery_history": "Described by Linnaeus (1758) as Ardea virgo; named 'Demoiselle' by Queen Marie Antoinette for its graceful posture. Celebrated in Rajasthani 'Kurjan' folk songs and protected at Khichan's community Chugga Ghar."
    },
    "Rosy Starling": {
        "order": "Passeriformes",
        "family": "Sturnidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Gulabi Myna / Tilyer | Gujarati: Vaiya | Marathi: Bhordya",
        "body_length": "21–24 cm",
        "wingspan": "37–40 cm",
        "body_mass": "65–90 g",
        "lifespan": "7–11 years",
        "plumage_and_dimorphism": "Adult has a rose-pink back, breast, and belly contrasting sharply with a glossy purplish-black crested head, neck, wings, and tail, and a pinkish-yellow bill. Non-breeding winter birds in India have duller buff-edged pink plumage that brightens by March before spring departure.",
        "indian_distribution": "Abundant winter migrant (August–April) across western, central, and southern India (Gujarat, Rajasthan, Maharashtra, Karnataka, Tamil Nadu, Telangana).",
        "vocalizations": "Continuous, sibilant, bubbling chatter and metallic whistles emitted by wheeling flocks (murmurations).",
        "breeding_biology": "Breeds May–July in dense colonies across Central Asian steppes and Eastern Europe, timing reproduction with outbreaks of migratory locusts. Clutch: 4–6 pale blue eggs in rock scree cavities.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Stable winter visitor in peninsular India (SoIB 2023).",
        "ecological_role": "Major pollinator of Butea monosperma and Erythrina trees in spring, disperser of Neem/Lantana/Ficus seeds, and voracious predator of locusts.",
        "discovery_history": "Described by Linnaeus (1758) as Turdus roseus; placed in monotypic genus Pastor by Temminck (1815)."
    },
    "Northern Shoveler": {
        "order": "Anseriformes",
        "family": "Anatidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Tidari / Punana | Tamil: Aandi Vaathu | Bengali: Pantamukhi",
        "body_length": "44–52 cm",
        "wingspan": "76–84 cm",
        "body_mass": "470–850 g",
        "lifespan": "10–15 years",
        "plumage_and_dimorphism": "Unmistakable large, spoon-shaped (spatulate) bill (~6.5 cm long, wider at tip than base) lined with comb-like lamellae. Breeding drake has an iridescent dark bottle-green head, bright yellow iris, pure white breast, rich chestnut-mahogany flanks and belly, and pale powder-blue forewing patch. Female is mottled brown like a female Mallard but easily told by the massive shovel-bill.",
        "indian_distribution": "Widespread winter migrant (October–March) across freshwater lakes, jheels, and village tanks throughout India (Keoladeo, Chilika, Harike, Sultanpur, Ranganathittu).",
        "vocalizations": "Male utters a low, quiet 'took-took'; female gives a nasal 'quack'.",
        "breeding_biology": "Breeds April–July in northern Palearctic marshes and tundra; winter flocks in India often swim in tight pinwheel circles to vortex plankton to the surface.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972; CMS Appendix II",
        "soib_trend": "Moderate Long-term Decline (~25% decline across inland Indian wetlands per SoIB 2023 & Asian Waterbird Census).",
        "ecological_role": "Specialized surface filter-feeding dabbling duck regulating micro-crustaceans (Daphnia, copepods), ostracods, and aquatic weed seeds.",
        "discovery_history": "Described by Linnaeus (1758) as Anas clypeata; reassigned to genus Spatula by Boie (1822) following molecular phylogenetic studies."
    },
    "Common Teal": {
        "order": "Anseriformes",
        "family": "Anatidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Chota Murghabi / Kerra | Tamil: Kiluvai | Bengali: Patari Hans",
        "body_length": "34–38 cm",
        "wingspan": "53–59 cm",
        "body_mass": "250–400 g",
        "lifespan": "10–15 years",
        "plumage_and_dimorphism": "Smallest dabbling duck in India. Breeding drake has a chestnut head with a broad iridescent emerald-green eye-patch bordered by fine cream lines, vermiculated grey flanks, and a creamy-yellow triangle on the black undertail. Both sexes show a brilliant metallic green-and-black wing speculum.",
        "indian_distribution": "Abundant winter migrant (October–March) across shallow marshes, jheels, and flooded rice fields throughout India.",
        "vocalizations": "Male utters a clear, liquid cricket-like whistle 'krit-krit'; female gives a high-pitched 'quack'.",
        "breeding_biology": "Breeds May–July across northern Palearctic taiga and tundra bogs; bird-ringing by BNHS at Bharatpur and Point Calimere confirmed 4,500–6,000 km migrations from Siberia and Kazakhstan.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972; CMS Appendix II",
        "soib_trend": "Long-term Decline in wintering numbers across shallow inland wetlands (SoIB 2023).",
        "ecological_role": "High-density wetland granivore dispersing sedge (Cyperus) and marsh grass seeds along the Central Asian Flyway.",
        "discovery_history": "Described by Linnaeus (1758) as Anas crecca. One of the primary target species ringed under the BNHS Bird Migration Project (1959–present)."
    },
    "Ruff": {
        "order": "Charadriiformes",
        "family": "Scolopacidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Gehwala | Tamil: பேதை உள்ளான் (Pethai Ullan)",
        "body_length": "Male (Ruff): 26–32 cm; Female (Reeve): 20–25 cm",
        "wingspan": "46–58 cm",
        "body_mass": "Male: 130–230 g; Female: 70–140 g",
        "lifespan": "10–14 years",
        "plumage_and_dimorphism": "Pronounced size dimorphism (males ~30% larger than females). In Indian winter plumage, both sexes have scaly greyish-brown upperparts, pale underparts, slightly drooped medium-length bill, orange-yellow or greenish legs, and white oval patches on either side of the uppertail in flight. In spring breeding plumage, males grow extravagant neck ruffs in polymorphic black, chestnut, or white.",
        "indian_distribution": "Common winter visitor (August–April) to mudflats, shallow lake margins, and coastal lagoons across India (Chilika, Point Calimere, Pulicat, Sambhar, Keoladeo).",
        "vocalizations": "Generally silent throughout the winter season and on lekking grounds.",
        "breeding_biology": "Famous lek-breeding shorebird in Arctic/sub-Arctic tundra marshes (May–July) featuring three genetically determined male morphs (Independent, Satellite, and female-mimic Faeder).",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972; CMS Appendix II",
        "soib_trend": "Rapid Long-term Decline (>50% wintering decline in India per SoIB 2023).",
        "ecological_role": "Benthic mudflat invertebrate consumer and long-distance nutrient linker between Arctic tundra and tropical Indian wetlands.",
        "discovery_history": "Described by Linnaeus (1758) as Tringa pugnax; placed in genus Calidris based on molecular phylogenetics (Gibson & Baker, 2012)."
    },
    "Osprey": {
        "order": "Accipitriformes",
        "family": "Pandionidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Machlimar / Machhlimanga | Tamil: Viral அடிப்பான் (Viral Adippan) | Bengali: Korol",
        "body_length": "52–60 cm",
        "wingspan": "145–170 cm",
        "body_mass": "1.2–2.0 kg",
        "lifespan": "15–25 years",
        "plumage_and_dimorphism": "Dark chocolate-brown upperparts, snow-white head and underparts with a bold dark mask through the bright yellow eye, and a mottled brown breast band. Long, narrow, angled ('M'-shaped) wings with dark carpal patches. Possesses a reversible outer toe (zygodactyl grip) and spiny footpads (spicules) to grasp slippery fish.",
        "indian_distribution": "Widespread winter visitor (September–April) across all major Indian river basins, reservoirs (Kabini, Bhadra, Pong, Hirakud), and coastal lagoons.",
        "vocalizations": "Series of sharp, piped whistles 'cheep-cheep-cheep'.",
        "breeding_biology": "Monogamous, building massive stick eyries on dead trees or cliffs in Palearctic breeding grounds (rare historical breeding records in the Himalayas).",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972; CITES Appendix II",
        "soib_trend": "Stable wintering population across major Indian reservoirs (SoIB 2023).",
        "ecological_role": "Apex piscivorous bio-indicator of aquatic heavy-metal and organochlorine pesticide contamination.",
        "discovery_history": "Described by Linnaeus (1758) as Falco haliaetus; placed in its own monotypic family Pandionidae by Savigny (1809)."
    },
    "Peregrine Falcon": {
        "order": "Falconiformes",
        "family": "Falconidae",
        "authority": "Tunstall, 1771",
        "vernacular_names": "Hindi: Bairi (Migratory) / Shaheen (Resident) | Tamil: பொறி வல்லூறு (Pori Valluru)",
        "body_length": "38–50 cm",
        "wingspan": "95–115 cm",
        "body_mass": "Male (Tiercel): 550–750 g; Female (Falcon): 900–1,300 g",
        "lifespan": "12–18 years",
        "plumage_and_dimorphism": "Slate-grey to bluish-black upperparts, bold black helmet and thick malar ('moustache') stripe contrasting with white cheeks and throat.Migratory tundra race (F. p. calidus) has white underparts finely barred with black; resident Indian Shaheen Falcon (F. p. peregrinator) has a darker black hood and rich rufous-salmon underparts.",
        "indian_distribution": "Calidus winters across Indian wetlands and coasts (October–April); Shaheen breeds year-round on rocky gorges and cliffs across the Western Ghats, Satpuras, and Aravallis.",
        "vocalizations": "Harsh, rapid, cackling 'kek-kek-kek-kek' near cliff eyries.",
        "breeding_biology": "Shaheen breeds January–April on inaccessible cliff ledges (clutch: 3–4 brick-red blotched eggs). Fastest animal on Earth, reaching hunting stoop velocities exceeding 320 km/h.",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972; CITES Appendix I",
        "soib_trend": "Stable in India (SoIB 2023).",
        "ecological_role": "Top aerial predator regulating pigeon, parakeet, and waterbird populations.",
        "discovery_history": "Described by Marmaduke Tunstall (1771); resident Indian Shaheen subspecies F. p. peregrinator described by Carl Jakob Sundevall (1837) from specimens collected between Kolkata and Chennai."
    },
    "Siberian Stonechat": {
        "order": "Passeriformes",
        "family": "Muscicapidae",
        "authority": "Pallas, 1773",
        "vernacular_names": "Hindi: Pidda | Nepali: Kalo Jhadi-pidda | Bengali: Khanjan",
        "body_length": "12.5–13 cm",
        "wingspan": "18–21 cm",
        "body_mass": "12–18 g",
        "lifespan": "4–6 years",
        "plumage_and_dimorphism": "Compact, upright-perching chat that constantly flicks its wings and tail. Breeding male has a jet-black head and back, pure white half-collar and rump, and bright orange-rufous breast patch. Wintering males in India have brownish-buff feather fringes veiling the black head; females are streaky sandy-brown above with a pale apricot breast.",
        "indian_distribution": "Breeds in the Himalayas (Kashmir to Arunachal Pradesh); winters abundantly across open grasslands, reedbeds, and mustard/paddy fields throughout mainland India.",
        "vocalizations": "Sharp, clicking 'tsak-tsak' (like two pebbles struck together) and a brief scratchy warble.",
        "breeding_biology": "Breeds April–July in Himalayan meadows (1,500–4,000 m) and Siberian steppes; cup nest hidden at the base of a grass tussock; clutch: 4–6 bluish-green speckled eggs.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Moderate Decline in wintering open-country habitats (SoIB 2023).",
        "ecological_role": "Sit-and-wait grassland insectivore controlling orthopterans, beetles, and caterpillars in winter crops.",
        "discovery_history": "Described by Peter Simon Pallas (1773) as Motacilla maura; split from European Stonechat (Saxicola rubicola) via mitochondrial DNA analysis (Wink et al., 2002)."
    },
    "Bluethroat": {
        "order": "Passeriformes",
        "family": "Muscicapidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Neelkanthi / Husaini Pidda | Bengali: Neelgola",
        "body_length": "13–14 cm",
        "wingspan": "20–23 cm",
        "body_mass": "15–23 g",
        "lifespan": "5–8 years",
        "plumage_and_dimorphism": "Slender terrestrial chat with a prominent whitish supercilium and diagnostic bright chestnut-red basal half of the outer tail feathers (flashed when tail is cocked or fanned). Male has a brilliant cobalt-blue throat bib with a central chestnut spot (race svecica) or white spot (pallidogularis), bordered below by black, white, and rufous breast bands.",
        "indian_distribution": "Breeds locally in Ladakh (Nubra/Suru valleys); winters widely (October–April) in damp reedbeds, sugarcane/mustard fields, and marshy edges across northern, central, and peninsular India.",
        "vocalizations": "Rich, varied nightingale-like song incorporating mimicry and metallic 'bell' notes; sharp 'chak' contact call.",
        "breeding_biology": "Breeds May–July in sub-Arctic willow/birch tundra and high Ladakh scrub; deep cup nest on boggy ground; clutch: 5–7 olive-greenish eggs.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Moderate Wintering Decline due to clearance of marshland reedbeds (SoIB 2023).",
        "ecological_role": "Specialist damp-undergrowth insectivore foraging on marsh beetles, aquatic insect larvae, and ants.",
        "discovery_history": "Described by Linnaeus (1758) as Motacilla svecica. High-altitude Ladakh breeding population (L. s. abbotti) described by Charles Wallace Richmond (1896)."
    },
    "Yellow Wagtail": {
        "order": "Passeriformes",
        "family": "Motacillidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Pilkya | Tamil: Manjal Vaalatti | Kannada: Haladi Kunidava | Bengali: Halud Khanjan",
        "body_length": "16.5–18 cm",
        "wingspan": "23–27 cm",
        "body_mass": "15–22 g",
        "lifespan": "5–8 years",
        "plumage_and_dimorphism": "Slender, long-tailed terrestrial passerine that constantly wags its tail up and down. Olive-green upperparts and bright canary-yellow underparts. Multiple Palearctic subspecies winter in India, distinguishable by male head patterns: Thunberg's (M. f. thunbergi, dark slaty crown and ear-coverts), Sykes's (M. f. beema, pale blue-grey head with white supercilium), and Black-headed (M. f. melanogrisea, jet-black head).",
        "indian_distribution": "Abundant winter migrant (September–April) across wet pastures, lake margins, and flooded paddy fields throughout India.",
        "vocalizations": "High, musical, buzzing 'tsweep' or 'psieep' given in undulating flight.",
        "breeding_biology": "Breeds May–July across Palearctic wet meadows and tundra; cup nest tucked beneath grass tussocks; clutch: 4–6 buff speckled eggs.",
        "wpa_schedule": "Schedule II, Indian Wildlife (Protection) Act, 1972",
        "soib_trend": "Moderate Decline (~20% over 25 years across Indian wetlands; SoIB 2023).",
        "ecological_role": "Important controller of mosquitoes, chironomid midges, aphids, and dipteran larvae around wetlands and livestock.",
        "discovery_history": "Described by Linnaeus (1758) as Motacilla flava; Indian-wintering race M. f. beema described by Colonel William Henry Sykes (1832) from the Deccan Plateau."
    },
    "Black-tailed Godwit": {
        "order": "Charadriiformes",
        "family": "Scolopacidae",
        "authority": "Linnaeus, 1758",
        "vernacular_names": "Hindi: Gudera / Gairiya | Tamil: Karuval மூக்கன் (Karuval Mookkan) | Odia: Gada Chadei",
        "body_length": "36–44 cm",
        "wingspan": "62–70 cm",
        "body_mass": "230–400 g",
        "lifespan": "15–22 years",
        "plumage_and_dimorphism": "Large, graceful, long-legged wader with a very long (7.5–12 cm), straight, pink-based black-tipped bill. In winter plumage, uniform brownish-grey above and white below. In flight, displays a diagnostic bold white wingbar and a pure white rump contrasting with a broad jet-black tail band. In spring breeding plumage, head, neck, and breast turn rich brick-red.",
        "indian_distribution": "Widespread winter migrant (August–April) across coastal mudflats and inland freshwater wetlands (Chilika Lake hosts 60,000+ birds; Bhitarkanika, Point Calimere, Pulicat, Sultanpur, Keoladeo).",
        "vocalizations": "Loud, nasal 'wicka-wicka-wicka' in flight.",
        "breeding_biology": "Breeds April–July in temperate Eurasian wet meadows, bogs, and steppes. Ground nest in tall grass; clutch: 4 olive-green blotched eggs; incubation 22–24 days.",
        "wpa_schedule": "Schedule I, Indian Wildlife (Protection) Act, 1972; CMS Appendix II",
        "soib_trend": "Near Threatened globally & declining in inland Indian wetlands due to habitat conversion (SoIB 2023).",
        "ecological_role": "Deep-probing mudflat specialist regulating polychaete worms, bivalve molluscs, and aquatic tubers (Scirpus); flagship conservation taxon of the Central Asian Flyway.",
        "discovery_history": "Described by Linnaeus (1758) as Scolopax limosa; eastern subspecies L. l. melanuroides described by John Gould (1846)."
    }
}


def get_complete_species_dossier(
    species_name: str,
    prediction_result: Optional[Dict[str, Any]] = None,
    observations: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Assemble the complete ornithological dossier, historical discovery record till date,
    live AI classification metrics, and cumulative session survey statistics for a bird species.
    """
    canonical = get_canonical_species_name(species_name) if species_name else "Unknown"
    base_meta = get_species_metadata(canonical) or {}
    ext_meta = SPECIES_EXTENDED_DOSSIERS.get(canonical, {})

    # Compute cumulative discovery & observation statistics from session/survey logs
    obs_list = observations or []
    verified_obs = [
        o for o in obs_list
        if not o.get("is_uncertain", False) and o.get("bird_detected", True) is not False
    ]
    species_obs = [
        o for o in verified_obs
        if get_canonical_species_name(o.get("species", "")) == canonical
    ]
    total_verified = len(verified_obs)
    species_count = len(species_obs)
    rel_abundance = round(species_count / total_verified, 4) if total_verified > 0 else 0.0
    mean_conf = (
        round(sum(float(o.get("confidence", 0.0)) for o in species_obs) / species_count, 4)
        if species_count > 0 else 0.0
    )
    timestamps = [o.get("timestamp", "") for o in species_obs if o.get("timestamp")]

    dossier = {
        "species_name": canonical,
        "scientific_name": base_meta.get("scientific_name", f"Taxon {canonical}"),
        "kingdom": "Animalia",
        "phylum": "Chordata",
        "class_name": "Aves (Birds)",
        "order": ext_meta.get("order", "Passeriformes / Avian Order"),
        "family": ext_meta.get("family", "Avian Family"),
        "authority": ext_meta.get("authority", "Classical Ornithological Authority"),
        "vernacular_names": ext_meta.get("vernacular_names", "Recorded in Indian regional ornithological lexicons"),
        "status_in_india": base_meta.get("status_in_india", "Recorded Taxon"),
        "category": base_meta.get("category", "Resident"),
        "iucn_status": base_meta.get("iucn_status", "Least Concern (LC)"),
        "wpa_schedule": ext_meta.get("wpa_schedule", "Protected under Indian Wildlife (Protection) Act, 1972"),
        "soib_trend": ext_meta.get("soib_trend", "Assessed under State of India's Birds (SoIB 2023) National Synthesis"),
        "body_length": ext_meta.get("body_length", "Medium avian biometric class"),
        "wingspan": ext_meta.get("wingspan", "Proportional to wing-loading guild"),
        "body_mass": ext_meta.get("body_mass", "Standard passerine/non-passerine mass"),
        "lifespan": ext_meta.get("lifespan", "5–15 years in the wild"),
        "plumage_and_dimorphism": ext_meta.get(
            "plumage_and_dimorphism",
            "Diagnostic plumage pattern, bill morphology, and feather coloration used for fine-grained visual recognition."
        ),
        "habitat": base_meta.get("habitat", "Woodland, wetland, or grassland avian habitat."),
        "diet": base_meta.get("diet", "Insects, seeds, nectar, or aquatic fauna."),
        "migration_details": base_meta.get("migration_details", "Documented in Indian ornithological checklists."),
        "indian_distribution": ext_meta.get(
            "indian_distribution",
            "Recorded across relevant Indian biogeographic zones and Important Bird Areas (IBAs)."
        ),
        "vocalizations": ext_meta.get("vocalizations", "Characteristic species-specific contact and territorial vocalizations."),
        "breeding_biology": ext_meta.get("breeding_biology", "Seasonal nesting and parental care aligned with resource availability."),
        "ecological_role": ext_meta.get("ecological_role", "Contributes to trophic regulation, seed dispersal, or insect control."),
        "discovery_history": ext_meta.get(
            "discovery_history",
            "Documented in formal ornithological taxonomy, BNHS surveys, and eBird India citizen-science records."
        ),
        "reference_source": base_meta.get("reference_source", "Salim Ali (BNHS); eBird India; IUCN Red List."),
        "survey_stats": {
            "sightings_count": species_count,
            "total_survey_observations": total_verified,
            "relative_abundance": rel_abundance,
            "relative_abundance_percent": f"{rel_abundance * 100:.2f}%",
            "mean_confidence_percent": f"{mean_conf * 100:.1f}%",
            "first_recorded": timestamps[0] if timestamps else "Current Inspection",
            "latest_recorded": timestamps[-1] if timestamps else "Current Inspection",
        },
        "ai_prediction": prediction_result
    }
    return dossier


def generate_bird_final_report_markdown(
    species_name: str,
    prediction_result: Optional[Dict[str, Any]] = None,
    observations: Optional[List[Dict[str, Any]]] = None
) -> str:
    """
    Generate a complete, formatted Markdown Final Report containing all taxonomic,
    morphological, ecological, conservation, and discovery details till date.
    """
    d = get_complete_species_dossier(species_name, prediction_result, observations)
    stats = d["survey_stats"]
    pred = d.get("ai_prediction") or {}

    ai_section = ""
    if pred:
        top5 = pred.get("top_predictions", [])
        top5_lines = "\n".join(
            [f"  - **{item['species']}** (`{item['raw_species']}`): {item['confidence_percent']}" for item in top5]
        )
        ai_section = f"""
## 2. Deep Learning Recognition & Verification Summary
- **Stage 1 COCO Object Detection Score:** `{pred.get('detection_percent', 'Verified')}`
- **Stage 2 Species Classifier Label:** `{pred.get('raw_species', d['species_name'])}`
- **Mapped Indian Registry Taxon:** **{d['species_name']}** (*{d['scientific_name']}*)
- **Species Classification Confidence:** **{pred.get('confidence_percent', 'N/A')}**
- **Normalized Shannon Entropy ($H_{{norm}}$):** `{pred.get('normalized_entropy', 0.0):.4f}`
- **Top-5 Candidate Probabilities:**
{top5_lines}
"""

    report_md = f"""# COMPREHENSIVE AVIAN FINAL REPORT & SCIENTIFIC DOSSIER
**Species:** {d['species_name']} (*{d['scientific_name']}*)
**Authority:** {d['authority']}
**Status in India:** {d['status_in_india']} ({d['category']})
**IUCN Red List Status:** {d['iucn_status']}

---

## 1. Taxonomic Hierarchy & Vernacular Nomenclature
- **Kingdom:** {d['kingdom']}
- **Phylum:** {d['phylum']}
- **Class:** {d['class_name']}
- **Order:** {d['order']}
- **Family:** {d['family']}
- **Binomial Name:** *{d['scientific_name']}* ({d['authority']})
- **Indian Vernacular Names:** {d['vernacular_names']}
{ai_section}
## 3. Historical Discovery & Ornithological Record Till Date
- **Taxonomic & Historical Discovery:** {d['discovery_history']}
- **State of India's Birds (SoIB 2023) Population Trend:** {d['soib_trend']}
- **Primary Reference Citations:** {d['reference_source']}

## 4. Morphology, Biometrics & Diagnostic Field Marks
- **Body Length:** {d['body_length']}
- **Wingspan:** {d['wingspan']}
- **Body Mass:** {d['body_mass']}
- **Wild Lifespan:** {d['lifespan']}
- **Plumage & Sexual Dimorphism:** {d['plumage_and_dimorphism']}

## 5. Biogeography, Indian Distribution & Migration Ecology
- **Indian Distribution & Key Sites:** {d['indian_distribution']}
- **Migration & Seasonality Details:** {d['migration_details']}
- **Primary Habitat & Microhabitats:** {d['habitat']}

## 6. Trophic Ecology, Vocalizations & Breeding Biology
- **Diet & Foraging Ecology:** {d['diet']}
- **Vocalizations & Acoustic Signature:** {d['vocalizations']}
- **Breeding Season, Nesting & Clutch:** {d['breeding_biology']}

## 7. Conservation Status, Legal Protection & Ecosystem Role
- **IUCN Global Status:** {d['iucn_status']}
- **Indian Statutory Protection:** {d['wpa_schedule']}
- **Ecological Role & Ecosystem Services:** {d['ecological_role']}
- **UN Sustainable Development Goal Alignment:** SDG 15 (Life on Land — Target 15.1 & 15.5)

## 8. Cumulative Field Survey Observations (Discovered in Session Till Date)
- **Verified Sightings of {d['species_name']}:** {stats['sightings_count']}
- **Total Verified Survey Sightings (All Species):** {stats['total_survey_observations']}
- **Relative Abundance ($p_i$):** {stats['relative_abundance']} ({stats['relative_abundance_percent']})
- **Mean Recognition Confidence:** {stats['mean_confidence_percent']}
- **First Recorded Timestamp:** {stats['first_recorded']}
- **Latest Recorded Timestamp:** {stats['latest_recorded']}

---
*Generated by AvianAI India — Deep Learning Bird Species Recognition & Biodiversity Informatics System*
"""
    return report_md


def generate_bird_final_report_html(
    species_name: str,
    prediction_result: Optional[Dict[str, Any]] = None,
    observations: Optional[List[Dict[str, Any]]] = None
) -> str:
    """
    Generate an executive, publication-grade printable HTML Final Report
    (ready for browser inspection or 1-click Print-to-PDF via Ctrl+P)
    containing exhaustive taxonomic, morphological, ecological, and historical
    details discovered till date.
    """
    d = get_complete_species_dossier(species_name, prediction_result, observations)
    stats = d["survey_stats"]
    pred = d.get("ai_prediction") or {}

    conf_str = pred.get("confidence_percent", "Verified (Catalog Profile)") if pred else "Curated Reference Profile"
    det_str = pred.get("detection_percent", "Confirmed") if pred else "Verified"
    raw_lbl = pred.get("raw_species", d["species_name"]) if pred else d["species_name"]
    entropy_val = pred.get("normalized_entropy", 0.0) if pred else 0.0

    # Clean Code for Dossier Ref
    spec_code = "".join([c for c in d["species_name"].upper() if c.isalnum()])[:8]
    doc_ref = f"IND-AVIS-{spec_code}-2026-R1"
    gen_time = datetime.datetime.now().strftime("%d %B %Y, %H:%M:%S IST")

    # IUCN Badge Styling
    iucn = d["iucn_status"]
    if "Vulnerable" in iucn or "Endangered" in iucn:
        iucn_bg = "#fef2f2"
        iucn_color = "#991b1b"
        iucn_border = "#f87171"
    elif "Near Threatened" in iucn:
        iucn_bg = "#fffbeb"
        iucn_color = "#92400e"
        iucn_border = "#fcd34d"
    else:
        iucn_bg = "#ecfdf5"
        iucn_color = "#065f46"
        iucn_border = "#6ee7b7"

    # AI Top-5 Candidate rows if present
    top5_html_rows = ""
    top5 = pred.get("top_predictions", [])
    if top5:
        for idx, item in enumerate(top5):
            prob_pct = item.get("confidence", 0.0) * 100
            top5_html_rows += f"""
            <tr>
              <td style="text-align: center; font-weight: 700;">#{idx + 1}</td>
              <td style="font-weight: 600;">{item.get('species', 'N/A')}</td>
              <td><code>{item.get('raw_species', 'N/A')}</code></td>
              <td style="text-align: right; font-weight: 700; color: #1b4332;">{item.get('confidence_percent', '0.0%')}</td>
              <td style="width: 140px;">
                <div style="background: #e2ece6; border-radius: 4px; height: 8px; overflow: hidden;">
                  <div style="background: #2d6a4f; width: {prob_pct:.1f}%; height: 100%;"></div>
                </div>
              </td>
            </tr>
            """

    ai_table_section = ""
    if pred:
        ai_table_section = f"""
    <!-- 2. AI COMPUTER VISION VERIFICATION -->
    <div class="report-section">
      <div class="section-title">2. Deep Learning Computer Vision & Verification Metrics</div>
      <div class="grid-2">
        <div class="card">
          <span class="card-label">Stage 1 COCO Object Detection</span>
          <div class="card-value">Bird Confirmed ({det_str})</div>
          <div class="card-sub">SSDLite320 MobileNetV3 Backbone</div>
        </div>
        <div class="card">
          <span class="card-label">Stage 2 Species Probability</span>
          <div class="card-value">{conf_str}</div>
          <div class="card-sub">EfficientNet-B0 Custom Head</div>
        </div>
        <div class="card">
          <span class="card-label">Normalized Prediction Entropy</span>
          <div class="card-value">{entropy_val:.4f}</div>
          <div class="card-sub">OOD Cutoff Safeguard: &lt; 0.8800</div>
        </div>
        <div class="card">
          <span class="card-label">Model Class Mapping</span>
          <div class="card-value"><code>{raw_lbl}</code></div>
          <div class="card-sub">Canonical Indian Registry Taxon</div>
        </div>
      </div>

      <table class="report-table" style="margin-top: 14px;">
        <thead>
          <tr>
            <th style="text-align: center; width: 40px;">Rank</th>
            <th>Canonical Candidate Species</th>
            <th>Raw Architecture Label</th>
            <th style="text-align: right;">Softmax Confidence</th>
            <th>Probability Bar</th>
          </tr>
        </thead>
        <tbody>
          {top5_html_rows}
        </tbody>
      </table>
    </div>
    """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Official Avian Dossier - {d['species_name']} ({d['scientific_name']})</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Playfair+Display:ital,wght@0,600;0,700;1,600&display=swap');

  * {{ box-sizing: border-box; }}
  body {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    background-color: #f0f4f1;
    color: #1b382b;
    margin: 0;
    padding: 32px 16px;
    line-height: 1.6;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  .report-page {{
    max-width: 960px;
    margin: 0 auto;
    background: #ffffff;
    border: 1px solid #cce3d5;
    border-radius: 16px;
    padding: 40px 48px;
    box-shadow: 0 10px 30px rgba(19, 62, 43, 0.08);
  }}

  /* Institutional Header */
  .inst-header {{
    border-bottom: 2px solid #1b4332;
    padding-bottom: 16px;
    margin-bottom: 24px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
  }}
  .inst-title {{
    font-size: 0.8rem;
    font-weight: 800;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    color: #2d6a4f;
  }}
  .inst-sub {{
    font-size: 0.72rem;
    color: #52665f;
    font-weight: 600;
    margin-top: 2px;
  }}
  .doc-meta {{
    text-align: right;
    font-size: 0.72rem;
    color: #4e655c;
    font-family: 'Courier New', Courier, monospace;
    line-height: 1.4;
  }}

  /* Executive Banner */
  .banner {{
    background: linear-gradient(135deg, #133e2b 0%, #1b4332 50%, #2d6a4f 100%);
    color: #ffffff;
    border-radius: 14px;
    padding: 28px 32px;
    margin-bottom: 28px;
    box-shadow: 0 4px 16px rgba(19, 62, 43, 0.2);
  }}
  .banner-eyebrow {{
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #b7e4c7;
    font-weight: 700;
  }}
  .species-title {{
    font-family: 'Playfair Display', Georgia, serif;
    font-size: 2.3rem;
    font-weight: 700;
    margin: 4px 0 2px 0;
    color: #ffffff;
    line-height: 1.15;
  }}
  .species-sci {{
    font-size: 1.2rem;
    font-style: italic;
    color: #d8f3dc;
    margin-bottom: 16px;
  }}
  .pill-strip {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 14px;
  }}
  .pill {{
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.25);
    padding: 5px 14px;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
    color: #ffffff;
  }}
  .pill-iucn {{
    background: {iucn_bg} !important;
    color: {iucn_color} !important;
    border: 1px solid {iucn_border} !important;
    font-weight: 700 !important;
  }}

  /* Report Sections */
  .report-section {{
    margin-bottom: 28px;
    page-break-inside: avoid;
  }}
  .section-title {{
    font-size: 1.15rem;
    font-weight: 800;
    color: #1b4332;
    border-bottom: 1.5px solid #d8f3dc;
    padding-bottom: 6px;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 8px;
  }}

  /* Grid Layouts */
  .grid-2 {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }}
  .grid-4 {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
  }}
  .card {{
    background: #f8faf8;
    border: 1px solid #e1ece5;
    border-radius: 10px;
    padding: 12px 16px;
  }}
  .card-label {{
    display: block;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #2d6a4f;
    margin-bottom: 4px;
  }}
  .card-value {{
    font-size: 0.95rem;
    font-weight: 700;
    color: #1b4332;
  }}
  .card-sub {{
    font-size: 0.75rem;
    color: #52665f;
    margin-top: 2px;
  }}

  .text-box {{
    background: #f8faf8;
    border: 1px solid #e1ece5;
    border-radius: 10px;
    padding: 14px 18px;
    font-size: 0.9rem;
    color: #244436;
    margin-top: 10px;
    line-height: 1.6;
  }}
  .text-box b {{
    color: #1b4332;
  }}

  /* Professional Data Tables */
  .report-table {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 10px;
    font-size: 0.86rem;
  }}
  .report-table th {{
    background: #eef5f0;
    color: #1b4332;
    font-weight: 700;
    text-align: left;
    padding: 9px 12px;
    border: 1px solid #d8e6dc;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.4px;
  }}
  .report-table td {{
    padding: 9px 12px;
    border: 1px solid #e2ece5;
    color: #244436;
  }}
  .report-table tr:nth-child(even) td {{
    background: #fbfdfb;
  }}

  /* Verification & Sign-off Block */
  .signoff-box {{
    margin-top: 36px;
    border: 1.5px dashed #95d5b2;
    background: #f7faf8;
    border-radius: 12px;
    padding: 20px 24px;
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: 20px;
    align-items: center;
  }}
  .signoff-title {{
    font-size: 0.85rem;
    font-weight: 800;
    color: #1b4332;
    text-transform: uppercase;
    margin-bottom: 4px;
  }}
  .signoff-text {{
    font-size: 0.78rem;
    color: #4e655c;
    line-height: 1.5;
  }}
  .seal {{
    text-align: center;
    border: 2px solid #2d6a4f;
    border-radius: 10px;
    padding: 10px;
    background: #ffffff;
    color: #1b4332;
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 0.5px;
    text-transform: uppercase;
  }}

  .footer-meta {{
    margin-top: 24px;
    text-align: center;
    font-size: 0.72rem;
    color: #748c80;
    border-top: 1px solid #e1ece5;
    padding-top: 14px;
  }}

  /* Print Stylesheet */
  @media print {{
    body {{
      background: #ffffff;
      padding: 0;
      color: #000000;
    }}
    .report-page {{
      border: none;
      box-shadow: none;
      padding: 0;
      max-width: 100%;
    }}
    .banner {{
      background: #1b4332 !important;
      color: #ffffff !important;
      box-shadow: none;
      padding: 20px;
    }}
    .card, .text-box, .report-table th, .report-table td {{
      background: #ffffff !important;
      border-color: #cccccc !important;
      color: #000000 !important;
    }}
    .signoff-box {{
      border: 1px solid #999999;
      background: #ffffff;
    }}
  }}
</style>
</head>
<body>

<div class="report-page">
  <!-- INSTITUTIONAL HEADER -->
  <div class="inst-header">
    <div>
      <div class="inst-title">AvianAI India • National Avifauna Informatics Repository</div>
      <div class="inst-sub">Center for Ecological Deep Learning & Biodiversity Computing</div>
    </div>
    <div class="doc-meta">
      <div>REF: <b>{doc_ref}</b></div>
      <div>GENERATED: {gen_time}</div>
      <div>VERIFIED RECORD</div>
    </div>
  </div>

  <!-- EXECUTIVE BANNER -->
  <div class="banner">
    <div class="banner-eyebrow">Official Scientific Species Dossier • Discovered Till Date</div>
    <div class="species-title">{d['species_name']}</div>
    <div class="species-sci"><i>{d['scientific_name']}</i> — {d['authority']}</div>
    <div class="pill-strip">
      <span class="pill">🌿 {d['status_in_india']}</span>
      <span class="pill">✈️ {d['category']}</span>
      <span class="pill pill-iucn">IUCN: {d['iucn_status']}</span>
      <span class="pill">⚖️ {d['wpa_schedule']}</span>
      <span class="pill">🎯 UN SDG 15 (Life on Land)</span>
    </div>
  </div>

  <!-- 1. TAXONOMIC CLASSIFICATION -->
  <div class="report-section">
    <div class="section-title">1. Taxonomic Classification & Vernacular Nomenclature</div>
    <div class="grid-4">
      <div class="card"><span class="card-label">Kingdom & Phylum</span><div class="card-value">{d['kingdom']} / {d['phylum']}</div></div>
      <div class="card"><span class="card-label">Class</span><div class="card-value">{d['class_name']}</div></div>
      <div class="card"><span class="card-label">Order</span><div class="card-value">{d['order']}</div></div>
      <div class="card"><span class="card-label">Family</span><div class="card-value">{d['family']}</div></div>
    </div>
    <div class="text-box">
      <b>Binomial Nomenclature & Authority:</b> <i>{d['scientific_name']}</i> ({d['authority']})<br>
      <b>Indian Vernacular & Regional Names:</b> {d['vernacular_names']}
    </div>
  </div>

  {ai_table_section}

  <!-- 3. MORPHOLOGY & BIOMETRICS -->
  <div class="report-section">
    <div class="section-title">3. Morphology, Biometrics & Diagnostic Field Marks</div>
    <div class="grid-4">
      <div class="card"><span class="card-label">Body Length</span><div class="card-value">{d['body_length']}</div></div>
      <div class="card"><span class="card-label">Wingspan</span><div class="card-value">{d['wingspan']}</div></div>
      <div class="card"><span class="card-label">Body Mass</span><div class="card-value">{d['body_mass']}</div></div>
      <div class="card"><span class="card-label">Wild Lifespan</span><div class="card-value">{d['lifespan']}</div></div>
    </div>
    <div class="text-box">
      <b>Plumage Traits & Sexual Dimorphism:</b> {d['plumage_and_dimorphism']}
    </div>
  </div>

  <!-- 4. BIOGEOGRAPHY & DISTRIBUTION -->
  <div class="report-section">
    <div class="section-title">4. Biogeography, Indian Distribution & Migration Ecology</div>
    <div class="text-box">
      <b>Distribution Across Indian States & Key Sanctuaries:</b> {d['indian_distribution']}<br><br>
      <b>Migration Pathways & Seasonality:</b> {d['migration_details']}<br><br>
      <b>Primary Habitat & Microhabitat Niches:</b> {d['habitat']}
    </div>
  </div>

  <!-- 5. TROPHIC ECOLOGY & BREEDING BIOLOGY -->
  <div class="report-section">
    <div class="section-title">5. Trophic Ecology, Vocalizations & Breeding Biology</div>
    <div class="text-box">
      <b>Diet & Foraging Strategy:</b> {d['diet']}<br><br>
      <b>Acoustic Signature & Vocalizations:</b> {d['vocalizations']}<br><br>
      <b>Breeding Biology, Nest Architecture & Clutch:</b> {d['breeding_biology']}<br><br>
      <b>Ecological Services & Ecosystem Role:</b> {d['ecological_role']}
    </div>
  </div>

  <!-- 6. HISTORICAL DISCOVERY & SOIB ASSESSMENT -->
  <div class="report-section">
    <div class="section-title">6. Historical Discovery & Ornithological Record Till Date</div>
    <div class="text-box">
      <b>Formal Scientific Discovery:</b> {d['discovery_history']}<br><br>
      <b>State of India's Birds (SoIB 2023) National Trend:</b> {d['soib_trend']}<br><br>
      <b>Authoritative Scientific Citations:</b> {d['reference_source']}
    </div>
  </div>

  <!-- 7. CUMULATIVE SURVEY SIGHTINGS TILL DATE -->
  <div class="report-section">
    <div class="section-title">7. Cumulative Field Survey Observations (Discovered Till Date)</div>
    <div class="grid-4">
      <div class="card"><span class="card-label">Verified Observations</span><div class="card-value">{stats['sightings_count']} sighting(s)</div></div>
      <div class="card"><span class="card-label">Community Share (pᵢ)</span><div class="card-value">{stats['relative_abundance_percent']}</div></div>
      <div class="card"><span class="card-label">Mean Confidence</span><div class="card-value">{stats['mean_confidence_percent']}</div></div>
      <div class="card"><span class="card-label">Total Survey Size</span><div class="card-value">{stats['total_survey_observations']} birds</div></div>
    </div>
    <div class="text-box">
      <b>First Observed Timestamp:</b> {stats['first_recorded']}<br>
      <b>Latest Observed Timestamp:</b> {stats['latest_recorded']}
    </div>
  </div>

  <!-- OFFICIAL SIGN-OFF BLOCK -->
  <div class="signoff-box">
    <div>
      <div class="signoff-title">Official Scientific Verification Declaration</div>
      <div class="signoff-text">
        This document represents an authoritative ornithological research dossier synthesized from
        deep learning computer vision (Two-Stage Detector + EfficientNet-B0), the State of India's Birds (SoIB 2023)
        synthesis, eBird India registry, and classic South Asian avifauna monographs.
      </div>
    </div>
    <div class="seal">
      <div style="font-size: 1.1rem; margin-bottom: 2px;">✔</div>
      AvianAI India<br>Verified Record<br>SDG 15 Compliant
    </div>
  </div>

  <div class="footer-meta">
    Department of Computer Science & Engineering (AI & ML) • College Environmental Science Initiative<br>
    UN Sustainable Development Goal 15: Life on Land • Document Reference: {doc_ref}
  </div>
</div>

</body>
</html>"""
    return html


def generate_bird_final_report_pdf(
    species_name: str,
    prediction_result: Optional[Dict[str, Any]] = None,
    observations: Optional[List[Dict[str, Any]]] = None
) -> bytes:
    """
    Generate an executive, publication-grade printable PDF Final Report
    containing exhaustive taxonomic, morphological, ecological, conservation,
    and historical details discovered till date.
    """
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError("ReportLab is required for PDF generation. Install via 'pip install reportlab'.")

    d = get_complete_species_dossier(species_name, prediction_result, observations)
    stats = d["survey_stats"]
    pred = d.get("ai_prediction") or {}

    spec_code = "".join([c for c in d["species_name"].upper() if c.isalnum()])[:8]
    doc_ref = f"IND-AVIS-{spec_code}-2026-R1"
    gen_time = datetime.datetime.now().strftime("%d %B %Y, %H:%M:%S IST")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=38
    )

    class NumberedCanvas(canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_page_states = []

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            num_pages = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self.draw_decorations(num_pages)
                canvas.Canvas.showPage(self)
            canvas.Canvas.save(self)

        def draw_decorations(self, page_count):
            self.saveState()
            self.setFont("Helvetica", 7.5)
            self.setFillColor(colors.HexColor("#4e655c"))
            
            # Header on later pages
            if self._pageNumber > 1:
                self.drawString(36, 842 - 24, "AvianAI India • National Avifauna Informatics Repository")
                self.drawRightString(595 - 36, 842 - 24, f"Official Dossier: {d['species_name']} ({doc_ref})")
                self.setStrokeColor(colors.HexColor("#cce3d5"))
                self.setLineWidth(0.5)
                self.line(36, 842 - 28, 595 - 36, 842 - 28)

            # Footer on all pages
            self.setStrokeColor(colors.HexColor("#cce3d5"))
            self.setLineWidth(0.5)
            self.line(36, 28, 595 - 36, 28)
            
            self.drawString(36, 18, "AvianAI India • UN SDG 15 (Life on Land) • College Environmental Science Initiative")
            self.drawRightString(595 - 36, 18, f"Page {self._pageNumber} of {page_count}")
            self.restoreState()

    def esc(val):
        if val is None:
            return ""
        return html.escape(str(val))

    # Base styles
    styles = getSampleStyleSheet()

    eyebrow_s = ParagraphStyle(
        "Eyebrow",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#b7e4c7")
    )
    title_s = ParagraphStyle(
        "Title",
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.white
    )
    sci_s = ParagraphStyle(
        "Sci",
        fontName="Helvetica-Oblique",
        fontSize=10.5,
        leading=13.5,
        textColor=colors.HexColor("#d8f3dc")
    )
    sec_s = ParagraphStyle(
        "Sec",
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#1b4332")
    )
    body_s = ParagraphStyle(
        "Body",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#162a22")
    )
    box_s = ParagraphStyle(
        "Box",
        fontName="Helvetica",
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#244436")
    )
    badge_s = ParagraphStyle(
        "Badge",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.white,
        alignment=1
    )
    th_s = ParagraphStyle(
        "TH",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#1b4332")
    )
    td_s = ParagraphStyle(
        "TD",
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#162a22")
    )

    story = []

    # 1. Institutional Header
    hdr_data = [
        [
            Paragraph("<b>AVIANAI INDIA • NATIONAL AVIFAUNA INFORMATICS REPOSITORY</b><br/><font size=\"6.5\" color=\"#52665f\">Center for Ecological Deep Learning & Biodiversity Computing</font>", body_s),
            Paragraph(f"<font size=\"7\" color=\"#1b4332\"><b>REF:</b> {doc_ref}</font><br/><font size=\"6.5\" color=\"#52665f\"><b>DATE:</b> {esc(gen_time)}</font><br/><font size=\"6.5\" color=\"#2d6a4f\"><b>OFFICIAL VERIFIED DOSSIER</b></font>", ParagraphStyle("HdrR", parent=body_s, alignment=2))
        ]
    ]
    hdr_tbl = Table(hdr_data, colWidths=[340, 183])
    hdr_tbl.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(hdr_tbl)
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#1b4332"), spaceBefore=2, spaceAfter=8))

    # 2. Executive Banner
    badge_cells = [
        Paragraph(f"🌿 {esc(d['status_in_india'])}", badge_s),
        Paragraph(f"✈️ {esc(d['category'])}", badge_s),
        Paragraph(f"IUCN: {esc(d['iucn_status'])}", badge_s),
        Paragraph(f"⚖️ {esc(d['wpa_schedule'])}", badge_s),
        Paragraph("🎯 UN SDG 15", badge_s),
    ]
    badges_tbl = Table([badge_cells], colWidths=[103, 85, 120, 110, 85])
    badges_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#255d44")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 2),
        ("RIGHTPADDING", (0,0), (-1,-1), 2),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
    ]))

    banner_content = [
        [Paragraph("OFFICIAL SCIENTIFIC SPECIES DOSSIER • DISCOVERED TILL DATE", eyebrow_s)],
        [Paragraph(esc(d["species_name"]), title_s)],
        [Paragraph(f"<i>{esc(d['scientific_name'])}</i> — {esc(d['authority'])}", sci_s)],
        [Spacer(1, 4)],
        [badges_tbl]
    ]
    banner_tbl = Table(banner_content, colWidths=[503])
    banner_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#1b4332")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 14),
        ("RIGHTPADDING", (0,0), (-1,-1), 14),
        ("TOPPADDING", (0,0), (-1,-1), 10),
        ("BOTTOMPADDING", (0,0), (-1,-1), 10),
    ]))
    story.append(banner_tbl)
    story.append(Spacer(1, 9))

    # 3. Section 1: Taxonomic Classification
    story.append(Paragraph("1. Taxonomic Classification & Vernacular Nomenclature", sec_s))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d8f3dc"), spaceBefore=2, spaceAfter=5))

    tax_grid = [
        [
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>KINGDOM & PHYLUM</b></font><br/><b>{esc(d['kingdom'])} / {esc(d['phylum'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>CLASS</b></font><br/><b>{esc(d['class_name'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>ORDER</b></font><br/><b>{esc(d['order'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>FAMILY</b></font><br/><b>{esc(d['family'])}</b>", body_s)
        ]
    ]
    tax_tbl = Table(tax_grid, colWidths=[125, 126, 126, 126])
    tax_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("INNERGRID", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(tax_tbl)

    vern_data = [[
        Paragraph(f"<b>Binomial Nomenclature & Authority:</b> <i>{esc(d['scientific_name'])}</i> ({esc(d['authority'])})<br/><b>Indian Vernacular & Regional Names:</b> {esc(d['vernacular_names'])}", box_s)
    ]]
    vern_tbl = Table(vern_data, colWidths=[503])
    vern_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(Spacer(1, 4))
    story.append(vern_tbl)
    story.append(Spacer(1, 9))

    # 4. Section 2: Deep Learning Vision (if prediction exists)
    if pred:
        story.append(Paragraph("2. Deep Learning Computer Vision & Verification Metrics", sec_s))
        story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d8f3dc"), spaceBefore=2, spaceAfter=5))

        det_str = pred.get("detection_percent", "Confirmed")
        conf_str = pred.get("confidence_percent", "N/A")
        ent_val = pred.get("normalized_entropy", 0.0)
        raw_lbl = pred.get("raw_species", d["species_name"])

        ai_grid = [
            [
                Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>STAGE 1 COCO DETECTOR</b></font><br/><b>Bird Confirmed ({esc(det_str)})</b><br/><font size=\"6.5\" color=\"#52665f\">SSDLite320 MobileNetV3</font>", body_s),
                Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>STAGE 2 CLASSIFIER</b></font><br/><b>{esc(conf_str)} Probability</b><br/><font size=\"6.5\" color=\"#52665f\">EfficientNet-B0 Custom Head</font>", body_s),
                Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>PREDICTION ENTROPY</b></font><br/><b>{ent_val:.4f}</b><br/><font size=\"6.5\" color=\"#52665f\">OOD Cutoff Safeguard: &lt; 0.8800</font>", body_s),
                Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>MODEL CLASS MAPPING</b></font><br/><b>{esc(raw_lbl)}</b><br/><font size=\"6.5\" color=\"#52665f\">Canonical Indian Registry Taxon</font>", body_s)
            ]
        ]
        ai_tbl = Table(ai_grid, colWidths=[125, 126, 126, 126])
        ai_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
            ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
            ("INNERGRID", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("TOPPADDING", (0,0), (-1,-1), 5),
            ("BOTTOMPADDING", (0,0), (-1,-1), 5),
            ("LEFTPADDING", (0,0), (-1,-1), 8),
            ("RIGHTPADDING", (0,0), (-1,-1), 8),
        ]))
        story.append(ai_tbl)

        top5 = pred.get("top_predictions", [])
        if top5:
            story.append(Spacer(1, 4))
            top5_rows = [[
                Paragraph("Rank", th_s),
                Paragraph("Canonical Candidate Species", th_s),
                Paragraph("Raw Model Label", th_s),
                Paragraph("Softmax Confidence", th_s)
            ]]
            for idx, item in enumerate(top5):
                top5_rows.append([
                    Paragraph(f"#{idx + 1}", td_s),
                    Paragraph(f"<b>{esc(item.get('species', 'N/A'))}</b>", td_s),
                    Paragraph(f"<code>{esc(item.get('raw_species', 'N/A'))}</code>", td_s),
                    Paragraph(f"<b>{esc(item.get('confidence_percent', '0.0%'))}</b>", td_s)
                ])
            top5_tbl = Table(top5_rows, colWidths=[45, 208, 140, 110])
            top5_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#eef5f0")),
                ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#d8e6dc")),
                ("INNERGRID", (0,0), (-1,-1), 0.5, colors.HexColor("#e2ece5")),
                ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                ("TOPPADDING", (0,0), (-1,-1), 4),
                ("BOTTOMPADDING", (0,0), (-1,-1), 4),
                ("LEFTPADDING", (0,0), (-1,-1), 6),
                ("RIGHTPADDING", (0,0), (-1,-1), 6),
            ]))
            story.append(top5_tbl)
        story.append(Spacer(1, 9))

    # 5. Section 3: Morphology & Biometrics
    story.append(Paragraph("3. Morphology, Biometrics & Diagnostic Field Marks", sec_s))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d8f3dc"), spaceBefore=2, spaceAfter=5))

    morph_grid = [
        [
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>BODY LENGTH</b></font><br/><b>{esc(d['body_length'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>WINGSPAN</b></font><br/><b>{esc(d['wingspan'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>BODY MASS</b></font><br/><b>{esc(d['body_mass'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>WILD LIFESPAN</b></font><br/><b>{esc(d['lifespan'])}</b>", body_s)
        ]
    ]
    morph_tbl = Table(morph_grid, colWidths=[125, 126, 126, 126])
    morph_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("INNERGRID", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(morph_tbl)

    plum_data = [[
        Paragraph(f"<b>Plumage Traits & Sexual Dimorphism:</b> {esc(d['plumage_and_dimorphism'])}", box_s)
    ]]
    plum_tbl = Table(plum_data, colWidths=[503])
    plum_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(Spacer(1, 4))
    story.append(plum_tbl)
    story.append(Spacer(1, 9))

    # 6. Section 4: Biogeography & Distribution
    story.append(Paragraph("4. Biogeography, Indian Distribution & Migration Ecology", sec_s))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d8f3dc"), spaceBefore=2, spaceAfter=5))

    bio_data = [[
        Paragraph(f"<b>Distribution Across Indian States & Key Sanctuaries:</b> {esc(d['indian_distribution'])}<br/><br/><b>Migration Pathways & Seasonality:</b> {esc(d['migration_details'])}<br/><br/><b>Primary Habitat & Microhabitat Niches:</b> {esc(d['habitat'])}", box_s)
    ]]
    bio_tbl = Table(bio_data, colWidths=[503])
    bio_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(bio_tbl)
    story.append(Spacer(1, 9))

    # 7. Section 5: Trophic Ecology & Breeding
    story.append(Paragraph("5. Trophic Ecology, Vocalizations & Breeding Biology", sec_s))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d8f3dc"), spaceBefore=2, spaceAfter=5))

    eco_data = [[
        Paragraph(f"<b>Diet & Foraging Strategy:</b> {esc(d['diet'])}<br/><br/><b>Acoustic Signature & Vocalizations:</b> {esc(d['vocalizations'])}<br/><br/><b>Breeding Biology, Nest Architecture & Clutch:</b> {esc(d['breeding_biology'])}<br/><br/><b>Ecological Services & Ecosystem Role:</b> {esc(d['ecological_role'])}", box_s)
    ]]
    eco_tbl = Table(eco_data, colWidths=[503])
    eco_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(eco_tbl)
    story.append(Spacer(1, 9))

    # 8. Section 6: Historical Discovery
    story.append(Paragraph("6. Historical Discovery & Ornithological Record Till Date", sec_s))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d8f3dc"), spaceBefore=2, spaceAfter=5))

    hist_data = [[
        Paragraph(f"<b>Formal Scientific Discovery:</b> {esc(d['discovery_history'])}<br/><br/><b>State of India's Birds (SoIB 2023) National Trend:</b> {esc(d['soib_trend'])}<br/><br/><b>Authoritative Scientific Citations:</b> {esc(d['reference_source'])}", box_s)
    ]]
    hist_tbl = Table(hist_data, colWidths=[503])
    hist_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(hist_tbl)
    story.append(Spacer(1, 9))

    # 9. Section 7: Cumulative Field Survey Sightings
    story.append(Paragraph("7. Cumulative Field Survey Observations (Discovered Till Date)", sec_s))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d8f3dc"), spaceBefore=2, spaceAfter=5))

    stats_grid = [
        [
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>VERIFIED SIGHTINGS</b></font><br/><b>{stats['sightings_count']} sighting(s)</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>COMMUNITY SHARE (pᵢ)</b></font><br/><b>{esc(stats['relative_abundance_percent'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>MEAN CONFIDENCE</b></font><br/><b>{esc(stats['mean_confidence_percent'])}</b>", body_s),
            Paragraph(f"<font size=\"6.5\" color=\"#2d6a4f\"><b>TOTAL SURVEY SIZE</b></font><br/><b>{stats['total_survey_observations']} birds</b>", body_s)
        ]
    ]
    stats_tbl = Table(stats_grid, colWidths=[125, 126, 126, 126])
    stats_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("INNERGRID", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(stats_tbl)

    stats_box_data = [[
        Paragraph(f"<b>First Observed Timestamp:</b> {esc(stats['first_recorded'])}<br/><b>Latest Observed Timestamp:</b> {esc(stats['latest_recorded'])}", box_s)
    ]]
    stats_box_tbl = Table(stats_box_data, colWidths=[503])
    stats_box_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8faf8")),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#e1ece5")),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(Spacer(1, 4))
    story.append(stats_box_tbl)
    story.append(Spacer(1, 12))

    # 10. Official Sign-Off Block
    seal_s = ParagraphStyle(
        "Seal",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#1b4332"),
        alignment=1
    )
    signoff_data = [
        [
            Paragraph("<b>OFFICIAL SCIENTIFIC VERIFICATION DECLARATION</b><br/><font size=\"6.5\" color=\"#4e655c\">This document represents an authoritative ornithological research dossier synthesized from deep learning computer vision (Two-Stage Detector + EfficientNet-B0), the State of India's Birds (SoIB 2023) synthesis, eBird India registry, and classic South Asian avifauna monographs.</font>", box_s),
            Paragraph("<b>✔ AVIANAI INDIA</b><br/><font size=\"6.5\" color=\"#2d6a4f\">VERIFIED RECORD<br/>SDG 15 COMPLIANT</font>", seal_s)
        ]
    ]
    signoff_tbl = Table(signoff_data, colWidths=[383, 120])
    signoff_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (0,0), colors.HexColor("#f7faf8")),
        ("BACKGROUND", (1,0), (1,0), colors.white),
        ("BOX", (0,0), (0,0), 0.8, colors.HexColor("#95d5b2")),
        ("BOX", (1,0), (1,0), 1.2, colors.HexColor("#2d6a4f")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("LEFTPADDING", (0,0), (-1,-1), 10),
        ("RIGHTPADDING", (0,0), (-1,-1), 10),
    ]))
    story.append(KeepTogether([signoff_tbl]))

    doc.build(story, canvasmaker=NumberedCanvas)
    return buf.getvalue()

