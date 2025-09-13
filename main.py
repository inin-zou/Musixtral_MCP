"""OpenDAW MCP Server
A Model Context Protocol server for Digital Audio Workstation operations
"""

from mcp.server.fastmcp import FastMCP
from pydantic import Field
import mcp.types as types
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime

mcp = FastMCP("OpenDAW Server", port=3000, stateless_http=True, debug=True)


# Audio Project Management Tools
@mcp.tool(
    title="Create Audio Project",
    description="Create a new audio project with specified parameters",
)
def create_project(
    name: str = Field(description="Name of the audio project"),
    sample_rate: int = Field(description="Sample rate in Hz (e.g., 44100, 48000)", default=44100),
    bit_depth: int = Field(description="Bit depth (16, 24, or 32)", default=24),
    tempo: float = Field(description="Project tempo in BPM", default=120.0)
) -> str:
    """Create a new audio project with the specified configuration"""
    project_id = str(uuid.uuid4())
    project_data = {
        "id": project_id,
        "name": name,
        "sample_rate": sample_rate,
        "bit_depth": bit_depth,
        "tempo": tempo,
        "created_at": datetime.now().isoformat(),
        "tracks": [],
        "effects": [],
        "automation": {}
    }
    
    # Create projects directory if it doesn't exist
    projects_dir = Path("projects")
    projects_dir.mkdir(exist_ok=True)
    
    # Save project file
    project_file = projects_dir / f"{project_id}.json"
    with open(project_file, "w") as f:
        json.dump(project_data, f, indent=2)
    
    return f"Created project '{name}' with ID: {project_id}\nSample Rate: {sample_rate}Hz, Bit Depth: {bit_depth}bit, Tempo: {tempo}BPM"

@mcp.tool(
    title="Add Audio Track",
    description="Add a new audio track to an existing project",
)
def add_track(
    project_id: str = Field(description="ID of the project to add track to"),
    track_name: str = Field(description="Name of the new track"),
    track_type: str = Field(description="Type of track: audio, midi, or instrument", default="audio"),
    channel_count: int = Field(description="Number of channels (1 for mono, 2 for stereo)", default=2)
) -> str:
    """Add a new track to an existing audio project"""
    project_file = Path("projects") / f"{project_id}.json"
    
    if not project_file.exists():
        return f"Error: Project with ID {project_id} not found"
    
    with open(project_file, "r") as f:
        project_data = json.load(f)
    
    track_id = str(uuid.uuid4())
    new_track = {
        "id": track_id,
        "name": track_name,
        "type": track_type,
        "channel_count": channel_count,
        "muted": False,
        "solo": False,
        "volume": 0.0,  # dB
        "pan": 0.0,     # -1.0 to 1.0
        "effects": [],
        "clips": []
    }
    
    project_data["tracks"].append(new_track)
    
    with open(project_file, "w") as f:
        json.dump(project_data, f, indent=2)
    
    return f"Added {track_type} track '{track_name}' (ID: {track_id}) to project {project_id}"

@mcp.tool(
    title="Apply Audio Effect",
    description="Apply an audio effect to a track",
)
def apply_effect(
    project_id: str = Field(description="ID of the project"),
    track_id: str = Field(description="ID of the track to apply effect to"),
    effect_type: str = Field(description="Type of effect: reverb, delay, eq, compressor, distortion"),
    parameters: str = Field(description="Effect parameters as JSON string", default="{}")
) -> str:
    """Apply an audio effect to a specific track"""
    project_file = Path("projects") / f"{project_id}.json"
    
    if not project_file.exists():
        return f"Error: Project with ID {project_id} not found"
    
    with open(project_file, "r") as f:
        project_data = json.load(f)
    
    # Find the track
    track = None
    for t in project_data["tracks"]:
        if t["id"] == track_id:
            track = t
            break
    
    if not track:
        return f"Error: Track with ID {track_id} not found"
    
    try:
        effect_params = json.loads(parameters)
    except json.JSONDecodeError:
        effect_params = {}
    
    effect_id = str(uuid.uuid4())
    effect = {
        "id": effect_id,
        "type": effect_type,
        "parameters": effect_params,
        "enabled": True
    }
    
    track["effects"].append(effect)
    
    with open(project_file, "w") as f:
        json.dump(project_data, f, indent=2)
    
    return f"Applied {effect_type} effect to track '{track['name']}' with parameters: {effect_params}"

