"""AI enrichment service (optional, requires GEMINI_API_KEY)."""
import os
import json


def generate_summary_and_tags(title, author, description):
    """Generate book summary and tags using Gemini API."""
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        raise ValueError('GEMINI_API_KEY not configured')

    # Placeholder — implement actual Gemini API call here
    # For now, return empty result to prevent crashes
    return json.dumps({
        'summary': f'{title} by {author}.',
        'tags': [author.split()[0] if author else 'General']
    })


def generate_embedding(text):
    """Generate text embedding using Gemini API."""
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        raise ValueError('GEMINI_API_KEY not configured')

    # Placeholder
    return json.dumps([0.0] * 768)
