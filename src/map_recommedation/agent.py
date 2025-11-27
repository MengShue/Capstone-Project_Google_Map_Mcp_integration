import asyncio
import logging
import os
from typing import Optional

from dotenv import load_dotenv
from google.genai import types
from google.adk.models.google_llm import Gemini

from google.adk.agents.llm_agent import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService

# MCP 連線元件
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

load_dotenv()  # Load .env
GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY")



# retry config
retry_config = types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504],  # Retry on these HTTP errors
)

# === Create McpToolset: Start Google Maps MCP server with npx and pass API key ===
maps_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx",
            args=[
                "-y",
                "@modelcontextprotocol/server-google-maps",
            ],
            env={
                "GOOGLE_MAPS_API_KEY": GOOGLE_MAPS_API_KEY or ""
            },
        ),
        timeout=60.0,
    ),
    # Can also use tool_filter to limit tool list (e.g. only keep nearby / details / geocode)
)

# === Create Agent instruction (system prompt)===
SYSTEM_INSTRUCTION = """
you are a local food guide. your task is to recommend the best restaurants and cafes in the area. Flow:
1) geocode the location provided by the user.
2) search for 8 cafes and 8 restaurants within 2 kilometers as candidates.
3) get details for each candidate, including rating, user_ratings_total, price_level, opening_hours, and recent reviews (if available).
4) first use rule score (e.g. weighted = rating * log1p(user_ratings_total)) to evaluate the reviews, then use semantic evaluation (flavor, consistency, environment, service, recent negative reviews) to evaluate the reviews.
5) finally output a list of top 3-5 cafes and top 3-5 restaurants (name, type, rating, rating count, representative review summary, target audience, address, and Google Maps link), with a brief explanation of the sorting criteria, but no more than 1000 characters.
Note:
- use maps_toolset to execute this task.
- prioritize recent reviews; if the review is mechanical/plagiarized, reduce the weight.
- price and opening hours are only for reference, if the information is missing, do not force it.
"""

# === Build Agent ===
root_agent = LlmAgent(
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    name="maps_recommendation",
    instruction=SYSTEM_INSTRUCTION,
    tools=[maps_toolset],
)

# === run query function ===
async def run_query(
    address: Optional[str],
    user_id: str,
    radius_m: int = 2000,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> str:
    """
    Run the map recommendation agent query and return the result as a string.

    Args:
        address (Optional[str]): Human readable address (if available).
        user_id (str): LINE user id used for session management.
        radius_m (int): Search radius in meters.
        latitude (Optional[float]): Latitude from LINE location event.
        longitude (Optional[float]): Longitude from LINE location event.

    Returns:
        str: Agent response text.

    Raises:
        ValueError: If both address and coordinates are missing.
    """
    if not address and (latitude is None or longitude is None):
        raise ValueError("address or latitude and longitude must be provided.")

    logging.info(
        "[run_query] start to execute food recommendation query - user_id: %s, address: %s, "
        "latitude: %s, longitude: %s, radius_m: %s",
        user_id,
        address,
        latitude,
        longitude,
        radius_m,
    )

    # user prompt
    location_lines = []
    if address:
        location_lines.append(f"address：{address}")
    if latitude is not None and longitude is not None:
        location_lines.append(f"latitude and longitude：{latitude:.6f}, {longitude:.6f}")
    location_desc = "\n".join(location_lines)
    user_prompt = f"""
Please use the following location as the center:
{location_desc}
and within {radius_m} meters:
- select the top 3-5 cafes and 3-5 restaurants
- first compare the rating and rating count, then read the review text for semantic sorting
- output a list of top 3-5 cafes and top 3-5 restaurants, with a brief explanation of the sorting criteria, but no more than 1000 characters.
- provide the restaurant link using the format https://www.google.com/maps/search/?api=1&query=%E8%97%8F%E9%AE%AE%E6%B5%B7%E9%AE%AE%E7%87%92%E7%83%A4%E6%96%99%E7%90%86
"""
    logging.info(
        "[run_query] user prompt created - address: %s, latitude: %s, longitude: %s, radius_m: %s",
        address,
        latitude,
        longitude,
        radius_m,
    )
    
    # initialize session and artifact service
    logging.info(f"[run_query] initialize session and artifact service")
    session_service = InMemorySessionService()
    artifact_service = InMemoryArtifactService()
    
    # create session
    logging.info(f"[run_query] create session - user_id: {user_id}, app_name: {root_agent.name}")
    session = await session_service.create_session(
        app_name=root_agent.name,
        user_id=user_id,
        state={},
    )
    logging.info(f"[run_query] session created successfully - session_id: {session.id}, user_id: {session.user_id}")
    
    # create runner
    logging.info(f"[run_query] create runner")
    runner = Runner(
        app_name=root_agent.name,
        agent=root_agent,
        session_service=session_service,
        artifact_service=artifact_service,
    )
    
    # convert user prompt to Content format
    content = types.Content(role="user", parts=[types.Part(text=user_prompt)])
    logging.info(f"[run_query] start to execute agent - session_id: {session.id}")
    
    # collect response text
    response_text = ""
    event_count = 0
    
    # run agent and iterate through event stream
    async for event in runner.run_async(
        user_id=session.user_id,
        session_id=session.id,
        new_message=content,
    ):
        event_count += 1
        # collect event with text content
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    response_text += part.text
                    logging.debug(f"[run_query] received event #{event_count}, accumulated response length: {len(response_text)} characters")
    
    logging.info(f"[run_query] agent execution completed - total received {event_count} events, response length: {len(response_text)} characters")
    
    # close MCP connection
    logging.info(f"[run_query] close MCP connection")
    await maps_toolset.close()
    logging.info(f"[run_query] MCP connection closed")
    
    logging.info(f"[run_query] query completed - user_id: {user_id}, address: {address}, response length: {len(response_text)} characters")
    
    return response_text

if __name__ == "__main__":
    # default address is "Banqiao District, New Taipei City, Taiwan"
    logging.info(f"[main] run agent.py directly")
    asyncio.run(run_query(address="Banqiao District, New Taipei City, Taiwan", user_id="test_user", radius_m=2000))
