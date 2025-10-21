import discord

NO_DATA_MESSAGE = "No data available"


def format_weekly_stats(stats: dict) -> discord.Embed:
    weeks = stats['weeks_back']
    
    embed = discord.Embed(
        title=f"📊 Statistics for the past {weeks} week(s)",
        color=discord.Color.blue()
    )
    
    if stats['topic_stats']:
        embed.add_field(
            name="🔥 Popular Topics",
            value="\n".join([f"**{topic}**: {count} messages" for topic, count in stats['topic_stats'][:5]]),
            inline=False
        )
    else:
        embed.add_field(
            name="🔥 Popular Topics",
            value=NO_DATA_MESSAGE,
            inline=False
        )
    
    if stats['role_stats']:
        embed.add_field(
            name="🎯 Most Recommended Roles",
            value="\n".join([f"**{role_name}** ({topic}): {count} times" for topic, role_name, count in stats['role_stats'][:5]]),
            inline=False
        )
    else:
        embed.add_field(
            name="🎯 Most Recommended Roles",
            value=NO_DATA_MESSAGE,
            inline=False
        )
    
    if stats['user_activity']:
        embed.add_field(
            name="👥 Most Active Users",
            value="\n".join([f"**{display_name or username}**: {total_messages} messages, {topics_count} topics" 
                            for username, display_name, topics_count, total_messages in stats['user_activity'][:5]]),
            inline=False
        )
    else:
        embed.add_field(
            name="👥 Most Active Users",
            value=NO_DATA_MESSAGE,
            inline=False
        )
    
    return embed
