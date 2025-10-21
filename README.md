# Dobby Role Manager

A Discord bot that automatically assigns roles to users based on their message content and provides weekly statistics about community activity.

## Features

- **Automatic Role Assignment**: Analyzes user messages to detect topics and assigns relevant roles when users reach a threshold
- **Topic Detection**: Uses keyword matching to identify 20 different topics including technology, health, science, business, education, and more
- **Weekly Statistics**: Automatically sends weekly activity reports to moderators every Monday at 8:00 AM
- **Database Tracking**: Stores user activity, topic statistics, and role assignment history
- **Role Management**: Automatically creates and syncs roles from configuration files

## Installation

1. Clone the repository:
```bash
git clone https://github.com/maivankien/dobby-role-manager.git
cd dobby-role-manager
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file with the following variables:
```
DISCORD_TOKEN=your_discord_bot_token
MOD_USER_ID=your_moderator_user_id
COUNT_TOPIC_ADD_ROLE=number
```

4. Run the bot:
```bash
python main.py
```

## Configuration

### Role-Topic Mapping
Edit `data/role_topic.json` to customize which roles are assigned for each topic:
```json
{
    "technology": "Tech Talker",
    "health": "Wellness Advocate",
    "science": "Science Enthusiast"
}
```

### Topic Keywords
Modify `data/topic_keywords.json` to add or update keywords for topic detection:
```json
{
    "technology": ["artificial intelligence", "machine learning", "programming"],
    "health": ["fitness", "nutrition", "wellness"]
}
```

## Database Schema

The bot uses SQLite with the following tables:

- **users**: Stores user information and activity
- **user_topic_stats**: Tracks message counts per topic per user
- **role_history**: Logs all role assignments with timestamps

## Bot Permissions

The bot requires the following Discord permissions:
- Send Messages
- Manage Roles
- Read Message History
- View Channels

## Weekly Statistics

The bot automatically sends weekly reports containing:
- Most popular topics
- Most assigned roles
- Most active users

Reports are sent every Monday at 8:00 AM to the configured moderator.

## Architecture

- **main.py**: Bot initialization and event handling
- **src/database.py**: Database operations and statistics
- **src/role.py**: Role management and synchronization
- **src/topic.py**: Topic detection and role assignment logic
- **src/weekly_stats.py**: Statistics formatting and reporting

## Dependencies

- discord.py: Discord API wrapper
- aiosqlite: Async SQLite database
- schedule: Task scheduling
- python-dotenv: Environment variable management
