#!/usr/bin/env python3
"""
YouTube Research Tool
Leikur að rannsaka YouTube - leita að myndböndum, greina rásir og fá tölfræði.
"""

import os
import sys
from datetime import datetime

import click
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from rich.console import Console
from rich.table import Table
from rich import box
from rich.panel import Panel
from rich.text import Text

load_dotenv()

console = Console()


def get_youtube_client():
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        console.print("[bold red]Villa:[/bold red] YOUTUBE_API_KEY vantar í .env skrá.")
        console.print("Búðu til .env skrá með: YOUTUBE_API_KEY=þín_lykill")
        sys.exit(1)
    return build("youtube", "v3", developerKey=api_key)


def format_number(n):
    """Snýr tölu í læsilegt form, t.d. 1500000 -> 1.5M"""
    try:
        n = int(n)
    except (ValueError, TypeError):
        return "N/A"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def parse_iso_duration(duration):
    """Breytir ISO 8601 tíma (PT4M13S) í MM:SS"""
    import re
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration)
    if not match:
        return duration
    hours, minutes, seconds = (int(x) if x else 0 for x in match.groups())
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


@click.group()
def cli():
    """YouTube Research Tool - Rannsaka YouTube gögn á einfaldan hátt."""
    pass


@cli.command("search")
@click.argument("query")
@click.option("--max", "max_results", default=10, show_default=True, help="Hámarksfjöldi niðurstaðna")
@click.option("--order", default="relevance", show_default=True,
              type=click.Choice(["relevance", "date", "viewCount", "rating", "title"]),
              help="Röðun niðurstaðna")
@click.option("--lang", default=None, help="Tungumálakóði, t.d. 'is' eða 'en'")
def search_videos(query, max_results, order, lang):
    """Leita að myndböndum á YouTube.

    \b
    Dæmi:
      python youtube_research.py search "python tutorial"
      python youtube_research.py search "íslenska tónlist" --order date --max 5
    """
    youtube = get_youtube_client()
    console.print(f"\n[bold cyan]Leita að:[/bold cyan] {query}\n")

    try:
        params = {
            "q": query,
            "part": "snippet",
            "type": "video",
            "maxResults": min(max_results, 50),
            "order": order,
        }
        if lang:
            params["relevanceLanguage"] = lang

        search_response = youtube.search().list(**params).execute()
        items = search_response.get("items", [])

        if not items:
            console.print("[yellow]Engar niðurstöður fundust.[/yellow]")
            return

        # Sækja tölfræði fyrir öll myndböndin í einu
        video_ids = [item["id"]["videoId"] for item in items]
        stats_response = youtube.videos().list(
            part="statistics,contentDetails",
            id=",".join(video_ids)
        ).execute()
        stats_map = {v["id"]: v for v in stats_response.get("items", [])}

        table = Table(
            title=f"Leitarniðurstöður: \"{query}\"",
            box=box.ROUNDED,
            show_lines=True,
            highlight=True,
        )
        table.add_column("#", style="dim", width=3, justify="right")
        table.add_column("Titill", style="bold", max_width=45)
        table.add_column("Rás", style="cyan", max_width=25)
        table.add_column("Views", justify="right", style="green")
        table.add_column("Likes", justify="right", style="yellow")
        table.add_column("Lengd", justify="right", style="magenta")
        table.add_column("Dags.", justify="right", style="dim")
        table.add_column("Video ID", style="dim")

        for i, item in enumerate(items, 1):
            snippet = item["snippet"]
            video_id = item["id"]["videoId"]
            stat = stats_map.get(video_id, {})
            statistics = stat.get("statistics", {})
            content = stat.get("contentDetails", {})

            published = snippet.get("publishedAt", "")[:10]
            duration = parse_iso_duration(content.get("duration", ""))

            table.add_row(
                str(i),
                snippet.get("title", ""),
                snippet.get("channelTitle", ""),
                format_number(statistics.get("viewCount")),
                format_number(statistics.get("likeCount")),
                duration,
                published,
                video_id,
            )

        console.print(table)
        console.print(f"\n[dim]Slóð: https://www.youtube.com/watch?v=VIDEO_ID[/dim]")

    except HttpError as e:
        console.print(f"[bold red]YouTube API villa:[/bold red] {e}")


