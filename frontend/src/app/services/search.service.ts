import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError, retry } from 'rxjs/operators';
import { SearchRequest, SearchResponse, Stats } from '../models/article.model';

@Injectable({
  providedIn: 'root'
})
export class SearchService {
  private apiUrl = '/api';

  constructor(private http: HttpClient) { }

  search(request: SearchRequest): Observable<SearchResponse> {
    return this.http.post<SearchResponse>(`${this.apiUrl}/search`, request)
      .pipe(
        retry(1),
        catchError(this.handleError)
      );
  }

  getStats(): Observable<Stats> {
    return this.http.get<Stats>(`${this.apiUrl}/stats`)
      .pipe(
        retry(1),
        catchError(this.handleError)
      );
  }

  triggerFetch(): Observable<{ message: string }> {
    return this.http.post<{ message: string }>(`${this.apiUrl}/trigger-fetch`, {})
      .pipe(
        catchError(this.handleError)
      );
  }

  summarizeArticle(title: string, url: string): Observable<{ summary: string; source: string; success: boolean }> {
    return this.http.post<{ summary: string; source: string; success: boolean }>(
      `${this.apiUrl}/summarize`,
      { title, url, depth: 'standard' }
    ).pipe(
      catchError(this.handleError)
    );
  }

  private handleError(error: HttpErrorResponse) {
    let errorMessage = 'An unknown error occurred';

    if (error.error instanceof ErrorEvent) {
      // Client-side error
      errorMessage = `Error: ${error.error.message}`;
    } else {
      // Server-side error
      errorMessage = `Error Code: ${error.status}\nMessage: ${error.message}`;
      if (error.error && error.error.detail) {
        errorMessage = error.error.detail;
      }
    }

    console.error(errorMessage);
    return throwError(() => new Error(errorMessage));
  }
}
