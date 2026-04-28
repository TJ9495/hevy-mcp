import os
import requests
import uvicorn
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

load_dotenv()

HEVY_API_KEY = os.getenv("HEVY_API_KEY")
PORT = int(os.environ.get("PORT", "8080"))

mcp = FastMCP(
    "hevy-mcp",
    host="0.0.0.0",
    port=PORT,
)

HEVY_BASE_URL = "https://api.hevyapp.com/v1"


def hevy_get(path: str, params: dict | None = None):
    if not HEVY_API_KEY:
        raise ValueError("HEVY_API_KEY missing")
    response = requests.get(
        f"{HEVY_BASE_URL}{path}",
        headers={
            "api-key": HEVY_API_KEY,
            "Accept": "application/json",
        },
        params=params or {},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


@mcp.tool()
async def get_recent_workouts(limit: int = 5) -> str:
    """Get recent Hevy workouts."""
    try:
        data = hevy_get("/workouts", {"limit": limit})
        workouts = data.get("data", [])

        if not workouts:
            return "No recent Hevy workouts found."

        lines = []
        for workout in workouts:
            name = workout.get("name", "Workout")
            date = workout.get("date", "Unknown date")
            duration = workout.get("duration_seconds")
            if duration:
                minutes = round(duration / 60)
                lines.append(f"• {name} — {date} — {minutes} min")
            else:
                lines.append(f"• {name} — {date}")

        return "Recent Hevy workouts:\n" + "\n".join(lines)
    except Exception as e:
        return f"Hevy error: {str(e)}"


@mcp.tool()
async def get_workout_count() -> str:
    """Get total Hevy workout count."""
    try:
        data = hevy_get("/workouts/count")
        count = data.get("workout_count", data.get("count", "unknown"))
        return f"Total Hevy workouts: {count}"
    except Exception as e:
        return f"Hevy error: {str(e)}"


@mcp.tool()
async def get_workout_by_id(workout_id: str) -> str:
    """Get details for a specific Hevy workout by ID."""
    try:
        workout = hevy_get(f"/workouts/{workout_id}")
        name = workout.get("name", "Workout")
        date = workout.get("date", "Unknown date")
        exercises = workout.get("exercises", [])

        lines = [f"{name} — {date}", ""]
        for exercise in exercises:
            title = exercise.get("title", "Exercise")
            sets = exercise.get("sets", [])
            lines.append(f"{title}: {len(sets)} sets")

        return "\n".join(lines)
    except Exception as e:
        return f"Hevy error: {str(e)}"


@mcp.resource("hevy://recent-workouts")
async def recent_workouts_resource() -> str:
    """Recent Hevy workouts resource."""
    return await get_recent_workouts(5)


async def healthcheck(request):
    return JSONResponse({"ok": True, "service": "hevy-mcp"})


app = Starlette(
    routes=[
        Route("/health", endpoint=healthcheck),
        Mount("/", app=mcp.sse_app()),
    ],
)

if __name__ == "__main__":
    print(f"HEVY MCP SERVER STARTING ON PORT {PORT}...")
    uvicorn.run(app, host="0.0.0.0", port=PORT)