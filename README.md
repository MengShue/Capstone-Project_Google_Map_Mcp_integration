# AI-Powered Map Recommendation System

An intelligent local food recommendation system that leverages Google Maps API and Google ADK (Agent Development Kit) to provide personalized restaurant and café recommendations based on location, ratings, and semantic analysis of reviews.

## Problem

This is Kaggle x Google 5-Day AI Agents Intensive Class Capstone Project. And This Project is trying to finding the best restaurants and cafés in a new area can be challenging. Traditional map applications provide basic information like ratings and reviews, but they often lack:

- **Intelligent filtering**: Simple rating-based sorting doesn't account for review quality, recency, or semantic meaning
- **Contextual understanding**: No semantic analysis of reviews to understand flavor profiles, service quality, or target audience
- **Comprehensive evaluation**: Limited ability to combine multiple factors (ratings, review counts, recent feedback, price, opening hours) in a meaningful way
- **Personalized recommendations**: Generic results that don't consider review authenticity or filter out mechanical/plagiarized content

Users need a system that can intelligently analyze multiple data points and provide curated, high-quality recommendations with clear explanations.

## Solution

This project implements an AI-powered recommendation agent that:

1. **Geocodes locations** from addresses or coordinates
2. **Searches for candidates** (8 cafés and 8 restaurants within 2km radius)
3. **Retrieves detailed information** including ratings, review counts, price levels, opening hours, and recent reviews
4. **Applies multi-stage evaluation**:
   - **Rule-based scoring**: Weighted formula using `rating × log1p(user_ratings_total)`
   - **Semantic analysis**: Evaluates reviews for flavor, consistency, environment, service quality, and recent negative feedback
5. **Filters and ranks** results, prioritizing recent reviews and reducing weight for mechanical/plagiarized content
6. **Generates curated recommendations** with top 3-5 cafés and top 3-5 restaurants, including:
   - Name, type, rating, and rating count
   - Representative review summary
   - Target audience identification
   - Address and Google Maps link
   - Brief explanation of sorting criteria

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    User Input Layer                         │
│  (Address or Coordinates + User ID + Search Radius)         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              Google ADK Agent Framework                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         LlmAgent (Gemini 2.5 Flash Lite)             │   │
│  │  - System Instruction (Food Guide Logic)             │   │
│  │  - Session Management (InMemorySessionService)       │   │
│  │  - Artifact Management (InMemoryArtifactService)     │   │
│  └──────────────────┬───────────────────────────────────┘   │
└─────────────────────┼───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              MCP Toolset (Model Context Protocol)           │
│  ┌──────────────────────────────────────────────────────┐   │
│  │    Google Maps MCP Server                            │   │
│  │  - Geocoding                                         │   │
│  │  - Nearby Search                                     │   │
│  │  - Place Details                                     │   │
│  │  - Review Retrieval                                  │   │
│  └──────────────────┬───────────────────────────────────┘   │
└─────────────────────┼───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              Google Maps API                                │
│  (Geocoding, Places API, Reviews)                           │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Input Processing**: User provides location (address or coordinates) and optional search radius
2. **Geocoding**: Convert address to coordinates using Google Maps Geocoding API
3. **Candidate Search**: Find 8 cafés and 8 restaurants within specified radius
4. **Detail Retrieval**: Fetch comprehensive information for each candidate
5. **Multi-Stage Evaluation**:
   - Rule-based scoring for initial ranking
   - Semantic analysis of reviews for quality assessment
6. **Filtering & Ranking**: Apply weights, filter low-quality reviews, prioritize recent feedback
7. **Response Generation**: Format top recommendations with explanations

### Key Technologies

- **Google ADK (Agent Development Kit)**: Framework for building LLM-powered agents
- **Gemini 2.5 Flash Lite**: Google's efficient LLM for agent reasoning
- **MCP (Model Context Protocol)**: Protocol for connecting LLMs to external tools
- **Google Maps API**: Geocoding, Places search, and place details
- **Python 3.10+**: Async/await for concurrent operations
- **Session Management**: In-memory session service for user context

## Setup Instructions

### Prerequisites

- Python 3.10 or higher
- Node.js and npm (for running MCP server via npx)
- Google Maps API key
- Google Cloud project with ADK access

### Installation

1. **Clone the repository**:
```bash
git clone <repository-url>
cd aigen-map-recommendation
```

