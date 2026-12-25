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

def _parse_positions(specs: list[str]) -> list[int]:
    """Turn ['1-3', '7'] into [1, 2, 3, 7]. Sorted, no duplicates."""
    positions: list[int] = []
    for spec in specs:
        spec = spec.strip()
        if "-" in spec:
            parts = spec.split("-", 1)
            try:
                start = int(parts[0])
                end = int(parts[1])
            except ValueError:
                raise typer.BadParameter(f"Invalid range: {spec} (use like 1-5)")
            if start < 1 or end < start:
                raise typer.BadParameter(f"Invalid range: {spec} (use like 1-5)")
            positions.extend(range(start, end + 1))
        else:
            try:
                pos = int(spec)
            except ValueError:
                raise typer.BadParameter(f"Invalid video number: {spec}")
            if pos < 1:
                raise typer.BadParameter(f"Invalid video number: {spec}")
            positions.append(pos)
    return sorted(set(positions))

@app.command()
def done(
    specs: list[str] = typer.Argument(..., help="Video numbers, e.g. 1 2 3 or 1-5"),
    ref: str = typer.Option("1", "--ref", help="Playlist number or ID"),
):
    """Mark videos as watched. Examples: ct done 1 2 3 / ct done 1-5"""
    conn = db.connect()
    playlist = _resolve(conn, ref)
    positions = _parse_positions(specs)
    marked: list[int] = []
    missing: list[int] = []
    for position in positions:
        if db.set_watched(conn, playlist.id, position, True):
            marked.append(position)
        else:
            missing.append(position)
    if marked:
        console.print(f"[green]Done:[/green] {', '.join(str(p) for p in marked)}")
    if missing:
        console.print(f"[red]No video:[/red] {', '.join(str(p) for p in missing)}")
        raise typer.Exit(1)
    conn.close()


@app.command()
def undone(
    specs: list[str] = typer.Argument(..., help="Video numbers, e.g. 1 2 3 or 1-5"),
    ref: str = typer.Option("1", "--ref", help="Playlist number or ID"),
):
    """Mark videos as not watched. Examples: ct undone 1 2 3 / ct undone 1-5"""
    conn = db.connect()
    playlist = _resolve(conn, ref)
    positions = _parse_positions(specs)
    marked: list[int] = []
    missing: list[int] = []
    for position in positions:
        if db.set_watched(conn, playlist.id, position, False):
            marked.append(position)
        else:
            missing.append(position)
    if marked:
        console.print(f"[yellow]Undone:[/yellow] {', '.join(str(p) for p in marked)}")
    if missing:
        console.print(f"[red]No video:[/red] {', '.join(str(p) for p in missing)}")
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
    conn = db.connect()
    playlist = _resolve(conn, ref)
    if not typer.confirm(f"Remove '{playlist.title}' from tracking?"):
        console.print("Cancelled.")
        conn.close()
        return
    db.delete_playlist(conn, playlist.id)
    conn.close()
    console.print(f"[yellow]Removed:[/yellow] {playlist.title}")

@app.command()
def serve(host: str = "127.0.0.1", port: int = 8765):
    import uvicorn
    from .server import app as fastapi_app
    console.print(f"[green]coursetrack server running on http://{host}:{port}[/green]")
    console.print("Press Ctrl+C to stop.")
    uvicorn.run(fastapi_app, host=host, port=port)


@app.command()
def track(
    player: str = typer.Option("streamtube", "--player"),
    server: str = typer.Option(
        "http://127.0.0.1:8765", "--server"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
):
    """Track playback from an external MPRIS player."""
    from .player_tracker import PlayerTracker

    PlayerTracker(
        player=player,
        server=server,
        verbose=verbose,
    ).run()


if __name__ == "__main__":
    app()
