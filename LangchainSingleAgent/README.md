# Groq ReAct Agent

Streamlit chat UI using Groq (`openai/gpt-oss-120b`) with two tools:
WeatherStack for current weather and Tavily for web search.

## Run locally

1. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project folder:

   ```text
   GROQ_API_KEY=your_groq_api_key
   TAVILY_API_KEY=your_tavily_api_key
   WEATHERSTACK_API_KEY=your_weatherstack_api_key
   ```

4. Start the app:

   ```powershell
   streamlit run main.py
   ```

If Windows reports that the Application Control policy blocked the `meteorjson`
DLL, the Python app cannot load that dependency under the current policy. Ask
your administrator to approve the package or use an approved Python environment;
do not disable the policy.