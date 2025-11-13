import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { SearchService } from '../../services/search.service';
import { Article, SearchRequest, Stats } from '../../models/article.model';

@Component({
  selector: 'app-search',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './search.component.html',
  styleUrls: ['./search.component.scss']
})
export class SearchComponent implements OnInit {
  query: string = '';
  searchType: 'hybrid' | 'semantic' | 'keyword' = 'hybrid';
  results: Article[] = [];
  isLoading: boolean = false;
  hasSearched: boolean = false;
  errorMessage: string = '';
  stats: Stats | null = null;
  isCached: boolean = false;
  summaries: Map<number, { text: string; loading: boolean; error?: string }> = new Map();

  constructor(private searchService: SearchService) {}

  ngOnInit(): void {
    this.loadStats();
  }

  loadStats(): void {
    this.searchService.getStats().subscribe({
      next: (stats) => {
        this.stats = stats;
      },
      error: (error) => {
        console.error('Error loading stats:', error);
      }
    });
  }

  onSearch(): void {
    if (!this.query.trim()) {
      return;
    }

    this.isLoading = true;
    this.hasSearched = true;
    this.errorMessage = '';

    const request: SearchRequest = {
      query: this.query,
      top_k: 10,
      search_type: this.searchType
    };

    this.searchService.search(request).subscribe({
      next: (response) => {
        this.results = response.results;
        this.isCached = response.cached;
        this.isLoading = false;
      },
      error: (error) => {
        this.errorMessage = error.message || 'An error occurred while searching';
        this.isLoading = false;
        this.results = [];
      }
    });
  }

  onSearchTypeChange(type: 'hybrid' | 'semantic' | 'keyword'): void {
    this.searchType = type;
    if (this.hasSearched && this.query.trim()) {
      this.onSearch();
    }
  }

  triggerFetch(): void {
    this.searchService.triggerFetch().subscribe({
      next: () => {
        alert('RSS fetch triggered! New articles will be available shortly.');
        setTimeout(() => this.loadStats(), 5000);
      },
      error: (error) => {
        alert('Error triggering fetch: ' + error.message);
      }
    });
  }

  getScore(article: Article): number {
    return article.rerank_score || article.semantic_score || article.fusion_score || 0;
  }

  getScoreLabel(article: Article): string {
    if (article.rerank_score !== undefined) {
      return 'Relevance Score';
    } else if (article.semantic_score !== undefined) {
      return 'Semantic Score';
    } else if (article.fusion_score !== undefined) {
      return 'Hybrid Score';
    }
    return 'Score';
  }

  formatDate(dateString?: string): string {
    if (!dateString) return 'Unknown date';

    try {
      const date = new Date(dateString);
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      });
    } catch {
      return dateString;
    }
  }

  getSourceBadgeClass(source: string): string {
    return `source-badge source-${source.toLowerCase()}`;
  }

  truncateContent(content: string, maxLength: number = 200): string {
    if (content.length <= maxLength) {
      return content;
    }
    return content.substring(0, maxLength).trim() + '...';
  }

  summarizeArticle(article: Article): void {
    this.summaries.set(article.id, { text: '', loading: true });

    this.searchService.summarizeArticle(article.title, article.url).subscribe({
      next: (response) => {
        this.summaries.set(article.id, {
          text: response.summary,
          loading: false
        });
      },
      error: (error) => {
        this.summaries.set(article.id, {
          text: '',
          loading: false,
          error: error.message || 'Failed to generate summary'
        });
      }
    });
  }

  getSummary(articleId: number): { text: string; loading: boolean; error?: string } | undefined {
    return this.summaries.get(articleId);
  }

  hasSummary(articleId: number): boolean {
    return this.summaries.has(articleId);
  }

  closeSummary(articleId: number): void {
    this.summaries.delete(articleId);
  }
}
