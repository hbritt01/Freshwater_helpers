from serpapi import GoogleSearch

params = {
    "engine": "google",
    "q": "OpenAI",
    "api_key": "60c7a8dcef79432fda249e0893339479418f327c8a68b93915dddbaac086f6bf"
}

search = GoogleSearch(params)
results = search.get_dict()
import json
print(json.dumps(results, indent=2))