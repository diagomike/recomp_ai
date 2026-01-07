from typing import List, Dict, Any

def format_output(results: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """
    Formats the raw retrieval results into the final structure.
    Currently just passes them through but can hold de-duplication logic here.
    """
    
    # 1. Deduplication could happen here if needed.
    # For now, we return the categorized lists as requested.
    
    formatted = {
        "recomposed_sequence": [], # Placeholder for advanced sequencing
        "raw_results": results
    }
    
    # Simple Flattening for a 'playlist' view
    playlist = []
    
    # Prioritize Segments
    for item in results.get("segments", []):
        playlist.append({
            "id": item["data"]["id"],
            "type": "segment",
            "score": item["score"],
            "text_preview": item["data"].get("text", "")[:50] + "..."
        })
        
    for item in results.get("sentences", []):
         playlist.append({
            "id": item["data"]["id"],
            "type": "sentence",
            "score": item["score"],
            "text_preview": item["data"].get("text", "")[:50] + "..."
        })
         
    # Add playlist to output
    formatted["recomposed_sequence"] = playlist
    
    return formatted
