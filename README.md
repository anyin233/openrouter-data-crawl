# OpenRouter Rankings Data Crawler

A Python tool for scraping and visualizing LLM usage rankings from [OpenRouter's Rankings page](https://openrouter.ai/rankings).

## Features

- **Web Scraping**: Uses Playwright to scrape dynamic JavaScript-rendered content from OpenRouter
- **Category-Based Data**: Extracts rankings for multiple categories including:
  - General (all)
  - Programming
  - Roleplay
  - Technology
  - Science
  - Translation
  - Marketing
  - Legal
  - Finance
  - Health
  - Academia
  - And more subcategories
- **Timespan Support**: Collects data for different time periods:
  - Day
  - Week
  - Month
- **Visualization**: Generates charts showing:
  - Token consumption per model across categories
  - Category comparison with top models
  - Multi-timespan views

## Installation

### Prerequisites

- Python 3.9+
- pip

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd openrouter-data-crawl
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
python -m playwright install chromium
python -m playwright install-deps chromium
```

## Usage

### Full Pipeline (Scrape + Visualize)

```bash
python main.py
```

### Scrape Only

```bash
python main.py --scrape
```

### Visualize Existing Data

```bash
python main.py --visualize
```

### Use Sample Data (Demo/Testing)

```bash
python main.py --sample
```

### Advanced Options

```bash
# Scrape specific categories
python main.py --categories programming roleplay

# Specify timespans
python main.py --timespans day week

# Custom output directories
python main.py --output-dir my_data --figures-dir my_figures

# Show browser window during scraping (for debugging)
python main.py --show-browser
```

## Output

### Data Files

Scraped data is saved as JSON files in the `data/` directory:
```
data/rankings_YYYYMMDD_HHMMSS.json
```

### Visualization Files

Generated figures are saved as PNG files in the `figures/` directory:

- **Per-model figures**: `{model_name}_{timespan}.png`
  - Shows token consumption across categories for a specific model

- **Multi-timespan figures**: `{model_name}_all_timespans.png`
  - Compares token consumption across day/week/month for all categories

- **Category comparison figures**: `category_{category}_{timespan}_top{n}.png`
  - Horizontal bar chart of top N models in a category

## Project Structure

```
openrouter-data-crawl/
├── main.py           # Main entry point with CLI
├── scraper.py        # Playwright-based web scraper
├── visualizer.py     # Matplotlib visualization generator
├── requirements.txt  # Python dependencies
├── data/             # Scraped JSON data files
└── figures/          # Generated visualization images
```

## Data Format

The scraped data is stored in JSON format:

```json
{
  "scrape_timestamp": "2025-12-04T01:00:00",
  "categories": {
    "all": {
      "day": {
        "category": "all",
        "timespan": "day",
        "timestamp": "...",
        "models": [
          {"model": "anthropic/claude-3.5-sonnet", "tokens": "2.5B"},
          {"model": "openai/gpt-4o", "tokens": "1.8B"}
        ],
        "success": true
      },
      "week": {...},
      "month": {...}
    },
    "programming": {...},
    "roleplay": {...}
  }
}
```

## API Reference

### OpenRouterRankingsScraper

```python
from scraper import OpenRouterRankingsScraper

async with OpenRouterRankingsScraper(headless=True) as scraper:
    # Scrape all categories
    data = await scraper.scrape_all_categories()

    # Or scrape specific category/timespan
    data = await scraper.scrape_category("programming", "week")
```

### RankingsVisualizer

```python
from visualizer import RankingsVisualizer

# Load from file
viz = RankingsVisualizer(data_path="data/rankings.json")

# Create model figure
viz.create_model_figure("anthropic/claude-3.5-sonnet", timespan="week")

# Create category comparison
viz.create_category_comparison_figure(category="programming", top_n=15)

# Create all figures
viz.create_all_model_figures(timespan="week")
```

## Notes

- The scraper uses Playwright with Chromium in headless mode
- Requests are rate-limited with 1 second delays between pages
- API responses are intercepted to capture raw data when available
- Sample data is available for testing when network access is limited

## Sources

- [OpenRouter Rankings](https://openrouter.ai/rankings)
- [OpenRouter API Documentation](https://openrouter.ai/docs/api/reference/overview)
- [OpenRouter App Attribution](https://openrouter.ai/docs/app-attribution)
