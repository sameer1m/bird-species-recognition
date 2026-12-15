export interface HealthResponse {
  status: string;
  app_name?: string;
  model_name: string;
  is_fine_tuned: boolean;
  is_hf_fallback: boolean;
  bioclip_available?: boolean;
  num_classes: number;
  img_size: number;
  temperature: number;
  recommended_threshold: number;
  device: string;
  weights_status: string;
  supported_indian_species_count: number;
  supported_global_species_count?: number;
}

export interface TopPrediction {
  species: string;
  raw_species: string;
  confidence: number;
  confidence_percent: string;
}

export interface BirdDetectionBox {
  bird_index: number;
  box: number[];
  detection_score: number;
  detection_percent: string;
  top_species: string;
  confidence: number;
  confidence_percent: string;
  is_uncertain: boolean;
}

export interface SpeciesInfo {
  common_name: string;
  scientific_name: string;
  order?: string;
  family?: string;
  category: string;
  status_in_india: string;
  iucn_status: string;
  conservation_status?: string;
  continents?: string[];
  region?: string;
  habitat: string;
  diet: string;
  distribution: string;
  behaviour: string;
  description?: string;
  interesting_facts?: string;
  migration_details: string;
  reference_source: string;
  image_url: string | null;
  image_attribution: string | null;
  is_featured?: boolean;
}

export interface IdentificationResult {
  analysis_id: string | null;
  filename: string;
  dimensions: string;
  file_size_bytes: number;
  detection_status: string;
  bird_detected: boolean;
  is_uncertain: boolean;
  predicted_species: string;
  scientific_name: string;
  confidence: number;
  confidence_percent: string;
  confidence_status: string;
  status_message: string;
  normalized_entropy: number;
  top_3_predictions: TopPrediction[];
  detected_birds: BirdDetectionBox[];
  detected_non_birds: { label: string; score_percent: string }[];
  species_info: SpeciesInfo | null;
  annotated_image_b64: string | null;
  model_limitations: string;
  error: string | null;
}

export interface DashboardSummary {
  total_images_analyzed: number;
  total_bird_detections: number;
  verified_identifications: number;
  unique_species_identified: number;
  average_confidence: number;
  average_confidence_percent: string;
  most_frequent_species: string;
  most_frequent_count: number;
  species_counts: Record<string, number>;
}

export interface HistoryRecord {
  analysis_id: string;
  analyzed_at: string;
  filename: string;
  image_dimensions: string;
  file_size_bytes: number;
  predicted_species: string;
  scientific_name: string;
  confidence: number;
  confidence_percent: string;
  confidence_status: string;
  detection_status: string;
  bird_detected: boolean;
  is_uncertain: boolean;
  status_message: string;
  species_description: string;
}

export interface DashboardResponse {
  summary: DashboardSummary;
  biodiversity: {
    total_observations: number;
    species_richness: number;
    shannon_index: number;
    evenness: number;
    simpson_dominance: number;
    simpson_diversity: number;
    inverse_simpson: number;
  };
  species_distribution: {
    Species: string;
    Count: number;
    "Relative Abundance (p_i)": number;
    "Percentage (%)": string;
  }[];
  recent_history: HistoryRecord[];
  supported_global_species_count?: number;
  supported_indian_species_count?: number;
  bird_of_the_day?: SpeciesInfo | null;
  did_you_know?: { fact: string; species: string }[];
  continent_counts?: { continent: string; featured_species: number }[];
}

export interface BiodiversityResponse {
  total_images_analysed: number;
  verified_identifications: number;
  unique_species_identified: number;
  shannon_diversity_index: number;
  pielou_evenness: number;
  simpson_dominance: number;
  simpson_diversity_index: number;
  inverse_simpson: number;
  species_frequency: {
    Species: string;
    Count: number;
    "Relative Abundance (p_i)": number;
    "Percentage (%)": string;
  }[];
  habitat_distribution: { habitat: string; count: number }[];
  monthly_activity: { month: string; count: number }[];
  disclaimer: string;
}

export interface EvaluationResponse {
  best_model: {
    model_name: string;
    img_size: number;
    temperature: number;
    recommended_threshold: number;
    validation_metrics: Record<string, number>;
    test_metrics: Record<string, number>;
    benchmark_comparison: {
      model_name: string;
      val_top1: number;
      val_f1_macro: number;
      test_top1: number;
      test_top3: number;
      test_f1_macro: number;
      test_ece_after: number;
    }[];
  } | null;
  evaluations: Record<string, {
    model_name: string;
    img_size: number;
    best_epoch: number;
    num_classes: number;
    split_sizes: { train: number; val: number; test: number };
    calibration: {
      fitted_temperature: number;
      recommended_threshold: number;
      val_ece_before: number;
      val_ece_after: number;
      test_ece_before: number;
      test_ece_after: number;
      test_brier_before: number;
      test_brier_after: number;
      test_mean_conf_correct: number;
      test_mean_conf_incorrect: number;
    };
    test_metrics: Record<string, number>;
    top_confused_pairs: { true_species: string; predicted_species: string; count: number }[];
    per_class_report: Record<string, { precision: number; recall: number; f1_score: number; support: number }>;
  }>;
  global_evaluation?: {
    catalog_size: number;
    bioclip_calibration: {
      val_top1: number;
      val_top3: number;
      val_ece_before: number;
      val_ece_after: number;
    };
    indian_test_comparison: {
      num_images: number;
      bioclip_2500_way: { top1: number; top3: number; top5: number };
      hybrid_router: { total: number; top1: number; top3: number };
    };
    global_test_comparison: {
      num_images: number;
      num_species: number;
      bioclip_2500_way: { top1: number; top3: number; top5: number };
      bioclip_ece_before: number;
      hybrid_router: { total: number; top1: number; top3: number };
    };
  } | null;
  dataset_report_md: string;
  available_plots: string[];
}