@cli.command("channel")
@click.argument("channel_id")
@click.option("--videos", "show_videos", default=10, show_default=True, help="Sýna nýjustu myndböndin")
def analyze_channel(channel_id, show_videos):
    """Greina YouTube rás og sýna tölfræði.

    \b
    Dæmi:
      python youtube_research.py channel UCxxxxxxxxxxxxxxxxxxxxxx
      python youtube_research.py channel @channelhandle
    """
    youtube = get_youtube_client()

    # Styður bæði channel ID og @handle
    params = {"part": "snippet,statistics,contentDetails"}
    if channel_id.startswith("@") or not channel_id.startswith("UC"):
        params["forHandle"] = channel_id.lstrip("@")
    else:
        params["id"] = channel_id

    try:
        response = youtube.channels().list(**params).execute()
        channels = response.get("items", [])

        if not channels:
            console.print(f"[yellow]Rás fannst ekki: {channel_id}[/yellow]")
            return

        ch = channels[0]
        snippet = ch["snippet"]
        stats = ch["statistics"]
        uploads_playlist = ch["contentDetails"]["relatedPlaylists"]["uploads"]

        # Upplýsingaspjald
        info = Text()
        info.append(snippet.get("title", ""), style="bold yellow")
        info.append(f"\n{snippet.get('description', '')[:200]}", style="dim")

        console.print(Panel(info, title="Rásarupplýsingar", border_style="cyan"))

        # Tölfræðitafla
        stat_table = Table(box=box.SIMPLE, show_header=False)
        stat_table.add_column("Flokkur", style="cyan")
        stat_table.add_column("Gildi", style="bold white", justify="right")
        stat_table.add_row("Áskrifendur", format_number(stats.get("subscriberCount")))
        stat_table.add_row("Heildaráhorf", format_number(stats.get("viewCount")))
        stat_table.add_row("Fjöldi myndbanda", format_number(stats.get("videoCount")))
        stat_table.add_row("Stofnað", snippet.get("publishedAt", "")[:10])
        stat_table.add_row("Land", snippet.get("country", "N/A"))
        console.print(stat_table)

        # Nýjustu myndböndin
        if show_videos > 0:
            console.print(f"\n[bold]Nýjustu {show_videos} myndböndin:[/bold]")
            pl_response = youtube.playlistItems().list(
                part="snippet",
                playlistId=uploads_playlist,
                maxResults=min(show_videos, 50),
            ).execute()
            pl_items = pl_response.get("items", [])
            vid_ids = [p["snippet"]["resourceId"]["videoId"] for p in pl_items]

            stats_resp = youtube.videos().list(
                part="statistics,contentDetails",
                id=",".join(vid_ids)
            ).execute()
            stats_map = {v["id"]: v for v in stats_resp.get("items", [])}

            vid_table = Table(box=box.ROUNDED, show_lines=True)
            vid_table.add_column("#", style="dim", width=3, justify="right")
            vid_table.add_column("Titill", style="bold", max_width=50)
            vid_table.add_column("Views", justify="right", style="green")
            vid_table.add_column("Likes", justify="right", style="yellow")
            vid_table.add_column("Lengd", justify="right", style="magenta")
            vid_table.add_column("Dags.", justify="right", style="dim")

            for i, pl_item in enumerate(pl_items, 1):
                sn = pl_item["snippet"]
                vid_id = sn["resourceId"]["videoId"]
                sv = stats_map.get(vid_id, {})
                s = sv.get("statistics", {})
                cd = sv.get("contentDetails", {})
                vid_table.add_row(
                    str(i),
                    sn.get("title", ""),
                    format_number(s.get("viewCount")),
                    format_number(s.get("likeCount")),
                    parse_iso_duration(cd.get("duration", "")),
                    sn.get("publishedAt", "")[:10],
                )

            console.print(vid_table)

    except HttpError as e:
        console.print(f"[bold red]YouTube API villa:[/bold red] {e}")


@cli.command("video")
@click.argument("video_id")
def video_stats(video_id):
    """Sýna nákvæmar upplýsingar og tölfræði um eitt myndband.

    \b
    Dæmi:
      python youtube_research.py video dQw4w9WgXcQ
    """
    youtube = get_youtube_client()

    try:
        response = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=video_id,
        ).execute()

        videos = response.get("items", [])
        if not videos:
            console.print(f"[yellow]Myndband fannst ekki: {video_id}[/yellow]")
            return

        v = videos[0]
        snippet = v["snippet"]
        stats = v["statistics"]
        content = v["contentDetails"]

        title_text = Text(snippet.get("title", ""), style="bold yellow")
        console.print(Panel(title_text, border_style="cyan"))

        table = Table(box=box.SIMPLE, show_header=False)
        table.add_column("Flokkur", style="cyan")
        table.add_column("Gildi", style="bold white")

        table.add_row("Rás", snippet.get("channelTitle", ""))
        table.add_row("Birting", snippet.get("publishedAt", "")[:10])
        table.add_row("Lengd", parse_iso_duration(content.get("duration", "")))
        table.add_row("Áhorf", format_number(stats.get("viewCount")))
        table.add_row("Likes", format_number(stats.get("likeCount")))
        table.add_row("Athugasemdir", format_number(stats.get("commentCount")))
        table.add_row("Tungumál", snippet.get("defaultAudioLanguage", "N/A"))
        table.add_row("Slóð", f"https://www.youtube.com/watch?v={video_id}")

        console.print(table)

        tags = snippet.get("tags", [])
        if tags:
            console.print(f"\n[bold cyan]Tags ({len(tags)}):[/bold cyan]")
            console.print("  " + " • ".join(f"[dim]{t}[/dim]" for t in tags[:20]))

        desc = snippet.get("description", "").strip()
        if desc:
            console.print(f"\n[bold cyan]Lýsing:[/bold cyan]")
            console.print(f"[dim]{desc[:500]}{'...' if len(desc) > 500 else ''}[/dim]")

    except HttpError as e:
        console.print(f"[bold red]YouTube API villa:[/bold red] {e}")


