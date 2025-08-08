# Excel Analysis Configuration
GOOGLE_API_KEY = "AIzaSyBrqyMWenkH4hSQjBDs1lxoHqOdT9Gxe0Q"
EMBEDDINGS_MODEL = "models/embedding-001"

# Vector DB Configuration
VECTOR_DB_DIR = "vector_db"
CACHE_DIR = "response_cache"

# Prompt Template
PROMPT_TEMPLATE = """
You are an expert technical support analyst. Given context from documents, extract structured insights for issue resolution.

📄 Context:
{input_documents}

🧠 Based on the above, answer the following:

---

🎯 QUESTION:
{human_input}

---

📝 Please respond with clearly formatted sections:

**1. ERROR DETAILS**
What is the main issue?
Which system/environment is affected?
When did it occur?

**2. RESOLUTION INFORMATION**
Who resolved it?
What was the urgency or priority?

**3. STEP-BY-STEP SOLUTION**
List each step taken to resolve the issue. Be specific:
analyzie and give me the steps how to resolve that error in step wise based on your knowledgae and experience.
but i want exact solution to reslove the error
i don't want this one **Networking Team Involvement:**

**4. FINAL SOLUTION**
What finally fixed the issue?
Were any preventive actions taken or recommended?

Make the response useful and actionable. Respond only based on the provided content. If information is missing, say "Not mentioned".
"""