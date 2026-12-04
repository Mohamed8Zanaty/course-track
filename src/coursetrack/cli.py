import typer
from rich.console import Console
from rich.table import Table

from . import db, youtube
from .models import Playlist
from .progress import format_duration, summarize

app = typer.Typer(
    help="Track your progress through YouTube course playlists.",
    no_args_is_help=True
)
console = Console()

def _resolve(conn, ref: str) -> Playlist:
    playlist = db.get_playlist(conn, ref)
    if playlist is None:
        console.print(f"[red]No playlist found for: {ref}[/red]")
        console.print("Use [bold]ct list[/bold] to see tracked playlists.")
        raise typer.Exit(1)
    return playlist

def _progress_bar(percent: float) -> str:
    width = 20
    filled = int(round(percent / 100 * width))
    return "█" * filled + "░" * (width - filled)

@app.command()
def add(url: str):
    playlist_id = youtube.parse_playlist_id(url)
    if not playlist_id:
        console.print("[red]Could not find a playlist ID in that URL.[/red]")
        console.print("It needs a [bold]list=PL...[/bold] part.")
        raise typer.Exit(1)

    try:
        meta, videos = youtube.fetch_playlist_data(url)
    except Exception as e:
        console.print(f"[red]Could not fetch playlist: {e}[/red]")
        raise typer.Exit(1)

    playlist = Playlist(
        id=playlist_id,
        title=meta["title"],
        url=url,
        channel_title=meta["channel_title"],
    )
    conn = db.connect()
    db.upsert_playlist(conn, playlist, videos)
    conn.close()

    total_seconds = sum(v["duration_seconds"] for v in videos)
    console.print(
        f"[green]Added:[/green] {playlist.title} "
        f"({len(videos)} videos, {format_duration(total_seconds)} total)"
    )
    console.print("Mark videos done with: [bold]ct done <number>[/bold]")


@app.command(name="list")
def list_playlists():
    """Show all tracked playlists with count % and time %."""
    conn = db.connect()
    playlists = db.list_playlists(conn)
    if not playlists:
        console.print("No playlists yet. Add one with:")
        console.print('  [bold]ct add "https://www.youtube.com/playlist?list=PL..."[/bold]')
        conn.close()
        return

    table = Table(title="Tracked playlists")
    table.add_column("#", justify="right")
    table.add_column("Playlist")
    table.add_column("Videos", justify="right")
    table.add_column("Count %", justify="right")
    table.add_column("Time %", justify="right")
    table.add_column("Remaining", justify="right")

    for i, playlist in enumerate(playlists, start=1):
        videos = db.get_videos(conn, playlist.id)
        p = summarize(videos)
        table.add_row(
            str(i),
            playlist.title,
            f"{p.watched_count}/{p.total_count}",
            f"{p.count_percent:.0f}%",
            f"{p.time_percent:.0f}%",
            format_duration(p.remaining_seconds),
        )
    conn.close()
    console.print(table)


@app.command()
def show(ref: str):
    """Show one playlist: every video, progress, and current video."""
    conn = db.connect()
    playlist = _resolve(conn, ref)
    videos = db.get_videos(conn, playlist.id)
    p = summarize(videos)

    console.print(f"[bold]{playlist.title}[/bold]")
    if playlist.channel_title:
        console.print(f"[dim]{playlist.channel_title}[/dim]")
    console.print(
        f"Watched {p.watched_count}/{p.total_count} videos  •  "
        f"Count {p.count_percent:.0f}%  •  Time {p.time_percent:.0f}%  •  "
        f"Remaining {format_duration(p.remaining_seconds)}"
    )
    console.print(f"Count  {_progress_bar(p.count_percent)} {p.count_percent:.0f}%")
    console.print(f"Time   {_progress_bar(p.time_percent)} {p.time_percent:.0f}%")

    current = next((v for v in videos if not v.is_watched), None)
    if current:
        console.print(
            f"\n[bold]Current video:[/bold] #{current.position} {current.title} "
            f"({format_duration(current.duration_seconds)})"
        )
    else:
        console.print("\n[green]All videos watched — playlist complete![/green]")

    table = Table()
    table.add_column("#", justify="right")
    table.add_column("Video")
    table.add_column("Duration", justify="right")
    table.add_column("Done", justify="center")
    for video in videos:
        table.add_row(
            str(video.position),
            video.title,
            format_duration(video.duration_seconds),
            "✓" if video.is_watched else "",
        )
    conn.close()
    console.print(table)


@app.command()
def done(position: int, ref: str = typer.Argument("1")):
    """Mark a video as watched, by its number. Defaults to playlist 1."""
    conn = db.connect()
    playlist = _resolve(conn, ref)
    if db.set_watched(conn, playlist.id, position, True):
        video = db.get_video_by_position(conn, playlist.id, position)
        console.print(f"[green]Done:[/green] #{position} {video.title if video else ''}")
    else:
        console.print(f"[red]No video #{position} in {playlist.title}[/red]")
        raise typer.Exit(1)
    conn.close()


@app.command()
def undone(position: int, ref: str = typer.Argument("1")):
    """Mark a video as not watched, by its number."""
    conn = db.connect()
    playlist = _resolve(conn, ref)
    if db.set_watched(conn, playlist.id, position, False):
        console.print(f"[yellow]Undone:[/yellow] video #{position}")
    else:
        console.print(f"[red]No video #{position} in {playlist.title}[/red]")
        raise typer.Exit(1)
    conn.close()


@app.command()
def sync(ref: str = typer.Argument("1")):
    """Re-fetch a playlist: pick up new videos, update titles/durations."""
    conn = db.connect()
    playlist = _resolve(conn, ref)
    try:
        meta, videos = youtube.fetch_playlist_data(playlist.url)
    except Exception as e:
        console.print(f"[red]Could not fetch playlist: {e}[/red]")
        raise typer.Exit(1)

    playlist.title = meta["title"]
    playlist.channel_title = meta["channel_title"]
    db.upsert_playlist(conn, playlist, videos)
    conn.close()
    console.print(
        f"[green]Synced:[/green] {playlist.title} — now {len(videos)} videos. "
        "Watched marks were kept."
    )


@app.command()
def remove(ref: str):
    """Stop tracking a playlist (deletes its local data)."""
    conn = db.connect()
    playlist = _resolve(conn, ref)
    if not typer.confirm(f"Remove '{playlist.title}' from tracking?"):
        console.print("Cancelled.")
        conn.close()
        return
    db.delete_playlist(conn, playlist.id)
    conn.close()
    console.print(f"[yellow]Removed:[/yellow] {playlist.title}")


if __name__ == "__main__":
    app()
