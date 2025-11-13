import requests
from typing import Dict, Optional
from src.config import LINKUP_API_KEY, LINKUP_API_URL
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LinkupService:
    """Linkup API service for article summarization."""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or LINKUP_API_KEY
        self.api_url = LINKUP_API_URL
        self.enabled = bool(self.api_key)

        if self.enabled:
            logger.info("Linkup service initialized")
        else:
            logger.warning("Linkup service disabled (no API key)")

    def summarize_article(
        self,
        title: str,
        url: str,
        depth: str = "standard"
    ) -> Optional[Dict]:
        """Summarize an article using Linkup API."""
        if not self.enabled:
            logger.warning("Linkup service is disabled")
            return None

        try:
            query = f"Read the article '{title}' and provide ONLY a concise 2-3 sentence summary of the main points. Do not include the full article text."

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            payload = {
                "q": query,
                "depth": depth,
                "outputType": "sourcedAnswer",
                "includeImages": "false"
            }

            logger.info(f"Requesting Linkup summary for: {title}")

            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=30
            )

            response.raise_for_status()
            data = response.json()

            if data and isinstance(data, dict):
                summary_text = data.get('answer', '')

                if not summary_text:
                    results = data.get('results', [])
                    if results and len(results) > 0:
                        first_result = results[0]
                        summary_text = first_result.get('snippet', first_result.get('description', ''))

                if summary_text and len(summary_text) < 1000:
                    return {
                        'summary': summary_text.strip(),
                        'source': 'Linkup',
                        'success': True
                    }
                else:
                    return {
                        'summary': 'Summary too long or unavailable',
                        'source': 'Linkup',
                        'success': False
                    }

            return {
                'summary': 'Unable to generate summary',
                'source': 'Linkup',
                'success': False
            }

        except requests.exceptions.Timeout:
            logger.error("Linkup API request timed out")
            return {
                'summary': 'Summary request timed out',
                'source': 'Linkup',
                'success': False
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Linkup API request failed: {e}")
            return {
                'summary': f'Failed to generate summary: {str(e)}',
                'source': 'Linkup',
                'success': False
            }
        except Exception as e:
            logger.error(f"Unexpected error in Linkup service: {e}")
            return {
                'summary': 'An unexpected error occurred',
                'source': 'Linkup',
                'success': False
            }
