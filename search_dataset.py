#!/usr/bin/env python3
"""
Search for Alto UAV dataset in common locations
"""

import requests
import json
from pathlib import Path

def search_zenodo(query: str):
    """Search Zenodo for dataset."""
    url = f"https://zenodo.org/api/records/?q={query}&size=20"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data.get('hits', {}).get('hits', [])
    except Exception as e:
        print(f"Error searching Zenodo: {e}")
    return []

def search_dataset():
    """Search for Alto UAV dataset."""
    print("Searching for Alto UAV dataset...")
    
    queries = [
        "Alto UAV",
        "Alto UAV dataset",
        "Alto UAV round",
        "UAV dataset 150km 260km"
    ]
    
    for query in queries:
        print(f"\nSearching Zenodo for: {query}")
        results = search_zenodo(query.replace(" ", "%20"))
        
        if results:
            print(f"Found {len(results)} results:")
            for i, result in enumerate(results[:5], 1):
                title = result.get('metadata', {}).get('title', 'N/A')
                doi = result.get('doi', 'N/A')
                print(f"  {i}. {title}")
                print(f"     DOI: {doi}")
                if 'files' in result:
                    files = result['files']
                    print(f"     Files: {len(files)}")
                    for file in files[:3]:
                        print(f"       - {file.get('key', 'N/A')} ({file.get('size', 0) / 1024 / 1024:.1f} MB)")
        else:
            print("  No results found")

if __name__ == "__main__":
    search_dataset()
