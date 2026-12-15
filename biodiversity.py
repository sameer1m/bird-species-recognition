"""
Biodiversity Estimation Module
==============================
Mathematical computations for ecological biodiversity indices based on
accepted bird species observations.

Calculated indices:
1. Species Richness (S): Total number of unique species observed.
2. Relative Abundance (p_i): Proportion of total observations represented by species i.
3. Shannon Diversity Index (H'): H' = - SUM [ p_i * ln(p_i) ]
4. Shannon Evenness / Pielou's Evenness (J'): J' = H' / ln(S) (measure of equitability)
5. Simpson Dominance Index (D): D = SUM [ p_i^2 ]
6. Gini-Simpson Index of Diversity (1 - D): Probability that two randomly selected
   individuals belong to different species.

Ecological Disclaimer:
These indices reflect the sample distribution of accepted photographic observations
uploaded during the session or survey. They do not represent a systematic transect census
or the true ecological population of an ecosystem. Repeated uploads of the same individual
bird introduce sampling bias and inflate species abundance.
"""

import math
from typing import Dict, List, Any, Tuple
import pandas as pd


def calculate_species_richness(species_counts: Dict[str, int]) -> int:
    """
    Calculate Species Richness (S), which is the total count of distinct species
    present with at least one observation.
    
    Args:
        species_counts: Mapping from species name to positive integer observation count.
        
    Returns:
        int: Number of unique species (S >= 0).
    """
    if not species_counts:
        return 0
    return sum(1 for count in species_counts.values() if count > 0)


def calculate_relative_abundance(species_counts: Dict[str, int]) -> Dict[str, float]:
    """
    Calculate the Relative Abundance (p_i) for each species:
        p_i = n_i / N
    where n_i is the count of species i, and N is the total count of all observations.
    
    Args:
        species_counts: Mapping from species name to observation count.
        
    Returns:
        Dict[str, float]: Mapping from species name to proportion p_i (sums to 1.0).
    """
    if not species_counts:
        return {}
    
    total_n = sum(species_counts.values())
    if total_n == 0:
        return {sp: 0.0 for sp in species_counts}
    
    return {
        species: round(count / total_n, 4)
        for species, count in species_counts.items()
        if count > 0
    }


def calculate_shannon_index(species_counts: Dict[str, int]) -> Tuple[float, float]:
    """
    Calculate the Shannon Diversity Index (H') and Pielou's Evenness (J').
    
    Formula:
        H' = - SUM [ p_i * ln(p_i) ]   for all p_i > 0
        J' = H' / ln(S)                 for S > 1, where S is Species Richness
        
    Interpretation:
        - H' = 0 when only 1 species is present.
        - Higher H' values (typically 1.5 to 3.5 in natural communities) indicate
          higher diversity and balanced abundance.
        - J' ranges from 0 to 1, where 1 indicates completely equal abundance across species.
        
    Args:
        species_counts: Mapping from species name to count.
        
    Returns:
        Tuple[float, float]: (Shannon Index H', Pielou Evenness J')
    """
    if not species_counts:
        return 0.0, 0.0
    
    total_n = sum(species_counts.values())
    if total_n <= 0:
        return 0.0, 0.0
    
    h_prime = 0.0
    richness = 0
    
    for count in species_counts.values():
        if count > 0:
            richness += 1
            p_i = count / total_n
            h_prime -= p_i * math.log(p_i)  # Natural logarithm base e
    
    # Calculate evenness
    if richness > 1:
        max_h = math.log(richness)
        evenness = h_prime / max_h if max_h > 0 else 0.0
    elif richness == 1:
        evenness = 1.0  # Only one species present, technically maximally even for S=1
    else:
        evenness = 0.0
        
    return round(h_prime, 4), round(evenness, 4)


def calculate_simpson_index(species_counts: Dict[str, int]) -> Tuple[float, float, float]:
    """
    Calculate the Simpson Diversity Indices:
    1. Simpson Dominance Index (D):
        D = SUM [ p_i^2 ]
        Ranges from 1/S (maximum diversity) to 1.0 (complete dominance by 1 species).
        
    2. Simpson's Index of Diversity / Gini-Simpson Index (1 - D):
        1 - D = 1 - SUM [ p_i^2 ]
        Represents the probability that two individuals randomly selected from a sample
        belong to different species. Ranges from 0 (monoculture) to ~1 (high diversity).
        
    3. Inverse Simpson Index (1 / D):
        Effective number of equally abundant species.
        
    Args:
        species_counts: Mapping from species name to count.
        
    Returns:
        Tuple[float, float, float]: (Simpson D, Gini-Simpson 1-D, Inverse Simpson 1/D)
    """
    if not species_counts:
        return 0.0, 0.0, 0.0
    
    total_n = sum(species_counts.values())
    if total_n <= 0:
        return 0.0, 0.0, 0.0
    
    d_sum = 0.0
    for count in species_counts.values():
        if count > 0:
            p_i = count / total_n
            d_sum += p_i * p_i
            
    d = round(d_sum, 4)
    one_minus_d = round(1.0 - d_sum, 4)
    inv_d = round(1.0 / d_sum, 4) if d_sum > 0 else 0.0
    
    return d, one_minus_d, inv_d


