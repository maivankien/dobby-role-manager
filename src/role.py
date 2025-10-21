import json
import discord
from typing import Dict


def load_role_topic_data() -> Dict[str, str]:
    with open('data/role_topic.json', 'r', encoding='utf-8') as f:
        return json.load(f)


async def create_role_if_not_exists(guild: discord.Guild, role_name: str, topic: str):
    existing_role = discord.utils.get(guild.roles, name=role_name)
    
    if existing_role:
        return
    
    try:
        await guild.create_role(
            name=role_name,
            color=discord.Color.random(),
            mentionable=True,
            reason=f"Auto-sync role for topic: {topic}"
        )
        print(f"Created role '{role_name}' in guild '{guild.name}'")
    except discord.Forbidden:
        print(f"Bot doesn't have permission to create roles in guild '{guild.name}'")
    except discord.HTTPException as e:
        print(f"Failed to create role '{role_name}' in guild '{guild.name}': {e}")


async def sync_roles_from_json(bot: discord.Client):
    try:
        role_topic_data = load_role_topic_data()
        
        for guild in bot.guilds:
            print(f"Syncing roles for guild: {guild.name}")
            
            for topic, role_name in role_topic_data.items():
                await create_role_if_not_exists(guild, role_name, topic)
        
        print("Role sync completed successfully")
    except FileNotFoundError:
        print("Error: role_topic.json file not found")
    except json.JSONDecodeError:
        print("Error: Invalid JSON format in role_topic.json")
    except Exception as e:
        print(f"Error syncing roles: {e}")