2. **Create and activate a virtual environment**:
```bash
# Using venv
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**:
   - Create a `.env` file in the project root:
```bash
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
GOOGLE_API_KEY＝your_google_api_key_here
```

5. **Verify Node.js installation** (required for MCP server):
    - Please install node.js here https://nodejs.org/en/download
    - Check node.js installation successfully.
```bash
node --version
npm --version
```

### Configuration

The system uses the following configuration (configurable in `agent.py`):

- **Model**: `gemini-2.5-flash-lite`
- **Retry Configuration**:
  - Maximum attempts: 5
  - Exponential backoff base: 7
  - Initial delay: 1 second
  - Retry on HTTP status codes: 429, 500, 503, 504
- **Default Search Radius**: 2000 meters (2 km)
- **MCP Connection Timeout**: 60 seconds

### Running the Application

#### Direct Execution

Run the agent directly with a test query:

```bash
python src/map_recommedation/agent.py
```

This will execute a default query for "Banqiao District, New Taipei City, Taiwan".

#### Programmatic Usage

```python
import asyncio
from src.map_recommedation.agent import run_query

async def main():
    result = await run_query(
        address="Banqiao District, New Taipei City, Taiwan",
        user_id="user_123",
        radius_m=2000
    )
    print(result)

asyncio.run(main())
```

#### Using Coordinates

```python
result = await run_query(
    address=None,
    user_id="user_123",
    latitude=25.0143,
    longitude=121.4637,
    radius_m=2000
)
```

### Logging

The application uses Python's `logging` module. Configure logging level as needed:

```python
import logging
logging.basicConfig(level=logging.INFO)  # or DEBUG for more details
```

## Project Structure

```
aigen-map-recommendation/
├── data/                  # Data files (if any)
├── docs/                  # Documentation
├── examples/              # Example usage scripts
├── scripts/               # Utility scripts
├── src/
│   └── map_recommedation/
│       ├── __init__.py    # Package initialization
│       └── agent.py       # Main agent implementation
├── tests/                 # Unit tests
├── venv/                  # Virtual environment (gitignored)
├── .env                   # Environment variables (gitignored)
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Features

- ✅ **Intelligent Location Processing**: Supports both addresses and coordinates
- ✅ **Multi-Stage Evaluation**: Combines rule-based and semantic analysis
- ✅ **Review Quality Filtering**: Detects and reduces weight for low-quality reviews
- ✅ **Comprehensive Information**: Ratings, reviews, price, hours, and more
- ✅ **Curated Recommendations**: Top 3-5 results with explanations
- ✅ **Session Management**: Maintains user context across interactions
- ✅ **Robust Error Handling**: Retry logic for API failures
- ✅ **Comprehensive Logging**: Detailed logs for debugging and monitoring

## API Reference

### `run_query()`

Main function for executing recommendation queries.

**Parameters**:
- `address` (Optional[str]): Human-readable address
- `user_id` (str): Unique user identifier for session management
- `radius_m` (int, default=2000): Search radius in meters
- `latitude` (Optional[float]): Latitude coordinate
- `longitude` (Optional[float]): Longitude coordinate

**Returns**:
- `str`: Agent response with recommendations

**Raises**:
- `ValueError`: If both address and coordinates are missing

## Integration Sample

You can refer to this project, https://github.com/MengShue/line-bot-my-bunny-buddy to see how to integate this to a project.

## Troubleshooting

### Common Issues

1. **MCP Connection Timeout**:
   - Ensure Node.js is installed and accessible
   - Check network connectivity
   - Verify Google Maps API key is valid

2. **API Key Errors**:
   - Verify `GOOGLE_MAPS_API_KEY` is set in `.env`
   - Verify `GOOGLE_API_KEY` is set in `.env`
   - Ensure API key has necessary permissions (Geocoding API, Places API)

3. **Import Errors**:
   - Activate virtual environment
   - Reinstall dependencies: `pip install -r requirements.txt`

4. **No Results Found**:
   - Try increasing `radius_m` parameter
   - Verify location coordinates/address are correct
   - Check if location has sufficient restaurants/cafés

## Contributing

Contributions are welcome! Please ensure:
- All functions have type annotations
- Google-style docstrings are included
- Tests are added for new features
- Logging is used appropriately

## Acknowledgments

- Google ADK for the agent framework
- Google Maps Platform for location services
- Model Context Protocol (MCP) for tool integration