@cli.command("trending")
@click.option("--region", default="IS", show_default=True, help="Landkóði, t.d. IS, US, GB")
@click.option("--category", default="0", show_default=True,
              help="Flokkur (0=Allt, 10=Tónlist, 20=Leikir, 22=Blog, 23=Gaman, 24=Skemmtun, 25=Fréttir)")
@click.option("--max", "max_results", default=15, show_default=True, help="Hámarksfjöldi")
def trending_videos(region, category, max_results):
    """Sýna vinsælustu/trending myndböndin á YouTube.

    \b
    Dæmi:
      python youtube_research.py trending
      python youtube_research.py trending --region US --category 10 --max 20
    """
    youtube = get_youtube_client()

    category_names = {
        "0": "Allt", "10": "Tónlist", "15": "Gæludýr/Dýr",
        "17": "Íþróttir", "20": "Leikir", "22": "Blog",
        "23": "Gaman/Comedy", "24": "Skemmtun", "25": "Fréttir",
        "26": "DIY/Sérfræði", "27": "Menntun", "28": "Vísindi/Tækni",
    }
    cat_name = category_names.get(category, f"Flokkur {category}")

    console.print(f"\n[bold cyan]Trending í {region} - {cat_name}[/bold cyan]\n")

    try:
        response = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            chart="mostPopular",
            regionCode=region,
            videoCategoryId=category,
            maxResults=min(max_results, 50),
        ).execute()

        items = response.get("items", [])
        if not items:
            console.print("[yellow]Engar niðurstöður.[/yellow]")
            return

        table = Table(
            title=f"Trending: {region} / {cat_name}",
            box=box.ROUNDED,
            show_lines=True,
        )
        table.add_column("#", style="dim", width=3, justify="right")
        table.add_column("Titill", style="bold", max_width=45)
        table.add_column("Rás", style="cyan", max_width=22)
        table.add_column("Views", justify="right", style="green")
        table.add_column("Likes", justify="right", style="yellow")
        table.add_column("Lengd", justify="right", style="magenta")
        table.add_column("Dags.", justify="right", style="dim")

        for i, v in enumerate(items, 1):
            sn = v["snippet"]
            st = v.get("statistics", {})
            cd = v.get("contentDetails", {})
            table.add_row(
                str(i),
                sn.get("title", ""),
                sn.get("channelTitle", ""),
                format_number(st.get("viewCount")),
                format_number(st.get("likeCount")),
                parse_iso_duration(cd.get("duration", "")),
                sn.get("publishedAt", "")[:10],
            )

        console.print(table)

    except HttpError as e:
        console.print(f"[bold red]YouTube API villa:[/bold red] {e}")


@cli.command("compare")
@click.argument("video_ids", nargs=-1, required=True)
def compare_videos(video_ids):
    """Bera saman mörg myndböndin hlið við hlið.

    \b
    Dæmi:
      python youtube_research.py compare dQw4w9WgXcQ xxxxxxxxxxx yyyyyyyyyyy
    """
    youtube = get_youtube_client()

    if len(video_ids) < 2:
        console.print("[yellow]Gefðu upp a.m.k. 2 video ID til að bera saman.[/yellow]")
        return

    try:
        response = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(video_ids),
        ).execute()

        items = response.get("items", [])
        if not items:
            console.print("[yellow]Engin myndböndin fundust.[/yellow]")
            return

        table = Table(
            title="Samanburður myndbanda",
            box=box.ROUNDED,
            show_lines=True,
        )
        table.add_column("Flokkur", style="cyan")
        for v in items:
            title = v["snippet"].get("title", "")[:30]
            table.add_column(title, justify="right", style="bold white")

        rows = [
            ("Rás", lambda v: v["snippet"].get("channelTitle", "")[:20]),
            ("Birting", lambda v: v["snippet"].get("publishedAt", "")[:10]),
            ("Lengd", lambda v: parse_iso_duration(v["contentDetails"].get("duration", ""))),
            ("Áhorf", lambda v: format_number(v["statistics"].get("viewCount"))),
            ("Likes", lambda v: format_number(v["statistics"].get("likeCount"))),
            ("Athugasemdir", lambda v: format_number(v["statistics"].get("commentCount"))),
        ]

        for label, getter in rows:
            table.add_row(label, *[getter(v) for v in items])

        console.print(table)

    except HttpError as e:
        console.print(f"[bold red]YouTube API villa:[/bold red] {e}")


if __name__ == "__main__":
    cli()
