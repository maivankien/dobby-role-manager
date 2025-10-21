import re
import json
import os
import discord
from typing import Optional
from src.database import increment_topic_count, log_role_assignment


def load_data_json(file_path: str) -> dict:
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


DATA_TOPIC = load_data_json('data/topic_keywords.json')
DATA_ROLE_TOPIC = load_data_json('data/role_topic.json')
COUNT_TOPIC_ADD_ROLE = int(os.getenv('COUNT_TOPIC_ADD_ROLE'))


def detect_topic(content: str) -> Optional[str]:
    tokens = re.findall(r'\b\w+\b', content.lower())

    text_words_set = set(tokens)

    if not text_words_set:
        return None

    topic_scores = {}
    for topic, keywords in DATA_TOPIC.items():
        matched_keywords = text_words_set.intersection(keywords)
        topic_scores[topic] = len(matched_keywords)

    if all(score == 0 for score in topic_scores.values()):
        return None

    return max(topic_scores, key=topic_scores.get)


async def handle_topic(message: discord.Message):
    topic = detect_topic(message.content)

    if not topic:
        return

    topic_count = await increment_topic_count(message.author.id, topic)

    if topic_count >= COUNT_TOPIC_ADD_ROLE:
        await add_role_by_topic(message.author, topic)


async def add_role_by_topic(user: discord.Member, topic: str):
    role_name = DATA_ROLE_TOPIC.get(topic)

    if not role_name:
        return

    role = discord.utils.get(user.guild.roles, name=role_name)
    
    if not role:
        print(f"Role '{role_name}' not found in server")
        return

    if role in user.roles:
        return

    try:
        await user.add_roles(role)
        print(f"Added role '{role_name}' to user {user.name}")
        
        await log_role_assignment(
            user_id=user.id,
            role_name=role_name,
            topic=topic,
            guild_id=user.guild.id
        )
    except discord.Forbidden:
        print(f"Bot doesn't have permission to add role '{role_name}'")
    except discord.HTTPException as e:
        print(f"Failed to add role '{role_name}': {e}")