@mcp.tool(
    title="Set Track Volume",
    description="Set the volume level for a track",
)
def set_track_volume(
    project_id: str = Field(description="ID of the project"),
    track_id: str = Field(description="ID of the track"),
    volume_db: float = Field(description="Volume level in decibels (-60 to +12)")
) -> str:
    """Set the volume level for a specific track"""
    project_file = Path("projects") / f"{project_id}.json"
    
    if not project_file.exists():
        return f"Error: Project with ID {project_id} not found"
    
    with open(project_file, "r") as f:
        project_data = json.load(f)
    
    # Find and update the track
    for track in project_data["tracks"]:
        if track["id"] == track_id:
            track["volume"] = max(-60, min(12, volume_db))  # Clamp between -60 and +12 dB
            
            with open(project_file, "w") as f:
                json.dump(project_data, f, indent=2)
            
            return f"Set volume for track '{track['name']}' to {track['volume']} dB"
    
    return f"Error: Track with ID {track_id} not found"


# Audio Project Resources
@mcp.resource(
    uri="project://{project_id}",
    description="Get detailed information about an audio project",
    name="Audio Project Resource",
)
def get_project_info(project_id: str) -> str:
    """Get comprehensive information about an audio project"""
    project_file = Path("projects") / f"{project_id}.json"
    
    if not project_file.exists():
        return f"Project with ID {project_id} not found"
    
    with open(project_file, "r") as f:
        project_data = json.load(f)
    
    # Format project information
    info = f"""Project: {project_data['name']}
ID: {project_data['id']}
Created: {project_data['created_at']}
Sample Rate: {project_data['sample_rate']} Hz
Bit Depth: {project_data['bit_depth']} bit
Tempo: {project_data['tempo']} BPM

Tracks ({len(project_data['tracks'])}):
"""
    
    for i, track in enumerate(project_data['tracks'], 1):
        info += f"  {i}. {track['name']} ({track['type']}) - Volume: {track['volume']} dB"
        if track['effects']:
            info += f" - Effects: {len(track['effects'])}"
        info += "\n"
    
    return info

@mcp.resource(
    uri="projects://list",
    description="List all available audio projects",
    name="Projects List Resource",
)
def list_projects() -> str:
    """List all available audio projects"""
    projects_dir = Path("projects")
    
    if not projects_dir.exists():
        return "No projects directory found. Create a project first."
    
    project_files = list(projects_dir.glob("*.json"))
    
    if not project_files:
        return "No projects found. Create a project first."
    
    projects_info = "Available Audio Projects:\n\n"
    
    for project_file in project_files:
        try:
            with open(project_file, "r") as f:
                project_data = json.load(f)
            
            projects_info += f"• {project_data['name']} (ID: {project_data['id']})\n"
            projects_info += f"  Created: {project_data['created_at']}\n"
            projects_info += f"  Tracks: {len(project_data['tracks'])}\n\n"
        except (json.JSONDecodeError, KeyError):
            continue
    
    return projects_info


# Music Production Prompts
@mcp.prompt("music_production_assistant")
def music_production_assistant(
    genre: str = Field(description="Musical genre for the production", default="electronic"),
    experience_level: str = Field(description="User's experience level: beginner, intermediate, advanced", default="intermediate"),
    goal: str = Field(description="Production goal: mixing, mastering, composition, sound_design", default="mixing")
) -> str:
    """Generate a music production assistance prompt"""
    
    base_prompt = f"You are an expert music producer and audio engineer specializing in {genre} music. "
    
    if experience_level == "beginner":
        base_prompt += "Explain concepts clearly with simple terms and provide step-by-step guidance. "
    elif experience_level == "advanced":
        base_prompt += "Provide detailed technical information and advanced techniques. "
    else:
        base_prompt += "Balance technical accuracy with clear explanations. "
    
    goal_guidance = {
        "mixing": "Focus on balance, EQ, compression, spatial placement, and creating a cohesive mix.",
        "mastering": "Emphasize loudness, stereo enhancement, final EQ touches, and preparing for distribution.",
        "composition": "Help with melody, harmony, rhythm, arrangement, and musical structure.",
        "sound_design": "Assist with synthesis, sampling, effects processing, and creating unique sounds."
    }
    
    base_prompt += goal_guidance.get(goal, "Provide general music production assistance.")
    base_prompt += " Always consider the creative and technical aspects of music production."
    
    return base_prompt

@mcp.prompt("mixing_feedback")
def mixing_feedback(
    track_description: str = Field(description="Description of the track or mix to analyze"),
    specific_concerns: str = Field(description="Specific areas of concern or focus", default="overall balance")
) -> str:
    """Generate a prompt for mixing feedback and analysis"""
    
    return f"""You are a professional mixing engineer. Analyze the following track description and provide detailed feedback:

Track: {track_description}
Focus Area: {specific_concerns}

Provide feedback on:
1. Frequency balance and EQ suggestions
2. Dynamic range and compression recommendations
3. Stereo imaging and spatial placement
4. Effects usage and processing chain
5. Overall mix cohesion and musicality

Be specific with your recommendations and explain the reasoning behind each suggestion."""


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
