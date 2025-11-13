export interface Article {
  id: number;
  title: string;
  content: string;
  url: string;
  source: string;
  category?: string;
  author?: string;
  published?: string;
  created_at?: string;
  semantic_score?: number;
  keyword_rank?: number;
  fusion_score?: number;
  base_semantic_score?: number;
  overlap_score?: number;
  rerank_score?: number;
  rerank_position?: number;
}

export interface SearchRequest {
  query: string;
  top_k?: number;
  search_type?: 'hybrid' | 'semantic' | 'keyword';
}

export interface SearchResponse {
  results: Article[];
  count: number;
  cached: boolean;
  search_type: string;
}

export interface Stats {
  total_articles: number;
  vector_count: number;
}
