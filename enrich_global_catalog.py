"""
Global Bird Catalog Enrichment & 7-Continent Showcase Image Curator
===================================================================
Enriches data/global_birds_catalog.json IN-PLACE (preserving exact 2,502-row index
alignment with models/bioclip_global_index.pt):
1. Populates authoritative avian taxonomy (order, family) across the catalog via
   iNaturalist Aves Taxa API (orders + families + species ancestor_ids).
2. Tags all 33 curated Indian species with accurate continents, descriptions, and
   verified ornithological facts from species_data.py.
3. Enriches ~30 iconic worldwide showcase species spanning all 7 continents
   (Asia, Africa, Europe, North America, South America, Australia, Antarctica) with
   iNaturalist taxonomy/conservation status + Wikipedia REST API factual summaries.
4. Curates CC0/CC-BY/CC-BY-SA open-license reference/test images for any global
   showcase species missing from data/global_birds_test/ so every continent has
   photographs and held-out test coverage, updating data/global_test_manifest.csv.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple
import urllib.parse
import urllib.request

from PIL import Image, ImageOps

from dataset_curator import USER_AGENT, crop_with_detector, download_one, fetch_inat_candidates
from model import BirdDetector
from species_data import INDIAN_BIRDS_DATABASE, get_complete_species_dossier


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATALOG_PATH = os.path.join(BASE_DIR, "data", "global_birds_catalog.json")
GLOBAL_TEST_DIR = os.path.join(BASE_DIR, "data", "global_birds_test")
GLOBAL_MANIFEST_PATH = os.path.join(BASE_DIR, "data", "global_test_manifest.csv")


# Continents for all 33 curated Indian species (strictly accurate geographic ranges)
INDIAN_SPECIES_CONTINENTS: Dict[str, List[str]] = {
    "Amur Falcon": ["Asia", "Africa"],
    "Asian Koel": ["Asia", "Australia"],
    "Bar-headed Goose": ["Asia"],
    "Barn Swallow": ["Asia", "Europe", "Africa", "North America", "South America", "Australia"],
    "Black Drongo": ["Asia"],
    "Black Kite": ["Asia", "Europe", "Africa", "Australia"],
    "Cattle Egret": ["Asia", "Africa", "Europe", "North America", "South America", "Australia"],
    "Common Kingfisher": ["Asia", "Europe", "Africa"],
    "Common Myna": ["Asia", "Australia"],
    "Common Tailorbird": ["Asia"],
    "Coppersmith Barbet": ["Asia"],
    "Demoiselle Crane": ["Asia", "Europe", "Africa"],
    "Eurasian Hoopoe": ["Asia", "Europe", "Africa"],
    "Eurasian Spoonbill": ["Asia", "Europe", "Africa"],
    "Greater Coucal": ["Asia"],
    "Greater Flamingo": ["Asia", "Europe", "Africa"],
    "Green Bee-eater": ["Asia", "Africa"],
    "House Crow": ["Asia", "Africa"],
    "House Sparrow": ["Asia", "Europe", "Africa", "North America", "South America", "Australia"],
    "Indian Cormorant": ["Asia"],
    "Indian Grey Hornbill": ["Asia"],
    "Indian Peafowl": ["Asia"],
    "Indian Pond Heron": ["Asia"],
    "Indian Robin": ["Asia"],
    "Indian Roller": ["Asia"],
    "Jungle Babbler": ["Asia"],
    "Northern Pintail": ["Asia", "Europe", "North America", "Africa"],
    "Oriental Magpie-Robin": ["Asia"],
    "Painted Stork": ["Asia"],
    "Red-vented Bulbul": ["Asia"],
    "Rose-ringed Parakeet": ["Asia", "Africa", "Europe"],
    "Sarus Crane": ["Asia", "Australia"],
    "White-throated Kingfisher": ["Asia", "Europe"],
}


# Iconic Global Showcase Species spanning all 7 continents
GLOBAL_SHOWCASE_PROFILES: Dict[str, Dict[str, Any]] = {
    # Antarctica & Sub-Antarctic
    "Emperor Penguin": {
        "continents": ["Antarctica"],
        "region": "Antarctica (circumpolar pack ice & fast ice)",
        "habitat": "Antarctic pack ice, stable coastal fast ice, and surrounding Southern Ocean waters.",
        "diet": "Piscivorous and pelagic; hunts Antarctic silverfish, squid, and krill during deep dives.",
        "iucn_status": "Near Threatened (NT)",
    },
    "Gentoo Penguin": {
        "continents": ["Antarctica"],
        "region": "Antarctic Peninsula & Sub-Antarctic islands",
        "habitat": "Ice-free coastal shores, tussock grass slopes, and frigid sub-Antarctic seas.",
        "diet": "Opportunistic marine forager consuming krill, crustaceans, and nearshore fish.",
        "iucn_status": "Least Concern (LC)",
    },
    "Black-browed Albatross": {
        "continents": ["Antarctica", "South America", "Africa", "Australia"],
        "region": "Southern Ocean, Sub-Antarctic islands, southern coasts",
        "habitat": "Open pelagic Southern Ocean waters and steep tussock-covered oceanic island cliffs.",
        "diet": "Feeds on squid, fish, crustaceans, and fishery discards near the sea surface.",
        "iucn_status": "Least Concern (LC)",
    },
    "Southern Royal Albatross": {
        "continents": ["Antarctica", "Australia", "South America"],
        "region": "Sub-Antarctic islands (Campbell & Auckland Islands) & Southern Ocean",
        "habitat": "Sweeping pelagic Southern Ocean waters and windswept sub-Antarctic island plateaus.",
        "diet": "Cephalopods (squid), fish, and pelagic crustaceans captured by surface-seizing.",
        "iucn_status": "Vulnerable (VU)",
    },
    # Africa
    "Secretarybird": {
        "continents": ["Africa"],
        "region": "Sub-Saharan Africa",
        "habitat": "Open grasslands, acacia savannas, and dry scrublands south of the Sahara.",
        "diet": "Carnivorous terrestrial hunter preying on snakes, lizards, locusts, tortoises, and small mammals.",
        "iucn_status": "Endangered (EN)",
    },
    "African Fish-Eagle": {
        "continents": ["Africa"],
        "region": "Sub-Saharan Africa",
        "habitat": "Freshwater lakes, broad rivers, reservoirs, swamps, and wooded coastal estuaries.",
        "diet": "Predominantly piscivorous; snatches catfish and cichlids from water surfaces, occasionally taking waterbirds.",
        "iucn_status": "Least Concern (LC)",
    },
    "Lilac-breasted Roller": {
        "continents": ["Africa"],
        "region": "Eastern and Southern Africa",
        "habitat": "Open woodland savannas, acacia thornveld, and bushveld with elevated perches.",
        "diet": "Feeds on grasshoppers, beetles, scorpions, spiders, and small lizards spotted from high perches.",
        "iucn_status": "Least Concern (LC)",
    },
    "Common Ostrich": {
        "continents": ["Africa"],
        "region": "Africa (Sahel, East & Southern African savannas)",
        "habitat": "Arid savannas, semi-deserts, and open Sahelian grasslands.",
        "diet": "Omnivorous; primarily grazes on seeds, shrubs, roots, leaves, plus insects and small vertebrates.",
        "iucn_status": "Least Concern (LC)",
    },
    "African Penguin": {
        "continents": ["Africa"],
        "region": "Coastlines of South Africa and Namibia",
        "habitat": "Inshore cold Benguela Current waters and sandy or rocky coastal island rookeries.",
        "diet": "Pelagic schooling fish such as anchovies and sardines, plus squid and crustaceans.",
        "iucn_status": "Critically Endangered (CR)",
    },
    # Europe
    "European Robin": {
        "continents": ["Europe", "Asia", "Africa"],
        "region": "Europe, Western Siberia, and North Africa",
        "habitat": "Woodlands, hedgerows, parks, and suburban gardens across temperate Europe.",
        "diet": "Feeds on earthworms, beetles, spiders, seeds, and autumn berries.",
        "iucn_status": "Least Concern (LC)",
    },
    "Atlantic Puffin": {
        "continents": ["Europe", "North America"],
        "region": "North Atlantic coasts & islands (Iceland, UK, Norway, Maine, Newfoundland)",
        "habitat": "Cold pelagic North Atlantic waters in winter; sea cliffs and grassy island burrows when breeding.",
        "diet": "Piscivorous diver carrying multiple sand eels, herring, and capelin crosswise in its bill.",
        "iucn_status": "Vulnerable (VU)",
    },
    "Mute Swan": {
        "continents": ["Europe", "Asia", "North America"],
        "region": "Temperate Europe, Central Asia (introduced in North America & elsewhere)",
        "habitat": "Slow rivers, tranquil freshwater lakes, marshes, and sheltered coastal lagoons.",
        "diet": "Mainly herbivorous aquatic grazer feeding on submerged waterweeds, algae, and shoreline grasses.",
        "iucn_status": "Least Concern (LC)",
    },
    "Barn Owl": {
        "continents": ["Europe", "Asia", "Africa", "North America", "South America", "Australia"],
        "region": "Cosmopolitan (every continent except Antarctica)",
        "habitat": "Open farmland, grasslands, woodland edges, marshes, barns, and hollow trees.",
        "diet": "Nocturnal raptor hunting voles, mice, shrews, and small nocturnal mammals using asymmetric ear acoustics.",
        "iucn_status": "Least Concern (LC)",
    },
    # North America
    "Bald Eagle": {
        "continents": ["North America"],
        "region": "Alaska, Canada, United States, and northern Mexico",
        "habitat": "Coastal shorelines, large lakes, river valleys, reservoirs, and old-growth perching forests.",
        "diet": "Opportunistic predator; predominantly salmon and other fish, plus waterfowl and carrion.",
        "iucn_status": "Least Concern (LC)",
    },
    "Great Blue Heron": {
        "continents": ["North America", "South America"],
        "region": "North & Central America, Caribbean, and Galapagos",
        "habitat": "Freshwater marshes, tidal mudflats, wooded swamps, mangroves, and shorelines.",
        "diet": "Stalk-and-strike wader eating fish, amphibians, reptiles, small mammals, and insects.",
        "iucn_status": "Least Concern (LC)",
    },
    "Snowy Owl": {
        "continents": ["North America", "Europe", "Asia"],
        "region": "Circumpolar Arctic tundra and northern temperate winter plains",
        "habitat": "Treeless Arctic tundra during summer breeding; open prairies, dunes, and marshes in winter.",
        "diet": "Preys heavily on lemmings in the Arctic as well as voles, hares, and seabirds.",
        "iucn_status": "Vulnerable (VU)",
    },
    "Ruby-throated Hummingbird": {
        "continents": ["North America"],
        "region": "Eastern North America & wintering grounds in Mexico and Central America",
        "habitat": "Deciduous woodland edges, meadows, orchards, and flowering residential gardens.",
        "diet": "Nectarivore and insectivore; drinks floral nectar while hovering and catches tiny spiders and gnats.",
        "iucn_status": "Least Concern (LC)",
    },
    "American Flamingo": {
        "continents": ["North America", "South America"],
        "region": "Caribbean islands, Yucatan, coastal northern South America, and Galapagos",
        "habitat": "Shallow saline lagoons, coastal mudflats, salt pans, and brackish mangrove estuaries.",
        "diet": "Filter-feeds with inverted specialized bill on brine shrimp, mollusks, crustaceans, and diatoms.",
        "iucn_status": "Least Concern (LC)",
    },
    "Mallard": {
        "continents": ["North America", "Europe", "Asia", "Australia"],
        "region": "Northern Hemisphere temperate wetlands (introduced in Oceania)",
        "habitat": "Ponds, marshes, rivers, flooded fields, and urban park lakes.",
        "diet": "Omnivorous dabbler eating aquatic vegetation, seeds, grain, insects, and mollusks.",
        "iucn_status": "Least Concern (LC)",
    },
    # South America
    "Blue-and-gold Macaw": {
        "continents": ["South America"],
        "region": "Amazon Basin & tropical South America (Panama south to Brazil/Bolivia)",
        "habitat": "Tropical humid rainforests, seasonally flooded várzea forests, and palm swamps.",
        "diet": "Frugivorous and granivorous; cracks hard nuts, palm fruits, and seeds and visits clay licks.",
        "iucn_status": "Least Concern (LC)",
    },
    "Scarlet Macaw": {
        "continents": ["South America", "North America"],
        "region": "Humid Neotropical lowlands from southern Mexico through Amazonia",
        "habitat": "Humid evergreen lowland rainforest canopy, riverine gallery forests, and mangroves.",
        "diet": "Nuts, forest seeds, ripe and unripe fruits, flowers, and mineral-rich river clay.",
        "iucn_status": "Least Concern (LC)",
    },
    "Toco Toucan": {
        "continents": ["South America"],
        "region": "Central and eastern South America (Brazil, Bolivia, Paraguay, Argentina)",
        "habitat": "Semi-open cerrado woodlands, forest edges, gallery forests, and savanna groves.",
        "diet": "Mainly frugivorous (figs, papayas, passionfruit), supplemented by insects, eggs, and tree frogs.",
        "iucn_status": "Least Concern (LC)",
    },
    "Andean Condor": {
        "continents": ["South America"],
        "region": "Andes Mountains & adjacent Pacific coasts of South America",
        "habitat": "High alpine paramo, rocky Andean cliffs, and open coastal deserts where thermals rise.",
        "diet": "Obligate scavenger feeding primarily on carcasses of large wild and domestic mammals.",
        "iucn_status": "Vulnerable (VU)",
    },
    "Resplendent Quetzal": {
        "continents": ["North America", "South America"],
        "region": "Montane cloud forests of southern Mexico through Central America to western Panama",
        "habitat": "Misty tropical montane cloud forests rich in mossy snag nesting trees.",
        "diet": "Specialist frugivore favoring wild avocados (Lauraceae fruits), plus insects and small lizards.",
        "iucn_status": "Near Threatened (NT)",
    },
    # Australia / Oceania
    "Laughing Kookaburra": {
        "continents": ["Australia"],
        "region": "Eastern & southeastern Australia (introduced in southwestern Australia & Tasmania)",
        "habitat": "Eucalyptus woodlands, open dry sclerophyll forests, farmland, and suburban parks.",
        "diet": "Ambush carnivore eating snakes, lizards, large insects, rodents, and small birds.",
        "iucn_status": "Least Concern (LC)",
    },
    "Superb Fairywren": {
        "continents": ["Australia"],
        "region": "Southeastern Australia and Tasmania",
        "habitat": "Woodlands, heathlands, coastal scrub, dense undergrowth, and well-vegetated parks.",
        "diet": "Insectivorous hopper foraging near the ground for ants, beetles, spiders, and larvae.",
        "iucn_status": "Least Concern (LC)",
    },
    "Emu": {
        "continents": ["Australia"],
        "region": "Mainland Australia",
        "habitat": "Sclerophyll forests, semi-arid savannas, acacia shrublands, and open plains.",
        "diet": "Omnivorous browser eating nutrient-rich seeds, fruits, shoots, insects, and swallowing pebbles as gastroliths.",
        "iucn_status": "Least Concern (LC)",
    },
    "Sulphur-crested Cockatoo": {
        "continents": ["Australia"],
        "region": "Northern and eastern Australia, New Guinea, and Indonesia",
        "habitat": "Tropical and temperate forests, riparian woodlands, farmland, and urban parks.",
        "diet": "Feeds on seeds, nuts, berries, roots, tubers, and bark-dwelling insect larvae.",
        "iucn_status": "Least Concern (LC)",
    },
    "Kiwi": {
        "continents": ["Australia"],
        "region": "North Island, New Zealand (Oceania)",
        "habitat": "Dense native subtropical and temperate forests, regenerating scrub, and pine plantations.",
        "diet": "Nocturnal ground prober using nostrils at the bill tip to locate earthworms, beetles, and fallen berries.",
        "iucn_status": "Vulnerable (VU)",
    },
}


EXTRA_EVAL_SPECIES: List[Tuple[str, str]] = [
    ("Gentoo Penguin", "Pygoscelis papua"),
    ("Black-browed Albatross", "Thalassarche melanophris"),
    ("African Fish-Eagle", "Icthyophaga vocifer"),
    ("Lilac-breasted Roller", "Coracias caudatus"),
    ("Common Ostrich", "Struthio camelus"),
    ("African Penguin", "Spheniscus demersus"),
    ("Andean Condor", "Vultur gryphus"),
    ("Emu", "Dromaius novaehollandiae"),
    ("Sulphur-crested Cockatoo", "Cacatua galerita"),
]


def _http_get_json(url: str, timeout: int = 12) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def fetch_aves_taxonomy_lookup() -> Tuple[Dict[int, str], Dict[int, Tuple[str, Optional[int]]]]:
    """Fetch all Aves taxonomic orders and families from iNaturalist in 3 requests."""
    orders: Dict[int, str] = {}
    families: Dict[int, Tuple[str, Optional[int]]] = {}

    data_ord = _http_get_json(
        "https://api.inaturalist.org/v1/taxa?taxon_id=3&rank=order&per_page=200&page=1",
        timeout=15,
    )
    if data_ord:
        for t in data_ord.get("results", []):
            orders[int(t["id"])] = str(t.get("name", ""))

    for page in (1, 2):
        data_fam = _http_get_json(
            f"https://api.inaturalist.org/v1/taxa?taxon_id=3&rank=family&per_page=200&page={page}",
            timeout=15,
        )
        if not data_fam or not data_fam.get("results"):
            break
        for t in data_fam["results"]:
            fid = int(t["id"])
            anc = [int(a) for a in (t.get("ancestor_ids") or [])]
            ord_id = next((a for a in anc if a in orders), None)
            families[fid] = (str(t.get("name", "")), ord_id)

    return orders, families


def populate_catalog_orders_and_families(catalog: List[Dict[str, Any]]) -> int:
    """Populate exact iNaturalist order & family for all entries via 13 species pages."""
    orders, families = fetch_aves_taxonomy_lookup()
    if not orders or not families:
        print("  [WARN] Could not fetch iNaturalist order/family maps.")
        return 0

    by_sci: Dict[str, Tuple[str, str]] = {}
    for page in range(1, 15):
        data = _http_get_json(
            f"https://api.inaturalist.org/v1/taxa?taxon_id=3&rank=species&per_page=200&page={page}&order_by=observations_count",
            timeout=15,
        )
        results = (data or {}).get("results", [])
        if not results:
            break
        for t in results:
            sci = (t.get("name") or "").strip().lower()
            anc = [int(a) for a in (t.get("ancestor_ids") or [])]
            fam_name = ""
            ord_name = ""
            for a in anc:
                if a in families:
                    fam_name, ord_id = families[a]
                    if ord_id and ord_id in orders:
                        ord_name = orders[ord_id]
                elif a in orders and not ord_name:
                    ord_name = orders[a]
            if sci and (fam_name or ord_name):
                by_sci[sci] = (ord_name, fam_name)
        time.sleep(0.1)

    updated = 0
    for item in catalog:
        sci = (item.get("scientific_name") or "").strip().lower()
        if sci in by_sci:
            ord_name, fam_name = by_sci[sci]
            if ord_name and not item.get("order"):
                item["order"] = ord_name
            if fam_name and not item.get("family"):
                item["family"] = fam_name
            updated += 1
    return updated


def fetch_wikipedia_facts(common_name: str, scientific_name: str, wiki_url: str = "") -> Dict[str, Any]:
    """Fetch verified factual summary and 1-2 interesting sentences from Wikipedia REST API."""
    candidates: List[str] = []
    if wiki_url and "/wiki/" in wiki_url:
        slug = wiki_url.split("/wiki/")[-1].strip()
        if slug:
            candidates.append(urllib.parse.unquote(slug))
    candidates.append(common_name.replace(" ", "_"))
    candidates.append(scientific_name.replace(" ", "_"))

    seen = set()
    for title in candidates:
        if not title or title in seen:
            continue
        seen.add(title)
        enc = urllib.parse.quote(title, safe="()")
        data = _http_get_json(f"https://en.wikipedia.org/api/rest_v1/page/summary/{enc}", timeout=10)
        if data and data.get("type") == "standard" and data.get("extract"):
            extract = " ".join(str(data["extract"]).split())
            # Split cleanly into sentences for concise description & interesting fact
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", extract) if len(s.strip()) > 20]
            description = " ".join(sentences[:2]) if sentences else extract[:350]
            interesting = " ".join(sentences[2:4]) if len(sentences) > 2 else (sentences[-1] if sentences else "")
            page_url = (data.get("content_urls") or {}).get("desktop", {}).get("page", "") or wiki_url
            return {
                "description": description,
                "interesting_facts": interesting,
                "wikipedia_url": page_url,
            }
    return {"description": "", "interesting_facts": "", "wikipedia_url": wiki_url}


def curate_extra_global_images() -> None:
    """Download CC0/CC-BY/CC-BY-SA Research-Grade images for any new 7-continent showcase species."""
    existing_rows: List[Dict[str, Any]] = []
    seen_species = set()
    if os.path.exists(GLOBAL_MANIFEST_PATH):
        with open(GLOBAL_MANIFEST_PATH, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                existing_rows.append(r)
                seen_species.add(r["species"].strip().lower())

    missing = [(c, s) for (c, s) in EXTRA_EVAL_SPECIES if c.lower() not in seen_species]
    if not missing:
        print("All extra 7-continent showcase species already present in global_test_manifest.csv.", flush=True)
        return

    detector = BirdDetector()
    new_rows: List[Dict[str, Any]] = []
    print(f"Downloading open-license images for {len(missing)} additional continent showcase species...", flush=True)
    for common, sci in missing:
        sp_dir = os.path.join(GLOBAL_TEST_DIR, common)
        candidates = fetch_inat_candidates(sci, target_count=7, max_pages=1)
        downloaded = []
        with ThreadPoolExecutor(max_workers=5) as pool:
            futs = [pool.submit(download_one, c, sp_dir) for c in candidates[:6]]
            for fut in as_completed(futs):
                res = fut.result()
                if res is not None:
                    downloaded.append(res)
                if len(downloaded) >= 4:
                    break

        for d in downloaded:
            try:
                with Image.open(d["local_path"]) as im:
                    pil_im = ImageOps.exif_transpose(im).convert("RGB")
                cropped, was_crop, det_sc, _ = crop_with_detector(pil_im, detector)
                cropped.save(d["local_path"], format="JPEG", quality=92)
                new_rows.append({
                    "species": common,
                    "scientific_name": sci,
                    "filename": d["filename"],
                    "local_path": d["local_path"],
                    "observation_id": d["observation_id"],
                    "user_id": d["user_id"],
                    "license_code": d["license_code"],
                    "attribution": d["attribution"],
                    "detector_cropped": was_crop,
                    "detector_score": round(det_sc, 4),
                })
            except Exception:
                pass
        print(f"  + {common:28s} ({sci}): {len(downloaded)} images", flush=True)

    all_rows = existing_rows + new_rows
    if all_rows:
        fieldnames = list(all_rows[0].keys())
        with open(GLOBAL_MANIFEST_PATH, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_rows)
        print(f"Updated {GLOBAL_MANIFEST_PATH}: {len(all_rows)} total global test images across {len(set(r['species'] for r in all_rows))} species.", flush=True)


def main():
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    print(f"Loaded {len(catalog)} entries from {CATALOG_PATH}", flush=True)

    # 1. Batch taxonomic family + order lookup
    tax_updated = populate_catalog_orders_and_families(catalog)
    print(f"Populated order & family via iNaturalist for {tax_updated} catalog entries.", flush=True)

    # 2. Enrich all 33 Indian curated species cleanly
    indian_count = 0
    for item in catalog:
        cname = item.get("common_name", "")
        if item.get("is_indian_curated") and cname in INDIAN_BIRDS_DATABASE:
            dossier = get_complete_species_dossier(cname)
            item["order"] = dossier.get("order", item.get("order", ""))
            item["family"] = dossier.get("family", item.get("family", ""))
            item["continents"] = INDIAN_SPECIES_CONTINENTS.get(cname, ["Asia"])
            item["region"] = dossier.get("indian_distribution", item.get("distribution", "South Asia / Indian Subcontinent"))
            item["conservation_status"] = dossier.get("iucn_status", item.get("iucn_status", "Least Concern (LC)"))
            item["description"] = dossier.get("plumage_identification", "")
            item["interesting_facts"] = f"{dossier.get('ecological_role', '')} {dossier.get('migration_details', '')}".strip()
            item["is_featured"] = True
            indian_count += 1
    print(f"Enriched {indian_count} curated Indian species with continents & dossiers.", flush=True)

    # 3. Enrich 29 global showcase species across all 7 continents + fetch Wikipedia factual summaries
    showcase_enriched = 0
    for item in catalog:
        cname = item.get("common_name", "")
        if cname in GLOBAL_SHOWCASE_PROFILES:
            prof = GLOBAL_SHOWCASE_PROFILES[cname]
            item["continents"] = prof["continents"]
            item["region"] = prof["region"]
            item["distribution"] = prof["region"]
            item["habitat"] = prof["habitat"]
            item["diet"] = prof["diet"]
            item["iucn_status"] = prof["iucn_status"]
            item["conservation_status"] = prof["iucn_status"]
            item["is_featured"] = True

            # Verify missing family/order via direct iNaturalist query if needed
            if not item.get("family") or not item.get("order"):
                q = urllib.parse.quote(item["scientific_name"])
                res = _http_get_json(f"https://api.inaturalist.org/v1/taxa?q={q}&rank=species", timeout=10)
                if res and res.get("results"):
                    tid = res["results"][0]["id"]
                    det = _http_get_json(f"https://api.inaturalist.org/v1/taxa/{tid}", timeout=10)
                    if det and det.get("results"):
                        for a in det["results"][0].get("ancestors", []):
                            if a.get("rank") == "order" and not item.get("order"):
                                item["order"] = a.get("name", "")
                            if a.get("rank") == "family" and not item.get("family"):
                                item["family"] = a.get("name", "")

            wiki = fetch_wikipedia_facts(cname, item["scientific_name"], item.get("wikipedia_url", ""))
            if wiki["description"]:
                item["description"] = wiki["description"]
            if wiki["interesting_facts"]:
                item["interesting_facts"] = wiki["interesting_facts"]
            if wiki["wikipedia_url"]:
                item["wikipedia_url"] = wiki["wikipedia_url"]
                item["reference_source"] = f"Wikipedia ({wiki['wikipedia_url']}); iNaturalist Aves; IUCN Red List"
            showcase_enriched += 1
            time.sleep(0.1)

    print(f"Enriched {showcase_enriched} 7-continent global showcase species with Wikipedia & iNaturalist data.", flush=True)

    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)
    print(f"Saved enriched {len(catalog)}-entry catalog to {CATALOG_PATH}", flush=True)

    # 4. Curate open-license images for extra continent showcase species
    curate_extra_global_images()


if __name__ == "__main__":
    main()