def compute_biodiversity_dataframe(observations: List[Dict[str, Any]]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Compute full biodiversity summary table and metrics from a list of observation records.
    
    Expected observation record schema:
        {
            "species": str,
            "confidence": float,
            "status": str (Resident / Migratory / etc.),
            "timestamp": str / datetime
        }
        
    Returns:
        Tuple[pd.DataFrame, Dict[str, Any]]:
            - DataFrame with columns: [Species, Count, Relative Abundance (p_i), Percentage (%)]
            - Dictionary of computed indices:
                {
                    "total_observations": int,
                    "species_richness": int,
                    "shannon_index": float,
                    "evenness": float,
                    "simpson_dominance": float,
                    "simpson_diversity": float,
                    "inverse_simpson": float
                }
    """
    if not observations:
        empty_df = pd.DataFrame(columns=["Species", "Count", "Relative Abundance (p_i)", "Percentage (%)"])
        metrics = {
            "total_observations": 0,
            "species_richness": 0,
            "shannon_index": 0.0,
            "evenness": 0.0,
            "simpson_dominance": 0.0,
            "simpson_diversity": 0.0,
            "inverse_simpson": 0.0,
        }
        return empty_df, metrics
    
    # Aggregate counts by species, strictly excluding rejected non-bird or uncertain records
    invalid_labels = {
        "Unknown",
        "Uncertain / Unverified",
        "No Bird Detected",
        "Uncertain Detection",
        "Unknown or unsupported bird species.",
        "No bird detected. Please upload a bird photograph.",
        "Unable to confirm a bird. Please upload a clearer image."
    }
    counts: Dict[str, int] = {}
    for obs in observations:
        if obs.get("is_uncertain", False):
            continue
        if obs.get("bird_detected", True) is False:
            continue
        sp = obs.get("species", "Unknown")
        if not sp or sp in invalid_labels:
            continue
        counts[sp] = counts.get(sp, 0) + 1
        
    total_obs = sum(counts.values())
    richness = calculate_species_richness(counts)
    rel_abund = calculate_relative_abundance(counts)
    h_prime, evenness = calculate_shannon_index(counts)
    d, one_minus_d, inv_d = calculate_simpson_index(counts)
    
    # Build summary dataframe sorted by abundance descending
    records = []
    for sp, cnt in sorted(counts.items(), key=lambda item: item[1], reverse=True):
        p_i = rel_abund.get(sp, 0.0)
        records.append({
            "Species": sp,
            "Count": cnt,
            "Relative Abundance (p_i)": p_i,
            "Percentage (%)": f"{p_i * 100:.2f}%"
        })
        
    df = pd.DataFrame(records)
    
    metrics = {
        "total_observations": total_obs,
        "species_richness": richness,
        "shannon_index": h_prime,
        "evenness": evenness,
        "simpson_dominance": d,
        "simpson_diversity": one_minus_d,
        "inverse_simpson": inv_d,
    }
    
    return df, metrics


def generate_sample_observations() -> List[Dict[str, Any]]:
    """
    Generate realistic sample field survey observations from a mock Indian wetland/woodland
    ecosystem for classroom demonstration and testing purposes.
    
    Includes a realistic mix of resident and winter migratory species.
    """
    sample_pool = [
        # Resident species
        {"species": "Indian Peafowl", "count": 8, "status": "Resident Breeder"},
        {"species": "House Sparrow", "count": 22, "status": "Resident Breeder"},
        {"species": "Common Myna", "count": 15, "status": "Resident Breeder"},
        {"species": "Red-vented Bulbul", "count": 12, "status": "Resident Breeder"},
        {"species": "White-throated Kingfisher", "count": 6, "status": "Resident Breeder"},
        {"species": "Black Drongo", "count": 9, "status": "Resident Breeder"},
        {"species": "Rose-ringed Parakeet", "count": 14, "status": "Resident Breeder"},
        {"species": "Indian Roller", "count": 4, "status": "Resident Breeder"},
        {"species": "Coppersmith Barbet", "count": 5, "status": "Resident Breeder"},
        
        # Migratory winter visitors
        {"species": "Bar-headed Goose", "count": 11, "status": "Winter Migrant"},
        {"species": "Northern Shoveler", "count": 18, "status": "Winter Migrant"},
        {"species": "Common Teal", "count": 14, "status": "Winter Migrant"},
        {"species": "Greater Flamingo", "count": 7, "status": "Winter Migrant / Regional Resident Breeder"},
        {"species": "Rosy Starling", "count": 16, "status": "Winter Migrant"},
        {"species": "Demoiselle Crane", "count": 5, "status": "Winter Migrant"},
        {"species": "Bluethroat", "count": 3, "status": "Winter Migrant"},
    ]
    
    observations: List[Dict[str, Any]] = []
    idx = 1
    for item in sample_pool:
        for _ in range(item["count"]):
            observations.append({
                "id": idx,
                "species": item["species"],
                "confidence": 0.88,
                "bird_detected": True,
                "is_uncertain": False,
                "status": item["status"],
                "note": "Field survey observation",
                "timestamp": "2026-10-13 09:00:00"
            })
            idx += 1
            
    return observations
