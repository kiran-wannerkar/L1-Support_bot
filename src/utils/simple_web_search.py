import requests

def google_search_summary(query, api_key, cx, num_results=10):
    url = "https://www.googleapis.com/customsearch/v1"
    
    params = {
        "key": api_key,
        "cx": cx,
        "q": query,
        "num": num_results,
    }

    response = requests.get(url, params=params)

    if response.status_code == 200:
        results = response.json().get("items", [])
        snippets = []
        
        formatted_results = f"🔍 Top {len(results)} search results for: '{query}'\n\n"
        
        for i, item in enumerate(results, 1):
            title = item.get("title")
            link = item.get("link")
            snippet = item.get("snippet", "")
            snippets.append(snippet)

            formatted_results += f"{i}. [{title}]({link})\n"
            formatted_results += f"   {snippet}\n\n"

        summary = summarize_snippets(snippets)
        formatted_results += "\n📝 Summary of search results:\n\n"
        formatted_results += summary
        
        return formatted_results

    else:
        return f"Error: {response.status_code}\n{response.json()}"

def summarize_snippets(snippets):
    all_text = " ".join(snippets)
    sentences = all_text.split(". ")
    unique_sentences = list(dict.fromkeys(sentences))
    summary = ". ".join(unique_sentences[:10]) + "."
    return summary

class SimpleWebSearcher:
    def __init__(self):
        self.api_key = "AIzaSyBMRQAtbMI9ZscNo0OUFjx-MNv2ZzO6ihI"
        self.cx = "72d1e4ca9782d420f"
    
    def search(self, query, num_results=10):
        result = google_search_summary(query, self.api_key, self.cx, num_results)
        return [{'title': 'Search Results', 'link': '', 'snippet': result}]
    
    def format_search_results(self, results, query):
        if results and len(results) > 0:
            return results[0]['snippet']
        return f"No results found for: {query}"

def create_simple_web_searcher():
    return SimpleWebSearcher()