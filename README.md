Graphite — AI-Powered EDA Studio
Graphite is a Streamlit app that helps you understand a dataset quickly. Upload a CSV or Excel file, ask a question in plain English, and the app builds a small dashboard for you: key numbers, charts and short written insights.
The important part: the AI never makes up numbers. Grok (xAI's model) only decides what to look at. Every value you see is calculated by Python from your actual file.
---
Table of contents
Why this app exists
What you can do with it
The look
How it works
Project structure
Getting started
Deploying online
How to use the app
Settings you can change
Troubleshooting
Limitations
---
Why this app exists
Most "AI data analyst" tools ask a language model to write numbers into the answer. That is risky: the model can invent values that look real.
Graphite splits the job in two:
Grok plans. It reads a safe summary of your data (column names, types, a few sample rows) and suggests which KPIs and charts would answer your question.
Python calculates. The plan is checked against the real table, and pandas/Plotly compute every result.
If Grok suggests a column that does not exist, that suggestion is dropped. Nothing made up reaches the screen.
---
What you can do with it
Feature	What it means for you
Upload CSV or Excel	Works with `.csv`, `.xlsx` and `.xls` files. Date-like columns are detected automatically.
Ask in plain English	For example: "Show me the main trends" or "Compare sales by region". No code needed.
KPI cards	Big numbers such as total revenue or average order value, with a green/red change indicator where it makes sense.
10 chart types	Bar, line, scatter, histogram, box, pie, heatmap, treemap, sunburst and funnel.
Live filters	The sidebar creates filters from your data: multi-select for categories, sliders for numbers, date pickers for dates.
Written insights	Short AI notes that explain what the computed numbers suggest.
Code export	Generate a standalone Python script that repeats the analysis, then download it.
Image export	Generate a dashboard mockup image as a visual idea, and download it.
Repeat answers are instant	Asking the same question about the same file reuses the earlier result instead of calling the API again.
---
The look
The app uses a custom theme called Graphite:
A dark navy background with a faint graph-paper grid.
Cyan, violet, amber, emerald and rose accents.
Colourful KPI cards, badges and insight rows.
One shared colour palette for every chart, so plots match the page.
Space Grotesk for headings, Inter for text, and JetBrains Mono for numbers.
The theme lives in two places:
`.streamlit/config.toml` — the base colours Streamlit uses.
`theme.css` — the detailed styling, loaded by `app.py`.
---
How it works
The app runs in a simple pipeline:
Load — `utils/data_loader.py` reads the file and tries to turn date-like text into real dates.
Profile — it builds a compact summary: column names, data types, missing values, basic statistics, correlations and sample rows.
Plan — `utils/grok_client.py` sends that summary and your question to Grok. Grok replies with JSON describing KPIs, charts and insights.
Check — `utils/eda_engine.py` validates every column and aggregation. Anything invalid is discarded.
Calculate — KPIs and charts are computed from your real data with pandas and Plotly.
Show — results appear in five tabs: KPIs, Charts, Insights, Code and Image.
Export — generated code and images are saved to the `outputs/` folder and can be downloaded.
Your data table and results are kept in Streamlit's session state, so pressing the code or image button does not re-run the analysis. Uploading a new file resets everything.
---
Project structure
```
eda-py-app-main/
├── app.py                     # Main Streamlit page and screen layout
├── config.py                  # API key and model settings
├── theme.css                  # Graphite look (colours, cards, charts)
├── requirements.txt           # Python packages needed
├── sample_sales_data.csv      # Example file you can test with
├── diagnose_api.py            # Small script to test the API connection
├── DESCRIPTION.md             # Short summary of the project
├── README.md                  # This file
│
├── .streamlit/
│   ├── config.toml            # Streamlit base theme
│   ├── secrets.toml           # Your local API key (not shared)
│   └── secrets.toml.example   # Template for the secrets file
│
├── utils/
│   ├── data_loader.py         # Reads files and profiles the data
│   ├── grok_client.py         # Talks to the xAI API, with retries
│   ├── prompts.py             # Instructions sent to Grok
│   ├── eda_engine.py          # Checks the plan, computes KPIs, builds charts
│   └── filters.py             # Sidebar filter widgets
│
└── outputs/
    ├── generated_code/        # Saved Python scripts
    └── generated_images/      # Saved dashboard mockups
```
---
Getting started
1. What you need
Python 3.10 or newer (the code uses modern type hints).
An xAI API key. You can create one at https://console.x.ai/.
2. Install the packages
Open a terminal in the project folder and run:
```bash
python -m venv .venv
```
Activate it:
Windows: `.venv\Scripts\activate`
macOS / Linux: `source .venv/bin/activate`
Then install everything:
```bash
pip install -r requirements.txt
```
3. Add your API key
You have two ways to do this. Pick one.
Option A — `.env` file (good for local use)
Create a file named `.env` in the project root:
```env
XAI_API_KEY=xai-your-key-here
```
Option B — Streamlit secrets (good for deployment)
Create or edit `.streamlit/secrets.toml`:
```toml
XAI_API_KEY = "xai-your-key-here"
```
> **Keep your key private.** Both `.env` and `.streamlit/secrets.toml` are already listed in `.gitignore`. Never commit them or paste them into a public repo.
The app checks Streamlit secrets first, then environment variables. If no key is found, it shows a clear message instead of crashing.
4. Run the app
```bash
streamlit run app.py
```
Your browser should open at `http://localhost:8501`. If it does not, open that link yourself.
5. Optional: check the API
If you want to confirm the key and model work before using the app:
```bash
python diagnose_api.py
```
It prints whether a key was found, which model is set, and the model's reply to a simple test message.
---
Deploying online
You can host the app for free on Streamlit Community Cloud:
Push the project to a GitHub repository. Make sure `.env` and `secrets.toml` are not included.
Go to https://share.streamlit.io/ and create a new app from that repository.
Set the main file to `app.py`.
Open the app's Settings → Secrets and add:
```toml
   XAI_API_KEY = "xai-your-key-here"
   ```
Save and let it rebuild.
Any other host that runs Python and Streamlit will work too. Just provide `XAI_API_KEY` as a secret or environment variable.
---
How to use the app
Upload a file in the sidebar. A small grid shows rows, columns, data types and missing values. Try `sample_sales_data.csv` if you just want to explore.
(Optional) Filter the data. Open Filter Data in the sidebar. The app creates filters that suit each column type. The filtered table is what gets analysed.
Ask a question. Type something like:
"Analyse the data."
"What are the most important KPIs?"
"Show the main trends over time."
"Compare sales by region."
"Which categories have the highest values?"
Press Analyze. A progress bar shows three steps: planning, calculating KPIs, and building charts.
Read the tabs:
KPIs — headline numbers in coloured cards.
Charts — interactive Plotly charts. Hover, zoom and download using the chart toolbar.
Insights — short written observations.
Code — generate and download a Python script for the same analysis.
Image — generate and download a dashboard mockup image.
Ask again whenever you like. Each new question replaces the previous results; the file and filters stay in place.
---
Settings you can change
Setting	Where	Notes
API key	`.env` or `.streamlit/secrets.toml`	Required.
Text model	`config.py` → `XAI_TEXT_MODEL`	Default: `grok-4-latest`.
Image model	`config.py` → `XAI_IMAGE_MODEL`	Default: `grok-imagine-image`.
API address	`config.py` → `XAI_BASE_URL`	Default: `https://api.x.ai/v1`.
Retry count	`utils/grok_client.py` → `max_retries`	Default: 3 tries, with growing waits for temporary errors.
Profile size limit	`utils/grok_client.py` → `_MAX_PROFILE_CHARS`	Keeps the data summary small enough for the model. Extra sample rows are trimmed first.
Chart colours	`utils/eda_engine.py` → `CHART_COLORS`	One palette used by every chart.
App colours and fonts	`theme.css` and `.streamlit/config.toml`	Change the variables at the top of `theme.css` to recolour the whole app.
---
Troubleshooting
Problem	Likely cause and fix
"XAI_API_KEY not found"	The key is missing or in the wrong place. Check `.env`, or Streamlit secrets when deployed. Restart the app after editing `.env`.
"Grok returned malformed JSON"	This happens occasionally. Click Analyze again. The app already retries temporary API errors.
"Grok API error: ..."	Usually a wrong key, no credits, or a network problem. Run `python diagnose_api.py` to see the real message.
A chart is missing	Grok may have suggested a column that failed checks, or the data does not suit that chart type (for example, a heatmap needs at least two numeric columns). Try asking more specifically.
Upload fails	Use `.csv`, `.xlsx` or `.xls`. Very large files may be slow because everything runs in memory.
App looks plain	Make sure `theme.css` is next to `app.py`. The app reads it at startup.
Changes do not appear	Stop the server (`Ctrl+C`) and run `streamlit run app.py` again.
---
Limitations
One file at a time. There is no joining of multiple tables.
Everything is in memory. Very large files can run out of RAM. For huge datasets, sample or aggregate first.
The AI plans, it does not calculate. Insights are commentary on computed values, not new numbers.
The generated image is a mockup. It is a visual concept, not a literal re-render of your charts.
API usage costs money. Each new question sends one request to xAI. Repeating the same question on the same file is cached and free.
The app is a starting point. Always check important results before making business decisions.
---
Built with Streamlit, Plotly, pandas and the xAI Grok API.
