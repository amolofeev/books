import click
import uvicorn


@click.group()
def cli() -> None:
    """Init event loop, logging config etc."""


@cli.command(short_help="start app")
def start() -> None:
    """Start REST API application."""
    # Lazy import keeps CLI startup (e.g. `--help`) free of app initialization.
    from src.interface.rest.litestar.app import app  # noqa: PLC0415

    uvicorn.run(app, host="0.0.0.0", port=5000)


if __name__ == "__main__":
    cli()
