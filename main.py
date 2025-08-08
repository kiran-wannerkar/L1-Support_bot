#!/usr/bin/env python3
"""
Main entry point for L1 Support Bot
Integrated multi-agent system with tool-based routing
"""

import sys
import os
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def create_integrated_app():
    """Create integrated Flask app with all agents"""
    app = Flask(__name__)
    CORS(app)
    
    # Conversation memory for each session
    conversation_memory = {}
    
    # Initialize all agents
    agents = {}
    
    # Initialize TIBCO agent
    try:
        from src.agents.tibco_agent import Intelligent_TIBCO_Agent
        agents['tibco'] = Intelligent_TIBCO_Agent()
        print("TIBCO agent initialized")
    except Exception as e:
        print(f"TIBCO agent failed: {e}")
        agents['tibco'] = None
    
    # Initialize Workato agent
    try:
        from src.agents.workato_agent import Intelligent_WORKATO_Agent
        agents['workato'] = Intelligent_WORKATO_Agent()
        print("Workato agent initialized")
    except Exception as e:
        print(f"Workato agent failed: {e}")
        agents['workato'] = None
    
    # Initialize Spotfire agent
    try:
        from src.agents.spotfire_agent import SpotfireAgent
        agents['spotfire'] = SpotfireAgent()
        print("Spotfire agent initialized")
    except Exception as e:
        print(f"Spotfire agent failed: {e}")
        agents['spotfire'] = None
    
    PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
    
    @app.route('/')
    def index():
        return send_from_directory(os.path.join(PROJECT_ROOT, 'templates'), 'index.html')
    
    @app.route('/static/css/<path:filename>')
    def serve_css(filename):
        return send_from_directory(os.path.join(PROJECT_ROOT, 'static', 'css'), filename)
    
    @app.route('/static/js/<path:filename>')
    def serve_js(filename):
        return send_from_directory(os.path.join(PROJECT_ROOT, 'static', 'js'), filename)
    
    def is_followup_question(query: str, context: list) -> bool:
        """Dynamic follow-up detection using AI"""
        if not context:
            return False
        
        try:
            from langchain_google_genai import GoogleGenerativeAI
            from config.tibco_config import GOOGLE_API_KEY
            
            model = GoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=GOOGLE_API_KEY, temperature=0.1, max_output_tokens=10)
            
            recent_context = "\n".join([f"Q: {item['user']}\nA: {item['bot']}" for item in context[-2:]])
            
            prompt = f"""Previous conversation:
{recent_context}

New question: {query}

Is this a follow-up question referencing the previous conversation? Answer only: YES or NO"""
            
            response = model.invoke(prompt).strip().upper()
            return "YES" in response
        except:
            return len(query.split()) <= 8  # Fallback: short queries likely follow-ups
    
    def handle_followup(query: str, context: list, agent_type: str) -> str:
        """AI-powered contextual response"""
        try:
            from langchain_google_genai import GoogleGenerativeAI
            from config.tibco_config import GOOGLE_API_KEY
            
            model = GoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=GOOGLE_API_KEY, temperature=0.2, max_output_tokens=300)
            
            context_text = "\n\n".join([f"User: {item['user']}\nAssistant: {item['bot']}" for item in context[-3:]])
            
            prompt = f"""You are a {agent_type.upper()} support assistant. Continue our conversation naturally.

Conversation:
{context_text}

User: {query}

Provide a helpful response that considers our conversation context:"""
            
            return model.invoke(prompt)
        except:
            return f"Could you provide more details about your {agent_type.upper()} question?"
    
    @app.route('/api/chat', methods=['POST'])
    def chat():
        try:
            data = request.get_json()
            user_query = data.get('query', '')
            selected_tool = data.get('tool', 'tibco')
            session_id = data.get('session_id', 'default')
            image_data = data.get('image', None)
            
            # Handle OCR if image is provided
            if image_data:
                from src.utils.ocr_processor import create_ocr_processor
                ocr = create_ocr_processor()
                extracted_text = ocr.extract_text_from_image(image_data)
                user_query = f"Image content: {extracted_text}\n\nQuery: {user_query}" if user_query else extracted_text
            
            if not user_query:
                return jsonify({'error': 'No query or image provided'}), 400
            
            print(f"CHAT: Tool={selected_tool}, Query={user_query[:50]}...")
            
            # Initialize session memory
            if session_id not in conversation_memory:
                conversation_memory[session_id] = []
            
            context = conversation_memory[session_id][-4:]  # Keep more context
            
            # Enhanced follow-up detection
            if is_followup_question(user_query, context):
                response = handle_followup(user_query, context, selected_tool)
                source = "Conversational AI"
            else:
                # Regular search flow: Google Drive → Vector DB → Gemini fallback
                from search_operations import search_query
                from config.tibco_config import GOOGLE_API_KEY, FOLDER_ID, PROJECT_CONFIGS
                
                selected_project = data.get('project', 'jsw')
                json_path = PROJECT_CONFIGS.get(selected_project, {}).get('EXCEL_PATH')
                
                # Get vector DB from agent if available
                vector_db = None
                agent = agents.get(selected_tool)
                if agent and hasattr(agent, 'persistent_vector_db'):
                    vector_db = agent.persistent_vector_db
                
                response, source = search_query(user_query, selected_tool, GOOGLE_API_KEY, FOLDER_ID, json_path, vector_db)
            
            # Store conversation with metadata
            conversation_memory[session_id].append({
                'user': user_query, 
                'bot': response, 
                'source': source,
                'agent': selected_tool,
                'timestamp': data.get('timestamp', '')
            })
            
            # Keep only last 10 exchanges to manage memory
            if len(conversation_memory[session_id]) > 10:
                conversation_memory[session_id] = conversation_memory[session_id][-10:]
            
            # Add source icon
            icons = {"Google Drive": "☁️", "JSON Database": "📊", "AI Assistant": "🤖", "Conversational AI": "💬", "System": "⚠️"}
            icon = icons.get(source, "📝")
            response = f"{response}\n\n---\n*{icon} {source}*"
            return jsonify({'response': response})
            
        except Exception as e:
            print(f"CHAT ERROR: {e}")
            return jsonify({'response': 'Sorry, I encountered an error. Please try again.'}), 500
    
    @app.route('/api/test-ocr', methods=['GET'])
    def test_ocr():
        try:
            from src.utils.ocr_processor import test_ocr_setup
            result = test_ocr_setup()
            return jsonify({'status': result})
        except Exception as e:
            return jsonify({'status': f'OCR test failed: {str(e)}'})
    
    @app.route('/api/image', methods=['POST'])
    @app.route('/api/ocr', methods=['POST'])
    def ocr_process():
        try:
            from src.utils.ocr_processor import create_ocr_processor
            
            # Handle both JSON and form data
            if request.is_json:
                data = request.get_json()
                image_data = data.get('image', '')
                selected_tool = data.get('tool', 'tibco')
            else:
                # Handle file upload
                if 'image' not in request.files:
                    return jsonify({'error': 'No image file provided'}), 400
                file = request.files['image']
                if file.filename == '':
                    return jsonify({'error': 'No image file selected'}), 400
                image_data = file.read()
                selected_tool = request.form.get('tool', 'tibco')
            
            if not image_data:
                return jsonify({'error': 'No image data received'}), 400
            
            # Extract text from image
            ocr = create_ocr_processor()
            extracted_text = ocr.extract_text_from_image(image_data)
            
            # Check if extraction was successful
            if extracted_text.startswith(('OCR Error:', 'Image analysis error:', 'Tesseract OCR not', 'Cannot open image:', 'Invalid base64', 'No readable text')):
                return jsonify({'response': f"**OCR Failed:**\n\n{extracted_text}"})
            
            # Skip if only noise detected
            if len(extracted_text.strip()) < 3 or extracted_text.strip() in ['——', '___', '---', '|||']:
                return jsonify({'response': '**OCR Failed:**\n\nNo meaningful text found in image'})
            
            # Send extracted text directly to selected agent
            if selected_tool == 'workato' and agents['workato']:
                response = agents['workato'].ask(extracted_text)
                return jsonify({'response': response})
            
            elif selected_tool == 'spotfire' and agents['spotfire']:
                response = agents['spotfire'].ask(extracted_text)
                return jsonify({'response': response})
            
            elif selected_tool == 'tibco' and agents['tibco']:
                project = request.form.get('project', 'jsw') if not request.is_json else data.get('project', 'jsw')
                response = agents['tibco'].ask(extracted_text, project)
                return jsonify({'response': response})
            
            else:
                return jsonify({'response': f"Extracted text: {extracted_text}"})
            
        except Exception as e:
            print(f"OCR ERROR: {e}")
            return jsonify({'response': f'OCR processing failed: {str(e)}'}), 500
    
    @app.route('/api/config', methods=['POST'])
    def update_config():
        try:
            data = request.get_json()
            model = data.get('model', 'gemini-1.5-flash')
            api_key = data.get('api_key', '')
            
            # Update config files
            update_agent_configs(model, api_key)
            
            return jsonify({'status': 'success', 'message': 'Configuration updated'})
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    def update_agent_configs(model, api_key):
        """Update all agent config files with new model and API key"""
        import os
        
        config_files = [
            'config/tibco_config.py',
            'config/workato_config.py', 
            'config/spotfire_config.py'
        ]
        
        for config_file in config_files:
            if os.path.exists(config_file):
                try:
                    with open(config_file, 'r') as f:
                        content = f.read()
                    
                    # Update API key
                    if 'GOOGLE_API_KEY' in content:
                        content = content.replace(
                            content.split('GOOGLE_API_KEY = "')[1].split('"')[0],
                            api_key
                        )
                    
                    # Update model name
                    if 'MODEL_NAME' in content:
                        content = content.replace(
                            content.split('MODEL_NAME = "')[1].split('"')[0],
                            model
                        )
                    
                    with open(config_file, 'w') as f:
                        f.write(content)
                        
                except Exception as e:
                    print(f"Error updating {config_file}: {e}")
    
    @app.route('/api/websearch', methods=['POST'])
    def web_search():
        try:
            from src.utils.simple_web_search import create_simple_web_searcher
            
            data = request.get_json()
            query = data.get('query', '')
            
            if not query:
                return jsonify({'error': 'No search query provided'}), 400
            
            print(f"WEB SEARCH: Query={query[:50]}...")
            
            # Create web searcher and perform search
            searcher = create_simple_web_searcher()
            results = searcher.search(query, num_results=5)
            formatted_response = searcher.format_search_results(results, query)
            
            return jsonify({'response': formatted_response})
            
        except Exception as e:
            print(f"WEB SEARCH ERROR: {e}")
            return jsonify({'response': 'Sorry, web search is currently unavailable. Please try again later.'}), 500
    
    return app

def main():
    """Main entry point for L1 Support Bot"""
    print("L1 Support Bot - Integrated Multi-Agent System")
    
    try:
        print("Initializing all agents...")
        app = create_integrated_app()
        
        print("Starting integrated Flask web server...")
        print("Open your browser and go to: http://localhost:5008")
        print("Server running on: http://0.0.0.0:5008")
        print("Select tool in UI: TIBCO, Workato, or Spotfire")
        print("Linear Search API endpoints:")
        print("  - POST /api/linear-search (Direct linear search)")
        print("  - POST /api/websearch (Enhanced with linear search option)")
        
        app.run(debug=True, host='0.0.0.0', port=5008, use_reloader=False)
        
    except KeyboardInterrupt:
        print("\nL1 Support Bot stopped by user")
    except Exception as e:
        print(f"Error starting L1 Support Bot: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()